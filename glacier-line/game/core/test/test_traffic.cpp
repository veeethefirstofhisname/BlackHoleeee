// the cars that drive by themselves: round what stands in their lane, back where there is only room for one, never into anybody
#include "actor.h"
#include "check.h"

/// a car on the ground: middle, direction, half length and half width
struct Brick { V3 at, ahead; double lng, wide; };
static double gap(const Brick& a, const Brick& b) {                                                                // metres between two rectangles, below 0: they overlap
    double most = -1e9; for (const Brick* p : {&a, &b}) { const Brick& q = p == &a ? b : a; const V3 f = unit(V3(p->ahead.x, p->ahead.y, 0)), r(f.y, -f.x, 0), d = q.at - p->at, g = unit(V3(q.ahead.x, q.ahead.y, 0)), h(g.y, -g.x, 0); for (const V3& n : {f, r}) { const double own = std::abs(dot(n, f)) > .5 ? p->lng : p->wide; most = std::max(most, std::abs(d.x * n.x + d.y * n.y) - own - std::abs(dot(g, n)) * q.lng - std::abs(dot(h, n)) * q.wide); } } return most;
}
static Brick block(const Routes& r, const Cruise& c) { const RideSheet& s = Play::sheet(c.ride); const Pose p = c.pose(r, s); return {p.out({0, 0, 0}) + p.forward * s.mid.y, p.forward, s.half.y, s.half.x}; }
static Obstacle obstacle(const Brick& b, double speed, int ride) { Obstacle o; o.at = b.at; o.ahead = b.ahead; o.lng = b.lng; o.wide = b.wide; o.speed = speed; o.ride = ride; return o; }

int main(int argc, char** argv) {
    std::vector<std::string> e; const auto v = read_valley(load_file, e); if (!v) return 1; const Routes r(*v); const std::string only = argc > 1 ? argv[1] : ""; const double dt = 1 / 60.;
    const auto car = [&](const char* n, int route, double x, double way, double top) { Cruise c; c.ride = ride_number(n); c.route = route; c.x = x; c.way = way; c.top = top / 3.6; return c; };
    const auto stands = [&](int route, double x, double right, double way, double turn = 0) { const Pose p = r.road[static_cast<std::size_t>(route)].pose(x); Brick b; b.at = p.at - p.left * right; const V3 f = p.forward * way; b.ahead = unit(f * std::cos(turn) + V3(f.y, -f.x, 0) * std::sin(turn)); b.lng = 2.21; b.wide = .96; return b; };
    const char* names[3] = {"post_bus", "red_car", "white_car"}; const double tops[3] = {48, 58, 52};
    if (only.empty() || only == "round") {                                                                        // a car that somebody has left in the lane
        int passed = 0, tries = 0; double least = 1e9, longest = 0, out = 0;
        for (int k = 0; k < 3; ++k) for (const double x0 : {700., 1500., 2300., 4500., 5400.}) for (const double way : {1., -1.}) for (const double right : {1.42, 1.9, 2.3}) {
            Cruise c = car(names[k], 0, x0 - 90 * way, way, tops[k]); const Brick b = stands(0, x0, right * way, way, .05); std::vector<Obstacle> all{obstacle(b, 0, 99)}; double t = 0, near = 1e9; ++tries;
            while ((c.x - x0) * way < 60 && t < 90) { const double a = c.give_way(r, Play::sheet(c.ride), all, dt); c.step(r, Play::sheet(c.ride), dt, a, false); const Brick m = block(r, c); near = std::min(near, gap(m, b)); const Pose p = r.road[0].pose(c.x); out = std::max(out, std::abs(dot(m.at - p.at, p.left)) + m.wide); t += dt; }
            const bool ok = (c.x - x0) * way >= 60; passed += ok; if (ok) longest = std::max(longest, t); least = std::min(least, near); CHECK(ok, "%s at %.0f way %.0f, %.2f right: stands at %.1f before it, aside %.2f goal %.2f angry %.0f", names[k], x0, way, right, (x0 - c.x) * way, c.aside, c.goal, c.angry); CHECK(near > .15, "%s at %.0f way %.0f: %.2f m beside it", names[k], x0, way, near); if (ok) CHECK(std::abs(c.aside) < .3, "back on its lane: %.2f", c.aside);
        }
        CHECK(out < 3.05, "%.2f m from the middle", out); std::printf("  round a car that stands in the lane: %d of %d, %.2f m between them at the closest, %.0f s for 150 m at most, never more than %.2f m from the middle\n", passed, tries, least, longest, out);
    }
    if (only.empty() || only == "narrow") {                                                                       // nose to nose: the other one is a player who only goes on when the way is free
        int done_ = 0, tries = 0; double least = 1e9, longest = 0;
        for (int k = 0; k < 3; ++k) for (const double way : {1., -1.}) for (const double deep : {6., 40., 70., 100.}) {
            const double a = way > 0 ? 3544 : 3654; Cruise c = car(names[k], 0, a + deep * way, way, tops[k]); c.speed = 4; double y = c.x + 45 * way, vy = 7, t = 0, near = 1e9; ++tries;       // y: metre of the player, who comes the other way on the usual side
            while (t < 150 && (y - c.x) * way > -15) {
                const Pose p = r.road[0].pose(y); Brick b; b.at = p.at - p.left * (Routes::side(0, y, -way) * -way); b.ahead = p.forward * -way; b.lng = 2.21; b.wide = .96; std::vector<Obstacle> all{obstacle(b, vy, 99)};
                const double f = c.give_way(r, Play::sheet(c.ride), all, dt); c.step(r, Play::sheet(c.ride), dt, f, false); const Brick m = block(r, c); { const double g = gap(m, b); if (g < .1 && near >= .1 && std::getenv("GL_LOUD")) std::printf("   %.1f s: %s at %.1f speed %.1f back %.1f yield %.1f, player at %.1f speed %.1f, %.2f m\n", t, names[k], c.x, c.speed, c.back, c.yield, y, vy, g); near = std::min(near, g); }
                Cruise me; me.ride = ride_number("blue_car"); me.route = 0; me.x = y; me.way = -way; const double room = me.look(r, Play::sheet(me.ride), {[&] { Obstacle o = obstacle(m, c.speed, 98); o.wide += .3; return o; }()}, 0).free; const double want = std::min(7., std::sqrt(2 * 2 * std::max(room - 3, 0.))); vy = towards(vy, want, dt * 4); y -= way * vy * dt; t += dt;
            }
            const bool ok = (y - c.x) * way <= -15; done_ += ok; if (ok) longest = std::max(longest, t); least = std::min(least, near); CHECK(ok, "%s way %.0f, %.0f m inside: car %.1f (speed %.1f back %.1f yield %.1f angry %.0f), player %.1f", names[k], way, deep, c.x, c.speed, c.back, c.yield, c.angry, y); CHECK(near > .1, "%s way %.0f, %.0f m inside: %.2f m between them", names[k], way, deep, near);
        }
        std::printf("  nose to nose in the narrow street: %d of %d let the player through, %.0f s at most, %.2f m between them at the closest\n", done_, tries, longest, least);
    }
    if (only.empty() || only == "person") {                                                                       // somebody stands in the road, then goes away
        Cruise c = car("red_car", 0, 1000, 1, 58); Obstacle o; const Pose p = r.road[0].pose(1060); o.at = p.at - p.left * 1.4; double t = 0; for (; t < 30; t += dt) { std::vector<Obstacle> all{o}; const double f = c.give_way(r, Play::sheet(c.ride), all, dt); c.step(r, Play::sheet(c.ride), dt, f, false); }
        CHECK(c.x < 1057.5 && c.x > 1050 && c.speed < .05, "it waits: %.1f", c.x); const double x = c.x; for (; t < 45; t += dt) { const double f = c.give_way(r, Play::sheet(c.ride), {}, dt); c.step(r, Play::sheet(c.ride), dt, f, false); } CHECK(c.x > x + 60, "and goes on: %.1f", c.x);
    }
    if (only.empty() || only == "alone") {                                                                        // the three among themselves for two hours
        Traffic q; q.start(r); double least = 1e9, stood[3] = {0, 0, 0}, most = 0; long pass = 0; std::vector<double> before(3, 0); const double step = 1 / 20.;
        for (double t = 0; t < 7200; t += step) {
            std::vector<Brick> b; std::vector<Obstacle> all; for (const Cruise& c : q.car) { b.push_back(block(r, c)); all.push_back(obstacle(b.back(), c.speed, c.ride)); }
            for (std::size_t i = 0; i < q.car.size(); ++i) { Cruise& c = q.car[i]; const double f = c.give_way(r, Play::sheet(c.ride), all, step); c.step(r, Play::sheet(c.ride), step, f, true); stood[i] = std::abs(c.speed) < .05 && c.wait <= 0 ? stood[i] + step : 0; most = std::max(most, stood[i]); for (std::size_t j = 0; j < i; ++j) if (length(b[i].at - b[j].at) < 14) { if (gap(b[i], b[j]) < .12 && least > .12) std::printf("  at %.0f s: %s route %d metre %.1f way %.0f speed %.1f aside %.2f goal %.2f back %.1f; %s route %d metre %.1f way %.0f speed %.1f aside %.2f goal %.2f back %.1f\n", t, Play::sheet(c.ride).name.c_str(), c.route, c.x, c.way, c.speed, c.aside, c.goal, c.back, Play::sheet(q.car[j].ride).name.c_str(), q.car[j].route, q.car[j].x, q.car[j].way, q.car[j].speed, q.car[j].aside, q.car[j].goal, q.car[j].back); least = std::min(least, gap(b[i], b[j])); pass += static_cast<long>(t * 20) % 20 == 0; } }
        }
        CHECK(least > .12, "%.2f m between two of them", least); CHECK(most < 75, "stood %.0f s", most); std::printf("  two hours among themselves: never closer than %.2f m, longest wait %.0f s\n", least, most);
    }
    return done("traffic");
}
