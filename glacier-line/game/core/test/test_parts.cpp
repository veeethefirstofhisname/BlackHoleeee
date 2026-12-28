// the moving parts of the train: bogies on the rails, rolling wheels, a collector whose arms never part, doors
#include "bot.h"
#include "check.h"
using namespace gl;

int main() {
    // the collector: knee and head hang together at every height, the head follows the wire
    for (double w = 4.0; w < 6.2; w += .01) {
        std::vector<Gear> o; parts::collector(o, w); CHECK(o.size() == 3, "%zu", o.size()); const V3 knee = o[0].at.at + o[0].at.forward * 1.550, head = o[1].at.at + o[1].at.forward * 1.760; CHECK(length(knee - o[1].at.at) < 1e-9, "%.3f knee %.4f", w, length(knee - o[1].at.at)); CHECK(length(head - o[2].at.at) < 1e-9, "%.3f head", w);
        const double want = clamp(w, 4.193, 5.95) - .115; CHECK(std::abs(head.z - want) < .012, "wire %.3f head %.4f instead of %.4f", w, head.z, want); CHECK(head.y < -1.5 && head.y > -3, "%.3f", head.y);
    }
    // rolling: the lowest point of a wheel stands still for a moment on the rail, whatever way it rolls
    const Pose flat = parts::put(0, 0, 0); for (const double way : {0., .1, 1.7, -3.2, 5200.3}) { const Pose a = parts::axle(flat, 1.15, .535, way), b = parts::axle(flat, 1.15, .535, way + 1e-5); const V3 mark = to_ride(a, V3(0, 1.15, 0)), after = from_ride(b, mark); CHECK(length(after - V3(0, 1.15, 0) + V3(0, 1e-5, 0)) < 1e-8, "way %.1f: %g %g %g", way, after.x, after.y - 1.15, after.z); }
    // the whole train on the real line: wheels stand on the rails, bogies turn into the bends, nothing jumps
    std::vector<std::string> err; const auto v = read_valley(load_file, err); if (!v) return 1;
    Railway q; q.start(*v); double most = 0, off = 0, turn = 0; for (const bool up : {false, true}) for (double x = up ? -4500 : 0; x < (up ? 0 : 4500); x += 37.3) {
        q.place(x, up); for (std::size_t i = 0; i < q.ride.size(); ++i) { const Pose c = q.pose(i); std::vector<Gear> o; parts::running(o, q.t.v[i], q.line(), q.t.middle(i), c, q.back[i] != 0, q.back[i] ? -x : x); CHECK(o.size() == 6, "%zu", o.size()); const double r = i ? .375 : .535;
            for (const Gear& a : o) { const Pose w = parts::in(c, a.at); const bool wheel = std::string(a.model).find("wheels") != std::string::npos; if (wheel) { const double m = q.line().nearest(w.at, q.t.middle(i), 12); const V3 d = w.at - q.line().at(m); most = std::max(most, std::abs(d.z - r)); off = std::max(off, std::hypot(d.x, d.y)); } else turn = std::max(turn, std::acos(clamp(std::abs(dot(w.forward, c.forward)), -1, 1)) * 180 / kPi); CHECK(std::abs(dot(w.left, w.forward)) < 1e-9 && std::abs(length(w.up) - 1) < 1e-9, "askew"); } }
    }
    std::printf("wheels: height wrong by at most %.4f m, beside the middle of the track %.4f m; bogies turn up to %.2f degrees\n", most, off, turn); CHECK(most < .01, "%.4f", most); CHECK(off < .02, "%.4f", off); CHECK(turn > 2.5 && turn < 5, "%.2f", turn);
    // the wire: down in front of the tunnels, never quicker than the collector follows
    double last = parts::wire(v->rail, 0); for (double x = 1; x < 4700; ++x) { const double w = parts::wire(v->rail, x); CHECK(std::abs(w - last) < .0165, "%.0f: %.3f after %.3f", x, w, last); if (v->rail.is(x, Line::Tunnel)) CHECK(w == 4.95, "%.0f", x); last = w; }
    CHECK(parts::wire(v->rail, 2600) == 5.95 || parts::wire(v->rail, 2500) == 5.95, "open line");
    // in the game: the doors of the coach open for somebody who comes near, at the platform, and not while it runs
    Session s(v, Settings{"Jonas", true, "", ""}); Bot b(s); const auto part = [&](const char* n, int ride, int k) -> const Drawn* { for (const Drawn& d : b.show.things) if (d.key >= Stage::kPart + static_cast<unsigned>(ride) * 64 && d.key < Stage::kPart + static_cast<unsigned>(ride + 1) * 64 && d.model == n && k-- == 0) return &d; return nullptr; };
    b.wait(1); const Drawn* bogie = part("loco_bogie", 0, 0); CHECK(bogie && bogie->on == Stage::kRide, "engine without bogies"); CHECK(part("coach_wheels", 1, 3) && part("coach_side_door", 1, 1) && !part("coach_wheels", 1, 4), "coach"); const Drawn *a0 = part("loco_wheels", 0, 0); const V3 was = a0 ? a0->at.forward : V3(); b.wait(.3); a0 = part("loco_wheels", 0, 0); CHECK(a0 && length(a0->at.forward - was) > .2, "the wheels do not turn");
    s.play.rail.held = true; for (int i = 0; i < 400 && std::abs(s.play.rail.t.speed) > .001; ++i) b.wait(.2); CHECK(std::abs(s.play.rail.t.speed) < .01, "does not stop");
    Stand& me = s.play.people[0].s; me.ride = 1; me.seat = -1; me.at = s.play.walk.at = {0, 0, 1.02}; b.wait(1.2); const double shut = s.stage.coach_doors[0][4]; me.at = s.play.walk.at = {0, 6.0, 1.02}; b.wait(1.2); CHECK(shut <= 0 && s.stage.coach_doors[0][4] >= 1, "glass door %.2f %.2f", shut, s.stage.coach_doors[0][4]); CHECK(s.stage.coach_doors[0][5] <= 0, "the other one is open too"); me.at = s.play.walk.at = {0, 0, 1.02}; b.wait(2); CHECK(s.stage.coach_doors[0][4] <= 0, "stays open");
    // at the station: the entrances on the side of the platform open by themselves and are shut again before it leaves
    me.ride = -1; me.at = s.play.walk.at = {0, 0, 900}; s.play.rail.held = false; s.play.rail.place(4500, false); s.play.rail.plan = 0; s.play.rail.waited = 0; int right = 0, left = 0; bool early = false, stood = false; for (int i = 0; i < 1200; ++i) { b.wait(.1); me.at = s.play.walk.at = {0, 0, 900}; s.play.walk.speed = V3(); double most_ = 0; for (int k = 0; k < 4; ++k) { const auto& d = s.stage.coach_doors[static_cast<std::size_t>(k)]; right += d[0] >= 1; left += d[1] >= 1; most_ = std::max({most_, d[0], d[1]}); } const double u = s.play.rail.t.speed; stood = stood || most_ >= 1; if (u > .06 && most_ > 0) early = true; if (stood && u > 2) break; }
    std::printf("at the station: right entrances open %.0f s, left ones %.0f s (all four coaches together)\n", right * .1, left * .1); CHECK(stood, "no door opens at the platform"); CHECK((right > 0) != (left > 0), "doors open on the wrong side too: right %d left %d", right, left); CHECK(!early, "it leaves with open doors");
    // the doors are solid while the train runs, and at the platform one walks out through the open one
    const auto push = [&](int r, double y, double side, double seconds) { Stand k; k.ride = r; k.at = {0, y, 1.02}; s.play.go(k); b.wait(1.6); double far = 0; for (double e = b.t + seconds; b.t < e && s.play.own().s.ride == r;) { b.h.ahead = 1; b.h.yaw = s.play.base + side / 57.29578; b.tick(); if (s.play.own().s.ride == r) far = std::max(far, std::abs(s.play.own().s.at.x)); } b.h.ahead = 0; return far; };
    s.play.rail.held = false; s.play.rail.place(3000, false); for (const double y : {7.43, -7.43}) for (const double side : {90., -90.}) { const double far = push(2, y, side, 4); CHECK(s.play.own().s.ride == 2 && far < 1.06, "through a closed door at %.2f towards %.0f: %.2f m from the middle, now in %d", y, side, far, s.play.own().s.ride); }
    s.play.rail.held = true; s.play.rail.place(4540, false); b.wait(3); for (const double side : {-90., 90.}) { push(2, 7.43, side, 5); const V3 at = s.play.world(s.play.own().s); CHECK((s.play.own().s.ride < 0) == (side > 0), "at the platform towards %.0f: in %d at (%.1f %.1f %.1f)", side, s.play.own().s.ride, at.x, at.y, at.z); if (side > 0) CHECK(at.z > 25.1 && at.z < 26.6, "beside the train at %.2f", at.z); }
    CHECK(b.bad == 0, "%ld", b.bad); return done("parts");
}
