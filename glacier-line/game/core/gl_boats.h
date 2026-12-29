// What lies, hangs and moves in the boats of the lake: the motor that turns with the rudder and its screw, the oars that row, the water between the ribs, the can to bail with, everything loose.
// Only pictures: nothing in here changes the game. Places are in the frame of the rules (keel, middle; x right, y to the bow, z up); the models of st_boat.py have the same frame.
#pragma once
#include <map>
#include "gl_boat_water.h"
#include "gl_parts.h"
#include "gl_play.h"
#include "gl_show.h"

namespace gl { namespace tackle {

constexpr std::uint64_t kKeys = 66000, kMoored = 67200, kOther = 69000, kBail = 69100;       // 32 keys for a boat; the boat that follows them; the cans in the hands
constexpr double kPin = -2.46, kScrewY = -.194, kScrewZ = -.180;                            // the pin of the steering, and the screw seen from it
inline V3 tiller_grip() { return {.100, .840, .785}; }                                                   // middle of the hand on the tiller, seen from the pin
constexpr double kInside = .565, kLockX = .701, kLockY = -.88, kLockZ = .660;                             // oar: from the rowlock to the middle of the hand; where the rowlocks of the rowing boat are

/// what one boat shows now
struct State {
    double helm = 0, beat = 0, rows = 0, turned = 0, runs = 0, tilt = 0, tilt_v = 0, nod = 0, water = 0, seen = -1;       // helm +1: full to the left; beat 0 to 1: one stroke; rows: how far the oars are at work; tilt: lean of the water inside against the boat
    /// clock: the clock of the host, so that everybody sees the same stroke. lean: roll of the boat, right side down +
    void step(double clock, double steer, double gas, bool on, double lean, double share) {
        double dt = clock - seen; const bool fresh = seen < 0 || dt < -1e-9 || dt > 1.5; if (fresh) dt = 0; seen = clock; dt = std::min(dt, .1); const double k = [&](double r) { return fresh ? 1. : 1 - std::exp(-r * dt); }(5);
        helm += (clamp(steer, -1, 1) - helm) * k; runs += ((on ? 1 : 0) - runs) * k; const double g = on ? std::abs(gas) : 0, rate = g < .03 ? 0 : g < .4 ? .42 : g < .8 ? .52 : .62; rows += ((rate > 0 ? 1 : 0) - rows) * (fresh ? 1. : 1 - std::exp(-2.6 * dt));
        if (rate > 0) { double off = clock * rate - beat; off -= std::floor(off + .5); beat += fresh ? off : dt * rate + clamp(off, -.12, .12) * std::min(1., dt * 1.5); beat -= std::floor(beat); }
        turned = std::fmod(turned + dt * (on ? 1.6 + 5.6 * g : 0) * (gas < 0 ? -1 : 1), 1.); water += (share - water) * (fresh ? 1. : 1 - std::exp(-1.6 * dt));
        // the water swings after the boat, a little too far each time
        if (fresh) { tilt = 0; tilt_v = 0; nod = lean; } tilt_v += (-(tilt + lean * .72) * 21 - 2.4 * tilt_v) * dt - (lean - nod) * .5; tilt += tilt_v * dt; tilt = clamp(tilt, -.20, .20); nod = lean;
    }
};

/// how far the motor is drawn turned, degrees to the right of the boat. The tiller goes away from the man who sits left of it farther than towards him
inline double angle(double helm) { return (helm > 0 ? 18.5 : 12.) * clamp(helm, -1, 1); }
inline Pose motor(const State& s, double clock) { const double t = s.runs * .0007; return parts::put(t * std::sin(clock * 83), kPin + t * std::sin(clock * 71 + 1), .6 * t * std::sin(clock * 97), angle(s.helm) + .10 * s.runs * std::sin(clock * 77), .08 * s.runs * std::sin(clock * 89), 0); }

/// one oar. side +1 right, -1 left. The rower looks to the bow, so he pushes: the blade is in the water while his hands go ahead, and comes back flat above it
struct Stroke { double sweep, dip, feather; };
inline Stroke stroke(double beat, double rows) {
    constexpr double kWork = .46; const double b = beat - std::floor(beat), u = b < kWork ? b / kWork : (b - kWork) / (1 - kWork), go = b < kWork ? -std::cos(kPi * u) : std::cos(kPi * u);
    const double wet = b < kWork ? soft(-.14, .10, u) * (1 - soft(.88, 1.10, u)) : (1 - soft(-.12, .10, u)) * 0 + soft(.90, 1.14, u), flat = b < kWork ? 1 - soft(-.2, .06, u) : soft(.0, .26, u) * (1 - soft(.70, .96, u)); Stroke s; s.sweep = lerp(.18, 27 * go, rows); s.dip = lerp(9.4, lerp(8.2, 20.2, clamp(wet, 0, 1)), rows); s.feather = lerp(84, 84 * flat, rows); return s;
}
inline Pose oar(double side, const Stroke& s) {
    const double a = s.sweep * kPi / 180, d = (s.dip - 0) * kPi / 180, f = s.feather * kPi / 180; Pose o; o.at = V3(side * kLockX, kLockY, kLockZ); const V3 x = unit(V3(side * std::cos(a) * std::cos(d), -std::sin(a) * std::cos(d), -std::sin(d) + .0)); V3 up = unit(V3(0, 0, 1) - x * x.z), ahead = cross(up, x);
    const V3 u2 = up * std::cos(f) + ahead * (std::sin(f) * side), y2 = cross(u2, x); o.left = -x; o.up = u2; o.forward = y2; return o;
}
/// the hand on an oar, and which way the wood runs
inline Grip hand_on(const Pose& o) { Grip g; g.on = true; g.at = from_ride(o, V3(-kInside, 0, 0)); g.along = o.left; g.tight = .78; return g; }
/// how far the rower's back is in the movement "row", which was made for somebody who pulls: his hands are ahead at 0, at his chest at .45
inline double back_of(double beat) { const double b = beat - std::floor(beat), t = b < .46 ? .45 * (1 - b / .46) : 1 - .55 * (b - .46) / .54; return t - std::floor(t); }

/// the can: from the floor over the edge of the boat, once in 1.7 seconds. at: seen from the one who bails (x right, y ahead, z from his feet); out: +1 he pours to the right
inline Pose scoop(double t, double out) {
    const double b = t / 1.7 - std::floor(t / 1.7), up = soft(.16, .44, b) * (1 - soft(.70, .98, b)), over = soft(.30, .52, b) * (1 - soft(.68, .92, b)), pour = soft(.46, .60, b) * (1 - soft(.70, .84, b)), dig = std::sin(kPi * clamp(b / .22, 0, 1));
    const V3 at(out * lerp(.07, .53, over), lerp(.40, .20, over) + .06 * dig, lerp(.35, .72, up)); return parts::put(at.x, at.y, at.z, out * 82 * over, lerp(-16 - 14 * dig, lerp(12, -58, pour), up), 0);
}

/// how full a boat is, 0 to 1 of what sinks it: the one who steers reckons it, the others are told
inline double share(const Play& p, int r) { const Machine& m = p.mach(r); return clamp(m.d.boat && p.mine(r) ? m.d.boat->water / std::max(1., m.d.boat->c.length * m.d.boat->c.beam * m.d.boat->c.side * 420) : m.water, 0, 1); }

/// height of the water above the keel for this share, metres
inline double level(bool rowing, double part) { const auto& t = rowing ? kFillA : kFillB; const double u = clamp(part, 0, 1) * static_cast<double>(t.size() - 1); const std::size_t i = std::min(t.size() - 2, static_cast<std::size_t>(u)); return lerp(t[i], t[i + 1], u - static_cast<double>(i)); }
/// the sheet of water between the ribs: the one that was cut for this height and this lean, turned by what is left
inline void bilge(std::vector<Gear>& o, bool rowing, const State& s) {
    const double z = level(rowing, s.water); if (z < .040) return; const auto pick = [](const auto& t, double q) { std::size_t b = 0; for (std::size_t i = 1; i < t.size(); ++i) if (std::abs(t[i] - q) < std::abs(t[b] - q)) b = i; return b; };
    const double deg = s.tilt * 180 / kPi; const std::size_t k = pick(kSheetZ, z), l = pick(kSheetLean, deg); static const std::vector<std::string> names = [] { std::vector<std::string> q; for (const char* c : {"b", "a"}) for (std::size_t i = 0; i < kSheetZ.size(); ++i) for (std::size_t j = 0; j < kSheetLean.size(); ++j) q.push_back(std::string("story/boat_bilge_") + c + std::to_string(i + 1) + "_" + std::to_string(j + 1)); return q; }();
    o.push_back({names[((rowing ? kSheetZ.size() : 0) + k) * kSheetLean.size() + l].c_str(), parts::put(0, 0, z, 0, 0, clamp(deg, -11, 11))});
}

/// everything in a boat. rowing: the small one without a motor. cord: also the handle on the motor (the boat of the story has its own); busy: somebody has the can in his hand; far away only what one can see from there
inline void fill(std::vector<Gear>& o, bool rowing, const State& s, double clock, double away, bool cord, bool busy, bool manned) {
    const auto add = [&](const char* m, const Pose& at) { o.push_back({m, at}); }; const Pose here = parts::put(0, 0, 0);
    if (rowing) {
        if (manned) for (const double side : {1., -1.}) add("story/boat_oar", oar(side, stroke(s.beat, s.rows)));
        else { add("story/boat_oar", parts::put(.551, -.13, .4795, 92.2, 86, 0)); add("story/boat_oar", parts::put(-.551, -.17, .4795, 87.8, 94, 0)); }
        if (away > 45) return; if (!busy) add("story/boat_bailer", parts::put(.24, -1.70, .323, 14)); bilge(o, true, s); return;
    }
    const Pose m = motor(s, clock); add("story/boat_clamp", parts::put(0, kPin, 0)); add("story/boat_motor", m); add("story/boat_screw", parts::in(m, parts::put(0, kScrewY, kScrewZ, 0, 0, s.turned * 360))); if (away > 120) return;
    if (cord) add("story/boat_motor_cord", parts::in(m, parts::put(0, .148, .800))); add("story/boat_oar", parts::put(.586, -.37, .4795, 91.7, 86, 0)); add("story/boat_oar", parts::put(-.586, -.33, .4795, 88.3, 94, 0)); if (away > 45) return;
    for (const char* n : {"story/boat_fuel", "story/boat_coil", "story/boat_anchor", "story/boat_vests", "story/boat_box", "story/boat_rags", "story/boat_lantern"}) add(n, here); if (!busy) add("story/boat_bailer", parts::put(.045, -1.80, .323, 8)); bilge(o, false, s);
}

/// all boats, from picture to picture
struct Fleet {
    std::map<std::uint64_t, State> all; State& of(std::uint64_t key) { return all[key]; }
    static double lean(const Pose& c) { return std::asin(clamp(c.left.z, -1, 1)); }                                          // left side up: it leans to the right
};
/// somebody in this boat bails now: he himself at the tiller, or whoever sits beside him
inline bool bails(const Play& p, int i) { const Person& q = p.people[static_cast<std::size_t>(i)]; if (!q.here || q.s.ride < 0 || q.s.seat < 0 || Play::sheet(q.s.ride).kind != RideKind::Boat || !p.mach(q.s.ride).there) return false; return q.s.seat == 0 ? i == p.me && p.now.hand_brake && Play::sheet(q.s.ride).model != "boat_a" : mates::of(p, q, q.s.ride).bail; }
inline bool bailed(const Play& p, int r) { for (int i = 0; i < kPlayers; ++i) if (p.people[static_cast<std::size_t>(i)].s.ride == r && bails(p, i)) return true; return false; }
}  // namespace tackle
}  // namespace gl
