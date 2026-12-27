// Reads a model file (.glm): header, corners, places, directions, channels. The writer is tool/glm.py, the format stands in unreal/DESIGN.md, section 3.
// No shared state: many threads may read different models at the same time.
#pragma once
#include "gl_json.h"
#include "gl_math.h"
#include "gl_xz.h"

namespace gl {

struct ModelPart { std::string slot; std::uint32_t first = 0, count = 0; };                               // triangles
struct Model {
    std::string name, lib, kind; V3 at; double step = 0; std::uint32_t nv = 0, nt = 0; int channels = 0; std::vector<double> channel_step;
    std::vector<float> point, normal, channel; std::vector<std::uint32_t> corner; std::vector<ModelPart> parts;      // point, normal: 3 per point; channel: `channels` per point
};

/// numbers that are stored column by column, and in every column byte by byte (lowest byte of all rows first)
struct ModelColumns {
    const std::uint8_t* d; std::size_t rows; int bytes;
    /// calls give(row, number) for one column
    template <class F> void read(int column, F&& give) const {
        const std::size_t r = rows; const std::uint8_t* const a = d + r * static_cast<std::size_t>(bytes) * static_cast<std::size_t>(column);
        switch (bytes) {
            case 1: for (std::size_t i = 0; i < r; ++i) give(i, std::uint32_t{a[i]}); break;
            case 2: for (std::size_t i = 0; i < r; ++i) give(i, a[i] | static_cast<std::uint32_t>(a[i + r]) << 8); break;
            case 3: for (std::size_t i = 0; i < r; ++i) give(i, a[i] | static_cast<std::uint32_t>(a[i + r]) << 8 | static_cast<std::uint32_t>(a[i + r * 2]) << 16); break;
            default: for (std::size_t i = 0; i < r; ++i) give(i, a[i] | static_cast<std::uint32_t>(a[i + r]) << 8 | static_cast<std::uint32_t>(a[i + r * 2]) << 16 | static_cast<std::uint32_t>(a[i + r * 3]) << 24); break;
        }
    }
    /// the numbers of a column of differences, added up
    template <class F> void sums(int column, F&& give) const {
        std::int64_t s = 0; read(column, [&](std::size_t i, std::uint32_t u) { s += static_cast<std::int64_t>(u >> 1) ^ -static_cast<std::int64_t>(u & 1); give(i, s); });
    }
};

/// false: broken, `error` says what is wrong. With only_header nothing is unpacked, and the data may end behind the header
inline bool read_model(const std::uint8_t* d, std::size_t n, Model& out, std::string& error, bool only_header = false) {
    out = Model(); error.clear(); const auto bad = [&](const std::string& why) { out = Model(); error = why; return false; };
    if (!d || n < 8 || std::memcmp(d, "GLM1", 4)) return bad("this is no model file");
    const std::size_t head = xz_little32(d + 4); if (head > n - 8) return bad("the file is cut in the header");
    Json h; if (!Json::parse(reinterpret_cast<const char*>(d + 8), head, h, error)) return bad("header: " + error);

    constexpr std::int64_t most = 200000000; const std::int64_t nv = h["nv"].whole(0, most, -1), nt = h["nt"].whole(0, most, -1); if (nv < 0 || nt < 0) return bad("header: nv or nt is wrong");
    const Json &lo = h["lo"], &cl = h["cl"], &cs = h["cs"], &at = h["at"], &size = h["size"], &bytes = h["bytes"]; const double step = h["step"].number(), m = h["m"].number();
    if (lo.size() != 3 || !(step > 0) || !(m > 0)) return bad("header: lo, step or m is wrong");
    if (cl.size() != cs.size() || cs.size() > 8) return bad("header: cl and cs do not fit together");
    if (at.size() != 0 && at.size() != 3) return bad("header: at is wrong");
    out.name = h["name"].text(); out.lib = h["lib"].text(); out.kind = h["kind"].text("solid"); out.at = V3(at[0].number(), at[1].number(), at[2].number());
    out.step = step; out.nv = static_cast<std::uint32_t>(nv); out.nt = static_cast<std::uint32_t>(nt); out.channels = static_cast<int>(cs.size()); out.channel_step = cs.numbers();
    for (const Json& p : h["parts"]) {
        const std::int64_t first = p[1].whole(0, nt, -1), count = p[2].whole(0, nt, -1); if (!p[0].is_text() || first < 0 || count < 0 || first + count > nt) return bad("header: a part is wrong");
        ModelPart q; q.slot = p[0].text(); q.first = static_cast<std::uint32_t>(first); q.count = static_cast<std::uint32_t>(count); out.parts.push_back(std::move(q));
    }
    if (only_header) return true;

    // unpack the four streams one after the other. The header says how large each one must be, so a broken file cannot ask for more memory
    static constexpr const char* const names[4] = {"corners", "points", "normals", "channels"}; const std::size_t N = static_cast<std::size_t>(nv), C = static_cast<std::size_t>(nt) * 3, W = cs.size();
    const std::size_t rows[4] = {C, N, N, N}, wide[4] = {1, 3, 2, W}; std::size_t p = 8 + head; std::vector<std::uint8_t> x;
    if (size.size() != 4 || bytes.size() != 4) return bad("header: size or bytes is wrong");
    for (int k = 0; k < 4; ++k) {
        const std::string what = names[k]; const std::int64_t s = size[k].whole(0, INT64_C(1) << 40, -1), b = bytes[k].whole(0, 4, -1); if (s < 0 || b < 0) return bad("header: size or bytes is wrong");
        if (static_cast<std::uint64_t>(s) > n - p) return bad(what + ": the file is cut");
        const std::size_t want = rows[k] * wide[k] * static_cast<std::size_t>(b), packed = static_cast<std::size_t>(s);
        if (!s) {                                                                                         // no such data: fine for directions, and where there is nothing to say
            if (k != 2 && rows[k] && wide[k]) return bad(what + ": missing");
            continue;
        }
        if (!b && rows[k] && wide[k]) return bad("header: size or bytes is wrong");
        if (!unxz(d + p, packed, x, want) || x.size() != want) return bad(what + ": the packed data are broken");
        p += packed; const ModelColumns c{x.data(), rows[k], static_cast<int>(b)}; if (!want) continue;
        if (k == 0) {
            out.corner.resize(C); std::uint32_t* const to = out.corner.data(); std::uint32_t high = 0; bool good = true;
            c.read(0, [&](std::size_t i, std::uint32_t u) { to[i] = high - u; good &= u <= high; high += u == 0; });      // a new corner has the code 0 and is the highest so far
            if (!good || high > nv) return bad("corners: a number is outside of the points");
            // u > 0 means a corner below `high`, u == 0 the next new one: with high <= nv at the end all are inside
        } else if (k == 1) {
            out.point.resize(N * 3); float* const to = out.point.data();
            for (int j = 0; j < 3; ++j) { const double l = lo[j].number(); c.sums(j, [&](std::size_t i, std::int64_t v) { to[i * 3 + static_cast<std::size_t>(j)] = static_cast<float>(static_cast<double>(v) * step + l); }); }
        } else if (k == 2) {
            out.normal.resize(N * 3); float* const to = out.normal.data();
            for (int j = 0; j < 2; ++j) c.sums(j, [&](std::size_t i, std::int64_t v) { to[i * 3 + static_cast<std::size_t>(j)] = static_cast<float>(v); });      // whole numbers below 2^24: exact in a float
            for (std::size_t i = 0; i < N; ++i) {
                float* const q = to + i * 3; double a = static_cast<double>(q[0]) / m, b2 = static_cast<double>(q[1]) / m; const double z = 1 - (std::abs(a) + std::abs(b2)), t = clamp(-z, 0, 1);      // the lower half is folded outwards
                a += a >= 0 ? -t : t; b2 += b2 >= 0 ? -t : t; const double l = std::sqrt(a * a + b2 * b2 + z * z), f = l > 1e-12 ? 1 / l : 0;
                q[0] = static_cast<float>(a * f); q[1] = static_cast<float>(b2 * f); q[2] = static_cast<float>(l > 1e-12 ? z * f : 1);
            }
        } else {
            out.channel.resize(N * W); float* const to = out.channel.data();
            for (std::size_t j = 0; j < W; ++j) { const double l = cl[j].number(), e = cs[j].number(); c.sums(static_cast<int>(j), [&](std::size_t i, std::int64_t v) { to[i * W + j] = static_cast<float>(static_cast<double>(v) * e + l); }); }
        }
    }
    if (p != n) return bad("the file is longer than its header says");
    return true;
}

}  // namespace gl
