// A person walks from point to point through the solid world and says where it does not go on. For the builders of rooms, stairs and paths.
//   stroll x,y,z x,y,z ...            the first point is the start (height: a point on or just above the floor), the others are walked to one after the other
//   stroll run crouch x,y,z ...       runs, or walks bent down
//   stroll free x,y,z ...             only looks at every point: floor, height of the room, how much space there is around
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>

#include "../gl_valley.h"

using namespace gl;

int main(int count, char** arg) {
    const auto file = [](const std::string& n, std::vector<std::uint8_t>& o) { const char* home = std::getenv("GL_HOME"); const std::string h = home ? home : ".."; for (const char* d : {"/data/", "/story/"}) { std::ifstream f(h + d + n, std::ios::binary); if (f) { o.assign(std::istreambuf_iterator<char>(f), {}); return true; } } return false; };
    static const char* const names[] = {"rock", "grass", "gravel", "asphalt", "stone", "wood", "metal", "snow", "forest", "mud"};
    bool run = false, crouch = false, only = false; std::vector<V3> p; for (int i = 1; i < count; ++i) { V3 q; if (!std::strcmp(arg[i], "run")) run = true; else if (!std::strcmp(arg[i], "crouch")) crouch = true; else if (!std::strcmp(arg[i], "free")) only = true; else if (std::sscanf(arg[i], "%lf,%lf,%lf", &q.x, &q.y, &q.z) == 3) p.push_back(q); else { std::printf("cannot read %s\n", arg[i]); return 2; } }
    if (p.empty()) { std::puts("stroll [run] [crouch] [free] x,y,z x,y,z ..."); return 2; }
    Hull h; std::vector<std::uint8_t> d; for (const char* n : {"hull_0.bin", "hull_1.bin", "hull_2.bin", "hull_3.bin", "hull_4.bin"}) if (!file(n, d) || !h.read(d)) { std::printf("%s cannot be read\n", n); return 2; }
    h.arrange(); WaterMap water; if (file("waters.bin", d)) water.read(d); const Lake lake; int bad = 0;
    const auto room = [&](const V3& at) { double low = 9; for (int i = 0; i < 9; ++i) { const double a = i * kPi / 4, r = i < 8 ? .2 : 0; const Touch t = h.ray(at + V3(std::cos(a) * r, std::sin(a) * r, .5), {0, 0, 1}, 9); if (t.ok) low = std::min(low, t.t + .5); } return low; };
    const auto wide = [&](const V3& at) { double m = 9; for (const double z : {.6, 1.2, 1.6}) for (int i = 0; i < 24; ++i) { const double a = i * kPi / 12; const Touch t = h.ray(at + V3(0, 0, z), {std::cos(a), std::sin(a), 0}, 9); if (t.ok) m = std::min(m, t.t); } return m; };
    if (only) { for (const V3& q : p) { const Touch t = h.down(q + V3(0, 0, .6), 30); if (!t.ok) { std::printf("%.2f,%.2f,%.2f no floor below\n", q.x, q.y, q.z); ++bad; continue; } std::printf("%.2f,%.2f,%.2f floor %.3f (%s, %.0f degrees) room above it %.2f m, nearest wall %.2f m\n", q.x, q.y, q.z, t.at.z, names[static_cast<int>(t.kind)], std::acos(clamp(t.n.z, -1, 1)) * 180 / kPi, room(t.at), wide(t.at)); } return bad ? 1 : 0; }
    Walker w; { const Touch t = h.down(p[0] + V3(0, 0, .9), 6); if (!t.ok) { std::puts("no floor at the start"); return 1; } w.at = t.at; std::printf("start %.2f,%.2f floor %.3f %s\n", p[0].x, p[0].y, t.at.z, names[static_cast<int>(t.kind)]); }
    double clock = 0, low = 9; for (std::size_t i = 1; i < p.size(); ++i) {
        const V3 a = w.at; const double far = std::hypot(p[i].x - a.x, p[i].y - a.y), limit = far / .5 + 6; double t = 0, best = 1e9, still = 0, top = -1e9, deep = 1e9, wet = 0; bool ok = false, swam = false; double fall = 0;
        while (t < limit) { const V3 e = p[i] - w.at; const double l = std::hypot(e.x, e.y); if (l < .3) { ok = true; break; } WalkHands k; k.ahead = std::min(1., .3 + l); k.yaw = std::atan2(e.x, e.y); k.run = run; k.crouch = crouch; const bool was = w.ground; w.move(h, k, 1 / 60., [&](const V3& q) { return water.at(q, lake, clock); });
            if (w.ground && !was) fall = std::max(fall, w.fell); swam = swam || w.swims; wet = std::max(wet, w.depth); top = std::max(top, w.at.z); deep = std::min(deep, w.at.z); if (static_cast<int>(t * 60) % 20 == 0) low = std::min(low, room(w.at)); t += 1 / 60.; clock += 1 / 60.; if (l < best - .02) { best = l; still = 0; } else if ((still += 1 / 60.) > 5) break; }
        const double dz = w.at.z - p[i].z; std::printf("%zu: to %.2f,%.2f,%.2f %s after %.1f s, now at %.2f,%.2f,%.2f on %s, heights %.2f to %.2f%s", i, p[i].x, p[i].y, p[i].z, ok ? std::abs(dz) < .6 ? "reached" : "reached, but at another height" : "STUCK", t, w.at.x, w.at.y, w.at.z, names[static_cast<int>(w.kind)], deep, top, swam ? ", swam" : ""); if (fall > .5) std::printf(", fell %.1f m", fall); if (wet > .02) std::printf(", water up to %.2f m", wet); std::puts(""); if (!ok || std::abs(dz) >= .6) ++bad;
        if (!ok) { const V3 e = unit(V3(p[i].x - w.at.x, p[i].y - w.at.y, 0)); for (const double z : {.1, .3, .5, .9, 1.4, 1.7}) { const Touch c = h.ray(w.at + V3(0, 0, z), e, 3); if (c.ok) std::printf("     %.1f m above the feet: %s in %.2f m, at %.2f,%.2f,%.2f\n", z, names[static_cast<int>(c.kind)], c.t, c.at.x, c.at.y, c.at.z); } std::printf("     slope under the feet %.0f degrees, room above %.2f m\n", std::acos(clamp(w.normal.z, -1, 1)) * 180 / kPi, room(w.at)); w.at = h.down(p[i] + V3(0, 0, .9), 6).ok ? h.down(p[i] + V3(0, 0, .9), 6).at : p[i]; w.speed = {}; std::puts("     goes on from the point it should have reached"); }
    }
    std::printf("lowest room above the head: %.2f m (a person needs 1.78)\n%s\n", low, bad ? "NOT RIGHT" : "RIGHT"); return bad ? 1 : 0;
}
