// The one train of the valley: which carriages it has, who drives it, and its timetable when nobody does.
// The engine always leads. At both ends the line disappears in a long tunnel: there, unseen, the engine goes to the other end and the train comes back.
// In the story the points at metre 254 lead into the hidden siding: then the same metres count along another line (Valley::side).
#pragma once
#include "gl_pull.h"
#include "gl_rides.h"
#include "gl_sway.h"
#include "gl_valley.h"
#include "gl_wire.h"

namespace gl {

struct Railway {
    const Valley* v = nullptr; Train t; bool uphill = false, side = false; std::vector<int> ride; std::vector<char> back;       // ride: number of vehicle i in ride_sheets(); back: its model looks against the way of growing metres. side: the points lead into the siding
    SpeedLimits limits[4]; TrainPilot pilot; int driver = -1; TrainHands wish; bool horn = false;                 // driver: number of the person at the lever; wish: what that person does
    struct Stop { bool uphill; double at, wait; bool turn; const char* place; };
    std::size_t plan = 0; double waited = 0, idle = 0; int turns = 0; bool tripped = false, held = false;        // tripped: the safety device brakes; held: the story decides when it goes on
    bool story = false, halt = false, lent = true; double goal = 1e30, cap = 1e9;                                 // story: no timetable, the computer only drives to goal and waits there; halt: brakes whatever the driver does; lent: players may take the driver's seat; cap: speed that is allowed now
    double stamp = 0, error = 0, seen_x = 0; bool fresh = true;                                                  // guests: when the last word of the host was true, and how far the picture is behind it

    static const std::vector<Stop>& stops() { static const std::vector<Stop> s{{false, 4540, 60, false, "station"}, {false, 4742, 40, true, "lower tunnel"}, {true, -4452, 60, false, "station"}, {true, 1402, 40, true, "upper tunnel"}}; return s; }
    double shaking = 1, highest = -1e30, felt = 0; bool firm = false, caught = false, crashed = false; int knocks = 0, catches = 0, crashes = 0;        // shaking: the setting of this computer, 0 to 1. The last pull (host): highest: the best place so far; firm: Beat holds the brake until the motors carry most of the weight; caught: he has pulled the emergency brake; crashed: she has hit the end of the siding. The numbers count
    /// the lost carriage hangs at the engine
    bool last_pull() const { static const int mail = ride_number("mail_1974"); return side && ride.size() == 2 && ride[1] == mail; }
    /// what the driver sees of it: he pulls the lever, and only then the brake lets go
    bool held_for_you() const { return last_pull() && !tripped && std::abs(t.speed) < .02 && t.hands.air > .98; }
    const Line& line() const { return side ? (uphill ? v->side_up : v->side) : uphill ? v->up : v->rail; }
    const SpeedLimits& allowed() const { return limits[(side ? 2 : 0) + (uphill ? 1 : 0)]; }
    double limit(double x) const { return std::min(allowed().at(x), cap); }
    /// metre of the railway (they grow downhill)
    double metre() const { return uphill ? -t.x : t.x; }

    void start(const Valley& valley) { v = &valley; compose({0, 1, 2, 3, 4}); const Line* all[] = {&v->rail, &v->up, &v->side, &v->side_up}; for (int k = 0; k < 4; ++k) if (!all[k]->empty()) limits[k].build(*all[k], t.length()); }
    void compose(const std::vector<int>& numbers) { ride = numbers; highest = -1e30; felt = 0; caught = firm = false; back.assign(ride.size(), 0); t.v.clear(); for (const int r : ride) { const RideSheet& s = ride_sheets()[static_cast<std::size_t>(r)]; Vehicle c = s.kind == RideKind::Engine ? engine614() : s.name == "mail_1974" ? mail_carriage() : coach(); c.model = s.model; if (s.name == "mail_1974") c.brakes_work = false; t.v.push_back(c); } }
    void place(double x, bool up, bool siding = false) { uphill = up; side = siding && !v->side.empty(); t.x = x; t.speed = 0; highest = -1e30; felt = 0; caught = firm = false; t.hands = TrainHands(); pilot = TrainPilot(); fresh = true; }
    int index(int r) const { for (std::size_t i = 0; i < ride.size(); ++i) if (ride[i] == r) return static_cast<int>(i); return -1; }
    /// where the rules have this vehicle: calm, and the same on every computer. Whatever bumps into the train bumps into this
    Pose calm(std::size_t i) const { Pose p = t.pose(line(), i); if (back[i]) { p.forward = -p.forward; p.left = -p.left; } return p; }
    /// where it is seen: with its swaying, which belongs to the setting of one computer
    Pose pose(std::size_t i) const { Pose p = t.pose(line(), i); if (shaking > 0 && std::abs(t.speed) > .02) { const Vehicle& c = t.v[i]; p = swayed(p, sway(t.middle(i), t.speed, c.bogies / 2, c.engine ? 1.15 : .90, c.engine ? .75 : 1), shaking); } if (back[i]) { p.forward = -p.forward; p.left = -p.left; } return p; }
    V3 speed(std::size_t i) const { return line().along(t.middle(i)) * t.speed; }
    bool hidden() const { const Line& l = line(); for (double a = t.x; a >= t.x - t.length(); a -= 4) if (!l.is(a, Line::Tunnel)) return false; return l.is(t.x - t.length(), Line::Tunnel); }
    bool at_end() const { return hidden() && (uphill ? metre() < -1250 : metre() > 4550); }
    /// the engine runs round the train. The coaches stay where they are, so nobody in them feels anything
    void turn() {
        if (t.v.empty()) return; const double coaches = t.length() - t.v[0].length, x = -(t.x - 2 * t.v[0].length - coaches); std::reverse(t.v.begin() + 1, t.v.end()); std::reverse(ride.begin() + 1, ride.end()); std::reverse(back.begin() + 1, back.end()); for (std::size_t i = 1; i < back.size(); ++i) back[i] = !back[i];
        uphill = !uphill; t.x = x; t.speed = 0; ++turns; fresh = true;
    }
    /// seconds until it leaves the platform, or -1
    double leaves() const { const Stop& s = stops()[plan]; return driver < 0 && !s.turn && !story && pilot.there ? std::max(s.wait - waited, 0.) : -1; }

    /// the siding: rails, wire, and what happens when the lost carriage rolls back. Before every small step
    void mountain(double wet) {
        t.wet = wet; t.slime = 0; t.battery = false; if (!side || t.v.empty()) return; const double m = -(uphill ? t.middle(0) : -t.middle(0)); if (line().is(t.middle(0), Line::Tunnel)) { t.wet = std::max(wet, soft(0, 25, m)); t.slime = pull::slime(m); t.battery = m + 2.2 > pull::kWire; }
        if (!last_pull()) { felt = t.speed; return; } const double before = felt; felt = t.speed; if (highest < -1e29 && std::abs(t.speed) < .05) { firm = true; t.pipe = 1; for (Vehicle& c : t.v) c.cylinder = c.brakes_work ? 1 : 0; } highest = std::max(highest, t.x);
        if (before < -.6 && t.speed > before + .5 && t.x - t.length() < line().begin() + 1.02) { crashed = true; return; }
        if (!caught && !firm && t.speed < -.05 && (highest - t.x > pull::kRollsBack || tripped)) { caught = true; ++catches; }
        if (caught) { tripped = true; if (std::abs(t.speed) < .02) { caught = tripped = false; firm = true; highest = t.x; } }
        if (firm && driver >= 0 && t.power > 47e3 && std::abs(t.speed) < .5) { firm = false; t.pipe = std::min(t.pipe, .45); }
    }
    void step(double dt, double wet) {
        const int n = std::max(1, static_cast<int>(std::ceil(dt / .02 - 1e-9))); const double h = dt / n;
        for (int i = 0; i < n; ++i) {
            mountain(wet);
            if (driver >= 0) { t.hands = wish; idle = 0; const double top = t.speed >= 0 ? limit(t.x) : 25 / 3.6; if (std::abs(t.speed) > top + 5.6) tripped = true; const double left = t.speed >= 0 ? line().end() - 9 - t.x : t.x - t.length() - line().begin() - 1.5; if (t.speed * t.speed > 2 * .6 * std::max(left, 0.) && std::abs(t.speed) > .3) tripped = true; if (left <= 0 && t.hands.reverser > 0 && t.speed >= 0) { t.hands.lever = std::min(t.hands.lever, 0.); t.hands.air = 1; }                    // nobody runs into the end of the line
                if (firm) t.hands.air = 1;
                if (halt) { t.hands.lever = 0; t.hands.air = 1; } if (tripped) { t.hands.emergency = true; t.hands.lever = std::min(t.hands.lever, 0.); if (std::abs(t.speed) < std::max(top - 1, .5)) tripped = false; } if (at_end() && t.v.size() > 1 && std::abs(t.speed) < .02) { waited += h; if (waited > 6) { turn(); waited = 0; } } else waited = 0; }
            else {
                tripped = false; const std::vector<Stop>& s = stops();
                if (t.speed < -.03 || idle < 0) { t.hands = TrainHands(); t.hands.air = 1; idle = std::abs(t.speed) < .01 ? 0 : -1; }                    // rolls the wrong way: stop first
                else if (story) { pilot.top = cap; if (goal < 1e29 && !halt && t.x < goal + 1.2) { pilot.stop_at = goal; pilot.hands(t, allowed(), line(), h); } else { t.hands = TrainHands(); t.hands.air = .8; pilot.there = false; } t.step(line(), h); continue; }
                else { pilot.top = cap; for (std::size_t k = 0; k < s.size() && (s[plan].uphill != uphill || t.x > s[plan].at + 1.2); ++k) { plan = (plan + 1) % s.size(); waited = 0; } if (s[plan].uphill != uphill || t.x > s[plan].at + 1.2) { t.hands = TrainHands(); t.hands.air = .8; pilot.there = false; if (std::abs(t.speed) < .02 && at_end()) { waited += h; if (waited > 8) { turn(); waited = 0; pilot = TrainPilot(); } } t.step(line(), h); continue; }     // a player has driven it to the very end
                    pilot.stop_at = held ? -1e30 : s[plan].at; if (held) { t.hands = TrainHands(); t.hands.air = .8; } else pilot.hands(t, allowed(), line(), h); }
                if (pilot.there && !held) { waited += h; if (waited > s[plan].wait) { if (s[plan].turn) turn(); plan = (plan + 1) % s.size(); waited = 0; pilot = TrainPilot(); } }
            }
            t.step(line(), h);
        }
    }

    void write(Pack& p) const { p.u8(uphill | (tripped << 1) | (horn << 2) | (t.slipping << 3) | (lent << 4) | (story << 5) | (side << 6)); p.u8(static_cast<std::uint32_t>(clamp(cap * 3.6 + .5, 0, 255))); p.u8(static_cast<std::uint32_t>(ride.size())); for (std::size_t i = 0; i < ride.size(); ++i) p.u8(static_cast<std::uint32_t>(ride[i]) | (back[i] ? 128u : 0u)); p.f64(t.x); p.f32(t.speed); p.f32(t.pull); p.part(t.hands.lever, 1); p.share(t.hands.air); p.part(t.hands.reverser, 1); p.share(t.pipe); p.part(t.power / 250e3, 1); p.u8(static_cast<std::uint32_t>(plan)); p.f32(waited); p.u8(pilot.there); p.u16(static_cast<std::uint32_t>(turns)); }
    /// guests: the word of the host about a moment on its clock; now: the clock here
    void read(Unpack& u, double when, double now) {
        const std::uint32_t f = u.u8(), most = u.u8(), n = u.u8(); if (n > 16) { u.ok = false; return; } std::vector<int> r; std::vector<char> b; for (std::uint32_t i = 0; i < n; ++i) { const std::uint32_t k = u.u8(); if ((k & 127) >= ride_sheets().size()) u.ok = false; r.push_back(static_cast<int>(k & 127)); b.push_back((k & 128) != 0); }
        const double x = u.f64(), s = u.f32(), a = u.f32(), l = u.part(1), air = u.share(), rev = u.part(1), pipe = u.share(), pw = u.part(1); const std::size_t pl = u.u8(); const double w = u.f32(); const bool th = u.u8() != 0; const int tu = static_cast<int>(u.u16()); if (!u.ok || (!fresh && when < stamp)) return;
        const bool jump = fresh || r != ride || b != back || ((f & 1) != 0) != uphill || ((f & 64) != 0) != side || tu != turns; if (jump && (r != ride || t.v.size() != r.size())) compose(r);
        back = b; uphill = f & 1; side = (f & 64) != 0 && !v->side.empty(); tripped = f & 2; horn = f & 4; t.slipping = f & 8; lent = f & 16; story = f & 32; cap = most >= 255 ? 1e9 : most / 3.6; t.speed = clamp(s, -60, 60); t.pull = clamp(a, -4, 4); t.hands.lever = l; t.hands.air = air; t.hands.reverser = static_cast<int>(std::lround(rev)); t.pipe = pipe; t.power = pw * 250e3; plan = pl % stops().size(); waited = w; pilot.there = th; turns = tu; stamp = when; base = clamp(x, line().begin(), line().end()); error = jump || std::abs(seen_x - ahead(now)) > 12 ? 0 : seen_x - ahead(now); fresh = false; follow(0, now);
    }
    void follow(double dt, double now) { error *= std::exp(-dt / .3); t.x = seen_x = ahead(now) + error; }
private:
    double base = 0;
    double ahead(double now) const { const double d = clamp(now - stamp, -.5, 1.5), v1 = t.speed + t.pull * d; return base + (t.speed * v1 < 0 ? 0 : t.speed * d + t.pull * d * d / 2); }
};

}  // namespace gl
