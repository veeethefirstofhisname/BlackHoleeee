// the list of everything that stands in the valley: is it whole, does everything stand inside the valley, is every place a turn times a size
#include "../gl_world.h"
#include "check.h"
#include <chrono>
#include <set>
using namespace gl;

/// triangles of a model from the head of its file, 0 if the file is not there
static double triangles(const std::string& name) {
    std::ifstream f(data_dir() + "../models/" + name + ".glm", std::ios::binary); char t[8]; if (!f.read(t, 8) || std::memcmp(t, "GLM1", 4) != 0) return 0; std::uint32_t n; std::memcpy(&n, t + 4, 4); if (n > 4000000) return 0; std::string h(n, ' '); f.read(&h[0], n); const auto k = h.find("\"nt\":"); return k == std::string::npos ? 0 : std::atof(h.c_str() + k + 5);
}
int main() {
    { WorldList w; CHECK(!w.read({}), "nothing is not a list"); CHECK(!w.read({1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13}), "rubbish is not a list"); CHECK(w.models.empty(), "and changes nothing"); }
    const auto file = read_file(data_dir() + "world.bin"); if (file.empty()) { std::printf("world: no world.bin here, nothing more tested\n"); return done("world"); }
    WorldList w; const auto t0 = std::chrono::steady_clock::now(); CHECK(w.read(file), "world.bin"); const double sec = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); const auto second = read_file(data_dir() + "world_2.bin"); if (!second.empty()) CHECK(w.read(second), "world_2.bin");
    std::printf("  %zu models, %zu groups, %zu things, %zu lamps, read in %.2f s\n", w.models.size(), w.groups.size(), w.things(), w.lamps.size(), sec);
    CHECK(w.models.size() > 2000 && w.things() > 300000 && w.lamps.size() > 100, "%zu %zu %zu", w.models.size(), w.things(), w.lamps.size());

    std::set<std::pair<std::string, What>> seen; int missing = 0; const bool have = triangles("land/" + std::string(w.models.empty() ? "" : w.models[0].name.substr(w.models[0].name.find('/') + 1))) > 0;
    std::vector<double> tri; for (const auto& m : w.models) {
        CHECK(seen.insert({m.name, m.what}).second, "%s stands twice in the list", m.name.c_str()); CHECK(m.radius > 0 && m.radius < 50000, "%s radius %g", m.name.c_str(), m.radius); CHECK(m.far == 0 || m.far >= 60, "%s far %g", m.name.c_str(), m.far); CHECK(!(m.shadow && m.kind != 0), "%s: glass, water and spray throw no shadow", m.name.c_str());
        for (const char* bad : {"loco", "coach", "coupe_", "jeep_", "bus_", "boat_", "sail_", "table_", "trees_so", "broad_bf"}) CHECK(m.name.compare(0, std::strlen(bad), bad) != 0, "%s does not belong here", m.name.c_str());
        tri.push_back(triangles(m.name)); if (have && tri.back() <= 0) { ++missing; std::printf("  no file for %s\n", m.name.c_str()); }
    } CHECK(missing == 0, "%d models without a file", missing);

    struct Row { std::size_t models = 0, things = 0; double tri = 0; }; Row rows[kWhats]; std::vector<std::size_t> copies(w.models.size(), 0); std::size_t askew = 0, outside = 0, mirrored = 0, sized = 0; double shear = 0, low = 1e9, high = -1e9;
    for (const auto& g : w.groups) {
        const WorldModel& m = w.models[g.model]; Row& r = rows[static_cast<std::size_t>(m.what)]; copies[g.model] += g.count; r.things += g.count; r.tri += g.count * tri[g.model]; CHECK(g.count > 0 && g.m.size() == g.count * 12u, "%s empty group", m.name.c_str());
        const bool wide = m.what == What::FarLand || m.what == What::FarWood || m.what == What::Lake; const double x0 = wide ? -20000 : -3584, x1 = -x0, y0 = wide ? -19000 : -2560, y1 = wide ? 22000 : 5632, slack = m.what == What::Lake ? 1e5 : 80;
        for (std::size_t i = 0; i < g.count; ++i) {
            const float* k = g.m.data() + 12 * i; const V3 a(k[0], k[4], k[8]), b(k[1], k[5], k[9]), c(k[2], k[6], k[10]); const double la = length(a), lb = length(b), lc = length(c); if (la < .01 || lb < .01 || lc < .01 || la > 4.5 || lb > 4.5 || lc > 4.5 || !std::isfinite(la + lb + lc)) { if (++sized < 9) { const V3 q = g.put(i, m.at); std::printf("  strange size: %s %.3f %.3f %.3f at %.1f %.1f %.1f\n", m.name.c_str(), la, lb, lc, q.x, q.y, q.z); } }
            const double s = std::max({std::abs(dot(a, b)) / (la * lb), std::abs(dot(b, c)) / (lb * lc), std::abs(dot(a, c)) / (la * lc)}); shear = std::max(shear, s); if (!(s < 1e-3)) ++askew; if (dot(cross(a, b), c) < 0) ++mirrored;
            const V3 p = g.put(i, m.at); if (!(p.x > x0 - slack && p.x < x1 + slack && p.y > y0 - slack && p.y < y1 + slack && p.z > -60 && p.z < 4500)) { if (++outside < 6) std::printf("  outside: %s at %.0f %.0f %.0f\n", m.name.c_str(), p.x, p.y, p.z); } low = std::min(low, p.z); high = std::max(high, p.z);
        }
    }
    for (const auto& m : w.models) ++rows[static_cast<std::size_t>(m.what)].models; for (std::size_t i = 0; i < copies.size(); ++i) CHECK(copies[i] > 0, "%s stands nowhere", w.models[i].name.c_str());
    CHECK(askew == 0, "%zu matrices are pushed askew, most %.5f", askew, shear); CHECK(outside == 0, "%zu things outside the valley", outside); CHECK(sized == 0, "%zu things with a strange size", sized); std::printf("  most askew %.1e, mirrored %zu, heights %.0f to %.0f m\n", shear, mirrored, low, high);
    for (std::size_t i = 0; i < kWhats; ++i) { CHECK(rows[i].things > 0, "no %s", what_name(static_cast<What>(i))); std::printf("  %-9s %5zu models %7zu things %12.1f million triangles\n", what_name(static_cast<What>(i)), rows[i].models, rows[i].things, rows[i].tri / 1e6); }

    std::size_t dark = 0; for (const auto& l : w.lamps) { dark += l.dark_only; CHECK(std::abs(length(l.to) - 1) < 1e-3, "direction of a lamp"); CHECK(l.lumen > 0 && l.reach > 0 && l.outer >= l.inner && l.outer < kPi / 2 && l.size > 0, "lamp at %.0f %.0f", l.at.x, l.at.y); CHECK(std::abs(l.at.x) < 3600 && l.at.y > -2560 && l.at.y < 5632 && l.at.z > 0, "lamp outside"); } std::printf("  lamps: %zu always, %zu only in the dark\n", w.lamps.size() - dark, dark);

    std::vector<std::size_t> o(w.models.size()); for (std::size_t i = 0; i < o.size(); ++i) o[i] = i; const auto table = [&](const char* t, auto&& v) { std::sort(o.begin(), o.end(), [&](std::size_t a, std::size_t b) { return v(a) > v(b); }); std::printf("  %s\n", t); for (std::size_t j = 0; j < 10 && j < o.size(); ++j) { const auto& m = w.models[o[j]]; std::printf("    %-38s %7zu copies %9.0f triangles %10.1f million together, radius %.2f m, far %.0f m\n", m.name.c_str(), copies[o[j]], tri[o[j]], tri[o[j]] * static_cast<double>(copies[o[j]]) / 1e6, m.radius, m.far); } };
    table("most copies:", [&](std::size_t i) { return static_cast<double>(copies[i]); }); if (have) table("most triangles times copies:", [&](std::size_t i) { return static_cast<double>(copies[i]) * tri[i]; });

    const std::size_t n = w.models.size(), g = w.groups.size(); CHECK(w.read(file), "a second time"); CHECK((second.empty() ? w.models.size() == 2 * n : w.models.size() > n) && w.groups.back().model >= n && w.models[w.groups[g].model].name == w.models[w.groups[0].model].name, "numbers of a second file are shifted");
    auto half = file; half.resize(half.size() / 2); const std::size_t before = w.models.size(); CHECK(!w.read(half) && w.models.size() == before, "half a file is refused");
    return done("world");
}
