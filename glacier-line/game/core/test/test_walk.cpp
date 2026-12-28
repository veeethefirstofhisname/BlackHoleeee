#include "../gl_walk.h"
#include "check.h"
using namespace gl;
struct Make { std::vector<V3> v; std::vector<std::uint32_t> f;
    void quad(V3 a, V3 b, V3 c, V3 d) { const auto k = static_cast<std::uint32_t>(v.size()); for (const V3& p : {a, b, c, d}) v.push_back(p); for (const std::uint32_t i : {0u, 1u, 2u, 0u, 2u, 3u}) f.push_back(k + i); }
    void box(V3 l, V3 h) { const V3 a(l.x, l.y, l.z), b(h.x, l.y, l.z), c(h.x, h.y, l.z), d(l.x, h.y, l.z), e(l.x, l.y, h.z), g(h.x, l.y, h.z), i(h.x, h.y, h.z), j(l.x, h.y, h.z); quad(a, b, c, d); quad(e, g, i, j); quad(a, b, g, e); quad(b, c, i, g); quad(c, d, j, i); quad(d, a, e, j); } };
static Walker go(const Hull& h, V3 at, double yaw, double seconds, bool run = false, const std::function<void(Walker&, double)>& each = {}, const Waters& w = {}) { Walker p; p.at = at; WalkHands k; k.yaw = yaw; k.ahead = 1; k.run = run; for (double t = 0; t < seconds; t += 1 / 60.) { p.move(h, k, 1 / 60., w); if (each) each(p, t); } return p; }
int main() {
    { // rays against a plain floor and a box
        Make m; m.quad({-50, -50, 0}, {50, -50, 0}, {50, 50, 0}, {-50, 50, 0}); m.box({4, -1, 0}, {5, 1, 2}); Hull h; h.add(m.v, m.f, Ground::Stone); const Touch a = h.ray({0, 0, 1}, {1, 0, 0}, 20), b = h.ray({0, 3, 1}, {1, 0, 0}, 20), c = h.down({1, 1, 3}, 10);
        CHECK(a.ok && std::abs(a.at.x - 4) < 1e-2 && a.n.x < -.99, "x %.3f", a.at.x); CHECK(!b.ok, "beside the box"); CHECK(c.ok && std::abs(c.t - 3) < 2e-3 && c.n.z > .99, "t %.4f", c.t); CHECK(!h.free({0, 0, 1}, {8, 0, 1}) && h.free({0, 0, 3}, {8, 0, 3}), "sight");
    }
    { // flat ground: speed, stopping
        Make m; m.quad({-90, -90, 0}, {90, -90, 0}, {90, 90, 0}, {-90, 90, 0}); Hull h; h.add(m.v, m.f, Ground::Grass); Walker p = go(h, {0, 0, .01}, 0, 5); CHECK(std::abs(p.speed.y - 1.55) < .02 && std::abs(p.at.y - 7.6) < .3 && p.ground, "walks %.2f m, %.2f m/s", p.at.y, p.speed.y); CHECK(std::abs(p.at.z) < .01, "z %.3f", p.at.z);
        p = go(h, {0, 0, .01}, kPi / 2, 5, true); CHECK(p.at.x > 19 && p.at.x < 22.6, "runs %.2f m", p.at.x); WalkHands w; for (int i = 0; i < 30; ++i) p.move(h, w, 1 / 60.); CHECK(length(p.speed) < .01, "stands still");
        double high = 0; Walker j; j.at = {0, 0, 0}; w.jump = false; for (int i = 0; i < 90; ++i) { w.jump = i == 10; j.move(h, w, 1 / 60.); high = std::max(high, j.at.z); } CHECK(high > .45 && high < .62 && j.ground, "jump %.2f m", high);
    }
    { // stairs up and down, 17.5 cm by 28 cm
        Make m; m.quad({-9, -20, 0}, {9, -20, 0}, {9, 60, 0}, {-9, 60, 0}); for (int i = 0; i < 20; ++i) m.box({-1, 3 + .28 * i, 0}, {1, 3 + .28 * (i + 1), .175 * (i + 1)}); m.box({-1, 8.6, 0}, {1, 14, 3.5}); Hull h; h.add(m.v, m.f, Ground::Stone); double worst = 0, last = 0; Walker p = go(h, {0, 0, 0}, 0, 9.5, false, [&](Walker& q, double) { const double e = q.eyes(); worst = std::max(worst, std::abs(e - last)); last = e; if (q.walked < .05) worst = 0; }); CHECK(std::abs(p.at.z - 3.5) < .02 && p.at.y > 9, "up at %.2f, y %.2f", p.at.z, p.at.y); CHECK(worst < .035, "eyes jump %.3f m", worst);
        p = go(h, {0, 12, 3.5}, kPi, 9); CHECK(std::abs(p.at.z) < .02 && p.at.y < 2.5, "down at %.2f, y %.2f", p.at.z, p.at.y);
    }
    { // walls, a corner, a gap too narrow, a door
        Make m; m.quad({-30, -30, 0}, {30, -30, 0}, {30, 30, 0}, {-30, 30, 0}); m.box({-5, 5, 0}, {5, 5.02, 3}); m.box({5, -5, 0}, {5.02, 5.02, 3}); Hull h; h.add(m.v, m.f, Ground::Wood); Walker p = go(h, {0, 0, 0}, 0, 6, true); CHECK(p.at.y < 5 - .24 && p.at.y > 4.6, "in front of the thin wall y %.3f", p.at.y);
        p = go(h, {0, 0, 0}, kPi / 4, 8, true); CHECK(p.at.x < 4.77 && p.at.y < 4.77 && p.at.x > 4.5, "corner %.3f %.3f", p.at.x, p.at.y); p = go(h, {0, 4, 0}, .5, 4); CHECK(p.at.x > 1.4 && p.at.y < 4.77, "slides along the wall to %.2f", p.at.x);
        Make d; d.quad({-30, -30, 0}, {30, -30, 0}, {30, 30, 0}, {-30, 30, 0}); d.box({-5, 5, 0}, {-.4, 5.2, 3}); d.box({.4, 5, 0}, {5, 5.2, 3}); d.box({-.4, 5, 2}, {.4, 5.2, 3}); Hull k; k.add(d.v, d.f, Ground::Wood); p = go(k, {.1, 0, 0}, 0, 7); CHECK(p.at.y > 8, "through the door y %.2f", p.at.y); Make e = d; e.box({-.4, 4.9, 1.5}, {.4, 5.3, 2.1}); Hull n; n.add(e.v, e.f, Ground::Wood); p = go(n, {0, 0, 0}, 0, 7); CHECK(p.at.y < 5, "door too low y %.2f", p.at.y); Walker c; c.at = {0, 0, 0}; WalkHands w; w.ahead = 1; w.crouch = true; for (int i = 0; i < 700; ++i) c.move(n, w, 1 / 60.); CHECK(c.at.y > 7, "crouches through y %.2f", c.at.y);
    }
    { // slopes: 30 degrees can be walked, 62 not; stones to step over, a rock to walk around
        for (const double deg : {30., 45., 62.}) { const double t = std::tan(deg * kPi / 180); Make m; m.quad({-30, -30, 0}, {30, -30, 0}, {30, 0, 0}, {-30, 0, 0}); m.quad({-30, 0, 0}, {30, 0, 0}, {30, 30, 30 * t}, {-30, 30, 30 * t}); Hull h; h.add(m.v, m.f, Ground::Rock); const Walker p = go(h, {0, -2, 0}, 0, 12); if (deg < 50) CHECK(p.at.y > (deg < 40 ? 8 : 5) && std::abs(p.at.z - p.at.y * t) < .12, "%.0f degrees: y %.2f z %.2f", deg, p.at.y, p.at.z); else CHECK(p.at.y < 1, "%.0f degrees: y %.2f", deg, p.at.y); }
        Make m; m.quad({-30, -30, 0}, {30, -30, 0}, {30, 30, 0}, {-30, 30, 0}); m.box({-1, 3, 0}, {1, 3.6, .35}); m.box({-1, 6, 0}, {1, 7, .8}); Hull h; h.add(m.v, m.f, Ground::Rock); const Walker p = go(h, {0, 0, 0}, 0, 8); CHECK(p.at.y > 5.5 && p.at.y < 6, "over the low stone, stops at the high one y %.2f", p.at.y);
    }
    { // who comes down on a slope while going up it finds the ground again: a start in the air, a jump, and then stairs
        for (const double deg : {8., 20., 35.}) { const double t = std::tan(deg * kPi / 180); Make m; m.quad({-30, -30, 0}, {30, -30, 0}, {30, 0, 0}, {-30, 0, 0}); m.quad({-30, 0, 0}, {30, 0, 0}, {30, 30, 30 * t}, {-30, 30, 30 * t}); Hull h; h.add(m.v, m.f, Ground::Rock);
            for (const bool run : {false, true}) {
                double air = 0; Walker p = go(h, {0, 2, 2 * t + .02}, 0, 2, run, [&](Walker& q, double t_) { if (!q.ground && t_ > .3) air += 1 / 60.; }); CHECK(air < .05 && p.ground, "%.0f degrees, starts just above the slope%s: %.2f s in the air", deg, run ? ", runs" : "", air);
                Walker j; j.at = {0, 1, t}; WalkHands w; w.ahead = 1; w.run = run; double high = 0; air = 0; for (int i = 0; i < 150; ++i) { w.jump = i == 40; j.move(h, w, 1 / 60.); high = std::max(high, j.at.z - std::max(0., j.at.y) * t); if (!j.ground && i > 41) air += 1 / 60.; } CHECK(high > .2 && j.ground && air < .75, "%.0f degrees, jump uphill%s: %.2f m above the slope, %.2f s in the air", deg, run ? ", runs" : "", high, air); } }
        Make m; m.quad({-9, -20, 0}, {9, -20, 0}, {9, 0, 0}, {-9, 0, 0}); m.quad({-9, 0, 0}, {9, 0, 0}, {9, 4, .4}, {-9, 4, .4}); for (int i = 0; i < 12; ++i) m.box({-1, 4 + .28 * i, 0}, {1, 4 + .28 * (i + 1), .4 + .175 * (i + 1)}); m.box({-1, 7.36, 0}, {1, 14, 2.5}); Hull h; h.add(m.v, m.f, Ground::Stone);
        const Walker p = go(h, {0, 2, .25}, 0, 6); CHECK(p.at.y > 7 && std::abs(p.at.z - 2.5) < .03, "from a start on the ramp up the stairs: y %.2f z %.2f", p.at.y, p.at.z);
    }
    { // a ledge: falls, notes the height; water: swims, comes out again
        Make m; m.quad({-30, -30, 0}, {30, -30, 0}, {30, 0, 0}, {-30, 0, 0}); m.quad({-30, 0, -4}, {30, 0, -4}, {30, 30, -4}, {-30, 30, -4}); m.quad({-30, 0, -4}, {30, 0, -4}, {30, 0, 0}, {-30, 0, 0}); Hull h; h.add(m.v, m.f, Ground::Rock); const Walker p = go(h, {0, -2, 0}, 0, 5); CHECK(std::abs(p.at.z + 4) < .02 && std::abs(p.fell - 4) < .16, "fell %.2f m", p.fell);
        Make b; b.quad({-30, -30, 0}, {30, -30, 0}, {30, 0, 0}, {-30, 0, 0}); b.quad({-30, 0, 0}, {30, 0, 0}, {30, 10, -4}, {-30, 10, -4}); b.quad({-30, 10, -4}, {30, 10, -4}, {30, 20, -4}, {-30, 20, -4}); b.quad({-30, 20, -4}, {30, 20, -4}, {30, 30, 0}, {-30, 30, 0}); b.quad({-30, 30, 0}, {30, 30, 0}, {30, 60, 0}, {-30, 60, 0}); Hull l; l.add(b.v, b.f, Ground::Gravel); double low = 0; bool swam = false; const Walker q = go(l, {0, -2, 0}, 0, 45, false, [&](Walker& s, double) { low = std::min(low, s.at.z); swam |= s.swims; }, [](const V3&) { return WaterLook{-.3, {}}; }); CHECK(swam && low > -2.0, "deepest %.2f", low); CHECK(q.at.y > 32 && q.ground && !q.swims, "other shore y %.2f", q.at.y);
        const Walker s = go(l, {0, 14, -1.7}, kPi / 2, 10, false, {}, [](const V3&) { return WaterLook{-.3, {0, 1.5, 0}}; }); CHECK(s.at.y > 22, "the current takes the swimmer along: y %.2f", s.at.y);
    }
    return done("walk");
}
