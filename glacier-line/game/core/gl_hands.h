// What the people of the village hold in their hands: which movement or person has which thing, where it is, where the fingers take hold, and how it comes and goes.
// The thing has its place from the rules and the hands go to it (gl_body.h), never the other way round. A thing at the ear, at the mouth or under the arm rides on the head or the chest (Follow in gl_show.h).
// Places are in the frame of the person: x right, y ahead, z up, for somebody of 1.72 m; Follow brings them to the real head of a taller or smaller one.
#pragma once
#include <map>
#include "gl_body.h"
#include "gl_company.h"
#include "gl_show.h"

namespace gl { namespace hands {

// ------------------------------------------------------------------------------------------------ for whoever draws: places that ride on a bone
/// between the frame of Drawn::at and the frame in which gl_body.h moves the bones (at rest size, always upright)
struct Upright {
    Pose p; double k = 1, yaw = 0; bool level = true; V3 at, ahead, right;
    explicit Upright(const Drawn& person) : p(person.at), k(person.size > 0 ? person.size : 1), yaw(std::atan2(person.at.forward.x, person.at.forward.y)), level(person.at.up.z > .99999), at(person.at.at / k), ahead(std::sin(yaw), std::cos(yaw), 0), right(ahead.y, -ahead.x, 0) {}
    V3 way(const V3& w) const { return level ? w : ahead * dot(w, p.forward) - right * dot(w, p.left) + V3(0, 0, dot(w, p.up)); }
    V3 point(const V3& w) const { return at + way(w - p.at) / k; }
    V3 own(const V3& q) const { const V3 d = q - at; return {dot(d, right), dot(d, ahead), d.z}; }                                  // from there to the person's own frame, in which the bones are given
    V3 out(const V3& q) const { return at + right * q.x + ahead * q.y + V3(0, 0, q.z); }
    V3 way_back(const V3& w) const { return level ? w : p.forward * dot(w, ahead) - p.left * dot(w, right) + p.up * w.z; }
    V3 point_back(const V3& w) const { return p.at + way_back(w - at) * k; }
};
/// how far a bone has moved away from where the rules thought it is. The bones stand in the person's own frame (x right, y ahead)
struct Ride {
    const Upright& u; V3 from, to; Quat turn; bool any = false;
    Ride(const Follow& f, const Upright& u_, const body::Bones& b) : u(u_) { if (!f.bone || f.share <= 0) return; any = true; const auto i = static_cast<std::size_t>(f.bone == 2 ? body::b_spine_05 : body::b_head); from = u.own(u.point(f.from)); to = lerp(from, f.bone == 3 ? (b.at[body::b_lip_up] + b.at[body::b_lip_low]) * .5 : b.at[i], f.share); turn = turn_mix(Quat{}, b.turn[i], f.share); }
    V3 point(const V3& q) const { return any ? u.out(to + turn.turn(u.own(q) - from)) : q; }
    V3 way(const V3& q) const { return any ? u.out(turn.turn(u.own(q + u.at))) - u.at : q; }
};
/// a hold as gl_body.h wants it. now: the bones as they stood in the picture before
inline body::Hold hold(const Grip& g, const Drawn& person, const body::Bones& now) { const Upright u(person); const Ride r(g.with, u, now); body::Hold h; h.on = g.on; h.at = r.point(u.point(g.at)); h.along = r.way(u.way(g.along)); h.grip = g.tight; return h; }
/// where a thing is drawn that rides on a bone of this person (Drawn::whose is his key), in the frame of Drawn::at
inline Pose place(const Drawn& thing, const Drawn& person, const body::Bones& now) { if (!thing.with.bone) return thing.at; const Upright u(person); const Ride r(thing.with, u, now); Pose o; o.at = u.point_back(r.point(u.point(thing.at.at))); const auto w = [&](const V3& q) { return unit(u.way_back(r.way(u.way(q)))); }; o.forward = w(thing.at.forward); o.up = w(thing.at.up); o.left = w(thing.at.left); return o; }

// ------------------------------------------------------------------------------------------------ the table
enum class Kind { Nothing, Phone, Photo, Book, Paper, Cup, Ball, Rod, Stick, Pole };
/// how long it takes to bring it out, seconds
inline double takes(Kind k) { return k == Kind::Phone ? 1.7 : k == Kind::Photo ? 2.0 : k == Kind::Book ? 2.9 : k == Kind::Paper ? 3.3 : k == Kind::Rod ? 1.4 : 0; }
inline bool is(const char* a, const char* b) { return std::strcmp(a, b) == 0; }
/// what somebody has now: by himself, or by the movement he makes
inline Kind kind(const Extra& e) {
    if (!village::kThingsInHands || !e.job || e.drives || e.lamp) return Kind::Nothing; const std::string& w = e.who; const bool land = e.s.ride < 0, rest = e.v < .12;
    if (w == "egli" && !land && e.sits) return Kind::Rod; if (!land) return Kind::Nothing; if (w == "aldo") return Kind::Ball;
    if ((w == "vogt" || w == "lauber" || w == "villager_3") && e.rove.active) return w == "villager_3" ? Kind::Pole : Kind::Stick;
    if (e.sits) return w == "cafe_1" || w == "cafe_2" || w == "ruedi" ? Kind::Cup : w == "hess" || (w == "villager_8" && is(e.doing, "sit_read")) ? Kind::Paper : is(e.doing, "sit_read") && w == "villager_5" ? Kind::Book : Kind::Nothing;
    if (!rest || e.s.act != Act::Stand) return Kind::Nothing; if (is(e.doing, "phone")) return Kind::Phone; return is(e.doing, "photo") && w != "villager_2" ? Kind::Photo : Kind::Nothing;              // of the two on holiday one takes the picture
}

/// the state of one person's thing
struct Carry {
    Kind what = Kind::Nothing; double c = 0, wait = 4; bool fresh = true, talks = false, letter = false;                         // c: how far it has come out, seconds; for a cup: seconds since he reached for it, below 0: it stands
    V3 table; bool has_table = false;                                                                                          // the cup's place, in his frame
    bool lies = false, on_bench = false; Pose bench;                                                                           // the newspaper beside him, in the valley
    bool dropped = false; double fell = 0; V3 drop, floor;                                                                     // the ball on the ground
    V3 tip, from, hand; double phase = .3, swing = -1, legs = 0; bool planted = false;                                          // the stick: its tip in the valley; swing 0 to 1, -1: weight is on it; hand: x and y in his frame
};

// what the models are like (tool/st_hand.py)
constexpr double kPoleSize = 1, kStick = .901, kPole = 1.085 * kPoleSize, kBallR = .110, kPaperW = .290, kBookW = .108;
inline V3 head_nominal(double seat) { return seat > 0 ? V3(0, -.04, seat + .75) : V3(0, .07, 1.597); }
inline V3 chest_nominal() { return {0, -.02, 1.275}; }
const V3 kBall(0, .300, 1.11);                                     // the football, held before the belly with both hands: under one arm the forearm would go through it

/// somebody who stands there and looks along yaw (0: +y, grows towards +x)
inline Pose stands(const V3& at, double yaw) { Pose q; q.at = at; q.forward = V3(std::sin(yaw), std::cos(yaw), 0); q.left = V3(-std::cos(yaw), std::sin(yaw), 0); return q; }
/// a thing in the frame of a drawn person: forward and up of the thing likewise
inline Pose held(const Pose& who, const V3& at, const V3& forward, const V3& up) { const auto way = [&](const V3& q) { return who.left * -q.x + who.forward * q.y + who.up * q.z; }; Pose o; o.at = who.at + way(at); o.up = unit(way(up)); const V3 f = way(forward); o.forward = unit(f - o.up * dot(f, o.up)); o.left = cross(o.up, o.forward); return o; }
inline V3 arc(const V3& a, const V3& b, const V3& c, double t) { return a * ((1 - t) * (1 - t)) + b * (2 * t * (1 - t)) + c * (t * t); }
/// one half of a book or newspaper (side -1 left, 1 right): turned about the spine by b towards the reader
inline Pose leaf(const Pose& s, int side, double b) { const V3 right = s.left * -1; Pose o = s; const V3 r = right * std::cos(b) + s.up * (side * std::sin(b)); o.up = s.up * std::cos(b) - right * (side * std::sin(b)); o.left = r * -1; return o; }

struct Holding {
    static constexpr std::uint64_t kKey = 62000; static constexpr double kFar = 60;
    std::map<std::string, Carry> by;

    static bool letter_for(const Company& co, const std::string& who) { for (const Plot::Voice& v : co.voices) if (v.line.size() >= 12 && v.line.compare(0, 8, "letter_l") == 0 && v.others.count(who)) return true; return false; }
    static bool talks_with(const Company& co, const std::string& who) { for (const Plot::Voice& v : co.voices) if (v.who == who || v.to == who || v.others.count(who)) return true; return false; }

    /// once per step, after everybody has moved
    void move(const Play& p, const Company& co, const V3& eye, double dt) {
        if (!village::kThingsInHands) return;
        for (const Extra& e : co.people) {
            if (!e.here || !e.job) { const auto i = by.find(e.who); if (i != by.end()) { const bool l = i->second.on_bench; const Pose b = i->second.bench; i->second = Carry{}; i->second.on_bench = l; i->second.bench = b; } continue; }
            Kind want = kind(e); auto i = by.find(e.who); if (i == by.end()) { if (want == Kind::Nothing) continue; i = by.emplace(e.who, Carry{}).first; } Carry& q = i->second; const V3 w = Company::feet_of(p, e); const bool seen = length(w - eye) < 200 && co.seen(p, w, 200); q.talks = talks_with(co, e.who); q.letter = letter_for(co, e.who);
            const bool stays = want == Kind::Ball || want == Kind::Cup || want == Kind::Stick || want == Kind::Pole; if (want != q.what && q.c <= 0 && !q.dropped) { const bool l = q.on_bench; const Pose b = q.bench; const bool f = q.fresh; q = Carry{}; q.fresh = f; q.on_bench = l; q.bench = b; q.what = want; q.wait = 3 + 9 * village::some(e.who, 5); }
            const double T = takes(q.what); bool out = want == q.what && want != Kind::Nothing; if (!stays && q.what != Kind::Rod && (q.talks || q.letter)) out = false; if (q.what == Kind::Rod && q.letter) out = false;
            if (e.rove.active && e.rove.now.halt >= 0 && T > 0 && e.rove.now.left < T + .4) out = false;                                                  // puts it away before he goes on
            if (T > 0) { q.c = clamp(q.c + (out ? dt : -dt), 0, T); if ((q.fresh || !seen) && !q.talks && !q.letter && length(w - eye) > 6) q.c = out ? T : q.c > 0 && !seen ? 0 : q.c; }
            q.fresh = false; const Pose me = stands(w, e.s.yaw + Company::heading(p, e.s.ride));
            if (q.what == Kind::Paper) { q.lies = q.c < 1.3; if (!q.on_bench || q.lies) bench(p, e, me, q); }
            else if (q.what == Kind::Cup) cup(p, e, me, q, dt); else if (q.what == Kind::Ball) ball(p, me, q, seen, dt); else if (q.what == Kind::Stick || q.what == Kind::Pole) stick(p, e, me, q, dt);
        }
    }
    /// the newspaper lies on the bench at his right side
    static void bench(const Play& p, const Extra& e, const Pose& me, Carry& q) { const V3 c = me.at - me.left * .39 + me.forward * .035; const Touch t = p.v->world.down(c + V3(0, 0, e.high + .35), .55); q.bench = me; q.bench.at = V3(c.x, c.y, t.ok ? t.at.z : me.at.z + e.high); q.bench.forward = me.forward * -1; q.bench.left = me.left * -1; q.on_bench = true; }
    /// where on the table the cup stands, and when he drinks
    static void cup(const Play& p, const Extra& e, const Pose& me, Carry& q, double dt) {
        if (!q.has_table) { for (const double even : {.008, .013}) for (const double y : {.46, .42, .50, .38, .55, .60}) for (const double x : {.15, .10, .05, .19, 0., .24, .29, -.05, -.10}) { if (q.has_table) continue; const auto top = [&](double a, double b) { const V3 c = me.at - me.left * a + me.forward * b; const Touch t = p.v->world.down(c + V3(0, 0, 1.15), .60); return t.ok ? 1.15 - t.t : -1.; }; const double z = top(x, y); bool flat = z > .60; for (const auto& o : {V3(.065, 0, 0), V3(-.045, 0, 0), V3(0, .045, 0), V3(0, -.045, 0)}) flat = flat && std::abs(top(x + o.x, y + o.y) - z) < even; if (flat) { q.table = V3(x, y, z); q.has_table = true; } } q.c = -1; if (!q.has_table) return; }
        (void)e; if (q.c >= 0) { q.c += q.talks ? (q.c < 3 ? -2 * dt : dt) : dt; if (q.c > 6.2 || q.c < 0) { q.c = -1; q.wait = 17 + 16 * village::some(e.who, std::floor(p.clock)); } } else if (!q.talks && (q.wait -= dt) < 0) q.c = 0;
    }
    /// the ball stays in his hands; when both hands take a letter it falls and lies there until nobody looks
    static void ball(const Play& p, const Pose& me, Carry& q, bool seen, double dt) {
        if (q.letter && !q.dropped) { q.dropped = true; q.fell = 0; q.drop = held(me, kBall, {0, 1, 0}, {0, 0, 1}).at; const V3 f = me.at + me.left * .52 + me.forward * .20; V3 g; q.floor = p.ground(f + V3(0, 0, .6), 1.4, g) ? g : V3(f.x, f.y, me.at.z); q.floor.z += kBallR; }
        if (q.dropped) { q.fell += dt; if (!q.letter && !q.talks && !seen) q.dropped = false; }
    }
    static V3 fallen(const Carry& q) { const double h = std::max(.05, q.drop.z - q.floor.z), t1 = std::sqrt(2 * h / 9.81); double t = q.fell, z = 0, x = 1; if (t < t1) { z = h - 4.905 * t * t; x = .6 * t / t1; } else { double v = 9.81 * t1 * .52; t -= t1; for (int i = 0; i < 4 && t > 2 * v / 9.81; ++i) { t -= 2 * v / 9.81; v *= .5; } z = v > .3 ? std::max(0., v * t - 4.905 * t * t) : 0; x = std::min(1., .6 + (q.fell - t1) * .35); } V3 o = lerp(q.drop, q.floor, x); o.z = q.floor.z + z; return o; }

    /// metres that somebody goes in two steps, as gl_body.h does it
    static double two_steps(double v, bool old) { return std::max(.35, 1.22 * std::pow(std::max(v, .15), .58) * (old ? .82 : 1)); }
    static V3 ground_at(const Play& p, const V3& w, double z) { V3 g; return p.ground(V3(w.x, w.y, z + .55), 1.3, g) ? g : V3(w.x, w.y, z); }
    /// the tip stands still on the ground while weight is on it; every second step it swings to where it is needed next
    static void stick(const Play& p, const Extra& e, const Pose& me, Carry& q, double dt) {
        const auto at = [&](double x, double y) { return me.at - me.left * x + me.forward * y; }; const double gone = clamp(e.legs - q.legs, 0, .5); q.legs = e.legs; const bool walks = (e.s.act == Act::Walk || e.s.act == Act::Run) && e.v > .12 && !e.sits; V3 hand = e.sits ? V3(.25, .31, 0) : V3(.255, .14, 0), rest = e.sits ? at(.30, .73) : at(.300, .165); const double C = two_steps(e.v, q.what == Kind::Stick);
        if (!q.planted || length(V3(q.tip.x - me.at.x, q.tip.y - me.at.y, 0)) > 1.5) { q.tip = ground_at(p, rest, me.at.z); q.hand = hand; q.planted = true; q.swing = -1; q.phase = .3; return; }
        if (walks) { q.phase += gone / C; const double f = q.phase - std::floor(q.phase); hand.y = f < .6 ? lerp(.16, .02, f / .6) : lerp(.02, .16, soft(0, 1, (f - .6) / .4)); if (q.swing < 0 && f >= .6) { q.swing = 0; q.from = q.tip; } const V3 d(q.tip.x - me.at.x, q.tip.y - me.at.y, 0); if (q.swing < 0 && (length(d) > .75 || dot(d, me.left) > -.10)) { q.phase = std::floor(q.phase) + .6; q.swing = 0; q.from = q.tip; } }
        else { q.phase = .30; const V3 d(q.tip.x - rest.x, q.tip.y - rest.y, 0); if (q.swing < 0 && length(d) > .13) { q.swing = 0; q.from = q.tip; } }
        if (q.swing >= 0) {
            const double was = q.swing; const double f = q.phase - std::floor(q.phase); if (walks) q.swing = std::max(was, f >= .6 ? (f - .6) / .4 : 1.); q.swing = std::max(q.swing, std::min(1., was + (walks ? .15 : 1 / .48) * dt)); const V3 goal = ground_at(p, walks ? at(.300, .30 * C + .04 + (1 - q.swing) * .4 * C * .5) : rest, me.at.z); const double u = soft(0, 1, q.swing); q.tip = lerp(q.from, goal, u); q.tip.z += .055 * std::sin(kPi * q.swing); if (q.swing >= 1) { q.tip = goal; q.swing = -1; if (walks && f >= .6) q.phase = std::floor(q.phase) + 1; }
        }
        q.hand = q.hand + (hand - q.hand) * (1 - std::exp(-dt / .10));
    }

    static void put(const Drawn& d, std::uint64_t n, const char* model, const Pose& at, Show& s, const Follow& f = {}, double size = 1) { Drawn t; t.key = n; t.model = model; t.on = d.on; t.at = at; t.size = size; t.with = f; t.whose = f.bone ? d.key : 0; s.things.push_back(t); }
    static Grip grip(const Pose& c, const V3& at, const V3& along, double tight, const Follow& f = {}) { Grip g; g.on = true; g.at = from_ride(c, at); g.along = along; g.tight = tight; g.with = f; return g; }

    /// what the person d holds: his hands (d.life) and the things, which come after him in the list. letter: his hands are busy with a letter. Gives the things back in o
    void show(const Play& p, const Extra& e, std::uint64_t number, Drawn& d, bool letter, Show& s, std::vector<Drawn>& o) const {
        if (!village::kThingsInHands) return; const std::string& doing = d.life.doing; const auto it = by.find(e.who); Show t; const std::uint64_t key = kKey + number * 4; const V3 eye = s.view.at; const Pose me = d.at; std::array<Grip, 2>& H = d.life.hold; const auto hold = [&](int side, const Grip& g) { if (!letter) H[static_cast<std::size_t>(side)] = g; };
        if (!letter && (doing == "phone" || doing == "photo")) d.life.doing = "look_around"; else if (!letter && doing == "sit_read") d.life.doing = "sit_2";
        if (it == by.end()) return; const Carry& q = it->second; const V3 feet = Company::feet_of(p, e); const bool close = length(feet - eye) < kFar; const auto follow = [&](int bone, const V3& at, double share) { Follow f; f.bone = share > 0 ? bone : 0; f.from = held(me, at, {0, 1, 0}, {0, 0, 1}).at; f.share = share; return f; }; const auto way = [&](const V3& w) { return me.left * -w.x + me.forward * w.y + me.up * w.z; };
        if (q.on_bench && (q.lies || q.what != Kind::Paper) && length(q.bench.at - eye) < kFar && !(q.what == Kind::Paper && q.c > .7)) { Drawn b; b.key = key + 3; b.model = "story/hand_paper_shut"; b.at = q.bench; t.things.push_back(b); }
        switch (q.what) {
        case Kind::Phone: case Kind::Photo: {
            if (q.c <= 0) break; const bool photo = q.what == Kind::Photo; if (!letter && q.c > .35) d.life.doing = photo ? "stand_2" : "phone"; const double u = soft(.50, takes(q.what) - .05, q.c); const V3 H0 = head_nominal(0), pocket(.100, .000, .84), out(.225, .070, .99); Pose c; Follow f;
            if (!photo) { const V3 dir = unit(V3(-.16, .60, -.78)), ear = H0 + V3(.0905, .002, .018), end = ear + dir * .056; const V3 at = u < .3 ? lerp(pocket, out, u / .3) : arc(out, {.30, .30, 1.30}, end, soft(0, 1, (u - .3) / .7)); c = held(me, at, lerp(V3(0, .15, 1), dir * -1, soft(.3, 1, u)), lerp(V3(-1, 0, 0), V3(-.97, -.24, .04), soft(.3, 1, u))); f = follow(1, H0, soft(.35, 1, u)); hold(1, grip(c, {-.019, .070, -.021}, lerp(way({0, .85, .5}), c.forward, soft(.2, .8, u)), .34, f)); }
            else { const V3 end(0, .375, H0.z + .005); const V3 at = u < .3 ? lerp(pocket, out, u / .3) : arc(out, {.24, .36, 1.28}, end, soft(0, 1, (u - .3) / .7)); const double r = soft(.3, .95, u); c = held(me, at, lerp(V3(0, .15, 1), V3(1, 0, 0), r), lerp(V3(-1, 0, 0), V3(0, -1, .03), r)); f = follow(1, H0, soft(.4, 1, u)); hold(1, grip(c, {.010 * r, .070 * r, -.014}, lerp(way({0, .85, .5}), c.left, r), .30, f)); if (q.c > 1.35) hold(0, grip(c, {.010, -.070, -.014}, c.left, .30, f)); d.life.looks = true; d.life.look = d.at.at + way({0, 30, 2.4}); }
            if (u < .28 && !letter) { Grip& g = H[1]; const V3 w = held(me, {.225, .05, .96}, {0, 1, 0}, {0, 0, 1}).at; g.at = lerp(w, g.at, soft(.15, .28, u)); }
            if (close && q.c > .3) put(d, key, photo && q.c > 1.2 ? "story/hand_phone_on" : "story/hand_phone", c, t, f); break;
        }
        case Kind::Book: {
            if (q.c <= 0) break; if (!letter && q.c > .3) d.life.doing = "sit_read"; const double z = e.high, u = soft(.50, 1.7, q.c), b = lerp(89.5, 20, soft(1.6, 2.8, q.c)) * kPi / 180; const V3 at = u < .4 ? lerp(V3(-.03, -.13, z + .37), V3(.02, .22, z + .42), u / .4) : lerp(V3(.02, .22, z + .42), V3(0, .37, z + .385), soft(0, 1, (u - .4) / .6)); const double r = soft(.35, 1, u); const Pose c = held(me, at, lerp(V3(0, .1, 1), V3(0, .80, .60), r), lerp(V3(1, 0, 0), V3(0, -.60, .80), r)), L = leaf(c, -1, b), R = leaf(c, 1, b);
            const double g0 = soft(.45, .75, q.c); Grip g = grip(R, {.098, -.040, -.017}, c.forward, .22); g.at = lerp(held(me, {.06, .13, z + .42}, {0, 1, 0}, {0, 0, 1}).at, g.at, g0 * soft(.05, .4, u)); hold(1, g); if (q.c > 1.35) hold(0, grip(L, {-.098, -.040, -.017}, c.forward, .22)); if (u > .5 && !letter) { d.life.looks = true; d.life.look = from_ride(c, {.055 * std::sin(p.clock * .45), .05 * std::cos(p.clock * .11), 0}); }
            if (close && q.c > .5) { put(d, key, "story/hand_book", L, t); put(d, key + 1, "story/hand_book_2", R, t); } break;
        }
        case Kind::Paper: {
            if (q.c <= 0) break; if (!letter && q.c > .3) d.life.doing = "sit_read"; const double z = e.high, u = soft(.70, 2.0, q.c), b = lerp(89, 15, soft(1.95, 3.25, q.c)) * kPi / 180; const V3 F = unit(V3(0, .42, .91)), U(0, -F.z, F.y), spine(0, .53, z + .47); const Pose c = held(me, spine, F, U), L = leaf(c, -1, b), R = leaf(c, 1, b);
            if (q.c < 2.0) { const V3 mid = spine + U * (kPaperW / 2); Pose at; { const V3 l0 = to_ride(me, q.bench.at); at = held(me, arc(l0, {.42, .42, z + .50}, mid, u), lerp(V3(0, -1, 0), F, soft(0, .85, u)), lerp(V3(0, 0, 1), V3(-1, 0, 0), soft(.15, 1, u))); } hold(1, grip(at, {.136, -.03, .004}, at.forward * (u < .4 ? -1 : 1), .02)); if (q.c > 1.55) hold(0, grip(at, {.136, -.03, .004}, at.forward, .02)); if (close && q.c > .7) put(d, key + 2, "story/hand_paper_shut", at, t); }
            else { hold(0, grip(L, {-.282, -.03, -.008}, c.forward, -.02)); hold(1, grip(R, {.282, -.03, -.008}, c.forward, -.02)); if (close) { put(d, key, "story/hand_paper", L, t); put(d, key + 1, "story/hand_paper_2", R, t); } }
            if (u > .5 && !letter) { d.life.looks = true; d.life.look = from_ride(c, {.14 * std::sin(p.clock * .31), .06 + .08 * std::cos(p.clock * .09), 0}); } break;
        }
        case Kind::Cup: {
            if (!q.has_table) break; const V3 H0 = head_nominal(e.high); const double u = q.c < 0 ? 0 : soft(.7, 2.0, q.c) * soft(5.2, 3.9, q.c), tilt = q.c < 0 ? 0 : soft(1.9, 2.5, q.c) * soft(3.8, 3.2, q.c) * .42 + .10 * u; const V3 up(0, -std::sin(tilt), std::cos(tilt)), ah(0, up.z, -up.y), lips = H0 + V3(0, .112, -.034), mouth = lips - up * .0600 + ah * .0405; const V3 at = arc(q.table, lerp(q.table, mouth, .5) + V3(.02, .07, .10), mouth, u); const Pose c = held(me, at, ah, up); const Follow f = follow(1, H0, soft(.2, 1, u));
            if (q.c >= 0 && q.c < 5.7) { hold(1, grip(c, {.066, 0, .036}, c.up, .62, f)); if (u > .6) { d.life.looks = true; d.life.look = d.at.at + way({0, 9, .9}); } } if (close) put(d, key, "story/hand_cup", c, t, f); break;
        }
        case Kind::Ball: {
            if (q.dropped) { if (close) { Drawn b; b.key = key; b.model = "story/hand_ball"; b.at = stands(fallen(q), .7); const Pose turn = b.at; const double a = std::min(q.fell, 1.6) * 1.4; b.at.up = turn.up * std::cos(a) + turn.forward * std::sin(a); b.at.forward = turn.forward * std::cos(a) - turn.up * std::sin(a); t.things.push_back(b); } break; }
            if (doing == "hands_hips" || doing == "arms_crossed" || (doing.empty() && e.v < .12)) d.life.doing = "stand_2"; const Follow f = follow(2, chest_nominal(), 1); const V3 mid = kBall; const Pose c = held(me, mid, {.25, 1, .1}, {.35, -.1, 1}); for (int side = 0; side < 2; ++side) { const double k = side ? 1 : -1; Grip g; g.on = true; g.at = held(me, mid + unit(V3(k * .93, .10, -.36)) * (kBallR + .016), {0, 1, 0}, {0, 0, 1}).at; g.along = way({k * .30, .30, .90}); g.tight = .06; g.with = f; hold(side, g); } if (close) put(d, key, "story/hand_ball", c, t, f); break;
        }
        case Kind::Rod: {
            const double u = soft(0, takes(Kind::Rod), q.c); const V3 F(-.50, .70, .52); const Pose c = held(me, lerp(V3(.46, .30, .30), V3(.16, .33, e.high + .33), u), lerp(V3(0, 1, .22), F, u), lerp(V3(.5, 0, 1), V3(.25, -.42, 1), u)); if (u > .25) { hold(1, grip(c, {0, -.02, .004}, c.forward, .72)); hold(0, grip(c, {0, .105, .002}, c.forward, .66)); } if (!close) break; put(d, key, "story/hand_rod", c, t); if (u < .97) break;
            Pose ride; const V3 tip = from_ride(c, {0, 2.056, -.066}); if (!p.pose(e.s.ride, ride)) break; const V3 w = Play::sheet(e.s.ride).turned ? from_ride(ride, {-tip.x, -tip.y, tip.z}) : from_ride(ride, tip); V3 out = w - feet; out.z = 0; const V3 q0 = w + unit(out) * 1.7; V3 end(q0.x, q0.y, p.lake.height(q0.x, q0.y, p.clock)); const V3 l = end - w; const double n = length(l); if (n < .2 || l.z > 0) break; Drawn b; b.key = key + 1; b.model = "story/hand_line"; b.size = n; b.at.at = w; b.at.up = l / -n; b.at.forward = unit(cross(b.at.up, V3(1, 0, 0))); b.at.left = cross(b.at.up, b.at.forward); t.things.push_back(b); Drawn a; a.key = key + 2; a.model = "story/hand_float"; a.at = stands(end, 0); t.things.push_back(a); break;
        }
        case Kind::Stick: case Kind::Pole: {
            if (!q.planted || d.on) break; if (doing == "hands_hips" || doing == "arms_crossed") d.life.doing = "look_around"; const bool pole = q.what == Kind::Pole; const double L = pole ? kPole : kStick; V3 h = feet - me.left * q.hand.x + me.forward * q.hand.y, r(h.x - q.tip.x, h.y - q.tip.y, 0); const double n = std::min(length(r), .62 * L); if (length(r) > 1e-6) r = unit(r) * n; const V3 up = unit(V3(r.x, r.y, std::sqrt(L * L - n * n)));
            Pose c; c.at = q.tip; c.up = up; c.forward = unit(me.forward - up * dot(me.forward, up)); c.left = cross(c.up, c.forward); const double z = c.at.z + kPole * up.z - feet.z, high = clamp(kPole + clamp(z, .95, .985) - z, kPole - .19, kPole + .04);                // up and down a slope the hand slides along the handle
            hold(1, pole ? grip(c, {0, 0, high}, c.up, .72) : grip(c, {0, -.045, kStick}, c.forward, .74)); if (close) put(d, key, pole ? "story/hand_pole" : "story/hand_stick", c, t, {}, pole ? kPoleSize : 1); break;
        }
        default: break;
        }
        for (Drawn& b : t.things) o.push_back(std::move(b));
    }
};

}}  // namespace gl::hands
