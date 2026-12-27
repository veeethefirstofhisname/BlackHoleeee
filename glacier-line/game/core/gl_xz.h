// Reads .xz files (LZMA2), the small packing of models and of the valley. Everything of the format that a packer writes for plain data is here:
// stored and packed chunks, resets, several blocks, several streams, checks CRC32 and CRC64 (SHA256 is stepped over). Not here: filters for programs, delta.
// Two steps: first the frame is walked from chunk to chunk (sizes, index, footers), so the size of the output is known and memory is taken once; then the chunks are unpacked.
// Broken or cut data gives false and never touches memory outside of the buffers. No shared state: many threads may unpack at the same time.
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <memory>
#include <vector>

namespace gl {

/// tables for a check that takes 8 bytes at a time; made by the compiler, so no thread ever waits for them
template <class T> struct CrcTable {
    T t[8][256];
    constexpr explicit CrcTable(T poly) : t() {
        for (int i = 0; i < 256; ++i) {
            T c = static_cast<T>(i);
            for (int k = 0; k < 8; ++k) c = (c & 1u) ? (c >> 1) ^ poly : c >> 1;
            t[0][i] = c;
        }
        for (int j = 1; j < 8; ++j) for (int i = 0; i < 256; ++i) t[j][i] = (t[j - 1][i] >> 8) ^ t[0][t[j - 1][i] & 255u];
    }
};
inline constexpr CrcTable<std::uint32_t> kCrc32{0xEDB88320u};
inline constexpr CrcTable<std::uint64_t> kCrc64{0xC96C5795D7870F42ull};

inline std::uint32_t xz_little32(const std::uint8_t* p) { return static_cast<std::uint32_t>(p[0]) | static_cast<std::uint32_t>(p[1]) << 8 | static_cast<std::uint32_t>(p[2]) << 16 | static_cast<std::uint32_t>(p[3]) << 24; }
inline std::uint64_t xz_little64(const std::uint8_t* p) { return static_cast<std::uint64_t>(xz_little32(p)) | static_cast<std::uint64_t>(xz_little32(p + 4)) << 32; }

inline std::uint32_t xz_crc32(const std::uint8_t* p, std::size_t n) {
    const auto& t = kCrc32.t; std::uint32_t c = 0xFFFFFFFFu;
    for (; n >= 8; n -= 8, p += 8) {
        const std::uint32_t a = c ^ xz_little32(p), b = xz_little32(p + 4);
        c = t[7][a & 255] ^ t[6][a >> 8 & 255] ^ t[5][a >> 16 & 255] ^ t[4][a >> 24] ^ t[3][b & 255] ^ t[2][b >> 8 & 255] ^ t[1][b >> 16 & 255] ^ t[0][b >> 24];
    }
    for (; n; --n, ++p) c = c >> 8 ^ t[0][(c ^ *p) & 255];
    return ~c;
}
inline std::uint64_t xz_crc64(const std::uint8_t* p, std::size_t n) {
    const auto& t = kCrc64.t; std::uint64_t c = ~std::uint64_t{0};
    for (; n >= 8; n -= 8, p += 8) {
        const std::uint64_t a = c ^ xz_little64(p);
        c = t[7][a & 255] ^ t[6][a >> 8 & 255] ^ t[5][a >> 16 & 255] ^ t[4][a >> 24 & 255] ^ t[3][a >> 32 & 255] ^ t[2][a >> 40 & 255] ^ t[1][a >> 48 & 255] ^ t[0][a >> 56];
    }
    for (; n; --n, ++p) c = c >> 8 ^ t[0][(c ^ *p) & 255];
    return ~c;
}

/// the range decoder: every bit has its own probability (0 to 2048) that learns
struct LzmaRange {
    const std::uint8_t* in; std::uint32_t range, code;
    void fill() { if (range < (1u << 24)) { range <<= 8; code = code << 8 | *in++; } }
    /// a bit that decides about the way through the program
    bool bit(std::uint16_t& p) {
        fill(); const std::uint32_t bound = (range >> 11) * p;
        if (code < bound) { range = bound; p = static_cast<std::uint16_t>(p + ((2048u - p) >> 5)); return false; }
        range -= bound; code -= bound; p = static_cast<std::uint16_t>(p - (p >> 5)); return true;
    }
    /// a bit of a number: nobody can guess it, so no jump. All ones for 1, zero for 0
    std::uint32_t mask(std::uint16_t& p) {
        fill(); const std::uint32_t was = p, bound = (range >> 11) * was, one = 0u - static_cast<std::uint32_t>(code >= bound);
        range -= bound; range += ~one & (bound - range); code -= bound; code += ~one & bound;
        // one step of learning for both cases: with 31 - 2048 the shift of the negative number rounds as (2048 - p) >> 5 does
        p = static_cast<std::uint16_t>(static_cast<std::int32_t>(was) - ((static_cast<std::int32_t>(was) + (static_cast<std::int32_t>(~one) & (31 - 2048))) >> 5)); return one;
    }
    /// number with n bits, highest first; every beginning of the number has its own probabilities
    std::uint32_t tree(std::uint16_t* p, int n) { std::uint32_t m = 1; for (int i = 0; i < n; ++i) m = m + m - mask(p[m]); return m - (1u << n); }
    /// the same, lowest bit first
    std::uint32_t tree_back(std::uint16_t* p, int n) {
        std::uint32_t m = 1, x = 0;
        for (int i = 0; i < n; ++i) { const std::uint32_t one = mask(p[m]); m = m + m - one; x |= (one & 1u) << i; }
        return x;
    }
    /// n bits without a probability
    std::uint32_t plain(int n) {
        std::uint32_t x = 0;
        for (int i = 0; i < n; ++i) { fill(); range >>= 1; const std::uint32_t one = 0u - static_cast<std::uint32_t>(code >= range); code -= range & one; x = x + x - one; }
        return x;
    }
};

/// what the decoder keeps from chunk to chunk
class Lzma {
public:
    /// properties of a chunk: (pb * 5 + lp) * 9 + lc
    bool set(std::uint8_t props) {
        if (props > 224) return false;
        lc_ = props % 9; lp_ = props / 9 % 5; const int pb = props / 45; if (lc_ + lp_ > 4) return false;
        lp_mask_ = (1u << lp_) - 1; pb_mask_ = (1u << pb) - 1; return true;
    }
    void reset() {
        const std::size_t n = kLiteral + (std::size_t{0x300} << (lc_ + lp_)); for (std::size_t i = 0; i < n; ++i) p_[i] = 1024;
        state_ = 0; for (std::uint32_t& r : rep_) r = 0;
    }
    /// one chunk: exactly `packed` bytes from `in` become exactly `size` bytes at `to`. begin: start of the dictionary (what is written since its last reset), end: end of the whole output
    bool unpack(const std::uint8_t* in, std::size_t packed, std::uint8_t* const begin, std::uint8_t* to, std::size_t size, const std::uint8_t* const end) {
        if (packed < 5 || in[0] != 0) return false;
        // one symbol never eats more than 22 bytes. So the test for the end of the input is needed once per symbol, if the last 32 bytes are read from a copy with zeros behind it
        std::uint8_t tail[64] = {}; const std::uint8_t* stop = in + packed; bool last = false;
        LzmaRange r{in + 5, 0xFFFFFFFFu, static_cast<std::uint32_t>(in[1]) << 24 | static_cast<std::uint32_t>(in[2]) << 16 | static_cast<std::uint32_t>(in[3]) << 8 | in[4]};
        const std::uint8_t* turn = packed > 37 ? stop - 32 : r.in;
        std::uint32_t state = state_, rep0 = rep_[0], rep1 = rep_[1], rep2 = rep_[2], rep3 = rep_[3];
        std::uint8_t* const goal = to + size; const int lc = lc_; const std::uint32_t lp_mask = lp_mask_, pb_mask = pb_mask_; std::uint16_t* const p = p_;
        while (to < goal) {
            if (r.in >= turn) {
                if (!last) { const std::size_t left = static_cast<std::size_t>(stop - r.in); std::memcpy(tail, r.in, left); r.in = tail; stop = tail + left; turn = stop + 1; last = true; }
                else return false;
            }
            const std::size_t have = static_cast<std::size_t>(to - begin); const std::uint32_t at = static_cast<std::uint32_t>(have), ps = at & pb_mask;
            if (!r.bit(p[kMatch + state * 16 + ps])) {                                                    // one byte as it is
                std::uint16_t* const q = p + kLiteral + std::size_t{0x300} * (((at & lp_mask) << lc) + ((have ? to[-1] : 0u) >> (8 - lc))); std::uint32_t m = 1;
                if (state < 7) { for (int i = 0; i < 8; ++i) m = m + m - r.mask(q[m]); }
                else {                                                                                    // after a match: the byte that would have gone on with it is a hint what this one is not
                    std::uint32_t hint = to[-static_cast<std::ptrdiff_t>(rep0) - 1], same = 0x100;
                    for (int i = 0; i < 8; ++i) { hint <<= 1; const std::uint32_t h = hint & same, one = r.mask(q[same + h + m]); m = m + m - one; same &= h ^ ~one; }
                }
                *to++ = static_cast<std::uint8_t>(m); state = state < 4 ? 0 : (state < 10 ? state - 3 : state - 6); continue;
            }
            std::uint32_t len;
            if (!r.bit(p[kRep + state])) {                                                                // new distance
                rep3 = rep2; rep2 = rep1; rep1 = rep0; len = length(r, p + kLen, ps); state = state < 7 ? 7 : 10;
                const std::uint32_t slot = r.tree(p + kSlot + 64 * (len < 6 ? len - 2 : 3), 6);
                if (slot < 4) rep0 = slot;
                else {
                    const int n = static_cast<int>(slot >> 1) - 1; rep0 = (2u | (slot & 1u)) << n;
                    if (slot < 14) rep0 += r.tree_back(p + kSpecial + 32 * (slot - 4), n);
                    else { rep0 += r.plain(n - 4) << 4; rep0 += r.tree_back(p + kAlign, 4); }
                }
            } else {                                                                                      // one of the last four distances
                if (!r.bit(p[kRep0 + state])) {
                    if (!r.bit(p[kRep0Long + state * 16 + ps])) {
                        if (rep0 >= have) return false;
                        *to = to[-static_cast<std::ptrdiff_t>(rep0) - 1]; ++to; state = state < 7 ? 9 : 11; continue;
                    }
                } else {
                    std::uint32_t d;
                    if (!r.bit(p[kRep1 + state])) d = rep1;
                    else {
                        if (!r.bit(p[kRep2 + state])) d = rep2;
                        else { d = rep3; rep3 = rep2; }
                        rep2 = rep1;
                    }
                    rep1 = rep0; rep0 = d;
                }
                len = length(r, p + kRepLen, ps); state = state < 7 ? 8 : 11;
            }
            if (rep0 >= have || len > static_cast<std::size_t>(goal - to)) return false;
            const std::size_t d = std::size_t{rep0} + 1; const std::uint8_t* from = to - d; std::uint8_t* const to_end = to + len;
            if (d >= 16 && static_cast<std::size_t>(end - to) >= len + 16u) { do { std::memcpy(to, from, 16); to += 16; from += 16; } while (to < to_end); }      // may write up to 15 bytes too many; the next ones cover them
            else if (d == 1) std::memset(to, *from, len);
            else { do *to++ = *from++; while (to < to_end); }
            to = to_end;
        }
        if (!last || r.in > stop) return false;                                                           // not in the copy yet: more than 10 bytes are left over
        r.fill(); state_ = state; rep_[0] = rep0; rep_[1] = rep1; rep_[2] = rep2; rep_[3] = rep3;
        return r.in == stop && r.code == 0;
    }

private:
    // places of the probabilities. A length has: choice, choice, 16 * 8 low, 16 * 8 middle, 256 high
    static constexpr std::size_t kMatch = 0, kRep = 192, kRep0 = 204, kRep1 = 216, kRep2 = 228, kRep0Long = 240, kSlot = 432, kSpecial = 688, kAlign = 1008, kLen = 1024, kRepLen = 1538, kLiteral = 2052, kAll = kLiteral + 0x300 * 16;
    static std::uint32_t length(LzmaRange& r, std::uint16_t* p, std::uint32_t ps) {
        if (!r.bit(p[0])) return 2 + r.tree(p + 2 + 8 * ps, 3);
        if (!r.bit(p[1])) return 10 + r.tree(p + 130 + 8 * ps, 3);
        return 18 + r.tree(p + 258, 8);
    }
    std::uint16_t p_[kAll] = {}; std::uint32_t state_ = 0, rep_[4] = {}, lp_mask_ = 0, pb_mask_ = 0; int lc_ = 0, lp_ = 0;
};

/// one chunk (packed 0: stored) and one block of the file
struct XzChunk { const std::uint8_t* in; std::uint32_t packed, size; std::uint8_t control, props; };
struct XzBlock { std::size_t chunks; std::uint64_t whole, size; const std::uint8_t* sum; int kind; };

/// whole number with 7 bits per byte
inline bool xz_number(const std::uint8_t* d, std::size_t n, std::size_t& p, std::uint64_t& x) {
    x = 0;
    for (int i = 0; i < 9; ++i) {
        if (p >= n) return false;
        const std::uint8_t b = d[p++]; x |= static_cast<std::uint64_t>(b & 127) << (7 * i);
        if (!(b & 128)) return b != 0 || i == 0;
    }
    return false;
}

/// one block from its header on: writes down the chunks, p goes behind the check
inline bool xz_block(const std::uint8_t* d, std::size_t n, std::size_t& p, int kind, std::size_t sum, std::vector<XzChunk>& chunks, XzBlock& b) {
    const std::size_t start = p, head = (std::size_t{d[p]} + 1) * 4; if (n - p < head || xz_little32(d + p + head - 4) != xz_crc32(d + p, head - 4)) return false;
    const std::size_t he = p + head - 4; const std::uint8_t flags = d[p + 1]; p += 2; if (flags & 0x3F) return false;      // exactly one filter
    std::uint64_t packed = 0, size = 0, id = 0, len = 0;
    if ((flags & 64) && (!xz_number(d, he, p, packed) || !packed)) return false;
    if ((flags & 128) && !xz_number(d, he, p, size)) return false;
    if (!xz_number(d, he, p, id) || id != 0x21 || !xz_number(d, he, p, len) || len != 1 || p >= he || d[p++] > 40) return false;
    while (p < he) if (d[p++]) return false;
    p = start + head; const std::size_t body = p, first = chunks.size(); bool need_dict = true, need_props = true; b.size = 0;
    for (;;) {
        if (p >= n) return false;
        XzChunk c{}; c.control = d[p++]; if (!c.control) break;
        if (c.control >= 0xE0 || c.control == 1) { need_dict = false; need_props = true; }
        else if (need_dict) return false;
        if (c.control < 0x80) {
            if (c.control > 2 || n - p < 2) return false;
            c.size = (static_cast<std::uint32_t>(d[p]) << 8 | d[p + 1]) + 1; p += 2; if (n - p < c.size) return false;
            c.in = d + p; p += c.size;
        } else {
            if (n - p < 5) return false;
            c.size = ((c.control & 31u) << 16 | static_cast<std::uint32_t>(d[p]) << 8 | d[p + 1]) + 1; c.packed = (static_cast<std::uint32_t>(d[p + 2]) << 8 | d[p + 3]) + 1; p += 4;
            if (c.control >= 0xC0) { c.props = d[p++]; need_props = false; }
            else if (need_props) return false;
            if (n - p < c.packed || c.size > std::uint64_t{c.packed} * 8192) return false;                // no chunk can be packed tighter than about 1 : 7100
            c.in = d + p; p += c.packed;
        }
        b.size += c.size; chunks.push_back(c);
    }
    const std::size_t used = p - body; if (((flags & 64) && packed != used) || ((flags & 128) && size != b.size)) return false;
    for (std::size_t k = used; k & 3; ++k) if (p >= n || d[p++]) return false;
    if (n - p < sum) return false;
    b.sum = d + p; p += sum; b.whole = head + used + sum; b.kind = kind; b.chunks = chunks.size() - first; return true;
}

/// the frame of the whole file: all streams with their blocks, and whether the index and the footers agree with them
inline bool xz_frame(const std::uint8_t* d, std::size_t n, std::vector<XzChunk>& chunks, std::vector<XzBlock>& blocks) {
    static constexpr std::uint8_t magic[6] = {0xFD, '7', 'z', 'X', 'Z', 0};
    static constexpr std::uint8_t sums[16] = {0, 4, 4, 4, 8, 8, 8, 16, 16, 16, 32, 32, 32, 64, 64, 64};
    std::size_t p = 0;
    do {
        if (n - p < 32 || std::memcmp(d + p, magic, 6) || d[p + 6] || d[p + 7] > 15 || xz_little32(d + p + 8) != xz_crc32(d + p + 6, 2)) return false;
        const std::size_t head = p, before = blocks.size(); const int kind = d[p + 7]; p += 12;
        for (;;) {
            if (p >= n) return false;
            if (!d[p]) break;
            XzBlock b{}; if (!xz_block(d, n, p, kind, sums[kind], chunks, b)) return false;
            blocks.push_back(b);
        }
        const std::size_t index = p++; std::uint64_t count, x, y; if (!xz_number(d, n, p, count) || count != blocks.size() - before) return false;
        for (std::size_t i = before; i < blocks.size(); ++i) if (!xz_number(d, n, p, x) || !xz_number(d, n, p, y) || x != blocks[i].whole || y != blocks[i].size) return false;
        while ((p - index) & 3) if (p >= n || d[p++]) return false;
        if (n - p < 16 || xz_little32(d + p) != xz_crc32(d + index, p - index)) return false;
        p += 4; if (xz_little32(d + p) != xz_crc32(d + p + 4, 6) || (std::uint64_t{xz_little32(d + p + 4)} + 1) * 4 != p - index || d[p + 8] || d[p + 9] != d[head + 7] || d[p + 10] != 'Y' || d[p + 11] != 'Z') return false;
        p += 12; while (n - p >= 4 && !xz_little32(d + p)) p += 4;                                           // zeros between streams and at the end are allowed
    } while (p < n);
    return true;
}

/// unpacks a whole .xz file (all its streams, one after the other). False: broken, cut, or larger than `most` bytes; then out is empty
inline bool unxz(const std::uint8_t* d, std::size_t n, std::vector<std::uint8_t>& out, std::size_t most = std::size_t{1} << 31) {
    out.clear(); std::vector<XzChunk> chunks; std::vector<XzBlock> blocks; if (!d || !xz_frame(d, n, chunks, blocks)) return false;
    std::uint64_t all = 0; for (const XzBlock& b : blocks) { all += b.size; if (all > most) return false; }
    if (!all) return true;
    out.resize(static_cast<std::size_t>(all)); std::uint8_t* to = out.data(); const std::uint8_t* const end = to + out.size(); std::size_t k = 0; bool good = true;
    const std::unique_ptr<Lzma> lzma(new Lzma);
    for (std::size_t i = 0; good && i < blocks.size(); ++i) {
        const XzBlock& b = blocks[i]; std::uint8_t* const begin = to; std::uint8_t* dict = to;
        for (const std::size_t last = k + b.chunks; good && k < last; ++k) {
            const XzChunk& c = chunks[k]; if (c.control == 1 || c.control >= 0xE0) dict = to;
            if (!c.packed) std::memcpy(to, c.in, c.size);
            else {
                if (c.control >= 0xC0) good = lzma->set(c.props);
                if (good && c.control >= 0xA0) lzma->reset();
                good = good && lzma->unpack(c.in, c.packed, dict, to, c.size, end);
            }
            to += c.size;
        }
        const std::size_t size = static_cast<std::size_t>(b.size);
        if (good && b.kind == 1) good = xz_crc32(begin, size) == xz_little32(b.sum);
        if (good && b.kind == 4) good = xz_crc64(begin, size) == xz_little64(b.sum);
    }
    if (!good) out.clear();
    return good;
}

}  // namespace gl
