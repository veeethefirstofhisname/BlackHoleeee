// plays the story: goes to the places, talks, uses things, drives
#pragma once
#include "bot.h"
struct Actor;
inline void pull_gently(Actor& a, bool sand, double stop_at);                             // puller.h
struct Actor : Bot {
    std::set<std::string> told; explicit Actor(Session& q) : Bot(q) {}
    bool done(const char* step) { return p().plot.now().done.count(step) > 0; }
    /// listens until the end of the conversation
    void talk(double most = 240) { wait(.6); const double e = t + most; int n = 0; while (p().plot.talks(p().me) && t < e) { h.next = true; h.answer = 1; tick(); wait(.4); ++n; } if (p().plot.talks(p().me)) say("!! the conversation does not end"); else if (n) say("   talked, %d keys", n); wait(.3); }
    const Spot* spot(const std::string& n) { const Spot* q = p().v->places.find(n); if (!q) say("!! no place %s", n.c_str()); return q; }
    V3 at(const Spot& q) { Pose c; if (q.kind == SpotKind::Vehicle && p().pose(ride_number(q.name), c)) return c.at; return q.in.empty() || !p().pose(ride_number(q.in), c) ? q.at : from_ride(c, q.at); }
    /// goes to a place. Far ways are skipped: the test player is put near it
    bool to(const std::string& n, double near = -1) {
        const Spot* q = spot(n); if (!q) return false; if (near < 0) near = std::max(q->reach * .55, .5); if (me().seat >= 0 && (q->in.empty() || ride_number(q->in) != me().ride || length(q->at - me().at) > q->reach)) { for (int i = 0; i < 3 && me().seat >= 0 && !p().by_back().hint.empty(); ++i) { h.back = true; tick(); wait(.4); } }
        if (!q->in.empty()) { const int r = ride_number(q->in); if (me().ride == r) { if (me().seat < 0) aisle(q->at.y - (std::abs(q->at.x) < .3 ? near : 0) * (q->at.y > me().at.y ? 1 : -1), 40); return true; } if (p().rail.index(r) >= 0 && me().ride >= 0) { if (!to_coach(r)) return false; aisle(q->at.y - (std::abs(q->at.x) < .3 ? near : 0) * (q->at.y > me().at.y ? 1 : -1), 40); return true; } }
        const V3 w = at(*q); if (std::hypot(w.x - feet().x, w.y - feet().y) > 26) { for (double d = std::max(3., near); d < 14; d += .7) { for (int i = 0; i < 16; ++i) { const double a = i * kPi / 8; V3 g; if (!p().ground(w + V3(std::sin(a) * d, std::cos(a) * d, 0), d < 8 ? 1.7 : 3, g) || !p().roomy(g) || std::abs(g.z - w.z) > 3 || (!p().v->world.free(g + V3(0, 0, 1.6), w + V3(0, 0, .4)) && !p().v->world.free(g + V3(0, 0, 1.6), w + V3(0, 0, .95)))) continue;          // .95: over the chair of somebody who sits
 Stand k; k.at = g; k.yaw = a + kPi; p().go(k); wait(1.4); d = 99; break; } } }
        const bool ok = walk_to(w, near, 30); if (!ok) where((n + " not reached").c_str()); return ok;
    }
    /// walks from point to point (through doors, round corners)
    bool way(const std::vector<V3>& w, double near = .35) { for (const V3& q : w) if (!walk_to(q, near, 25)) { where("!! the way is blocked"); return false; } return true; }
    /// goes to a car or a boat and gets in
    bool board(const std::string& n, const char* want) { if (me().seat >= 0) { h.back = true; tick(); wait(.4); } Pose c; const int r = ride_number(n); if (!p().pose(r, c)) { say("!! no vehicle %s", n.c_str()); return false; } if (length(c.at - feet()) > 26) to(n, 5); const double e = t + 25; double side = 0; while (t < e) { p().pose(r, c); tick(); if (p().use_.what == Do::Sit && p().use_.ride == r && p().use_.hint.find(want) != std::string::npos) { h = keep(); say("   E %s", p().use_.hint.c_str()); h.use = true; tick(); wait(.5); return me().ride == r; } const V3 q = to_ride(c, feet()); turn_to({c.at.x, c.at.y, p().eye().z}); h.ahead = 1; side += dt; h.side = side > 4 ? (static_cast<int>(side / 3) % 2 ? .8 : -.8) : 0; (void)q; } h = keep(); where((n + ": cannot get in").c_str()); return false; }
    /// goes to a door of a carriage or of the engine and climbs in
    bool climb(const std::string& n, const char* want) {
        const int r = ride_number(n); Pose c; if (!p().pose(r, c)) { say("!! no vehicle %s", n.c_str()); return false; } const RideSheet& c_ = Play::sheet(r); std::vector<V3> doors; if (c_.kind == RideKind::Engine) for (const int k : {1, 2, 3, 4}) doors.push_back(c_.seats[static_cast<std::size_t>(k)].door); else for (const Door& d : c_.doors) doors.push_back({d.side * 2.05, d.y, 0});
        const V3 q = to_ride(c, feet()); std::sort(doors.begin(), doors.end(), [&](const V3& a, const V3& b) { return length(a - q) < length(b - q); }); for (const V3& d : doors) { p().pose(r, c); const V3 w = from_ride(c, d); if (std::abs(q.x) < c_.half.x + .4) { const V3 side = from_ride(c, {(d.x > 0 ? 1 : -1) * (c_.half.x + 1.1), q.y, 0}); walk_to(side, .4, 6); } if (!walk_to(w, .45, 20)) continue; tick(); tick(); const Offer& o = p().use_; if ((o.what == Do::On || o.what == Do::Sit) && o.ride == r && o.hint.find(want) != std::string::npos) { h = keep(); say("   E %s", o.hint.c_str()); h.use = true; tick(); wait(.5); return me().ride == r; } where(("door of " + n).c_str()); }
        where((n + ": cannot climb in").c_str()); return false;
    }
    /// waits (and listens) until there is something to do
    bool ready(double most = 400) { const double e = t + most, b0 = t; while (t < e) { look_at(); if (p().plot.talks(p().me)) talk(); else if (!p().plot.goals().empty() && show.words.black < .5) { if (t - b0 > 2) say("   waited %.0f s", t - b0); return true; } wait(.5); } say("!! nothing to do any more"); return false; }
    /// uses a thing or talks to somebody
    bool take(const std::string& n) {
        const Spot* q = spot(n); if (!q) return false; to(n); for (int i = 0; i < 40; ++i) { turn_to(at(*q) + V3(0, 0, q->kind == SpotKind::Person ? 1.3 : 0)); tick(); const Offer& o = p().use_; if (o.what == Do::Use && o.place == n) { say("   E %s", o.hint.c_str()); h.use = true; tick(); talk(); return true; } } where((n + ": no key").c_str()); const auto u = p().plot.usable(p().me); for (const auto& k : u) say("      usable: %s '%s' %.2f", k.place.c_str(), k.hint.c_str(), k.far); say("      distance %.2f, reach %.2f, sight %d", length(at(*q) - p().eye()), q->reach, p().v->world.free(p().eye(), at(*q))); return false;
    }
    void goal() { look_at(); std::string x; for (const auto& e : show.words.extras) x += " | " + e; say("GOAL [%s] %s%s", p().plot.chapter().c_str(), show.words.goal.c_str(), x.c_str()); for (const auto& e : show.words.news) say("   news: %s", e.c_str()); }
    bool expect(const char* step) { for (int i = 0; i < 90 && !done(step); ++i) tick(); if (!done(step)) { say("!! step %s is not done", step); return false; } if (told.insert(step).second) say("   ok %s", step); return true; }
    /// the driver: to this metre, not faster than kmh
    bool train_to(double metre, double kmh, double most, const std::function<bool()>& stop = {}) {
        if (me().ride != 0 || me().seat != 0) { for (int i = 0; i < 4 && !(me().ride == 0 && me().seat == 0); ++i) { tick(); h.use = true; tick(); wait(.3); } if (me().seat != 0 || me().ride != 0) { where("!! not in the driver's seat"); return false; } } const double e = t + most; double air = 0; while (t < e) {
            if (p().rail.last_pull()) { if (stop && stop()) { h = keep(); h.hand_brake = true; wait(4); h.hand_brake = false; return true; } h = keep(); if (p().own().train.reverser < 0) { h.change = std::abs(p().rail.t.speed) < .05 && static_cast<long>(t * 2) % 2 == 0; tick(); continue; } pull_gently(*this, true, metre - 1); tick(); if (std::abs(p().rail.metre() - metre) < 3 && std::abs(p().rail.t.speed) < .05 && !stop) { h = keep(); h.hand_brake = true; wait(1); return true; } continue; }                   // the last pull needs more feeling than a lever that is pulled right through
            const Railway& r = p().rail; const double x = r.uphill ? -metre : metre, left = (x - r.t.x) * (p().own().train.reverser), v = r.t.speed * p().own().train.reverser; if (stop && stop()) { h = keep(); h.hand_brake = true; wait(4); h.hand_brake = false; return true; } if (left < .6 && std::abs(v) < .05) { h = keep(); h.hand_brake = true; wait(1); return true; }
            const double want = std::min({r.limit(r.t.x) * .93, kmh / 3.6, std::sqrt(2 * .30 * std::max(left - .3, 0.))}); const double lever = clamp((want - v) * .9, -1, 1), a = p().own().train.lever; h.ahead = lever > a + .04 ? 1 : lever < a - .04 ? -1 : 0; if (a == 0 && std::abs(h.ahead) > 0 && static_cast<int>(t * 20) % 3 == 0) h.ahead = 0; h.hand_brake = v - want > 1.2 || (want < .1 && v > .05); (void)air; tick(); } h = keep(); say("!! the train did not get there: metre %.1f", p().rail.metre()); return false;
    }
    Hands keep() { Hands k; k.yaw = h.yaw; k.pitch = h.pitch; return k; }
    /// boat or car straight to a point
    bool steer_to(const V3& w, double near, double most, double top = 99, const std::function<bool()>& stop = {}) { const double e = t + most; while (t < e) { Pose q; p().pose(me().ride, q); const V3 d = w - q.at; if (std::hypot(d.x, d.y) < near || (stop && stop())) { h = keep(); return true; } const double ang = std::atan2(-dot(d, q.left), dot(d, q.forward)); h.steer = clamp(ang * 1.6, -1, 1); h.gas = p().speed(me().ride) * 3.6 < top ? 1 - .5 * clamp(std::abs(ang), 0, 1) : 0; tick(); } h = keep(); return false; }
};
#include "puller.h"
