// The meadow around the player: what the ground is like (data/masks.bin), and which pieces of meadow have to be grown or can go while he moves.
// The rules which plant grows where stand in gl_cover.h; here is only what they need to know, and the bookkeeping. No engine, no clock, no random numbers of its own.
//
// data/masks.bin (made by tool/masks.py) is one xz stream. Inside, little endian: "GLMK", uint32 n, n times int32 i, int32 j (square of 32 m, corner at 32 i, 32 j), then for all squares one after the other:
//   6 masks (rock, gravel, wet, shade, mown, mead), mask by mask: n * 32 * 32 bytes, the middle of every 1 m cell, rows from south to north; 255 = 1; mead: 128 = 0, 1 = -1. A byte is the difference to the
//     one before it in its row, the first of a row the difference to the first of the row before
//   2 masks (path, bare): the same with n * 64 * 64 bytes, cells of 50 cm
//   solid: n * 32 * 32 uint16, bit 4 * y + x of a cell: on this small square of 25 cm stands something (house, road, rails, wall, big stone) or water covers the ground
//   height: n float = lowest corner, n * 33 * 33 uint16 = height of the corners of the cells above it in cm, as differences to the plane through the three neighbours
#pragma once
#include <set>

#include "gl_cover.h"
#include "gl_hull.h"
#include "gl_xz.h"

namespace gl {

class Masks {
public:
    static constexpr int kSquare = 32;
    bool read(const std::vector<std::uint8_t>& packed) {
        *this = Masks(); std::vector<std::uint8_t> d; if (packed.empty() || !unxz(packed.data(), packed.size(), d)) return false; std::uint32_t n = 0; if (d.size() < 8 || std::memcmp(d.data(), "GLMK", 4) != 0) return false; std::memcpy(&n, d.data() + 4, 4);
        constexpr std::size_t C = kSquare * kSquare, H = (kSquare + 1) * (kSquare + 1), one = 8 + kCoarse * C + kFine * 4 * C + 2 * C + 4 + 2 * H; if (n == 0 || n > 1000000 || d.size() != 8 + n * one) return false; const std::uint8_t* p = d.data() + 8;
        std::vector<std::int32_t> at(2 * std::size_t{n}); std::memcpy(at.data(), p, at.size() * 4); p += at.size() * 4; int x1 = at[0], y1 = at[1]; x0 = at[0]; y0 = at[1]; for (std::size_t k = 0; k < n; ++k) { x0 = std::min(x0, at[2 * k]); x1 = std::max(x1, at[2 * k]); y0 = std::min(y0, at[2 * k + 1]); y1 = std::max(y1, at[2 * k + 1]); }
        if (x0 < -100000 || y0 < -100000 || x1 > 100000 || y1 > 100000 || std::int64_t{x1 - x0 + 1} * (y1 - y0 + 1) > 50000000) return false; w = x1 - x0 + 1; h = y1 - y0 + 1; where.assign(static_cast<std::size_t>(w) * static_cast<std::size_t>(h), -1); for (std::size_t k = 0; k < n; ++k) where[index(at[2 * k], at[2 * k + 1])] = static_cast<std::int32_t>(k);
        look_.resize(kCoarse * C * n); fine_.resize(kFine * 4 * C * n); solid_.resize(C * n); corner.resize(H * n); low.resize(n); high.resize(n);
        const auto unroll = [&](std::vector<std::uint8_t>& to, std::size_t many, std::size_t wide) { for (std::size_t m = 0; m < many; ++m) for (std::size_t k = 0; k < n; ++k) { std::uint8_t row = 0; for (std::size_t y = 0; y < wide; ++y) { std::uint8_t v = row; for (std::size_t x = 0; x < wide; ++x) { v = static_cast<std::uint8_t>(v + *p++); if (x == 0) row = v; to[many * ((k * wide + y) * wide + x) + m] = v; } } } };
        unroll(look_, kCoarse, kSquare); unroll(fine_, kFine, 2 * kSquare);
        std::memcpy(solid_.data(), p, 2 * C * n); p += 2 * C * n; std::memcpy(low.data(), p, 4 * std::size_t{n}); p += 4 * std::size_t{n}; std::memcpy(corner.data(), p, 2 * H * n);
        for (std::size_t k = 0; k < n; ++k) { std::uint16_t* c = corner.data() + k * H; std::uint16_t top = 0; for (std::size_t y = 0; y <= kSquare; ++y) for (std::size_t x = 0; x <= kSquare; ++x) { const std::size_t i = y * (kSquare + 1) + x; c[i] = static_cast<std::uint16_t>(c[i] + (x ? c[i - 1] : 0) + (y ? c[i - kSquare - 1] : 0) - (x && y ? c[i - kSquare - 2] : 0)); top = std::max(top, c[i]); } high[k] = low[k] + top * .01f; }
        return true;
    }
    std::size_t squares() const { return low.size(); }
    std::size_t bytes() const { return look_.capacity() + fine_.capacity() + 2 * solid_.capacity() + 2 * corner.capacity() + 4 * (low.capacity() + high.capacity() + where.capacity()); }
    /// is there any square between x0, y0 and x1, y1, and how high does its ground lie
    bool any(double ax, double ay, double bx, double by, double& lo, double& hi) const {
        lo = 1e9; hi = -1e9; for (int j = std::max(floor_(ay / kSquare), y0); j < std::min(ceil_(by / kSquare), y0 + h); ++j) for (int i = std::max(floor_(ax / kSquare), x0); i < std::min(ceil_(bx / kSquare), x0 + w); ++i) { const std::int32_t k = where[index(i, j)]; if (k >= 0) { lo = std::min(lo, static_cast<double>(low[static_cast<std::size_t>(k)])); hi = std::max(hi, static_cast<double>(high[static_cast<std::size_t>(k)])); } } return lo <= hi;
    }
    /// height and slope of the coarse ground, and how far its corners lie apart in height
    bool height(double x, double y, GroundLook& g, double& rough) const {
        const int cx = floor_(x), cy = floor_(y); const std::int32_t s = square(cx >> 5, cy >> 5); if (s < 0) return false; const std::size_t k = static_cast<std::size_t>(s); const std::uint16_t* c = corner.data() + k * (kSquare + 1) * (kSquare + 1) + (cy & 31) * (kSquare + 1) + (cx & 31);
        const double a = c[0] * .01, b = c[1] * .01, d = c[kSquare + 1] * .01, e = c[kSquare + 2] * .01, u = x - cx, v = y - cy; g.z = low[k] + (a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + e * u) * v; g.gx = (b - a) * (1 - v) + (e - d) * v; g.gy = (d - a) * (1 - u) + (e - b) * u; rough = std::max(std::max(a, b), std::max(d, e)) - std::min(std::min(a, b), std::min(d, e)); return true;
    }
    bool solid(double x, double y) const { const int qx = floor_(x * 4), qy = floor_(y * 4); const std::int32_t s = square(qx >> 7, qy >> 7); return s < 0 || (solid_[static_cast<std::size_t>(s) * kSquare * kSquare + static_cast<std::size_t>((qy >> 2 & 31) * kSquare + (qx >> 2 & 31))] >> (4 * (qy & 3) + (qx & 3)) & 1); }
    /// what the ground is like, smooth between the middles of the cells. ok = false: nothing can grow here. With the solid world the height is that of the ground one stands on, without it the coarse one
    GroundLook at(double x, double y, const Hull* hull = nullptr) const {
        GroundLook g; double rough = 0; if (solid(x, y) || !height(x, y, g, rough)) return g;
        double m[kCoarse] = {}, f[kFine] = {}; smooth<kCoarse, 5>(look_, x, y, m); smooth<kFine, 6>(fine_, 2 * x, 2 * y, f);
        g.rock = m[0] / 255; g.gravel = m[1] / 255; g.wet = m[2] / 255; g.shade = m[3] / 255; g.mown = m[4] / 255; g.mead = (m[5] - 128) / 127; g.path = f[0] / 255; g.bare = f[1] / 255; g.ok = true;
        if (hull) {
            // from a little above. On rock from higher, because broken rock stands some metres in front of the smooth ground, and its ledges are what one sees; but not from above a bridge or a roof
            const auto from = [&](double up) { return hull->down(V3(x, y, g.z + up), up + 1.5 + rough); }; Touch t = from(2.5 + 9.5 * g.rock); if (g.rock > .05 && t.ok && t.kind != Ground::Rock) t = from(2.5); if (!t.ok) return g;
            if (t.kind == Ground::Wood || t.kind == Ground::Stone || t.kind == Ground::Metal || (t.kind != Ground::Rock && t.at.z > g.z + .6 + rough)) { g.ok = false; return g; }
            const double nz = std::max(t.n.z, .05); g.z = t.at.z; g.gx = -t.n.x / nz; g.gy = -t.n.y / nz;
        }
        return g;
    }
private:
    static constexpr std::size_t kCoarse = 6, kFine = 2;
    static int floor_(double x) { return static_cast<int>(std::floor(x)); }
    static int ceil_(double x) { return static_cast<int>(std::ceil(x)); }
    std::size_t index(int i, int j) const { return static_cast<std::size_t>(j - y0) * static_cast<std::size_t>(w) + static_cast<std::size_t>(i - x0); }
    std::int32_t square(int i, int j) const { return i < x0 || j < y0 || i >= x0 + w || j >= y0 + h ? -1 : where[index(i, j)]; }
    /// N masks at x, y (in cells; a square has 2^B of them in a row), smooth between the middles of four cells. Where there is no square the nearest cell counts
    template <std::size_t N, int B> void smooth(const std::vector<std::uint8_t>& from, double x, double y, double* o) const {
        const auto cell = [&](int i, int j) -> const std::uint8_t* { constexpr int in = (1 << B) - 1; const std::int32_t s = square(i >> B, j >> B); return s < 0 ? nullptr : from.data() + N * ((static_cast<std::size_t>(s) << 2 * B) + static_cast<std::size_t>((j & in) << B | (i & in))); };
        const int i = floor_(x - .5), j = floor_(y - .5); const double a = x - .5 - i, b = y - .5 - j, k[4] = {(1 - a) * (1 - b), a * (1 - b), (1 - a) * b, a * b}; const std::uint8_t* own = cell(floor_(x), floor_(y)); if (!own) return;
        for (int q = 0; q < 4; ++q) { const std::uint8_t* c = cell(i + (q & 1), j + (q >> 1)); if (!c) c = own; for (std::size_t n = 0; n < N; ++n) o[n] += k[q] * c[n]; }
    }
    int x0 = 0, y0 = 0, w = 0, h = 0; std::vector<std::int32_t> where; std::vector<std::uint8_t> look_, fine_; std::vector<std::uint16_t> solid_, corner; std::vector<float> low, high;
};

/// a square piece of one layer
struct MeadowCell {
    std::uint16_t layer = 0; std::int32_t i = 0, j = 0;
    bool operator<(const MeadowCell& b) const { return layer != b.layer ? layer < b.layer : (j != b.j ? j < b.j : i < b.i); }
    bool operator==(const MeadowCell& b) const { return layer == b.layer && i == b.i && j == b.j; }
};

/// Which pieces of meadow stand around the eye. follow() is for one thread, grow() for as many as one likes, also at the same time.
/// A cell is grown whole; the picture shows of it what lies in the ring of its layer (ring()), plant by plant, so the size of the cells is never seen.
class Meadow {
public:
    /// cover, masks and hull have to live as long as this. hull can be missing: then the plants stand on the coarse ground. Several threads look into the solid world later, so its trees are made here if nobody has done it yet
    Meadow(const Cover& c, const Masks& m, const Hull* h) : cover(&c), masks(&m), hull(h) { if (h) for (const Block& b : h->blocks) b.grow(); }
    /// width of the cells: about 2000 plants in each, whatever the layer
    static double size(const Cover::Layer& l) { return l.far <= 40 ? 16 : l.far <= 100 ? 32 : l.far <= 200 ? 64 : 128; }
    double size(const MeadowCell& c) const { return size(cover->layers[c.layer]); }
    /// between which distances a kind of a layer is seen. The kinds of a layer end one after the other, and those of the next layer begin there: no visible edge
    static void ring(const Cover::Layer& l, std::size_t kind, double& from, double& to) { const double q = 1 - kSpread + kSpread * (static_cast<double>(kind) + .5) / static_cast<double>(l.kinds.size()); from = l.near * q; to = l.far * q; }
    struct Work { std::vector<MeadowCell> grow, drop; };
    /// what has to change for this eye: at most `most` new cells, nearest first. Those cells count as standing from now on. Cells that are left behind go later than they came, so nothing flickers when somebody walks to and fro
    void follow(const V3& eye, std::size_t most, Work& out) {
        out.grow.clear(); out.drop.clear(); if (!more && length(eye - last) < .5) return; last = eye;
        for (auto c = have.begin(); c != have.end();) { const Cover::Layer& l = cover->layers[c->layer]; double a, b; const bool some = reach(*c, eye, a, b); if (!some || a > l.far + ahead(l) + keep(l) || b < l.near * (1 - kSpread) - ahead(l) - keep(l)) { out.drop.push_back(*c); c = have.erase(c); } else ++c; }
        std::vector<std::pair<double, MeadowCell>> q;
        for (std::size_t n = 0; n < cover->layers.size(); ++n) {
            const Cover::Layer& l = cover->layers[n]; const double s = size(l), r = l.far + ahead(l);
            for (int j = static_cast<int>(std::floor((eye.y - r) / s)); j <= static_cast<int>(std::floor((eye.y + r) / s)); ++j) for (int i = static_cast<int>(std::floor((eye.x - r) / s)); i <= static_cast<int>(std::floor((eye.x + r) / s)); ++i) {
                const MeadowCell c{static_cast<std::uint16_t>(n), i, j}; double a, b; if (reach(c, eye, a, b) && a < r && b > l.near * (1 - kSpread) - ahead(l) && !have.count(c)) q.push_back({std::max(a, l.near), c});
            }
        }
        std::sort(q.begin(), q.end()); more = q.size() > most; if (more) q.resize(most); for (const auto& c : q) { out.grow.push_back(c.second); have.insert(c.second); }
    }
    bool stands(const MeadowCell& c) const { return have.count(c) > 0; }
    std::size_t cells() const { return have.size(); }
    bool ready() const { return !more; }
    void clear() { have.clear(); more = true; }
    /// all plants of a cell, sorted by kind. The same on every computer
    std::vector<std::vector<Plant>> grow(const MeadowCell& c) const {
        std::vector<std::vector<Plant>> o(cover->layers[c.layer].kinds.size()); std::vector<Plant> p; const double s = size(c); cover->grow(c.layer, c.i * s, c.j * s, (c.i + 1) * s, (c.j + 1) * s, [this](double x, double y) { return masks->at(x, y, hull); }, p);
        std::vector<std::size_t> n(o.size()); for (const Plant& a : p) ++n[a.kind]; for (std::size_t k = 0; k < o.size(); ++k) o[k].reserve(n[k]); for (const Plant& a : p) o[a.kind].push_back(a); return o;
    }
private:
    static constexpr double kSpread = .16;                                                                                                 // this part of the reach is used to let a layer thin out
    static double ahead(const Cover::Layer& l) { return std::max(8., l.far * .08); }                                                        // grown before it is seen: a car needs a third of a second for 8 m
    static double keep(const Cover::Layer& l) { return 4 + .1 * size(l); }
    /// smallest and largest distance from the eye to the ground of a cell; false: there is no ground
    bool reach(const MeadowCell& c, const V3& e, double& a, double& b) const {
        const double s = size(c), x0 = c.i * s, y0 = c.j * s; double lo, hi; if (!masks->any(x0, y0, x0 + s, y0 + s, lo, hi)) return false; const double dx = std::max(std::max(x0 - e.x, e.x - x0 - s), 0.), dy = std::max(std::max(y0 - e.y, e.y - y0 - s), 0.), dz = std::max(std::max(lo - e.z, e.z - hi), 0.);
        a = std::sqrt(dx * dx + dy * dy + dz * dz); const double fx = std::max(e.x - x0, x0 + s - e.x), fy = std::max(e.y - y0, y0 + s - e.y), fz = std::max(std::abs(lo - e.z), std::abs(hi - e.z)); b = std::sqrt(fx * fx + fy * fy + fz * fz); return true;
    }
    const Cover* cover; const Masks* masks; const Hull* hull; std::set<MeadowCell> have; V3 last{1e9, 1e9, 1e9}; bool more = true;
};

}  // namespace gl
