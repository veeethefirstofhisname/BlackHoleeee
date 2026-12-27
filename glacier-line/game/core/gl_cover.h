// What grows on the ground around a player. Nothing of it is stored: rules (data/cover.txt) and the masks of the ground are enough.
// Every small square draws its plant from a number made of its own place, so every computer grows the same meadow.
// The same sums as tool/cover.py; the test compares both.
#pragma once
#include <sstream>

#include "gl_math.h"

namespace gl {

/// what the ground is like at one place
struct GroundLook { bool ok = false; double z = 0, gx = 0, gy = 0; double rock = 0, gravel = 0, path = 0, bare = 0, wet = 0, shade = 0, mown = 0, mead = 0; };
using GroundLooks = std::function<GroundLook(double x, double y)>;

/// soft random hills, about -0.5 to 0.5
inline double cloud(double x, double y, double size, int seed) {
    double o = 0, a = .5;
    for (int k = 0; k < 3; ++k, a *= .5) {
        double u = x / size * (1 << k) + k * 17.3, v = y / size * (1 << k) + k * 9.1; const double i = std::floor(u), j = std::floor(v); u -= i; v -= j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
        const auto q = [&](int p, int r) { return square_random(square_hash(static_cast<std::int32_t>(i) + p, static_cast<std::int32_t>(j) + r, static_cast<std::uint32_t>(seed + k * 101)), 0); };
        o += a * ((q(0, 0) * (1 - u) + q(1, 0) * u) * (1 - v) + (q(0, 1) * (1 - u) + q(1, 1) * u) * v - .5);
    }
    return o * 1.35;
}

struct Plant { std::uint16_t layer = 0, kind = 0; V3 at, x, y, z; double size = 1; float own = 0; };       // x, y, z: axes of the model; own: number 0 to 1 for its colour and its wind

struct Cover {
    enum Mask : std::int8_t { Rock, Gravel, Path, Bare, Wet, Shade, Mown, Mead, Slope, Noise };
    struct Factor { Mask mask = Rock; double from = 0, to = 1, much = 1; bool more = false; double size = 1; int seed = 0; };
    struct Layer { std::string name; std::vector<std::string> kinds; double cell = 1, near = 0, far = 10, chance = 1, small = 1, big = 1, sink = 0, lean = 1, tilt = 0; std::vector<Factor> factors, sizes; };
    std::vector<Layer> layers;

    bool read(const std::string& text) {
        layers.clear(); std::istringstream f(text); std::string l;
        while (std::getline(f, l)) {
            std::istringstream w(l); std::string k; if (!(w >> k) || k[0] == '#') continue;
            if (k == "layer") { Layer q; if (!(w >> q.name >> q.cell >> q.near >> q.far >> q.chance >> q.small >> q.big >> q.sink >> q.lean >> q.tilt)) return false; layers.push_back(q); }
            else if (layers.empty()) return false;
            else if (k == "kinds") { std::string n; while (w >> n) layers.back().kinds.push_back(n); }
            else if (k == "factor" || k == "size") {
                Factor q; std::string m, s; if (!(w >> m >> q.from >> q.to >> s >> q.much)) return false; q.more = s == "+"; static const char* names[] = {"rock", "gravel", "path", "bare", "wet", "shade", "mown", "mead", "slope"}; q.mask = Noise; for (int i = 0; i < 9; ++i) if (m == names[i]) q.mask = static_cast<Mask>(i);
                if (q.mask == Noise) { const std::size_t c = m.find(':'); if (m[0] != 'n' || c == std::string::npos) return false; q.size = std::atof(m.substr(1, c - 1).c_str()); q.seed = std::atoi(m.substr(c + 1).c_str()); } (k == "factor" ? layers.back().factors : layers.back().sizes).push_back(q);
            } else return false;
        }
        return !layers.empty();
    }
    static double value(const Factor& f, const GroundLook& g, double x, double y) { switch (f.mask) { case Rock: return g.rock; case Gravel: return g.gravel; case Path: return g.path; case Bare: return g.bare; case Wet: return g.wet; case Shade: return g.shade; case Mown: return g.mown; case Mead: return g.mead; case Slope: return std::hypot(g.gx, g.gy); default: return cloud(x, y, f.size, f.seed); } }
    static double factor(const std::vector<Factor>& a, const GroundLook& g, double x, double y) { double p = 1; for (const auto& f : a) { const double t = soft(f.from, f.to, value(f, g, x, y)); p *= f.more ? (1 - f.much) + f.much * t : 1 - f.much * t; if (p <= 0) return 0; } return p; }

    /// all plants of one layer whose squares begin inside x0..x1, y0..y1
    void grow(std::size_t layer, double x0, double y0, double x1, double y1, const GroundLooks& look, std::vector<Plant>& out) const {
        const Layer& r = layers[layer]; const double c = r.cell; const auto a0 = static_cast<std::int32_t>(std::ceil(x0 / c)), a1 = static_cast<std::int32_t>(std::ceil(x1 / c)), b0 = static_cast<std::int32_t>(std::ceil(y0 / c)), b1 = static_cast<std::int32_t>(std::ceil(y1 / c));
        for (std::int32_t j = b0; j < b1; ++j) for (std::int32_t i = a0; i < a1; ++i) {
            const std::uint32_t h = square_hash(i, j, 1000u + static_cast<std::uint32_t>(layer)); const double u = square_random(h, 3); if (u >= r.chance) continue;
            const double x = (i + square_random(h, 1)) * c, y = (j + square_random(h, 2)) * c; const GroundLook g = look(x, y); if (!g.ok || g.z <= .12) continue; if (u >= r.chance * factor(r.factors, g, x, y)) continue;
            Plant p; p.layer = static_cast<std::uint16_t>(layer); p.size = (r.small + (r.big - r.small) * square_random(h, 4)) * factor(r.sizes, g, x, y); p.kind = static_cast<std::uint16_t>(std::min(static_cast<std::size_t>(square_random(h, 5) * static_cast<double>(r.kinds.size())), r.kinds.size() - 1)); p.own = static_cast<float>(square_random(h, 9));
            const double t = 2 * kPi * square_random(h, 6), nx = -g.gx * r.lean, ny = -g.gy * r.lean, ln = std::sqrt(nx * nx + ny * ny + 1); p.z = unit({nx / ln + (square_random(h, 7) - .5) * 2 * r.tilt, ny / ln + (square_random(h, 8) - .5) * 2 * r.tilt, 1 / ln});
            const V3 a(std::cos(t), std::sin(t), 0); p.x = unit(a - p.z * dot(a, p.z)); p.y = cross(p.z, p.x); p.at = V3(x, y, g.z) - p.z * (r.sink * p.size); out.push_back(p);
        }
    }
};

}  // namespace gl
