#include "../gl_car.h"
#include "../gl_line.h"
#include "check.h"
using namespace gl;
// flat ground with a slope, or the surface of a real road of the valley
static GroundRay plane(double slope, double grip) { const V3 n = unit(V3(-slope, 0, 1)); return [=](const V3& a, const V3& d, double reach) { GroundHit h; const double t = dot(V3() - a, n) / dot(d, n); h.hit = t >= 0 && t <= reach; h.distance = t; h.normal = n; h.grip = grip; return h; }; }
struct Road { Line l; mutable double guess = 0; GroundRay ray() const { return [this](const V3& a, const V3& d, double reach) { GroundHit h; const double x = l.nearest(a, guess, 12); guess = x; const Pose p = l.pose(x); const double t = dot(p.at - a, p.up) / dot(d, p.up); h.hit = t >= 0 && t <= reach; h.distance = t; h.normal = p.up; h.grip = 1; return h; }; } };
static Body on(const Car& c, const Pose& p) { Body b; b.at = p.at + p.up * c.c.height; b.turn = Quat::axes(p.forward, p.left, p.up); return b; }
static void run(Car& c, Body& b, const CarHands& h, const GroundRay& r, double sec, const std::function<void(double)>& see = {}) { const double dt = 1 / 480.0; V3 f, t; const int n = static_cast<int>(sec / dt); for (int i = 0; i < n; ++i) { c.forces(b, h, r, dt, f, t); Car::move(b, f, t, c.c, dt); if (see) see(i * dt); } }
int main() {
    for (const CarSetup& s : {silver_coupe(), blue_coupe(), farm_jeep(), post_bus()}) { const bool bus = s.model == "bus_body";
        // stands still and level
        Car c(s); Body b = on(c, Pose()); CarHands h; h.want_gear = 0; h.brake = 1; run(c, b, h, plane(0, 1), 4); CHECK(length(b.speed) < .01 && std::abs(b.at.z - s.height) < .03, "%s: rest height %.3f instead of %.3f, speed %.4f", s.model.c_str(), b.at.z, s.height, length(b.speed));
        // stands on a hill of 15 % with the hand brake, does not creep
        Car k(s); Pose hill; hill.forward = unit(V3(1, 0, .15)); hill.up = unit(V3(-.15, 0, 1)); Body q = on(k, hill); CarHands p; p.want_gear = 0; p.hand_brake = true; run(k, q, p, plane(.15, 1), 2); const V3 a0 = q.at; run(k, q, p, plane(.15, 1), 10); CHECK(length(q.at - a0) < .02, "%s creeps %.3f m on the hill", s.model.c_str(), length(q.at - a0));
        // from 0 to 100
        h.brake = 0; h.gas = 1; h.want_gear = 1; double t100 = -1, top = 0; run(c, b, h, plane(0, 1), 40, [&](double t) { const double v = c.speed_kmh(b); top = std::max(top, v); if (t100 < 0 && v >= 100) t100 = t; });
        CHECK(t100 > 4 && t100 < (bus ? 39 : 19), "%s: 0 to 100 in %.1f s", s.model.c_str(), t100); CHECK(std::abs(b.at.y) < 3, "%s drifts %.2f m sideways", s.model.c_str(), b.at.y);
        // stop from 100
        while (c.speed_kmh(b) > 100) { h.gas = 0; h.brake = .2; run(c, b, h, plane(0, 1), .05); } const double x0 = b.at.x; h.gas = 0; h.brake = 1; run(c, b, h, plane(0, 1), 9); const double way = b.at.x - x0;
        CHECK(way > 28 && way < (bus ? 70 : 56.5), "%s: stops after %.1f m", s.model.c_str(), way); std::printf("  %-12s 0 to 100 km/h in %.1f s, top after 40 s %.0f km/h, stops from 100 in %.1f m\n", s.model.c_str(), t100, top, way);
        // circle: greatest sideways acceleration, does not fall over
        Car d(s); Body w = on(d, Pose()); CarHands g; g.gas = .45; g.steer = .55; double side = 0, tilt = 1; run(d, w, g, plane(0, 1), 14, [&](double t) { if (t > 8) side = std::max(side, std::abs(dot(w.spin, V3(0, 0, 1))) * length(w.speed)); tilt = std::min(tilt, w.turn.turn({0, 0, 1}).z); }); CHECK(side > 4 && side < 12.5, "%s: %.1f m/s2 sideways", s.model.c_str(), side); CHECK(tilt > .97, "%s leans too much (%.3f)", s.model.c_str(), tilt);
    }
    // up the real canyon road with all its hairpins: a driver that looks ahead
    Road r; { const auto d = read_file(data_dir() + "road_gorge.line"); CHECK(r.l.read(d.data(), d.size()), "road_gorge.line"); }
    for (const CarSetup& s : {farm_jeep(), silver_coupe(), post_bus()}) for (int way : {1, -1}) { const bool bus = s.model == "bus_body";
        Car c(s); const double from = way > 0 ? 20 : r.l.end() - 20, to = way > 0 ? r.l.end() - 20 : 20; Pose p = r.l.pose(from); if (way < 0) { p.forward = -p.forward; p.left = -p.left; } Body b = on(c, p); r.guess = from; const GroundRay ray = r.ray(); double x = from, off = 0, clock = 0, fast = 0; CarHands h; V3 f, t; const double dt = 1 / 480.0; int n = 0;
        while ((to - x) * way > 0 && clock < 900) {
            if (n++ % 8 == 0) {
                x = r.l.nearest(b.at, x, 12); const double v = std::max(c.speed_kmh(b) / 3.6, 0.0), look = 3.2 + .55 * v; const V3 g = b.turn.back(r.l.at(clamp(x + way * look, r.l.begin(), r.l.end())) - b.at); const double bend = 2 * g.y / std::max(g.x * g.x + g.y * g.y, 1.0); const double most = c.c.steer * lerp(1.0, .16, soft(6, 42, v)); h.steer = clamp(std::atan(bend * c.c.wheelbase) / most, -1, 1);
                double goal = 22; for (double a = 0; a < 60; a += 2) { const double k = std::abs(r.l.curvature(x + way * a)); goal = std::min(goal, std::sqrt((bus ? 1.8 : 3.6) / std::max(k, 1e-3) + 2 * (bus ? 1.6 : 3.0) * a)); } h.gas = clamp((goal - v) * .35, 0, 1); h.brake = clamp((v - goal) * .30 - .05, 0, 1); off = std::max(off, std::abs(dot(b.at - r.l.at(x), r.l.pose(x).left))); fast = std::max(fast, v);
            }
            c.forces(b, h, ray, dt, f, t); Car::move(b, f, t, c.c, dt); clock += dt;
        }
        std::printf("  %-12s canyon road %s: %d:%02d minutes, up to %.0f km/h, never more than %.2f m from the middle\n", s.model.c_str(), way > 0 ? "up  " : "down", int(clock) / 60, int(clock) % 60, fast * 3.6, off); CHECK(clock < 899, "%s does not arrive (stuck at %.0f)", s.model.c_str(), x); CHECK(off < 1.6, "%s leaves the lane: %.2f m", s.model.c_str(), off);
    }
    return done("car");
}
