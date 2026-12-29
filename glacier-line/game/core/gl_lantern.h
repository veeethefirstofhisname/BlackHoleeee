// The other boat on the lake in the fourth chapter ("other_light" in story.txt): a lamp that follows the motor boat. When the telephone in the boathouse rings it comes close and stands there, with nobody in it.
// When they put the telephone down the lamp is out, and the boat goes on to the river without it, with a man in it.
#pragma once
#include "gl_play.h"

namespace gl {

struct Lantern {
    static constexpr double kBehind = 260, kClose = 60, kPace = 11, kGoes = 6, kGone = 420;              // metres behind the boat, metres from the slip, metres per second at most, metres per second without a lamp, metres after which nobody sees it any more
    V3 at; double yaw = 0, far_off = kBehind, now = -1; bool there = false, lit = false, manned = true;
    void step(const Play& p) {
        const bool called = p.plot.telling("c4_phone"), rings = called || p.on.count("phone") > 0, over = !rings && p.plot.now().done.count("c4_phone") > 0; const double dt = now < 0 ? -1 : clamp(p.clock - now, 0., .5); now = p.clock;
        const Spot* const home = p.v->places.find("jetty_chain"); const Spot* const river = p.v->places.find("river_mouth"); Pose b; const int r = ride_number("motor_boat"); if (!p.on.count("other_light") || !home || !river || r < 0 || !p.pose(r, b)) { there = lit = false; now = -1; return; }
        V3 go; if (over) { if (dt < 0 || !there) { there = lit = false; return; } lit = false; manned = true; go = V3(river->at.x - at.x, river->at.y - at.y, 0); far_off += kGoes * dt; if (far_off > kGone) { there = false; return; } go = go * (kGoes / std::max(length(go), 1.)); at += go * dt; }
        else {
            const V3 d(home->at.x - b.at.x, home->at.y - b.at.y, 0); const double n = length(d); there = lit = true; manned = !rings; if (dt < 0) far_off = rings ? kClose : kBehind; else far_off = towards(far_off, rings ? kClose : kBehind, kPace * dt);
            const V3 want = b.at + d * (std::min(far_off, n) / std::max(n, 1.)); go = V3(want.x - at.x, want.y - at.y, 0); const double w = length(go); if (dt < 0 || w > 700) { at = want; yaw = yaw_of(d * -1); go = V3(); } else { go = go * (std::min(w, kPace * 1.2) / std::max(w, 1e-6)); at += go * dt; if (w < 4) go = V3(); }
        }
        if (length(go) > 1 && dt > 0) yaw += clamp(std::remainder(yaw_of(go) - yaw, 2 * kPi), -.5 * dt, .5 * dt); at.z = p.lake.height(at.x, at.y, p.clock);
    }
    V3 point(double ahead, double up) const { return at + yaw_forward(yaw) * ahead + V3(0, 0, up); }
};

}  // namespace gl
