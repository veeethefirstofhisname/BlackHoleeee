// What the hands feel through the gamepad: two motors, a slow heavy one and a quick light one, each 0 to 1 (gl_show.h: Feel). Out of what happens around the own player, in every picture; nothing in here changes the game.
// Short blows come with their sounds: whoever plays a new sound that one should feel writes its name into blows().
#pragma once
#include "gl_play.h"

namespace gl {

struct Shudder {
    /// how hard a sound beats: at its place, metres until nothing is felt (0: everywhere), seconds until half of it is gone
    struct Blow_ { const char* sound; double low, high, reach, half; };
    static const std::vector<Blow_>& blows() {
        static const std::vector<Blow_> b{{"coupling", 1., .5, 30, .11}, {"boat_slam", .85, .35, 9, .10}, {"land_1", .55, .45, 5, .05}, {"land_2", .85, .55, 14, .08}, {"land_3", 1., .7, 14, .13}, {"splash", .5, .35, 6, .09}, {"thunder_1", .75, .12, 0, .35}, {"thunder_2", .22, .05, 0, .45}}; return b;
    }
    Feel now;

    void move(const Play& p, const std::vector<Bang>& heard, const V3& ear, double dt) {
        if (dt <= 0) return; const Stand& s = p.own().s; const bool seat = s.ride >= 0 && s.seat >= 0, drives = seat && Play::sheet(s.ride).seats[static_cast<std::size_t>(s.seat)].drives, rides = s.ride >= 0;
        for (std::size_t i = pulse.size(); i-- > 0;) { pulse[i].left *= std::exp2(-dt / pulse[i].half); if (pulse[i].left < .02) pulse.erase(pulse.begin() + static_cast<std::ptrdiff_t>(i)); }
        std::set<std::uint64_t> all; for (const std::vector<Bang>* q : {&p.bangs, &heard}) for (const Bang& b : *q) { all.insert(b.key); if (seen.count(b.key)) continue; for (const Blow_& k : blows()) if (b.sound == k.sound) { const double w = b.loud * (k.reach > 0 && !b.head ? clamp(1 - length(b.at - ear) / k.reach, 0, 1) : 1); if (w > .02) pulse.push_back({k.low, k.high, std::min(w, 1.), k.half}); } } seen.swap(all);
        double low = 0, high = 0; const int i = rides ? p.rail.index(s.ride) : -1; const Train& t = p.rail.t;
        if (i >= 0) {
            const double v = std::abs(t.speed); if (t.slipping && s.ride == 0) { low += .28; high += .50; } if (t.hands.emergency && v > .4) { low += .42; high += .22; }
            const Vehicle& c = t.v[static_cast<std::size_t>(i)]; const double m = t.middle(static_cast<std::size_t>(i)); for (int k = 0; k < 2; ++k) { const double at = std::floor((m + (k ? .5 : -.5) * c.bogies) / 15.); double& was = joint[static_cast<std::size_t>(k)]; if (was != at && std::abs(was - at) < 1.5 && v > .6) pulse.push_back({.16, .26, clamp(.35 + v / 14, 0, 1), .035}); was = at; }      // every bogie knocks over a joint, the rails are 15 m long
        } else if (rides && Play::sheet(s.ride).kind == RideKind::Car) {
            const Machine& m = p.mach(s.ride); const double k = clamp(p.speed(s.ride) / 13, 0, 1); Pose q; const bool mine = m.there && m.d.s && p.mine(s.ride); const Ground g = mine ? m.d.ground : p.pose(s.ride, q) ? p.v->surface(q.at, Ground::Asphalt) : Ground::Asphalt; const double rough = roughness(g); low += .16 * rough * k; high += .34 * rough * k; if (mine) { low += .30 * m.d.skid * k; high += .45 * m.d.skid * k; }
        }
        for (const Pulse& q : pulse) { low += q.low * q.left; high += q.high * q.left; } const double part = p.black > .6 || p.credits() >= 0 ? 0 : drives || !rides ? 1 : 1 / 3.; const double keep = std::exp(-dt / .04); now.low = std::max(clamp(low, 0, 1) * part, now.low * keep); now.high = std::max(clamp(high, 0, 1) * part, now.high * keep); if (part <= 0) now = Feel(); if (now.low < .01) now.low = 0; if (now.high < .01) now.high = 0;
    }

private:
    struct Pulse { double low, high, left, half; }; std::vector<Pulse> pulse; std::set<std::uint64_t> seen; std::array<double, 2> joint{{1e18, 1e18}};
};

}  // namespace gl
