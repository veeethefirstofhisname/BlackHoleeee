// What the ear finds in the world besides the loops of the engine room: the feet of everybody else, somebody who falls into the water or shuts a car door, motors that start and stop, and the watch that ticks.
// Everything is found from what this computer draws anyway. Nothing of it goes over the net, nothing changes the game.
#pragma once
#include <functional>
#include "gl_company.h"
#include "gl_play.h"
#include "gl_tread.h"

namespace gl { namespace ears {

/// a sound that is heard once: name, place, loudness, pitch, near, far
using Hear = std::function<void(const std::string&, const V3&, double, double, double, double)>;

// ------------------------------------------------------------------------------------------------ the feet of the others
struct Feet {
    static constexpr double kFar = 25; static constexpr int kMost = 6;                                     // only within 25 m, and only the six nearest
    struct Was { double legs = 0, seen = 0; int ride = -1, foot = 0; Act act = Act::Stand; bool sat = false, falls = false; };
    struct One { int key = 0; V3 at; int ride = -1; Act act = Act::Stand; bool sits = false; double legs = 0, far = 0; const std::string* who = nullptr; };
    struct Late { double at = 0; std::string n; V3 w; double loud = 1, pitch = 1; };
    std::map<int, Was> was; std::vector<One> all; std::vector<Late> late; std::uint32_t dice = 7; double door_at = -9; int count = 0;      // count: steps so far, for tests
    std::uint32_t roll() { dice = dice * 1664525u + 1013904223u; return dice >> 8; }

    void move(const Play& p, const Company& c, const V3& e, double indoors, const Hear& hear) {
        all.clear(); const bool still = p.black > .9;
        for (int i = 0; i < kPlayers; ++i) { const Person& q = p.people[static_cast<std::size_t>(i)]; if (!q.here || i == p.me) continue; One o; o.key = i; o.at = p.world(q.s); o.ride = q.s.ride; o.act = q.s.act; o.sits = q.s.seat >= 0; o.legs = q.legs; all.push_back(o); }
        for (std::size_t i = 0; i < c.people.size(); ++i) { const Extra& x = c.people[i]; if (!x.here || !x.job) continue; One o; o.key = 100 + static_cast<int>(i); o.at = Company::feet_of(p, x); o.ride = x.s.ride; o.act = x.s.act; o.sits = x.sits; o.legs = x.legs; o.who = &x.who; all.push_back(o); }
        for (One& o : all) o.far = length(o.at - e); std::sort(all.begin(), all.end(), [](const One& a, const One& b) { return a.far < b.far; }); int heard = 0; const double now = p.clock;
        for (const One& o : all) {
            const bool fresh = !was.count(o.key); Was& w = was[o.key]; const bool gap = fresh || now - w.seen > .5 || now < w.seen || still; const bool goes = !o.sits && (o.act == Act::Walk || o.act == Act::Run || o.act == Act::Crouch); const double step = tread::stride(o.act); const std::uint32_t own = static_cast<std::uint32_t>(o.key) * 2654435761u >> 24;                            // everybody has a pitch and a weight of his own
            if (!gap && o.far < 60) {
                const bool wet = o.act == Act::Swim && w.act != Act::Swim; if (wet) hear("splash", o.at + V3(0, 0, 1.4), w.act == Act::Fall ? .9 : .30, 1 + .1 * (own / 255. - .5), 3, 120);
                if (o.sits != w.sat) { const int r = o.sits ? o.ride : w.ride; Pose q; if (r >= 0 && Play::sheet(r).kind == RideKind::Car && p.pose(r, q)) { const double at = std::max(now + .15, door_at + .42); door_at = at; late.push_back({at, "car_door", o.sits ? o.at + V3(0, 0, .6) : q.at + q.up * .8, .62, .94 + .12 * (own / 255.)}); } }          // one door after the other
            }
            if (gap || !goes || std::abs(o.legs - w.legs) > 3 * step || o.legs < w.legs - .01 || (!w.falls && w.act == Act::Stand && o.act != Act::Stand)) w.legs = o.legs - (goes ? 0 : .4 * step);          // the first step comes a little earlier than a whole one
            else if (o.legs - w.legs >= step) {
                w.legs += step; ++w.foot; if (o.far < kFar && heard < kMost) {
                    const std::uint32_t d = roll(); const bool in = o.ride >= 0; double depth = 0; Ground g = Ground::Wood; if (!in) { g = p.v->surface(o.at, Ground::Stone); depth = p.water(o.at).surface - o.at.z; if (depth > 60) depth = 0; }
                    const double loud = (o.act == Act::Run ? .60 : o.act == Act::Crouch ? .13 : .34) * (.85 + .3 * (own / 255.)) * (w.foot % 2 ? 1 : .92) * (in && o.ride == p.own().s.ride ? 1 : 1 - .72 * indoors); ++count; hear(tread::step(g, depth, d), o.at + V3(0, 0, .1), loud, .90 + .14 * (own / 255.) + .05 * ((d >> 8 & 255) / 255. - .5), 1.5, kFar);
                }
            }
            if (goes && o.far < kFar) ++heard;
            w.seen = now; w.ride = o.ride; w.act = o.act; w.sat = o.sits;
        }
        for (std::size_t i = late.size(); i-- > 0;) if (late[i].at <= now || late[i].at > now + 20) { const Late q = late[i]; late.erase(late.begin() + static_cast<std::ptrdiff_t>(i)); if (!still && q.at > now - 1) hear(q.n, q.w, q.loud, q.pitch, 3, 90); }
        for (auto i = was.begin(); i != was.end();) if (now - i->second.seen > 5 || now < i->second.seen) i = was.erase(i); else ++i;
    }
};

// ------------------------------------------------------------------------------------------------ motors of the cars
struct Motors {
    static constexpr double kStarter = 1.0, kIn = 1.1, kShift = .30;                                       // the starter alone; seconds until the running motor has taken over; how long the gas is away while the gear changes
    struct One { bool known = false, runs = false, pulled = false; double since = 99, dip = 99; int gear = 1; }; std::map<int, One> all;
    static int gear_of(double v) { static const double top[] = {4.6, 8.8, 13.2, 18.5}; int g = 1; for (const double t : top) if (v >= t) ++g; return g; }
    static bool on(const Play& p, int r) { const Machine& m = p.mach(r); return p.traffic.index(r) >= 0 || (m.there && m.driver >= 0 && !m.dead); }
    void move(const Play& p, const V3& e, double dt, const Hear& hear) {
        for (int r = 5; r < static_cast<int>(Play::rides()); ++r) {
            const RideSheet& c = Play::sheet(r); if (c.kind != RideKind::Car) continue; One& o = all[r]; Pose q; if (!p.pose(r, q)) { o = One(); continue; } const bool runs = on(p, r), near_ = length(q.at - e) < 420 && p.black < .9; const V3 at = q.at + q.up * .6 + q.forward * c.half.y * .6; const double pitch = c.name == "post_bus" ? .66 : c.model == "jeep_body" ? .80 : 1;
            o.since += dt; o.dip += dt; if (runs != o.runs || !o.known) { const bool heard = o.known && near_; o.runs = runs; o.since = heard ? 0 : 99; if (heard) hear(runs ? "car_start" : "engine_stop", at, runs ? .8 : .7, pitch, 3, 120); } o.known = true;
            const Machine& m = p.mach(r); const bool own = p.own().s.ride == r && p.own().s.act == Act::Drive && m.driver == p.me; const double v = std::abs(p.speed(r)); int g = own && m.d.car ? m.d.car->gear : gear_of(v);
            if (!own && g < o.gear && v > (o.gear == 2 ? 4.6 : o.gear == 3 ? 8.8 : o.gear == 4 ? 13.2 : 18.5) - .6) g = o.gear;                                   // a car that rolls right at the limit does not change to and fro
            if (g != o.gear) { if (g > 0 && o.gear > 0 && v > .8 && runs) { const bool soon = o.dip < .7; o.dip = 0; if (own && !soon) hear("gear_shift", at, .5, 1, 1.5, 12); } else if (own) hear("gear_shift", at, .6, .94, 1.5, 12); o.gear = g; }
            const bool pull = own && p.now.hand_brake; if (pull != o.pulled) { if (own) hear("hand_brake", q.at + q.up * .7, pull ? .7 : .28, pull ? 1 : 1.25, 1.5, 12); o.pulled = pull; }
        }
    }
    /// how loud the running motor is: nothing while the starter turns, less while the gear changes
    double level(int r) const { const auto i = all.find(r); if (i == all.end()) return 1; const One& o = i->second; const double in = soft(kStarter, kStarter + kIn, o.since), d = o.dip < kShift ? std::sin(kPi * o.dip / kShift) : 0; return in * (1 - .55 * d); }
};

// ------------------------------------------------------------------------------------------------ the watch of Jakob Steiner
/// It ticks at the chest of whoever carries it, just loud enough to be heard when it is quiet and he stands still. Near a paper band that nobody has found yet it grows: the quietest help for whoever searches, without a sign on the screen
struct Tick {
    static constexpr double kBase = .15, kFrom = 12, kFull = 1.5;                                          // volume far from everything; metres from where it grows and where it is full
    double now = 0, near_ = 0, again = 0, swells = 0; std::vector<const Spot*> places; unsigned version = ~0u;

    /// the places of the open extras that bring a paper band
    static std::vector<const Spot*> traces(const Play& p) {
        std::vector<const Spot*> o; const Story& s = p.plot.told(); for (const Step* q : s.open(p.plot.now())) {
            if (!q->extra) continue; bool band = false; for (const std::string& a : q->act) if (a.compare(0, 4, "say ") == 0) { const auto t = s.talks.find(trim(a.substr(4))); if (t != s.talks.end()) for (const auto& k : t->second.parts) for (const auto& b : k.second.before) for (const std::string& w : b) band = band || trim(w) == "add traces 1"; }
            if (band) for (const std::string& a : q->on) { const auto w = gl::words(a); if (w.size() == 2 && (w[0] == "use" || w[0] == "look")) if (const Spot* const at = p.v->places.find(w[1])) o.push_back(at); }
        }
        return o;
    }
    static bool where(const Play& p, const Spot& s, V3& w) { if (s.planned) return false; if (s.in.empty()) { w = s.at; return true; } const int r = ride_number(s.in); Pose q; if (r < 0 || !p.pose(r, q)) return false; w = from_ride(q, s.at); return true; }
    /// from 0 to 1 on the way to a place
    static double grows(double d) { return clamp((kFrom - d) / (kFrom - kFull), 0, 1); }
    static double volume(double k) { return kBase * std::pow(1 / kBase, clamp(k, 0, 1)); }                 // even steps for the ear
    /// who carries it: the number of a player, -1 nobody
    static int holder(const Play& p) { const auto& s = p.plot.now(); const auto i = s.items.find("watch"); if (i == s.items.end() || s.done.count("c7_watch") || p.plot.over()) return -1; const int n = i->second.size() == 1 && i->second[0] >= '0' && i->second[0] < '0' + kPlayers ? i->second[0] - '0' : 0; return p.people[static_cast<std::size_t>(n)].here ? n : p.people[0].here ? 0 : -1; }
    void move(const Play& p, double dt) {
        const int n = holder(p); if ((again -= dt) < 0 || version != p.plot.version()) { again = .5; if (version != p.plot.version()) { version = p.plot.version(); places = traces(p); } }
        if (n < 0) { now = near_ = swells = 0; return; } const Stand& h = p.people[static_cast<std::size_t>(n)].s; const V3 me = p.world(h, V3(0, 0, 1.2)); near_ = 0; for (const Spot* const s : places) { V3 w; if (where(p, *s, w)) near_ = std::max(near_, grows(length(w - me))); }
        const bool c6 = p.plot.chapter() == "c6"; const auto& done = p.plot.now().done; if (c6 && !done.count("c6_follow") && !p.plot.telling("c6_there")) { Pose q; const int r = ride_number("mail_1974"); if (r >= 0 && p.pose(r, q)) near_ = std::max(near_, .8 * clamp(1 - (length(q.at - me) - 6) / 60, 0, 1)); }          // home is near
        const bool gallery = c6 && p.plot.telling("c6_gallery"); swells = gallery ? std::min(.92, swells + dt / 14) : towards(swells, 0, dt / 10);                                         // chapter 6: it swells before Mira asks "That ticking?"
        const double want = std::max(near_, swells); now = towards(now, want, dt / 1.6);
    }
    void fill(const Play& p, const V3& eye, std::uint64_t key, double talk, std::vector<Heard>& out) const {
        const int n = holder(p); Heard h; h.key = key; h.sound = "watch_tick"; h.near = .45; h.far = 3; if (p.black > .95) return;
        if (n < 0) { const Spot* const s = p.plot.chapter() == "c1" && !p.plot.now().done.count("c1_watch") ? p.v->places.find("watch_table") : nullptr; V3 w; if (!s || !where(p, *s, w) || length(w - eye) > 4) return; h.at = w; h.volume = .5; h.far = 4; out.push_back(h); return; }          // it lies on the table and waits
        const Stand& s = p.people[static_cast<std::size_t>(n)].s; const bool mine = n == p.me; const double quiet = 1 - .45 * talk * (1 - soft(.2, .6, swells)); h.volume = volume(now) * quiet * (1 - p.black); if (mine) { h.at = eye - V3(0, 0, .38); h.near = .6; } else { h.at = p.world(s, V3(0, 0, s.seat >= 0 ? .55 : 1.25)); h.volume = std::max(h.volume, .4 * quiet * (1 - p.black)); if (length(h.at - eye) > 3) return; } out.push_back(h);
    }
};

}}  // namespace gl::ears
