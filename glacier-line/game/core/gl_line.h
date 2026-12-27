// A line through the valley: the railway or a road. Points one metre apart, smooth in between.
#pragma once
#include "gl_math.h"

namespace gl {

struct Line {
    enum Flag : std::uint8_t { Tunnel = 1, Bridge = 2 };
    double x0 = 0, step = 1;
    std::vector<V3> p;                 // railway: top of the rails; road: middle of the surface
    std::vector<float> bend;           // 1 / radius, + to the left
    std::vector<std::uint8_t> flags;

    double begin() const { return x0; }
    double end() const { return x0 + step * (static_cast<double>(p.size()) - 1); }
    bool empty() const { return p.size() < 4; }

    /// file written by tool/lines.py: "GLN1", number, x0, step, then x y z of every point (double), bend (float), flags (byte)
    bool read(const std::uint8_t* d, std::size_t n) {
        if (n < 24 || std::memcmp(d, "GLN1", 4) != 0) return false;
        std::uint32_t c = 0; std::memcpy(&c, d + 4, 4); std::memcpy(&x0, d + 8, 8); std::memcpy(&step, d + 16, 8);
        if (c < 4 || step <= 0 || n < 24 + static_cast<std::size_t>(c) * 29) return false;
        p.resize(c); bend.resize(c); flags.resize(c); const std::uint8_t* q = d + 24;
        for (std::uint32_t i = 0; i < c; ++i, q += 24) { double v[3]; std::memcpy(v, q, 24); p[i] = {v[0], v[1], v[2]}; }
        std::memcpy(bend.data(), q, c * 4); q += c * 4; std::memcpy(flags.data(), q, c); return true;
    }
    /// smooth curve through the points (Catmull and Rom)
    V3 at(double x) const { int i; double t; cell(x, i, t); const V3 a = pt(i - 1), b = pt(i), c = pt(i + 1), d = pt(i + 2); return (b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * (t * t) + (b * 3 - a - c * 3 + d) * (t * t * t)) * .5; }
    V3 along(double x) const { int i; double t; cell(x, i, t); const V3 a = pt(i - 1), b = pt(i), c = pt(i + 1), d = pt(i + 2); return unit((c - a) + (a * 2 - b * 5 + c * 4 - d) * (2 * t) + (b * 3 - a - c * 3 + d) * (3 * t * t)); }
    double curvature(double x) const { int i; double t; cell(x, i, t); return lerp(static_cast<double>(bend[idx(i)]), static_cast<double>(bend[idx(i + 1)]), t); }
    /// rise per metre
    double slope(double x) const { return along(x).z; }
    bool is(double x, Flag f) const { int i; double t; cell(x, i, t); return (flags[idx(t < .5 ? i : i + 1)] & f) != 0; }
    Pose pose(double x) const { Pose q; q.at = at(x); q.forward = along(x); q.left = unit(cross({0, 0, 1}, q.forward)); q.up = cross(q.forward, q.left); return q; }
    /// a body that stands on two bogies (their middles at xa and xb, xa in front)
    Pose body(double xa, double xb) const { const V3 a = at(xa), b = at(xb); Pose q; q.at = (a + b) * .5; q.forward = unit(a - b); q.left = unit(cross({0, 0, 1}, q.forward)); q.up = cross(q.forward, q.left); return q; }
    /// the place on the line that is nearest to a point; look only near the guess if there is one
    double nearest(const V3& w, double guess = 1e30, double reach = 60) const {
        int a = 0, b = static_cast<int>(p.size()) - 1;
        if (guess < 1e29) { a = std::max(a, static_cast<int>((guess - reach - x0) / step)); b = std::min(b, static_cast<int>((guess + reach - x0) / step) + 1); if (a > b) std::swap(a, b); a = static_cast<int>(idx(a)); b = static_cast<int>(idx(b)); }
        int best = a; double bd = 1e300;
        for (int i = a; i <= b; ++i) { const double dx = p[i].x - w.x, dy = p[i].y - w.y, dz = (p[i].z - w.z) * .5, d = dx * dx + dy * dy + dz * dz; if (d < bd) { bd = d; best = i; } }
        double x = x0 + best * step;
        for (int k = 0; k < 3; ++k) { const V3 f = along(x), d = w - at(x); x = clamp(x + clamp(d.x * f.x + d.y * f.y, -step, step), begin(), end()); }
        return x;
    }

private:
    void cell(double x, int& i, double& t) const { const double u = clamp((x - x0) / step, 0.0, static_cast<double>(p.size()) - 1.000001); i = static_cast<int>(u); t = u - i; }
    std::size_t idx(int i) const { return static_cast<std::size_t>(std::max(0, std::min(i, static_cast<int>(p.size()) - 1))); }
    /// beyond the ends the line goes straight on
    V3 pt(int i) const { const int n = static_cast<int>(p.size()); if (i < 0) return p[0] * 2 - p[1]; if (i >= n) return p[n - 1] * 2 - p[n - 2]; return p[i]; }
};

}  // namespace gl
