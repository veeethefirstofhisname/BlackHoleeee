// The solid world: triangles that one can stand on, bump into and see through or not.
// The same file (data made by tool/hull.py) is used by the game and by the tests, so nobody falls through a floor that is only there on one computer.
#pragma once
#include "gl_math.h"

namespace gl {

/// what a surface is made of: sound of the steps, grip of the wheels
enum class Ground : std::uint8_t { Rock, Grass, Gravel, Asphalt, Stone, Wood, Metal, Snow, Forest, Mud };

struct Touch { bool ok = false; double t = 0; V3 at, n{0, 0, 1}; Ground kind = Ground::Rock; bool back = false; };      // back: a ray came from behind, out of the wall or the rock

/// nearest point of the triangle a, b, c to p
inline V3 nearest_on_triangle(const V3& p, const V3& a, const V3& b, const V3& c) {
    const V3 ab = b - a, ac = c - a, ap = p - a; const double d1 = dot(ab, ap), d2 = dot(ac, ap); if (d1 <= 0 && d2 <= 0) return a;
    const V3 bp = p - b; const double d3 = dot(ab, bp), d4 = dot(ac, bp); if (d3 >= 0 && d4 <= d3) return b;
    const double vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) return a + ab * (d1 / (d1 - d3));
    const V3 cp = p - c; const double d5 = dot(ab, cp), d6 = dot(ac, cp); if (d6 >= 0 && d5 <= d6) return c;
    const double vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) return a + ac * (d2 / (d2 - d6));
    const double va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) return b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)));
    const double s = va + vb + vc; return s > 1e-18 ? a + ab * (vb / s) + ac * (vc / s) : a;
}
/// nearest points of the lines p0..p1 and q0..q1
inline void nearest_on_lines(const V3& p0, const V3& p1, const V3& q0, const V3& q1, V3& p, V3& q) {
    const V3 u = p1 - p0, v = q1 - q0, w = p0 - q0; const double a = dot(u, u), b = dot(u, v), c = dot(v, v), d = dot(u, w), e = dot(v, w), D = a * c - b * b; double s = D > 1e-12 ? clamp((b * e - c * d) / D, 0, 1) : 0, t = c > 1e-12 ? (b * s + e) / c : 0;
    if (t < 0) { t = 0; s = a > 1e-12 ? clamp(-d / a, 0, 1) : 0; } else if (t > 1) { t = 1; s = a > 1e-12 ? clamp((b - d) / a, 0, 1) : 0; } p = p0 + u * s; q = q0 + v * t;
}
inline bool ray_triangle(const V3& o, const V3& d, const V3& a, const V3& b, const V3& c, double& t) {
    const V3 e1 = b - a, e2 = c - a, p = cross(d, e2); const double det = dot(e1, p); if (std::abs(det) < 1e-14) return false; const V3 s = o - a; const double u = dot(s, p) / det; if (u < -1e-7 || u > 1 + 1e-7) return false; const V3 q = cross(s, e1); const double v = dot(d, q) / det; if (v < -1e-7 || u + v > 1 + 1e-7) return false; t = dot(e2, q) / det; return t >= 0;
}

/// triangles with their tree: a square of the ground, about 128 m wide, or a piece that stands at many places
class Block {
public:
    V3 at; double step = .002; std::vector<std::uint16_t> q; std::vector<std::uint32_t> f; std::vector<Ground> kind; V3 lo, hi;
    V3 point(std::uint32_t i) const { return {q[3 * i] * step, q[3 * i + 1] * step, q[3 * i + 2] * step}; }
    std::size_t triangles() const { return f.size() / 3; }
    void measure() { lo = V3(1e18, 1e18, 1e18); hi = -lo; for (std::size_t i = 0; i < q.size() / 3; ++i) { const V3 p = point(static_cast<std::uint32_t>(i)) + at; lo = {std::min(lo.x, p.x), std::min(lo.y, p.y), std::min(lo.z, p.z)}; hi = {std::max(hi.x, p.x), std::max(hi.y, p.y), std::max(hi.z, p.z)}; } }
    /// the tree of boxes; made when it is needed for the first time
    void grow() const {
        if (!nodes.empty() || f.empty()) return;
        const std::size_t n = triangles(); order.resize(n); std::vector<float> c(3 * n); for (std::size_t i = 0; i < n; ++i) { order[i] = static_cast<std::uint32_t>(i); const V3 m = (point(f[3 * i]) + point(f[3 * i + 1]) + point(f[3 * i + 2])) / 3; c[3 * i] = static_cast<float>(m.x); c[3 * i + 1] = static_cast<float>(m.y); c[3 * i + 2] = static_cast<float>(m.z); }
        nodes.reserve(n / 2 + 8); split(0, n, c);
    }
    /// calls use(triangle) for all triangles whose box touches lo..hi (world)
    template <class F> void near(const V3& a, const V3& b, F&& use) const {
        grow(); if (nodes.empty()) return; const float l[3] = {static_cast<float>(a.x - at.x), static_cast<float>(a.y - at.y), static_cast<float>(a.z - at.z)}, h[3] = {static_cast<float>(b.x - at.x), static_cast<float>(b.y - at.y), static_cast<float>(b.z - at.z)};
        std::uint32_t st[64]; int k = 0; st[k++] = 0;
        while (k) { const Node& m = nodes[st[--k]]; bool out = false; for (int i = 0; i < 3; ++i) out |= m.lo[i] > h[i] || m.hi[i] < l[i]; if (out) continue; if (m.n) { for (std::uint32_t i = 0; i < m.n; ++i) use(order[m.a + i]); } else { st[k++] = m.a; st[k++] = static_cast<std::uint32_t>(&m - nodes.data()) + 1; } }
    }
    /// nearest hit of a ray; d has length 1; only hits nearer than best.t count
    void ray(const V3& o, const V3& d, Touch& best) const {
        grow(); if (nodes.empty()) return; const V3 p = o - at; const double inv[3] = {1 / (std::abs(d.x) > 1e-12 ? d.x : 1e-12), 1 / (std::abs(d.y) > 1e-12 ? d.y : 1e-12), 1 / (std::abs(d.z) > 1e-12 ? d.z : 1e-12)}, s[3] = {p.x, p.y, p.z};
        std::uint32_t st[64]; int k = 0; st[k++] = 0;
        while (k) {
            const std::uint32_t at_ = st[--k]; const Node& m = nodes[at_]; double t0 = 0, t1 = best.t; for (int i = 0; i < 3; ++i) { double u = (m.lo[i] - s[i]) * inv[i], w = (m.hi[i] - s[i]) * inv[i]; if (u > w) std::swap(u, w); t0 = std::max(t0, u); t1 = std::min(t1, w); } if (t0 > t1 + 1e-6) continue;
            if (!m.n) { st[k++] = m.a; st[k++] = at_ + 1; continue; }
            for (std::uint32_t i = 0; i < m.n; ++i) { const std::uint32_t j = order[m.a + i]; double t; const V3 a = point(f[3 * j]), b = point(f[3 * j + 1]), c = point(f[3 * j + 2]); if (ray_triangle(p, d, a, b, c, t) && t < best.t) { best.t = t; best.ok = true; best.kind = kind[j]; V3 e = unit(cross(b - a, c - a)); best.back = dot(e, d) > 0; if (best.back) e = -e; best.n = e; best.at = o + d * t; } }
        }
    }
private:
    struct Node { float lo[3], hi[3]; std::uint32_t a, n; };                                     // n = 0: the children are the next node and a
    mutable std::vector<Node> nodes; mutable std::vector<std::uint32_t> order;
    std::uint32_t split(std::size_t a, std::size_t b, std::vector<float>& c) const {
        const auto me = static_cast<std::uint32_t>(nodes.size()); nodes.push_back({}); Node m{{1e30f, 1e30f, 1e30f}, {-1e30f, -1e30f, -1e30f}, 0, 0}; float l[3] = {1e30f, 1e30f, 1e30f}, h[3] = {-1e30f, -1e30f, -1e30f};
        for (std::size_t i = a; i < b; ++i) { const std::uint32_t t = order[i]; for (std::size_t j = 0; j < 3; ++j) { l[j] = std::min(l[j], c[3 * t + j]); h[j] = std::max(h[j], c[3 * t + j]); for (std::size_t k = 0; k < 3; ++k) { const float x = static_cast<float>(q[3 * f[3 * t + k] + j] * step); m.lo[j] = std::min(m.lo[j], x - 1e-3f); m.hi[j] = std::max(m.hi[j], x + 1e-3f); } } }
        if (b - a <= 4) { m.a = static_cast<std::uint32_t>(a); m.n = static_cast<std::uint32_t>(b - a); nodes[me] = m; return me; }
        std::size_t ax = 0; for (std::size_t j = 1; j < 3; ++j) if (h[j] - l[j] > h[ax] - l[ax]) ax = j; const std::size_t mid = (a + b) / 2; std::nth_element(order.begin() + static_cast<std::ptrdiff_t>(a), order.begin() + static_cast<std::ptrdiff_t>(mid), order.begin() + static_cast<std::ptrdiff_t>(b), [&](std::uint32_t x, std::uint32_t y) { return c[3 * x + ax] < c[3 * y + ax]; });
        split(a, mid, c); m.a = split(mid, b, c); m.n = 0; nodes[me] = m; return me;
    }
};

/// where a block stands. plain: its points are places in the world already
struct Place {
    std::uint32_t block = 0; bool plain = true; double m[9] = {1, 0, 0, 0, 1, 0, 0, 0, 1}, i[9] = {1, 0, 0, 0, 1, 0, 0, 0, 1}; V3 p, lo, hi;
    static V3 mul(const double* a, const V3& v) { return {a[0] * v.x + a[1] * v.y + a[2] * v.z, a[3] * v.x + a[4] * v.y + a[5] * v.z, a[6] * v.x + a[7] * v.y + a[8] * v.z}; }
    V3 out(const V3& v) const { return plain ? v : mul(m, v) + p; }
    V3 in(const V3& v) const { return plain ? v : mul(i, v - p); }
    V3 slope(const V3& n) const { return plain ? n : unit(V3(i[0] * n.x + i[3] * n.y + i[6] * n.z, i[1] * n.x + i[4] * n.y + i[7] * n.z, i[2] * n.x + i[5] * n.y + i[8] * n.z)); }
    /// the box around a turned box
    static void box(const double* a, const V3& add, const V3& l, const V3& h, V3& lo, V3& hi) { const V3 c = (l + h) / 2, e = (h - l) / 2, q = mul(a, c) + add; const V3 r(std::abs(a[0]) * e.x + std::abs(a[1]) * e.y + std::abs(a[2]) * e.z, std::abs(a[3]) * e.x + std::abs(a[4]) * e.y + std::abs(a[5]) * e.z, std::abs(a[6]) * e.x + std::abs(a[7]) * e.y + std::abs(a[8]) * e.z); lo = q - r; hi = q + r; }
    bool back() { const double a = m[0], b = m[1], c = m[2], d = m[3], e = m[4], f = m[5], g = m[6], h = m[7], k = m[8], D = a * (e * k - f * h) - b * (d * k - f * g) + c * (d * h - e * g); if (std::abs(D) < 1e-12) return false; const double q[9] = {e * k - f * h, c * h - b * k, b * f - c * e, f * g - d * k, a * k - c * g, c * d - a * f, d * h - e * g, b * g - a * h, a * e - b * d}; for (int j = 0; j < 9; ++j) i[j] = q[j] / D; return true; }
};

/// the trunk of a tree
struct Post { float x, y, z, r, h; };

/// many blocks; finds the few that matter
class Hull {
public:
    std::vector<Block> blocks; std::vector<Place> places; std::vector<Post> posts;
    static constexpr double kCell = 32;
    /// adds the content of a file; call arrange() after the last one
    bool read(const std::vector<std::uint8_t>& d) {
        const std::uint8_t* p = d.data(); const std::uint8_t* const end = p + d.size(); if (d.size() < 16 || std::memcmp(p, "GLH2", 4) != 0) return false; std::uint32_t n[3]; std::memcpy(n, p + 4, 12); p += 16; const auto first = static_cast<std::uint32_t>(blocks.size());
        for (std::uint32_t z = 0; z < n[0] + n[1]; ++z) {
            blocks.emplace_back(); Block& b = blocks.back(); if (end - p < 40) return false; double o[3]; float s; std::uint32_t k[3]; std::memcpy(o, p, 24); std::memcpy(&s, p + 24, 4); std::memcpy(k, p + 28, 12); p += 40; b.at = {o[0], o[1], o[2]}; b.step = s;
            const std::size_t nv = k[0], nt = k[1], w = k[2], need = nv * 6 + nt * 3 * w + nt; if (static_cast<std::size_t>(end - p) < need || (w != 2 && w != 4)) return false; b.q.resize(3 * nv); std::memcpy(b.q.data(), p, nv * 6); p += nv * 6; b.f.resize(3 * nt);
            if (w == 4) std::memcpy(b.f.data(), p, nt * 12); else for (std::size_t i = 0; i < 3 * nt; ++i) { std::uint16_t x; std::memcpy(&x, p + 2 * i, 2); b.f[i] = x; }
            p += nt * 3 * w; b.kind.resize(nt); for (std::size_t i = 0; i < nt; ++i) b.kind[i] = static_cast<Ground>(p[i]); p += nt; for (const std::uint32_t i : b.f) if (i >= nv) return false; b.measure(); if (z < n[0]) { Place q; q.block = first + z; places.push_back(q); }
        }
        if (static_cast<std::size_t>(end - p) < std::size_t{n[2]} * 64) return false;
        for (std::uint32_t z = 0; z < n[2]; ++z, p += 64) { Place q; std::uint32_t k; float m[9]; double o[3]; std::memcpy(&k, p, 4); std::memcpy(m, p + 4, 36); std::memcpy(o, p + 40, 24); if (k >= n[1]) return false; q.block = first + n[0] + k; q.plain = false; for (int j = 0; j < 9; ++j) q.m[j] = m[j]; q.p = {o[0], o[1], o[2]}; if (q.back()) places.push_back(q); }
        return true;
    }
    /// for tests and for small things: triangles as they are
    void add(const std::vector<V3>& v, const std::vector<std::uint32_t>& f, Ground g) {
        Block b; b.at = V3(1e18, 1e18, 1e18); V3 h = -b.at; for (const V3& p : v) { b.at = {std::min(b.at.x, p.x), std::min(b.at.y, p.y), std::min(b.at.z, p.z)}; h = {std::max(h.x, p.x), std::max(h.y, p.y), std::max(h.z, p.z)}; } b.step = std::max(std::max(h.x - b.at.x, h.y - b.at.y), std::max(h.z - b.at.z, .01)) / 65535.;
        for (const V3& p : v) for (const double x : {p.x - b.at.x, p.y - b.at.y, p.z - b.at.z}) b.q.push_back(static_cast<std::uint16_t>(std::lround(x / b.step))); b.f = f; b.kind.assign(f.size() / 3, g); b.measure(); Place q; q.block = static_cast<std::uint32_t>(blocks.size()); places.push_back(q); blocks.push_back(std::move(b)); arrange();
    }
    void arrange() { grid.clear(); for (std::size_t i = 0; i < places.size(); ++i) { Place& q = places[i]; const Block& b = blocks[q.block]; if (b.f.empty()) continue; if (q.plain) { q.lo = b.lo; q.hi = b.hi; } else Place::box(q.m, q.p, b.lo, b.hi, q.lo, q.hi); for (int y = cell(q.lo.y); y <= cell(q.hi.y); ++y) for (int x = cell(q.lo.x); x <= cell(q.hi.x); ++x) grid[{x, y}].push_back(static_cast<std::uint32_t>(i)); } }
    /// a piece more that stands somewhere (a door, a gate); returns its number for put()
    std::uint32_t put(std::uint32_t block, const Pose& at) { Place q; q.block = block; q.plain = false; set(q, at); places.push_back(q); const auto k = static_cast<std::uint32_t>(places.size() - 1); const Block& b = blocks[block]; Place& r = places[k]; Place::box(r.m, r.p, b.lo, b.hi, r.lo, r.hi); for (int y = cell(r.lo.y); y <= cell(r.hi.y); ++y) for (int x = cell(r.lo.x); x <= cell(r.hi.x); ++x) grid[{x, y}].push_back(k); return k; }
    bool read_posts(const std::vector<std::uint8_t>& d) { if (d.size() < 8 || std::memcmp(d.data(), "GLP1", 4) != 0) return false; std::uint32_t n; std::memcpy(&n, d.data() + 4, 4); if (d.size() < 8 + n * sizeof(Post)) return false; posts.resize(n); std::memcpy(posts.data(), d.data() + 8, n * sizeof(Post)); trunks.clear(); for (std::uint32_t i = 0; i < n; ++i) trunks[{wood(posts[i].x), wood(posts[i].y)}].push_back(i); return true; }
    template <class F> void posts_near(double x, double y, double r, F&& use) const { if (posts.empty()) return; for (int j = wood(y - r - 1); j <= wood(y + r + 1); ++j) for (int i = wood(x - r - 1); i <= wood(x + r + 1); ++i) { const auto g = trunks.find({i, j}); if (g != trunks.end()) for (const std::uint32_t k : g->second) { const Post& p = posts[k]; if (std::hypot(p.x - x, p.y - y) < r + p.r) use(p); } } }
    std::size_t triangles() const { std::size_t n = 0; for (const Block& b : blocks) n += b.triangles(); return n; }
    void hit(std::uint32_t i, const V3& o, const V3& d, Touch& best) const { const Place& q = places[i]; const Block& b = blocks[q.block]; if (q.plain) { b.ray(o, d, best); return; } Touch t; t.t = best.t; b.ray(q.in(o), Place::mul(q.i, d), t); if (!t.ok) return; best = t; best.at = o + d * t.t; best.n = q.slope(t.n); if (dot(best.n, d) > 0) best.n = -best.n; }

    Touch ray(const V3& from, const V3& direction, double far) const {
        const V3 d = unit(direction); Touch best; best.t = far; const double run = std::hypot(d.x, d.y) * far; const int k = 1 + static_cast<int>(run / (kCell * .5)); std::vector<std::uint32_t> seen; int lx = 1 << 30, ly = 0;
        // the cells along the way, a little generous, nearest first
        for (int i = 0; i <= k; ++i) { const V3 p = from + d * (far * i / k); const int cx = cell(p.x), cy = cell(p.y); if (cx == lx && cy == ly) continue; lx = cx; ly = cy; if (best.ok && best.t < far * (i - 2) / k) break; for (int y = cy - (run > 0 ? 1 : 0); y <= cy + (run > 0 ? 1 : 0); ++y) for (int x = cx - (run > 0 ? 1 : 0); x <= cx + (run > 0 ? 1 : 0); ++x) { const auto g = grid.find({x, y}); if (g == grid.end()) continue; for (const std::uint32_t b : g->second) if (std::find(seen.begin(), seen.end(), b) == seen.end()) { seen.push_back(b); hit(b, from, d, best); } } }
        return best;
    }
    Touch down(const V3& from, double far) const { Touch best; best.t = far; const auto g = grid.find({cell(from.x), cell(from.y)}); if (g != grid.end()) for (const std::uint32_t b : g->second) { const Place& q = places[b]; if (from.x >= q.lo.x && from.x <= q.hi.x && from.y >= q.lo.y && from.y <= q.hi.y && from.z >= q.lo.z) hit(b, from, V3(0, 0, -1), best); } return best; }
    bool free(const V3& a, const V3& b) const { const double n = length(b - a); return n < 1e-6 || !ray(a, b - a, n - .02).ok; }
    /// numbers of all places whose box touches lo..hi, for bodies that ask many times at nearly the same place
    void gather(const V3& lo, const V3& hi, std::vector<std::uint32_t>& out) const {
        out.clear(); for (int y = cell(lo.y); y <= cell(hi.y); ++y) for (int x = cell(lo.x); x <= cell(hi.x); ++x) { const auto g = grid.find({x, y}); if (g == grid.end()) continue; for (const std::uint32_t i : g->second) { const Place& Q = places[i]; if (Q.lo.x > hi.x || Q.lo.y > hi.y || Q.lo.z > hi.z || Q.hi.x < lo.x || Q.hi.y < lo.y || Q.hi.z < lo.z) continue; out.push_back(i); } }
        std::sort(out.begin(), out.end()); out.erase(std::unique(out.begin(), out.end()), out.end());
    }
    /// one place: all its triangles that come nearer than r to the line a..b: use(point of the line, point of the triangle, normal, kind)
    template <class F> void touch(std::uint32_t i, const V3& a, const V3& b, double r, F&& use) const {
        const V3 lo(std::min(a.x, b.x) - r, std::min(a.y, b.y) - r, std::min(a.z, b.z) - r), hi(std::max(a.x, b.x) + r, std::max(a.y, b.y) + r, std::max(a.z, b.z) + r); const Place& Q = places[i]; if (Q.lo.x > hi.x || Q.lo.y > hi.y || Q.lo.z > hi.z || Q.hi.x < lo.x || Q.hi.y < lo.y || Q.hi.z < lo.z) return; const Block& k = blocks[Q.block]; V3 l2 = lo, h2 = hi; if (!Q.plain) Place::box(Q.i, -Place::mul(Q.i, Q.p), lo, hi, l2, h2);
        k.near(l2, h2, [&](std::uint32_t t) {
            const V3 A = Q.out(k.point(k.f[3 * t]) + k.at), B = Q.out(k.point(k.f[3 * t + 1]) + k.at), C = Q.out(k.point(k.f[3 * t + 2]) + k.at); V3 p = a, q = nearest_on_triangle(a, A, B, C); double best = dot(p - q, p - q); const V3 d = b - a; const double n = length(d);
            if (n > 1e-9) {
                const auto better = [&](const V3& u, const V3& w) { const double e = dot(u - w, u - w); if (e < best) { best = e; p = u; q = w; } }; better(b, nearest_on_triangle(b, A, B, C)); V3 u, w; nearest_on_lines(a, b, A, B, u, w); better(u, w); nearest_on_lines(a, b, B, C, u, w); better(u, w); nearest_on_lines(a, b, C, A, u, w); better(u, w);
                double s; if (ray_triangle(a, d / n, A, B, C, s) && s <= n) { p = a + d * (s / n); q = p; best = 0; }
            }
            if (best < r * r) use(p, q, unit(cross(B - A, C - A)), k.kind[t]); });
    }
    /// the same for everything, trunks too
    template <class F> void touching(const V3& a, const V3& b, double r, F&& use) const {
        posts_near(a.x, a.y, r, [&](const Post& t) { if (b.z < t.z - .3 || a.z > t.z + t.h) return; V3 d(a.x - t.x, a.y - t.y, 0); const double e = length(d); d = e > 1e-6 ? d / e : V3(1, 0, 0); const double z = clamp(t.z + 1, a.z, b.z); use(V3(a.x, a.y, z), V3(t.x + d.x * t.r, t.y + d.y * t.r, z), d, Ground::Wood); });
        const V3 lo(std::min(a.x, b.x) - r, std::min(a.y, b.y) - r, std::min(a.z, b.z) - r), hi(std::max(a.x, b.x) + r, std::max(a.y, b.y) + r, std::max(a.z, b.z) + r); std::vector<std::uint32_t> seen; gather(lo, hi, seen); for (const std::uint32_t i : seen) touch(i, a, b, r, use);
    }
private:
    /// models look along +y, their right side is +x
    static void set(Place& q, const Pose& a) { const V3 r = -a.left, f = a.forward, u = a.up; q.m[0] = r.x; q.m[3] = r.y; q.m[6] = r.z; q.m[1] = f.x; q.m[4] = f.y; q.m[7] = f.z; q.m[2] = u.x; q.m[5] = u.y; q.m[8] = u.z; q.p = a.at; q.back(); }
    static int cell(double x) { return static_cast<int>(std::floor(x / kCell)); }
    static int wood(double x) { return static_cast<int>(std::floor(x / 8)); }
    std::map<std::pair<int, int>, std::vector<std::uint32_t>> trunks;
    std::map<std::pair<int, int>, std::vector<std::uint32_t>> grid;
};

}  // namespace gl
