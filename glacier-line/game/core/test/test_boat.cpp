#include "../gl_rides.h"
#include "check.h"
using namespace gl;
static Body put(const Boat& b, double x, double y, double z, double turn) { Body q; q.turn = Quat::about({0, 0, 1}, turn); q.at = V3(x, y, z) + q.turn.turn(b.c.centre); return q; }
static double lean(const Body& b) { return std::acos(clamp(b.turn.turn({0, 0, 1}).z, -1, 1)) * 180 / kPi; }
int main() {
    const double dt = 1 / 240.0;
    // waves: the same for everybody, in the size that a storm on such a lake has
    { Lake l; l.wind = 1; double s = 0, top = 0, low = 0; int n = 0; for (double x = 0; x < 400; x += 1.7) for (double t = 0; t < 40; t += 1.3) { const double h = l.height(x, .7 * x, t); s += h * h; ++n; top = std::max(top, h); low = std::min(low, h); }
      const double hs = 4 * std::sqrt(s / n); std::printf("  storm: waves %.2f m high, highest crest %.2f, deepest trough %.2f\n", hs, top, low); CHECK(hs > .45 && hs < 1.2, "waves %.2f m", hs); Lake c; double m = 0; for (double x = 0; x < 200; x += .9) m = std::max(m, std::abs(c.height(x, 0, 3))); CHECK(m < .05, "calm lake moves %.3f m", m);
      const double t = 86400 * 2.0 + 5, e = 1e-3; const V3 v = l.flow(10, 20, t); CHECK(std::abs((l.height(10, 20, t + e) - l.height(10, 20, t - e)) / (2 * e) - v.z) < .15, "speed of the water %.3f and %.3f", (l.height(10, 20, t + e) - l.height(10, 20, t - e)) / (2 * e), v.z); }
    for (const BoatSetup& s : {motor_boat(), dinghy()}) {
        const double people = 75.0 * s.people / 2; Lake l;
        // floats level, the keel a little under water, and rights itself
        Boat b(s); b.load = people; Body q = put(b, 0, 0, .1, 0); for (int i = 0; i < 240 * 20; ++i) b.step(q, {}, l, i * dt, dt); const double keel = (q.at + q.turn.turn(V3() - s.centre)).z; std::printf("  %-10s keel %.2f m under water, bow %.1f degrees up, freeboard %.2f m\n", s.model.c_str(), -keel, std::asin(q.turn.turn({1, 0, 0}).z) * 180 / kPi, s.side + keel);
        CHECK(keel < -.06 && keel > -.45, "%s keel at %.2f", s.model.c_str(), keel); CHECK(lean(q) < 6, "%s leans %.1f", s.model.c_str(), lean(q)); CHECK(length(q.speed) < .1, "%s drifts %.2f", s.model.c_str(), length(q.speed));
        q.turn = Quat::about({1, 0, 0}, .6) * q.turn; for (int i = 0; i < 240 * 10; ++i) b.step(q, {}, l, i * dt, dt); CHECK(lean(q) < 6 && b.water < 40, "%s does not come up again: %.1f degrees, %.0f kg", s.model.c_str(), lean(q), b.water);
        // full speed on calm water, then a circle
        BoatHands h; h.gas = 1; for (int i = 0; i < 240 * 30; ++i) b.step(q, h, l, i * dt, dt); const double v = length(q.speed) * 3.6, bow = std::asin(q.turn.turn({1, 0, 0}).z) * 180 / kPi; h.steer = 1; double yaw = 0, most = 0; for (int i = 0; i < 240 * 20; ++i) { b.step(q, h, l, i * dt, dt); if (i > 240 * 10) yaw += q.spin.z * dt; most = std::max(most, lean(q)); }
        const double r = length(q.speed) / std::max(std::abs(yaw / 10), 1e-3); std::printf("  %-10s full speed %.0f km/h, bow %.1f degrees up, circle of %.0f m, leans up to %.0f degrees\n", s.model.c_str(), v, bow, 2 * r, most);
        CHECK(v > (s.length > 5 ? 28 : 9) && v < 62, "%s runs %.0f km/h", s.model.c_str(), v); CHECK(yaw > 0, "%s turns the wrong way", s.model.c_str()); CHECK(r < 40, "%s circle %.0f m", s.model.c_str(), 2 * r); CHECK(most < 35, "%s leans %.0f", s.model.c_str(), most); CHECK(bow > -2 && bow < 14, "%s bow %.1f", s.model.c_str(), bow);
        h.steer = 0; h.gas = -1; for (int i = 0; i < 240 * 15; ++i) b.step(q, h, l, i * dt, dt); CHECK(dot(q.speed, q.turn.turn({1, 0, 0})) < -.5, "%s goes back", s.model.c_str());
    }
    // four people in the small boats: on the quiet lake and in some wind nobody gets wet feet
    for (const double wind : {.1, .4}) for (const auto& c : ride_sheets()) { if (c.kind != RideKind::Boat) continue; Boat b(c.boat); b.load = 75. * static_cast<double>(c.seats.size()); Lake l; l.wind = wind; Body q = put(b, 0, 0, -.12, .7); BoatHands h; double most = 0, water = 0; for (int i = 0; i < 240 * 90; ++i) { h.gas = i > 240 * 10 ? .7 : 0; b.step(q, h, l, i * dt, dt); if (i > 240 * 3) most = std::max(most, lean(q)); water = std::max(water, b.water); } std::printf("  %-10s with %zu people, wind %.1f: leans %.0f degrees, water %.0f kg\n", c.name.c_str(), c.seats.size(), wind, most, water); CHECK(!b.swamped && water < 60 && most < 30, "%s sinks with all its people", c.name.c_str()); }
    // one minute across the waves of the storm, nobody at the engine, already forty kilos in the bilge: every hand that bails helps
    { double left[3] = {0, 0, 0}; for (int hands = 0; hands < 3; ++hands) { Boat b(motor_boat()); b.load = 225; b.water = 400; Lake l; l.wind = .35; Body q = put(b, -40, 3300, -.2, .6); BoatHands h; h.bail = hands; for (int i = 0; i < 240 * 60; ++i) b.step(q, h, l, 500 + i * dt, dt); left[hands] = b.water; } std::printf("  water after one minute: %.0f kg, one bails %.0f, two bail %.0f\n", left[0], left[1], left[2]); CHECK(left[1] < left[0] - 200 && left[2] < std::max(left[1] - 100, 1.), "bailing: %.0f %.0f %.0f", left[0], left[1], left[2]); CHECK(left[0] > 300, "the water does not go by itself: %.0f", left[0]); }
    // the way over the lake in the storm: from the landing stage to the bay on the other side, a helmsman who takes the waves carefully
    const V3 from(-60, 2790, 0), to(100, 4150, 0);
    for (bool bail : {true, false}) for (double against : {0.0, 1.0, 2.2}) {
        Boat b(motor_boat()); b.load = 220; Lake l; l.wind = 1; l.heading = -kPi / 2 + against; Body q = put(b, from.x, from.y, -.2, std::atan2(to.y - from.y, to.x - from.x)); double t = 1000, most = 0, water = 0, slam = 0; int hits = 0; const double t0 = t;
        while (t - t0 < 900) {
            const V3 g = q.turn.back(V3(to.x - q.at.x, to.y - q.at.y, 0)); const double e = std::atan2(g.y, g.x), v = dot(q.speed, q.turn.turn({1, 0, 0})); BoatHands h; h.steer = clamp(e * 2 - q.spin.z * .6, -1, 1); h.gas = clamp((5.2 - v) * .5 + .30, 0, 1); h.bail = bail ? 1 : 0; b.step(q, h, l, t, dt); t += dt; most = std::max(most, lean(q)); water = std::max(water, b.water); if (b.slam > .5 && slam <= .5) ++hits; slam = b.slam; if (std::hypot(to.x - q.at.x, to.y - q.at.y) < 12) break;
        }
        std::printf("  over the lake in the storm (wind turned by %.1f, %s): %d:%02d, leans up to %.0f degrees, %d hard hits, at most %.0f kg water in the boat\n", against, bail ? "somebody bails" : "nobody bails", int(t - t0) / 60, int(t - t0) % 60, most, hits, water);
        CHECK(t - t0 < 600, "does not arrive"); CHECK(most < 50, "leans %.0f", most); CHECK(std::isfinite(q.at.x) && std::abs(q.at.z) < 4, "lost");
    }
    // the same start gives the same end, also when a second computer calculates it
    Lake l; l.wind = .7; Boat a(motor_boat()), b(motor_boat()); Body p = put(a, 5, 5, 0, 1), q = p; BoatHands h; h.gas = .8; h.steer = .2; for (int i = 0; i < 5000; ++i) { a.step(p, h, l, i * dt, dt); b.step(q, h, l, i * dt, dt); } CHECK(p.at.x == q.at.x && p.at.z == q.at.z, "same waves, same way");
    return done("boat");
}
