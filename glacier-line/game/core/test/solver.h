// a player who only follows the goal on the screen: whatever has happened before, he looks at the next open step and does it. Far ways are skipped, but a vehicle that the story needs has to be where a person can get in
#pragma once
#include "actor.h"
#include <random>
struct Solver : Actor {
    Session* world = nullptr;                                                              // the host, when this player is a guest
    Railway& rails() { return world ? world->play.rail : p().rail; }
    std::string why, pick; std::mt19937 dice{7}; bool watched = true; double dark = 0, empty = 0; std::map<std::string, double> odd;      // why: what he cannot do; pick: part of the answer that he prefers; odd: what was wrong on the screen, and for how long
    explicit Solver(Session& q) : Actor(q) { quiet = !std::getenv("LOUD"); other = [this](double d) { eyes(d); if (after) after(d); }; }
    std::function<void(double)> after;
    bool calm = false; std::map<std::string, double> took;                                 // calm: sits still while the screen says "Ready to leave"; if not, he gets out and in again all the time, like somebody who cannot wait. took: seconds for every step
    void eyes(double d) {
        if (!watched) return; const Play& q = s.play; const auto worst = [&](const std::string& k, double v) { odd[k] = std::max(odd[k], v); };
        dark = q.black > .9 ? dark + d : 0; if (dark > 6) worst("black " + q.plot.chapter(), dark);
        const auto& w = show.words; const bool nothing = q.host && q.credits() < 0 && w.goal.empty() && w.extras.empty() && w.said.empty() && w.page.empty() && w.answers.empty() && w.title.empty(); empty = nothing ? empty + d : 0; if (empty > 25) worst("no goal in " + q.plot.chapter(), empty);
        const V3 f = q.world(q.people[static_cast<std::size_t>(q.me)].s); if (!fine(f)) worst("lost in space", 1); else if (f.z < q.lake.level - 60) worst("below the world", -f.z);
    }
    const Step* open() { for (const Step* q : p().plot.told().open(p().plot.now())) if (!q->extra) return q; return nullptr; }
    std::string id() { const Step* q = open(); return q ? q->id : ""; }
    void chat(double most = 200) {
        const double e = t + most; while (p().plot.talks(p().me) && t < e) { look_at(); const auto& a = show.words.answers; h.next = a.empty(); if (!a.empty()) { std::size_t k = dice() % a.size(); for (std::size_t i = 0; i < a.size(); ++i) if (!pick.empty() && a[i].find(pick) != std::string::npos) k = i; h.answer = static_cast<int>(k) + 1; } tick(); h.next = false; wait(.4); }
        if (p().plot.talks(p().me)) why = "a conversation does not end";
    }
    bool stand(const V3& at, double yaw = 0) { Stand k; k.at = at; k.yaw = yaw; p().go(k); wait(1.5); return true; }
    /// a place where one can stand near a point
    bool near_to(const V3& w, double most, V3& o) { for (double d = 0; d < most; d += .4) for (int i = 0; i < 12; ++i) { const double a = i * kPi / 6; V3 g; if (p().ground({w.x + d * std::sin(a), w.y + d * std::cos(a), w.z + .3}, 1.6, g) && p().roomy(g) && p().v->world.free(g + V3(0, 0, 1.5), w + V3(0, 0, 1.5))) { o = g; return true; } } return false; }
    /// into the vehicle: only if it stands where a person can walk to it
    bool enter(const std::string& n) {
        const int r = ride_number(n); if (me().ride == r) { wait(1.8); look_at(); if (me().ride == r && me().seat >= 0 && (id().empty() || (calm && show.words.goal.compare(0, 14, "Ready to leave") == 0))) return true; h.back = true; tick(); wait(.6); }
        Pose c; if (!p().pose(r, c)) { why = n + " does not exist"; return false; } V3 at; bool ok = false; for (double d = 0; d < 34 && !ok; d += 1.5) for (int i = 0; i < 16 && !ok; ++i) { const double a = i * kPi / 8; V3 g; ok = p().ground(c.at + V3(d * std::sin(a), d * std::cos(a), .6), 3, g) && g.z > p().v->water.at(g, p().lake, p().clock).surface - .6 && p().roomy(g); if (ok) at = g; }
        if (!ok) { char b[160]; std::snprintf(b, sizeof b, "%s lies at (%.0f,%.0f,%.1f), no land within 34 m", n.c_str(), c.at.x, c.at.y, c.at.z); why = b; return false; }
        if (p().beside(r, 0, at)) {} stand(at); for (int i = 0; i < 240 && !(p().use_.what == Do::Sit && p().use_.ride == r); ++i) { turn_to({c.at.x, c.at.y, p().eye().z}); p().pose(r, c); h.ahead = i % 80 < 40 ? .5 : 0; tick(); } h = keep(); if (p().use_.what != Do::Sit || p().use_.ride != r) { char b[200]; std::snprintf(b, sizeof b, "cannot get into %s at (%.0f,%.0f,%.1f), key says '%s'", n.c_str(), c.at.x, c.at.y, c.at.z, p().use_.hint.c_str()); why = b; return false; }
        h.use = true; tick(); wait(1.9); if (me().ride != r) { why = "not in " + n; return false; } return true;
    }
    bool drive_to(double metre, double kmh, double most, const std::string& step) {
        Railway& r = p().rail; if (me().ride != 0 || me().seat != 0) { Stand k; k.ride = 0; k.seat = 0; if (world) { Person& w = world->play.people[static_cast<std::size_t>(p().me)]; w.s.ride = 0; w.s.at = Play::sheet(0).seats[0].at; w.trail.clear(); world->play.grant(p().me, 0, 0); } p().go(k); wait(1.8); } if (me().ride != 0 || me().seat != 0) { why = "cannot sit down in the driver's seat (lent " + std::to_string(r.lent) + ", ride " + std::to_string(me().ride) + ", seat " + std::to_string(me().seat) + ")"; return false; }
        for (int i = 0; i < 400 && std::abs(r.t.speed) > .25; ++i) { h.hand_brake = true; tick(); } h.hand_brake = false; double x = r.uphill ? -metre : metre; if (std::abs(x - r.t.x) > 500) { const double way = x > r.t.x ? 1 : -1; if (std::abs(r.t.speed) < 1) { rails().t.x = x - way * (r.side ? 60 : 200); r.fresh = rails().fresh = true; if (world) wait(1.5); } }
        x = r.uphill ? -metre : metre; if ((x - r.t.x) * p().own().train.reverser < 0) { h.change = true; tick(); wait(.2); } if (!quiet) say("to metre %.0f from %.1f, uphill %d side %d, reverser %d, cap %.1f, lent %d, driver %d", metre, r.metre(), r.uphill, r.side, p().own().train.reverser, r.cap, r.lent, r.driver); train_to(metre, kmh, most, [&] { if (!quiet && static_cast<long>(t * 25) % 100 == 0) { const Railway& z = rails(); say("   own lever %.2f air %.2f rev %d | host: driver %d lever %.2f air %.2f rev %d pipe %.2f speed %.3f tripped %d halt %d metre %.2f", p().own().train.lever, p().own().train.air, p().own().train.reverser, z.driver, z.t.hands.lever, z.t.hands.air, z.t.hands.reverser, z.t.pipe, z.t.speed, z.tripped, z.halt, z.metre()); } return done(step.c_str()) || p().plot.now().done.empty(); }); return true;
    }
    /// does the next step of the story. false: he has found no way
    bool act() {
        why.clear(); if (p().plot.talks(p().me)) { chat(); return why.empty(); } look_at(); const Step* q = open(); if (!q || p().goes || show.words.goal.empty()) { wait(.5); return true; } const std::string me_ = q->id;
        if (q->on.empty()) { for (const Step* o : p().plot.told().open(p().plot.now())) if (o->extra) { const auto w = gl::words(o->on[0]); if (!hand(w.back())) return false; chat(); return true; } why = me_ + ": nothing is left that could do it"; return false; }
        const auto w = gl::words(q->on[0]); const std::string k = w[0], x = w.back(); const Spot* z = spot(x); if (k == "wait") { wait(1); return true; } if (!z) { why = "no place " + x; return false; }
        if (k == "enter") return enter(x);
        if (k == "escape") { wait(5); return true; }
        if (k == "train") { if (w[1] == "coupled") { if (p().rail.uphill && p().rail.side) return drive_to(330, 4, 120, me_); why = "the engine cannot come to the carriage any more: uphill " + std::to_string(p().rail.uphill) + ", side " + std::to_string(p().rail.side); return false; } return drive_to(z->metre + (x == "bridge_end" ? -2 : 0), 25, 400, me_); }
        if (k == "use" || k == "look") { if (!hand(x)) return false; if (q->on.size() > 1 || q->two > 0) for (int i = 0; i < 40 && !done(me_.c_str()); ++i) wait(.2); return true; }
        if (k == "see") { V3 o; if (z->in == "mail_1974") { const Pose b = p().v->side.pose(326); if (near_to(b.at + b.left * 2.1, 3, o)) { stand(o); turn_to(at(*z)); wait(1); return true; } } if (p().plot.chapter() == "c1") { rails().t.x = z->metre + 40; rails().fresh = p().rail.fresh = true; wait(1); return true; } if (!near_to(at(*z) + V3(3, 0, -1), 14, o)) { why = "no place near " + x; return false; } stand(o); turn_to(at(*z)); wait(1); return true; }
        if (k == "match") { stand(z->at, z->yaw); h.yaw = p().base + z->yaw; wait(2); return true; }
        if (k == "reach") { const int r = me().ride; if (r >= 0 && me().seat == 0 && Play::sheet(r).kind == RideKind::Boat && z->reach > 10) { V3 to_ = z->at; const V3 d = p().mach(r).b.at - to_; if (length(d) > z->reach) { const V3 u = unit(V3(d.x, d.y, 0)); to_ = to_ + u * (z->reach * .8); } p().mach(r).moored = false; p().mach(r).d.put(floating(Play::sheet(r), p().lake, to_.x, to_.y, 0, .145, p().clock)); p().mach(r).b = p().mach(r).d.body; wait(1); return true; }
            V3 o; if (!z->in.empty()) { Stand s_; s_.ride = ride_number(z->in); s_.at = z->at; Pose c; if (!p().pose(s_.ride, c)) { why = z->in + " is not there"; return false; } s_.yaw = 0; p().go(s_); wait(1.6); return true; } if (!near_to(at(*z), std::max(z->reach, 1.), o)) o = at(*z); stand(o); wait(.5); return true; }
        why = "unknown " + k; return false;
    }
    /// goes to a thing or a person and uses it
    bool hand(const std::string& n) {
        const Spot* z = spot(n); if (!z) return false; if (!z->in.empty()) { const int r = ride_number(z->in); const RideKind kind = Play::sheet(r).kind; Pose c; if (!p().pose(r, c)) { why = z->in + " does not exist"; return false; } if ((kind == RideKind::Boat || kind == RideKind::Car) && me().ride != r && !enter(z->in)) return false; if (kind == RideKind::Coach) { V3 k = z->at; k.x = clamp(k.x * .2, -.3, .3); k.y -= .5; Stand s_; s_.ride = r; s_.at = V3(k.x, k.y, r > 4 ? Play::sheet(r).floor : kCoachFloor); p().go(s_); wait(1.6); } }
        else { V3 o; bool ok = false; V3 low = at(*z); V3 g; if (p().ground(low, 2.4, g)) low = g; ok = near_to(low, std::max(z->reach * .8, .6), o); if (ok) { stand(o); } else to(n); }
        for (int i = 0; i < 90; ++i) { turn_to(at(*z) + V3(0, 0, z->kind == SpotKind::Person ? 1.3 : 0)); tick(); if (p().use_.what == Do::Use && p().use_.place == n) { h.use = true; tick(); return true; } if (p().plot.talks(p().me)) return true; if (i == 60) { to(n); } }
        char b[300]; std::snprintf(b, sizeof b, "no key at %s, it says '%s', %.1f m away, at (%.1f,%.1f,%.1f) ride %d seat %d", n.c_str(), p().use_.hint.c_str(), length(at(*z) - p().eye()), feet().x, feet().y, feet().z, me().ride, me().seat); why = b; return false;
    }
    /// to the end of the chapter. Every step may fail a few times
    bool finish(double most = 1800) {
        const std::string c = p().plot.chapter(); const double e = t + most; int bad_ = 0; std::string last; double since = t; while (t < e && p().plot.chapter() == c && !p().plot.over()) { const std::string i = id(); if (i != last) { last = i; since = t; } if (!act()) { if (++bad_ > 16) { why = i + ": " + why; return false; } wait(2); } took[i] = t - since; if (t - since > 420) { why = i + " is not done after 420 s. " + why; return false; } } if (p().plot.chapter() == c && !p().plot.over()) { why = "too slow at " + id(); return false; } return true;
    }
};
