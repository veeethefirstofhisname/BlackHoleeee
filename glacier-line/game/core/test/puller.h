// somebody who drives the lost carriage out of the mountain as Beat says: sand, a little lever, and back with it when the wheels slip
#pragma once
#include "actor.h"
/// the driver's lever to a place; the keys only say more or less
inline void lever_to(Actor& a, double want) { const double now = a.p().own().train.lever; a.h.ahead = want > now + .015 ? 1 : want < now - .015 ? -1 : 0; }
/// sets the hands for the next picture. He stops at a metre of the line
inline void pull_gently(Actor& a, bool sand, double stop_at) {
    const Railway& r = a.p().rail; const Train& t = r.t; const double v = t.speed, m = std::abs(t.middle(0)) + 2.2, left = r.metre() - stop_at, want = std::min(22 / 3.6, std::sqrt(2 * .25 * std::max(left - .4, 0.))); a.h.sand = sand && r.metre() > 0;
    if (r.metre() < 20 && v > want + .4) { lever_to(a, 0); a.h.hand_brake = v > want + .8 || left < 3; return; } if (left < .8) { lever_to(a, 0); a.h.hand_brake = true; return; }
    if (t.slipping) { lever_to(a, .15); return; } if (m > pull::kWire) lever_to(a, m < pull::kWire + 5 && v > .8 ? .36 : sand ? 1. : .92); else lever_to(a, clamp((want - v) * .3 + (r.metre() > 45 ? .24 : .04), 0, sand ? .50 : m > 240 ? .335 : .40));
}
