#include "../gl_train.h"
#include "check.h"
using namespace gl;
static Line rail() { Line l; const auto d = read_file(data_dir() + "rail.line"); if (!l.read(d.data(), d.size())) { std::printf("no rail.line\n"); std::exit(2); } return l; }
static Train train(int coaches) { Train t; t.v.push_back(engine614()); for (int i = 0; i < coaches; ++i) t.v.push_back(coach()); return t; }
int main() {
    const Line l = rail();
    // the line: no kinks, no jumps
    double kink = 0, gap = 0; for (double x = l.begin() + 2; x < l.end() - 2; x += .1) { kink = std::max(kink, std::acos(clamp(dot(l.along(x), l.along(x + .1)), -1, 1)) / .1); gap = std::max(gap, length(l.at(x + .1) - l.at(x))); }
    CHECK(kink < 1 / 60.0, "sharpest bend %.4f per metre", kink); CHECK(gap < .101, "longest step %.4f", gap);
    for (double x = -1400; x < 4700; x += 333) CHECK(std::abs(l.nearest(l.at(x) + V3(1.5, -2, 1)) - x) < 4, "nearest %.1f", l.nearest(l.at(x)));
    CHECK(l.is(400, Line::Tunnel) && !l.is(-60, Line::Tunnel) && l.is(-60, Line::Bridge) && !l.is(1300, Line::Bridge), "tunnel and bridge flags");
    // holds on the slope with a little air, rolls away without
    Train t = train(4); t.x = 1300; t.hands.air = .5; t.pipe = .5; for (auto& c : t.v) c.cylinder = .5;
    for (int i = 0; i < 3000; ++i) t.step(l, .02);
    CHECK(std::abs(t.x - 1300) < .01 && t.speed == 0, "crept %.3f m", t.x - 1300);
    t.hands.air = 0; for (int i = 0; i < 1500; ++i) t.step(l, .02);
    CHECK(t.speed > 5, "without brakes after 30 s: %.1f m/s", t.speed);
    std::printf("  rolls away: after 30 s %.1f km/h\n", t.speed * 3.6);
    t.hands.emergency = true; const double x0 = t.x, v0 = t.speed; double clock = 0; while (t.speed > 0 && clock < 200) { t.step(l, .02); clock += .02; }
    std::printf("  emergency stop from %.0f km/h: %.0f m in %.1f s, hottest brake %.0f degrees\n", v0 * 3.6, t.x - x0, clock, t.v[0].heat); CHECK(t.speed == 0 && t.x - x0 < 300, "stops within %.0f m", t.x - x0);
    // uphill start with full power (the other way round)
    Train u = train(4); u.x = 3000; u.hands.reverser = -1; u.hands.lever = 1; for (int i = 0; i < 6000; ++i) u.step(l, .02);
    std::printf("  uphill with full power after 120 s: %.1f km/h, slipping %d\n", -u.speed * 3.6, u.slipping); CHECK(-u.speed * 3.6 > 30 && -u.speed * 3.6 < 101, "uphill %.1f", -u.speed * 3.6);
    // wet rail: full lever makes the wheels slip
    Train w = train(8); w.x = 3000; w.wet = 1; w.hands.reverser = -1; w.hands.lever = 1; bool slip = false; for (int i = 0; i < 1500; ++i) { w.step(l, .02); slip |= w.slipping; } CHECK(slip, "should slip on the wet rail");
    // journeys that drive themselves
    struct Leg { const char* n; double a, b; }; for (const Leg& g : {Leg{"from the upper tunnel to the signal on the bridge", -1240, -30}, Leg{"from the bridge to the station by the lake", -30, 4530}}) {
        Journey j; const bool ok = j.drive(l, train(4), g.a, g.b); CHECK(ok, "%s: does not arrive (%.1f)", g.n, j.x.empty() ? 0. : j.x.back()); double top = 0, side = 0, jerk = 0, back = 0;
        for (double q = 1; q < j.duration() - 1; q += .1) { const double v = j.speed(q); top = std::max(top, v); side = std::max(side, v * v * std::abs(l.curvature(j.at(q)))); jerk = std::max(jerk, std::abs(j.speed(q + .5) - v) / .5); back = std::min(back, v); }
        std::printf("  %s: %.0f m in %d:%02d, top %.0f km/h, sideways %.2f, braking %.2f m/s2, stops %.2f m from the mark\n", g.n, g.b - g.a, int(j.duration()) / 60, int(j.duration()) % 60, top * 3.6, side, jerk, std::abs(j.x.back() - g.b));
        CHECK(side < 1.0, "sideways %.2f", side); CHECK(jerk < 1.0, "acceleration %.2f", jerk); CHECK(std::abs(j.x.back() - g.b) < .8, "stop"); CHECK(back > -.02, "rolls back %.3f", back);
    }
    // two computers find the same journey
    Journey a, b; a.drive(l, train(3), -1240, -30); b.drive(l, train(3), -1240, -30); CHECK(a.x == b.x, "same journey twice");
    // the lost carriage: engine brake only, brakes of the carriage cut off, blocks that get hot
    Train m = train(0); m.v.push_back(mail_carriage()); m.v[1].brakes_work = false; m.x = 820; m.hands.reverser = 1; double hot = 0; for (int i = 0; i < 20000 && m.x < 4400; ++i) { m.hands.air = m.speed > 9 ? .75 : (m.speed < 7 ? 0 : m.hands.air); m.step(l, .02); hot = std::max(hot, m.v[0].heat); }
    std::printf("  lost carriage on its own air brake: hottest %.0f degrees, fade to %.0f %%\n", hot, 100 * m.v[0].fade()); CHECK(hot > 200, "brakes get hot: %.0f", hot);
    // the hands of a driver on the air brake (keys comma and full stop, .6 of the way in a second, he looks every quarter of a second): from 45 km/h to the mark at the platform, never more than half air
    for (const double kmh : {30., 45., 60.}) for (const double wet : {0., 1.}) {
        Train q = train(3); q.wet = wet; q.x = 4530 - 45 - kmh * kmh / 9; q.speed = kmh / 3.6; double lever = 0, most = 0, hard = 0, t_ = 0; int key = 0, turns = 0;
        for (int i = 0; i < 9000 && q.speed > 0; ++i, t_ += .02) { const double left = 4530 - q.x, v = q.speed, needs = left > .2 ? v * v / (2 * left) : 9; if (i % 12 == 0) { const int k = needs > .36 + .06 && lever < .5 ? 1 : needs < .36 - .06 && lever > 0 ? -1 : 0; turns += k != key; key = k; } lever = clamp(lever + key * .6 * .02, 0, .5); most = std::max(most, lever); q.hands.air = lever; q.step(l, .02); hard = std::max(hard, (v - q.speed) / .02); }
        std::printf("  half air from %.0f km/h%s: stops %.2f m from the mark after %.0f s, air at most %.2f, hardest %.2f m/s2, %d touches\n", kmh, wet > 0 ? ", wet" : "", q.x - 4530, t_, most, hard, turns); CHECK(q.speed == 0 && std::abs(q.x - 4530) < 3, "stops %.1f m from the mark", q.x - 4530);
    }
    // the last pull: behind the gate only the battery, slimy rails. A lever that is pulled right through breaks the wheels loose and she rolls back; with sand she climbs, and what spins catches again when the lever comes back
    const auto climb = [&](double lever, bool sand, double seconds) { Train q = train(0); q.v.push_back(mail_carriage()); q.v[1].brakes_work = false; q.x = 1300; q.wet = q.slime = 1; q.battery = true; q.hands.reverser = -1; q.hands.sand = sand; q.hands.lever = lever; q.current_lever = lever; q.power = -lever * Train::kBattery; for (double c = 0; c < seconds; c += .02) q.step(l, .02); return q; };
    const Train up = climb(1, true, 12), loose = climb(1, false, 12), soft_ = climb(.92, false, 12); std::printf("  the last pull, 12 s on the battery: with sand %.1f m, full lever without %.1f m (spin %.2f), a little less lever %.1f m\n", 1300 - up.x, 1300 - loose.x, loose.spin, 1300 - soft_.x); CHECK(1300 - up.x > 5 && 1300 - up.x < 20, "with sand %.1f m", 1300 - up.x); CHECK(loose.slipping && loose.x > 1305, "a full lever without sand holds: %.1f", 1300 - loose.x); CHECK(!soft_.slipping && soft_.x < 1300, "without sand it cannot be done at all: %.1f m", 1300 - soft_.x);
    Train sp = loose; sp.speed = 0; sp.hands.sand = true; sp.hands.lever = .3; double catches = 0; while (sp.slipping && catches < 10) { sp.step(l, .02); catches += .02; } CHECK(catches < 3, "the wheels do not catch again: %.1f s", catches);
    return done("train");
}
