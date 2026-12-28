// a person walks along every road, track and path of the real valley, and over the great bridge
#include "../gl_line.h"
#include "../gl_walk.h"
#include "check.h"
#include <chrono>
#include <mutex>
#include <thread>
using namespace gl;
int main() {
    Hull h; const auto t0 = std::chrono::steady_clock::now(); for (const char* n : {"hull_0.bin", "hull_1.bin", "hull_2.bin", "hull_3.bin", "hull_4.bin"}) { const auto d = read_file(data_dir() + n); if (d.empty()) { std::printf("valley: no %s here, nothing tested\n", n); return 0; } CHECK(h.read(d), "%s", n); } h.arrange(); CHECK(h.read_posts(read_file(data_dir() + "posts.bin")), "posts");
    { std::vector<std::thread> w; for (std::size_t k = 0; k < 4; ++k) w.emplace_back([&h, k] { for (std::size_t i = k; i < h.blocks.size(); i += 4) h.blocks[i].grow(); }); for (auto& t : w) t.join(); }
    std::printf("  %zu blocks at %zu places, %zu triangles, %zu trunks, ready after %.1f s\n", h.blocks.size(), h.places.size(), h.triangles(), h.posts.size(), std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count());
    struct Run { std::string name; double dir; std::string out; int bad = 0; };
    std::vector<Run> runs; for (const char* n : {"road_gorge", "road_east", "road_corner", "road_west", "road_forest", "road_ridge", "road_hill", "road_station", "path_trail", "path_view", "path_yard", "path_fort", "path_shore", "path_bay", "lane_water", "lane_left", "lane_right", "lane_up", "lane_main"}) for (const double d : {1., -1.}) runs.push_back({n, d, "", 0});
    std::vector<std::thread> w; std::size_t next = 0; std::mutex lock;
    for (int k = 0; k < 4; ++k) w.emplace_back([&] { for (;;) { std::size_t i; { std::lock_guard<std::mutex> g(lock); if (next >= runs.size()) return; i = next++; } Run& r = runs[i]; Line l; const auto d = read_file(data_dir() + r.name + ".line"); if (!l.read(d.data(), d.size())) { r.out = "no line"; r.bad = 1; continue; }
        const double a = l.begin() + (r.name == "road_east" ? 22 : 2), b = l.end() - 2;      // the lake road leaves its line for the corner beside the lakehouse: its first 22 metres are beach
         double x = r.dir > 0 ? a : b; Walker p; p.at = l.at(x) + V3(0, 0, .3); WalkHands q; q.ahead = 1; q.run = true; double t = 0, far = 0, up = 0, stuck = 0, last = x, dist = 0; int falls = 0, stops = 0; std::string where;
        while ((r.dir > 0 ? x < b - 1 : x > a + 1) && t < 6000) {
            const V3 g = l.at(clamp(x + r.dir * 1.6, a, b)); q.yaw = std::atan2(g.x - p.at.x, g.y - p.at.y); p.move(h, q, 1 / 60.); t += 1 / 60.; const double y = l.nearest(p.at, x, 12); if (r.dir > 0 ? y > x : y < x) x = y;
            const V3 c = l.at(x); far = std::max(far, std::hypot(p.at.x - c.x, p.at.y - c.y)); up = std::max(up, std::abs(p.at.z - c.z)); if (p.fell > 1.2) { ++falls; char s[80]; std::snprintf(s, 80, " fell %.1f m at %.0f", p.fell, x); where += s; p.fell = 0; }
            stuck += 1 / 60.; if (std::abs(x - last) > 1) { last = x; stuck = 0; } if (stuck > 4) { ++stops; char s[120]; std::snprintf(s, 120, " stuck at %.0f (%.1f, %.1f, %.1f)", x, p.at.x, p.at.y, p.at.z); where += s; x = clamp(x + r.dir * 4, a, b); p.at = l.at(x) + V3(0, 0, .4); p.speed = V3(); last = x; stuck = 0; } dist = p.walked;
        }
        char s[300]; std::snprintf(s, 300, "%-12s %s %5.0f m in %4.1f min, off the line %.2f m, height against the line %.2f m", r.name.c_str(), r.dir > 0 ? "there" : "back ", dist, t / 60, far, up); r.out = s + where; r.bad = falls + stops; } });
    for (auto& t : w) t.join(); for (const Run& r : runs) { std::printf("  %s\n", r.out.c_str()); CHECK(r.bad == 0, "%s", r.name.c_str()); }
    return done("valley");
}
