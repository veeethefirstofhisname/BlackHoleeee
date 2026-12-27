#include "../gl_cover.h"
#include "check.h"
using namespace gl;
int main() {
    Cover c; { const auto d = read_file(data_dir() + "cover.txt"); CHECK(c.read({d.begin(), d.end()}), "cover.txt"); }
    const auto look = [](double x, double y) { GroundLook g; g.ok = true; g.z = 30 + 4 * std::sin(x * .05) + 3 * std::cos(y * .07); g.gx = .2 * std::cos(x * .05); g.gy = -.21 * std::sin(y * .07); const auto w = [&](double a, double b, double k) { return clamp(std::sin(x * a + b) * std::cos(y * k) * 1.4, 0, 1); }; g.rock = w(.31, 1, .27); g.gravel = w(.23, 2, .19); g.path = w(.17, 3, .29); g.bare = w(.11, 4, .13) * .2; g.wet = w(.2, 5, .2); g.shade = w(.09, 0, .08); g.mown = w(.05, 2, .06); g.mead = w(.04, 1, .03); return g; };
    std::vector<Plant> p; for (std::size_t i = 0; i < c.layers.size(); ++i) c.grow(i, -30, 100, 50, 170, look, p);
    std::istringstream f([] { const auto d = read_file("cover_sample.txt"); return std::string(d.begin(), d.end()); }()); int l, k; double x, y, s; std::size_t n = 0, bad = 0; double most = 0;
    while (f >> l >> k >> x >> y >> s) { if (n < p.size()) { const Plant& q = p[n]; const V3 at = q.at + q.z * (c.layers[q.layer].sink * q.size); const double e = std::hypot(at.x - x, at.y - y); most = std::max(most, e); if (q.layer != l || q.kind != k || e > 2e-6 || std::abs(q.size - s) > 2e-6) ++bad; } ++n; }
    std::printf("  %zu plants of %zu layers, the same as in Python: largest difference %.7f m\n", p.size(), c.layers.size(), most); CHECK(n == p.size() && n > 3000, "%zu plants, Python has %zu", p.size(), n); CHECK(bad == 0, "%zu different", bad);
    // the same plants, no matter how the ground is cut into blocks
    std::vector<Plant> q; for (int a = 0; a < 5; ++a) for (int b = 0; b < 7; ++b) c.grow(0, -30 + a * 16, 100 + b * 10, -14 + a * 16, 110 + b * 10, look, q); std::size_t m = 0; for (const auto& r : p) m += r.layer == 0; CHECK(q.size() == m, "%zu in blocks, %zu at once", q.size(), m);
    return done("cover");
}
