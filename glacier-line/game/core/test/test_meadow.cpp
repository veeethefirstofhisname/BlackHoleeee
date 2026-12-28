// the meadow around a player in the real valley: the same plants however it is cut into cells and whoever grows them, nothing on roads, rails and water, no flicker, and what it costs
#include "../gl_line.h"
#include "../gl_meadow.h"
#include "check.h"
#include <atomic>
#include <chrono>
#include <thread>
using namespace gl;
static double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static bool before(const Plant& a, const Plant& b) { return a.layer != b.layer ? a.layer < b.layer : (a.at.y != b.at.y ? a.at.y < b.at.y : a.at.x < b.at.x); }
static bool same(const Plant& a, const Plant& b) { return a.layer == b.layer && a.kind == b.kind && a.own == b.own && a.size == b.size && length(a.at - b.at) + length(a.x - b.x) + length(a.y - b.y) + length(a.z - b.z) == 0; }
static bool same(std::vector<Plant> a, std::vector<Plant> b) { if (a.size() != b.size()) return false; std::sort(a.begin(), a.end(), before); std::sort(b.begin(), b.end(), before); for (std::size_t i = 0; i < a.size(); ++i) if (!same(a[i], b[i])) return false; return true; }
static double reach(const Cover::Layer& l) { double a, b; Meadow::ring(l, l.kinds.size() - 1, a, b); return b; }
int main() {
    const auto packed = read_file(data_dir() + "masks.bin"); if (packed.empty()) { std::printf("meadow: no masks.bin here, nothing tested\n"); return 0; }
    double t = now(); Masks m; CHECK(m.read(packed), "masks.bin"); if (!m.squares()) return done("meadow"); std::printf("  %zu squares of ground, %.1f MB in memory, %.1f MB on disk, read in %.2f s\n", m.squares(), static_cast<double>(m.bytes()) / 1e6, static_cast<double>(packed.size()) / 1e6, now() - t);
    { Masks x; auto cut = packed; cut.resize(cut.size() / 2); CHECK(!x.read(cut) && x.squares() == 0 && !x.at(0, 0).ok, "half a file"); CHECK(!x.read({}), "no file"); }
    Cover c; { const auto d = read_file(data_dir() + "cover.txt"); CHECK(c.read({d.begin(), d.end()}), "cover.txt"); }
    Hull h; bool all = true; for (const char* n : {"hull_0.bin", "hull_1.bin", "hull_2.bin", "hull_3.bin", "hull_4.bin"}) all = all && h.read(read_file(data_dir() + n)); if (all) h.arrange(); else std::printf("  no solid world here: plants stand on the coarse ground\n"); const Hull* solid = all ? &h : nullptr;
    t = now(); Meadow meadow(c, m, solid); std::printf("  trees of the solid world made in %.1f s\n", now() - t);
    const auto floor_at = [&](double x, double y) { GroundLook g; double r = 0; return m.height(x, y, g, r) ? g.z : 0; };
    struct Spot { const char* name; double x, y; }; const Spot spots[] = {{"village street", -151, 2626}, {"canyon road", -59, 777}, {"lake shore", 46, 4264}, {"farm meadow", -190, 480}, {"forest path", -566, 491}};

    // cut into cells or grown at once: exactly the same plants, on 512 x 512 m with two cells of the largest size on every side
    for (const double x0 : {-256., -768.}) {
        const double y0 = x0 < -700 ? 256 : 2432; std::vector<Plant> one, cut; const auto look = [&](double x, double y) { return m.at(x, y, solid); };
        for (std::size_t l = 0; l < c.layers.size(); ++l) { const double s = Meadow::size(c.layers[l]); const int a = static_cast<int>(x0 / s), b = static_cast<int>(y0 / s), n = static_cast<int>(256 / s); c.grow(l, x0, y0, x0 + 256, y0 + 256, look, one); for (int j = 0; j < n; ++j) for (int i = 0; i < n; ++i) for (const auto& k : meadow.grow({static_cast<std::uint16_t>(l), a + i, b + j})) cut.insert(cut.end(), k.begin(), k.end()); }
        std::printf("  %zu plants on 256 x 256 m at once, %zu in cells\n", one.size(), cut.size()); CHECK(same(one, cut) && one.size() > 50000, "%zu and %zu", one.size(), cut.size());
    }
    // the order of the kinds is the order of the list, and four threads in another order grow the same
    { Meadow q(c, m, solid); Meadow::Work w; q.follow(V3(-151, 2626, floor_at(-151, 2626) + 1.7), 100000, w); std::vector<std::vector<Plant>> a(w.grow.size()), b(w.grow.size()); const auto flat = [&](const MeadowCell& k) { std::vector<Plant> o; std::size_t n = 0; for (const auto& s : meadow.grow(k)) { for (const Plant& p : s) if (p.kind != n) o.clear(); o.insert(o.end(), s.begin(), s.end()); ++n; } return o; };
      double most = 0, sum = 0; for (std::size_t i = 0; i < a.size(); ++i) { const double t0 = now(); a[i] = flat(w.grow[i]); const double e = now() - t0; most = std::max(most, e); sum += e; }
      std::atomic<std::size_t> next{0}; std::vector<std::thread> v; for (int k = 0; k < 4; ++k) v.emplace_back([&] { for (std::size_t i; (i = next++) < b.size();) b[b.size() - 1 - i] = flat(w.grow[b.size() - 1 - i]); }); for (auto& k : v) k.join();
      std::size_t bad = 0, n = 0; for (std::size_t i = 0; i < a.size(); ++i) { n += a[i].size(); bad += a[i].size() != b[i].size(); for (std::size_t k = 0; k < std::min(a[i].size(), b[i].size()); ++k) bad += !same(a[i][k], b[i][k]); } CHECK(bad == 0 && n > 10000, "%zu of %zu plants differ between the threads", bad, n);
      std::printf("  %zu cells: %.2f ms for one, the longest %.1f ms\n", a.size(), sum * 1e3 / static_cast<double>(a.size()), most * 1e3); }

    // a way through the valley: work is limited, nearest first; where the work is done, every place that has to be green stands on a grown cell
    { Meadow q(c, m, solid); Meadow::Work w; std::set<MeadowCell> have; std::size_t twice = 0, lost = 0, over = 0, holes = 0, looked = 0, grown = 0, order = 0; Line l; { const auto d = read_file(data_dir() + "road_gorge.line"); CHECK(l.read(d.data(), d.size()), "road_gorge.line"); }
      const auto take = [&](std::size_t most) { over += w.grow.size() > most; grown += w.grow.size(); for (const auto& k : w.drop) lost += !have.erase(k); for (const auto& k : w.grow) twice += !have.insert(k).second; };
      q.follow(l.at(5) + V3(0, 0, 1.7), 4, w); take(4); CHECK(w.grow.size() == 4 && !q.ready(), "%zu cells in the first step", w.grow.size()); for (const auto& k : w.grow) { const double s = q.size(k); const V3 e = l.at(5); order += e.x < k.i * s - 8 || e.x > (k.i + 1) * s + 8 || e.y < k.j * s - 8 || e.y > (k.j + 1) * s + 8; } CHECK(order == 0, "%zu of the first cells are far away", order);
      for (double x = 5; x < 1500; x += .4) {                                                             // 24 m per second at 60 pictures, 4 cells in every picture
          const V3 e = l.at(x) + V3(0, 0, 1.7); q.follow(e, 4, w); take(4); if (x < 60 || std::fmod(x, 25) > .4) continue;
          for (std::size_t n = 0; n < c.layers.size(); ++n) { const Cover::Layer& r = c.layers[n]; const double s = Meadow::size(r), far = reach(r), near = r.near * .84; for (int i = 0; i < 400; ++i) { const double a = i * 2.399963, d = near + (far - near) * std::sqrt((i + .5) / 400.), px = e.x + d * std::cos(a), py = e.y + d * std::sin(a), z = floor_at(px, py); if (z == 0 || std::hypot(d, z - e.z) > far) continue; ++looked; holes += !q.stands({static_cast<std::uint16_t>(n), static_cast<std::int32_t>(std::floor(px / s)), static_cast<std::int32_t>(std::floor(py / s))}); } }
      }
      std::printf("  drive of 1500 m at 86 km/h: %zu cells grown, at the end %zu stand, %zu places looked at, %zu without their cell\n", grown, q.cells(), looked, holes); CHECK(twice == 0 && lost == 0 && over == 0 && have.size() == q.cells(), "twice %zu, lost %zu, over %zu", twice, lost, over); CHECK(holes == 0 && looked > 10000, "%zu of %zu", holes, looked);
      // to and fro on the spot, and a jump to another place and back
      const V3 e = l.at(700) + V3(0, 0, 1.7); q.follow(e, 100000, w); take(100000); std::size_t moves = 0; for (int i = 0; i < 4000; ++i) { q.follow(e + V3(1.9 * std::sin(i * .05), 1.9 * std::cos(i * .083), 0), 100000, w); take(100000); if (i > 2000) moves += w.grow.size() + w.drop.size(); } CHECK(moves == 0, "%zu cells changed while somebody walks to and fro", moves);
      q.follow(V3(-190, 480, floor_at(-190, 480) + 1.7), 100000, w); take(100000); q.follow(V3(1e6, 0, 0), 100000, w); take(100000); CHECK(have.empty() && q.cells() == 0, "%zu cells stand far from everything", q.cells()); q.follow(V3(-151, 2626, floor_at(-151, 2626) + 2000), 100000, w); CHECK(w.grow.empty(), "%zu cells for an eye 2000 m above", w.grow.size()); }

    // nothing on roads, rails, streets and in the water
    { const std::size_t grass = 0; std::size_t places = 0, bad = 0; const auto dense = [&](double x, double y) { const GroundLook g = m.at(x, y, solid); return g.ok && g.z > .12 && Cover::factor(c.layers[grass].factors, g, x, y) > .02; };
      for (const char* n : {"rail", "road_gorge", "road_east", "road_west", "road_forest", "road_ridge", "road_hill", "road_station", "road_quay", "lane_main", "lane_left", "lane_right", "lane_up", "lane_water"}) { Line l; const auto d = read_file(data_dir() + n + ".line"); if (!l.read(d.data(), d.size())) continue; std::size_t w = 0, k = 0; const bool track = std::string(n).rfind("lane", 0) != 0 && std::string(n) != "rail"; for (double x = l.begin() + 6; x < l.end() - 6; x += 1.7) { if (l.is(x, Line::Tunnel) || l.is(x, Line::Bridge) || l.is(x - 5, Line::Bridge) || l.is(x + 5, Line::Bridge) || l.is(x - 5, Line::Tunnel) || l.is(x + 5, Line::Tunnel)) continue; const Pose p = l.pose(x); for (const double o : {-.75, 0., .75}) { if (track && o == 0) continue; ++k; w += dense(p.at.x + p.left.x * o, p.at.y + p.left.y * o); } } places += k; bad += w; CHECK(w * 50 <= k, "%s: grass at %zu of %zu places. Does the ground (tool/tiles.py) have this way in it, and is masks.bin newer than the ground?", n, w, k); }
      std::printf("  grass at %zu of %zu places on roads, streets and rails\n", bad, places);
      std::vector<Plant> p; for (std::size_t l = 0; l < c.layers.size(); ++l) c.grow(l, -300, 2700, 60, 3000, [&](double x, double y) { return m.at(x, y, solid); }, p); double low = 1e9; for (const Plant& a : p) low = std::min(low, a.at.z + a.z.z * c.layers[a.layer].sink * a.size); CHECK(low > .11 && !p.empty(), "a plant stands %.2f m above the lake", low); }
    if (solid) { std::vector<double> e; for (const Spot& s : spots) for (int i = 0; i < 800; ++i) { const std::uint32_t r = square_hash(i, 7, 5); const double x = s.x + 160 * square_random(r, 1) - 80, y = s.y + 160 * square_random(r, 2) - 80; const GroundLook a = m.at(x, y), b = m.at(x, y, solid); if (a.ok && b.ok && a.rock < .05) e.push_back(std::abs(a.z - b.z)); } std::sort(e.begin(), e.end()); std::printf("  coarse and solid ground: half of %zu places nearer than %.3f m, 99 of 100 nearer than %.3f m\n", e.size(), e[e.size() / 2], e[e.size() * 99 / 100]); CHECK(e[e.size() / 2] < .02 && e[e.size() * 99 / 100] < .25, "ground"); }

    // what stands around a player
    for (const Spot& s : spots) {
        Meadow q(c, m, solid); Meadow::Work w; const V3 e(s.x, s.y, floor_at(s.x, s.y) + 1.7); q.follow(e, 100000, w); std::size_t n = 0, seen = 0, parts = 0; std::map<std::string, std::size_t> by; t = now();
        for (const auto& k : w.grow) { const auto g = q.grow(k); for (std::size_t i = 0; i < g.size(); ++i) { double a, b; Meadow::ring(c.layers[k.layer], i, a, b); parts += !g[i].empty(); n += g[i].size(); for (const Plant& p : g[i]) { const double d = length(p.at - e); if (d >= a && d < b) { ++seen; ++by[c.layers[k.layer].name]; } } } }
        std::printf("  %-14s %3zu cells, %4zu groups, %6zu plants grown, %5zu seen, all grown in %.0f ms (one thread):", s.name, w.grow.size(), parts, n, seen, (now() - t) * 1e3); for (const auto& b : by) std::printf(" %s %zu", b.first.c_str(), b.second); std::printf("\n"); CHECK(seen > 5000 && n < 400000, "%zu seen, %zu grown", seen, n);
    }
    return done("meadow");
}
