// The game on one computer: where everybody and everything is, and what happens next.
// The host decides about the train, the weather, the traffic, the story and who sits where. Every player moves the own body and the car or boat in the own hands; the others hear of it (gl_game.h).
#pragma once
#include <array>
#include <cctype>
#include <cstdio>
#include <functional>
#include <map>
#include <memory>
#include <set>

#include "gl_cast.h"
#include "gl_drive.h"
#include "gl_mates.h"
#include "gl_plot.h"
#include "gl_rail.h"
#include "gl_sign.h"
#include "gl_saved.h"
#include "gl_traffic.h"
#include "gl_trail.h"
#include "gl_weather.h"

namespace gl {

constexpr int kPlayers = 8;

struct Settings { std::string name = "Player"; bool host = true; std::string chapter; std::string saved; bool friends = false; };       // friends: others may come: they meet before the story begins (gl_cast.h). chapter empty: the open valley; saved: text of Session::save()

/// a car or a boat that players can drive
struct Machine {
    bool there = false, moored = false, lamps = false, horn = false, dead = false; int driver = -1; Drive d; Body b; Trail<Body> trail;      // b: where it is seen now. dead: the motor does not run
    V3 berth; double yaw = 0, ease = 1; Body from; double rpm = 0, gas = 0, steer = 0, roll = 0, sunk = 0, held = 0, jam = 0, hit_until = 0, water = 0; int hit_by = -1; V3 held_at; bool parked = false;                                      // moored: it only follows the waves at its berth; ease: 0 to 1 on the way from where it was. held: seconds that the driver gives gas and nothing moves. water: how full a boat is, 0 to 1. jam: seconds that the train has it between itself and a wall. hit_by, hit_until: this other one reckons the crash of the two
};
struct Person { int part = -1; bool sure = false; bool here = false; std::string name = "Player", role; Stand s; Trail<Stand> trail; double legs = 0; int ride = -1, seat = -1; TrainHands train; bool horn = false; MateHands mate; };      // part: who he is (gl_cast.h); sure: he has chosen that himself. mate: what he does beside the driver. ride, seat: what the host has given to this person
/// a boat that only lies at the landing stage, or a sailing boat on its round over the lake
struct Mooring { std::string model; RideSheet s; V3 berth; double yaw = 0, round = 0; Pose at; };                 // round: radius of the circle, + to the right, 0 = it lies still
/// a sound that is heard once
struct Bang { std::uint64_t key = 0; std::string sound; V3 at; double loud = 1, pitch = 1, near = 3, far = 160, until = 0; bool head = false; };
/// a wish that only the host can grant, or something that it has to know for certain
enum class Wish : std::uint8_t { Sit, Rise, Use, Next, Answer, Push, Halt, Role, Fetch };
struct Ask { Wish what = Wish::Sit; int ride = -1, seat = -1, number = 0; std::string place; V3 at, impulse; Body b; };
/// what one of the keys does now
enum class Do : std::uint8_t { None, Use, Sit, Rise, Off, On, Coach, Halt, Free, Climb };
struct Offer { Do what = Do::None; std::string hint, place; int ride = -1, seat = -1; V3 at; };

struct Play {
    using Someone = Person; using Wishes = Wish; using Does = Do;
    cast::Table table; signs::Signs signs; std::map<int, std::string> names; bool friends = false; static Ask asks() { return {}; }                                  // names: who has played which part, also on other evenings; friends: others may come, or this is a guest
    std::shared_ptr<const Valley> v; Routes routes; bool host; int me = 0; double clock = 0;
    Railway rail; Traffic traffic; Weather weather; Lake lake; std::vector<Machine> machine; std::map<int, Pose> fixed; Plot plot; std::array<Person, kPlayers> people; std::set<std::string> on;     // on: what the story has switched on ("phone", "open rock_gate", "light boathouse")
    std::vector<Mooring> moorings; std::vector<int> fixed_ride;                                                                                                   // fixed_ride: the vehicle of every line in Valley::stands.fixed
    std::vector<MovingBox> boxes; std::vector<std::vector<char>> full; Facts facts; std::vector<Bang> bangs; mutable std::vector<Facts::Folk> folk; Offer hello_; double hello_at = -9; std::uint64_t count = 0; unsigned saves = 0, news = 0;             // full: seats of the passengers; news: grows when the guests have to know something new. folk: who of the people of gl_company.h is where; they write it down here with every picture
    std::function<void(const Ask&)> send;                                                                                                                         // guests: takes a wish to the host
    std::function<void(int, const Stand&)> move;                                                                                                                  // host: puts a guest somewhere
    std::function<void(const Bang&)> shout;                                                                                                                       // host: a sound for everybody

    // the own player
    Hands now, was; Walker walk; double base = 0, black = 0, shake = 0, fall = 0, tick = 0, rail_at = 1e30, notch = 0; V3 pinned_at; double turned_at = -1e9, bus_way = 0; int turned = 0; bool goes = false, waits = false; Stand to, safe; V3 swing; double swing_yaw = 0, swing_pitch = 0; int camera = 0; Offer use_, back_;
    Keeper keeper; std::array<bool, kPlayers> absent{};                                                                                                              // absent: whose hands are not at the keys now, for the names (gl_away.h)
    Likes likes; Gait gait; double calm = 0, ease_back = 0, yaw_seen = 0, pitch_seen = 0; bool behind = false;                                                     // likes: from the settings. calm: seconds since the player has turned his head himself; behind: looks back over the shoulder
    // the things of the story, the dark of the mountain, the end
    std::set<std::string> kept; std::vector<double> moved; double deep = 0, deep_goal = 0, deep_wait = 0, under = 0, pinned = 0, hold = 0, hour_seen = -1, shown = -1; unsigned told = ~0u;      // moved: how far every thing of Valley::things is open, 0 to 1. deep: 0 under the sky, 1 deep in the mountain. hold: seconds that the picture stays black

    static const RideSheet& sheet(int r) { return ride_sheets()[static_cast<std::size_t>(r)]; }
    static std::size_t rides() { return ride_sheets().size(); }
    Machine& mach(int r) { return machine[static_cast<std::size_t>(r)]; }
    const Machine& mach(int r) const { return machine[static_cast<std::size_t>(r)]; }
    Person& own() { return people[static_cast<std::size_t>(me)]; }
    const Person& own() const { return people[static_cast<std::size_t>(me)]; }

    Play(std::shared_ptr<const Valley> valley, bool host_) : v(std::move(valley)), routes(*v), host(host_), plot(v->story, v->places, v->letters) {
        plot.host = host; rail.start(*v); traffic.start(routes); kept = v->things.waits_for(); lake.heading = .35; machine.resize(rides());          // the wind blows along the lake: waves that turned round would race over the water
        full.resize(rides()); for (std::size_t r = 0; r < rides(); ++r) { full[r].assign(ride_sheets()[r].seats.size(), 0); if (sheet(static_cast<int>(r)).kind == RideKind::Coach) for (const auto& f : v->stands.fixed) if (f.on == ride_sheets()[r].name && f.model.compare(0, 7, "people/") == 0) for (std::size_t k = 0; k < full[r].size(); ++k) if (length(ride_sheets()[r].seats[k].at - f.at) < .25) full[r][k] = 1; }
        for (const auto& f : v->stands.fixed) fixed_ride.push_back(ride_number(f.on)); for (const auto* list : {&v->stands.boats, &v->stands.sails}) for (const auto& h : *list) { Mooring m; m.model = h.name; m.berth = h.at; m.yaw = h.yaw + kPi; const bool a = h.name == "boat_a", b = h.name == "boat_b"; m.s.kind = RideKind::Boat; m.s.half = a ? V3(.76, 2.16, .40) : b ? V3(.81, 2.41, .42) : h.name == "sail_0" || h.name == "story/quay_sail_0" ? V3(1.23, 3.81, .7) : V3(1.08, 3.21, .6); m.s.mid = {0, 0, m.s.half.z}; if (list == &v->stands.sails) m.round = 105 * ((3500 - h.at.y) * -std::sin(m.yaw) > 0 ? 1 : -1); moorings.push_back(m); }
        for (const auto& h : v->stands.rides) { const int r = ride_number(h.name); if (r >= 0) home(r); } for (int i = 0; i < kPlayers; ++i) { people[static_cast<std::size_t>(i)].part = i; people[static_cast<std::size_t>(i)].role = cast::part(i).role; }
        rail.place(3750, false); rail.t.speed = 9;                                                                     // the train reaches the station a minute or two after the start
    }

    // ------------------------------------------------------------------ where things are
    bool pose(int r, Pose& p) const {
        if (r < 0 || static_cast<std::size_t>(r) >= rides()) return false; const int i = rail.index(r); if (i >= 0) { p = rail.pose(static_cast<std::size_t>(i)); return true; }
        const int c = traffic.index(r); if (c >= 0) { p = traffic.car[static_cast<std::size_t>(c)].pose(routes, sheet(r)); return true; } if (mach(r).there) { p = model_pose(sheet(r), mach(r).b); return true; }
        const auto f = fixed.find(r); if (f == fixed.end()) return false; p = f->second; return true;
    }
    V3 velocity(int r) const { const int i = rail.index(r); if (i >= 0) return rail.speed(static_cast<std::size_t>(i)); const int c = traffic.index(r); if (c >= 0) return traffic.car[static_cast<std::size_t>(c)].velocity(routes); return mach(r).there ? mach(r).b.speed : V3(); }
    double speed(int r) const { return length(velocity(r)); }
    V3 world(const Stand& s, const V3& up = V3()) const { Pose p; return s.ride >= 0 && pose(s.ride, p) ? from_ride(p, s.at + up) : s.at + up; }
    static double heading(const Pose& p) { return yaw_of(p.forward); }
    V3 look(const Stand& s) const { const double c = std::cos(s.pitch); const V3 d(std::sin(s.yaw) * c, std::cos(s.yaw) * c, std::sin(s.pitch)); Pose p; return s.ride >= 0 && pose(s.ride, p) ? p.forward * d.y - p.left * d.x + p.up * d.z : d; }
    static double tall(const Stand& s) { if (s.seat >= 0 && s.ride >= 0 && static_cast<std::size_t>(s.seat) < sheet(s.ride).seats.size()) return sheet(s.ride).seats[static_cast<std::size_t>(s.seat)].eye; return s.act == Act::Crouch ? 1.05 : s.act == Act::Swim ? 1.55 : 1.66; }
    /// from the place of somebody to the eyes
    static V3 above(const Stand& s) { V3 o(0, 0, tall(s)); if (s.seat >= 0 && s.ride >= 0 && static_cast<std::size_t>(s.seat) < sheet(s.ride).seats.size()) { const Seat& q = sheet(s.ride).seats[static_cast<std::size_t>(s.seat)]; o = o + yaw_forward(q.yaw) * q.ahead; } return o; }
    bool taken(int r, int k) const { if (mates::kept(*this, r, k)) return true; if (sheet(r).kind == RideKind::Coach && full[static_cast<std::size_t>(r)][static_cast<std::size_t>(k)]) return true; if (sheet(r).name == "post_bus" && k == 0) return true; for (const Person& p : people) if (p.here && ((p.s.ride == r && p.s.seat == k) || (p.ride == r && p.seat == k))) return true; return false; }
    /// is a car or boat moved by this computer?
    bool mine(int r) const { const Machine& m = mach(r); return m.driver == me ? own().s.ride == r : host && m.driver < 0; }
    void bang(const std::string& n, const V3& at, double loud = 1, double pitch = 1, double near = 3, double far = 160, bool head = false) { Bang b; b.key = (static_cast<std::uint64_t>(me + 1) << 40) + ++count; b.sound = n; b.at = at; b.loud = loud; b.pitch = pitch; b.near = near; b.far = far; b.until = clock + .6; b.head = head; bangs.push_back(b); }

    /// a car or a boat goes back to where it belongs
    void home(int r) {
        for (const auto& h : v->stands.rides) if (h.name == sheet(r).name) { put(r, h.at, h.yaw); return; }
    }
    void put(int r, const V3& at, double yaw) {
        Machine& m = mach(r); if (m.driver >= 0 && host) free_seat(m.driver); traffic.remove(r); fixed.erase(r); m = Machine(); m.there = true; m.d.make(sheet(r)); m.d.park(); if (sheet(r).kind == RideKind::Boat) { m.moored = true; m.berth = at; m.yaw = yaw; m.b = body_at(sheet(r), floating(sheet(r), lake, at.x, at.y, yaw, .145, clock)); m.d.body = m.b; return; }
        double z = at.z; const Touch t = v->world.down(at + V3(0, 0, 1.6), 6); if (t.ok) z = at.z + 1.6 - t.t; m.d.put(level_pose({at.x, at.y, z + .06}, yaw)); m.b = m.d.body;
    }
    bool room(int r, const V3& at) const { for (const MovingBox& b : boxes) if (b.id != r && std::hypot(b.at.at.x - at.x, b.at.at.y - at.y) < std::hypot(b.half.x, b.half.y) + sheet(r).half.y && std::abs(b.at.at.z - at.z) < b.half.z + 3) return false; return true; }
    /// a car goes back onto the road beside it, where nobody else stands
    void roadside(int r) {
        Machine& m = mach(r); const Pose here = v->road(m.b.at, m.b.turn.turn({1, 0, 0})); Pose best; bool found = false;
        for (const double k : {0., 8., -8., 16., -16., 24., -24., 32., -32., 40., -40.}) { Pose p = k == 0 ? here : v->road(here.at + here.forward * k, here.forward); p.at = p.at - p.left * 1.42 + p.up * .25; if (!found) best = p; found = true; if (room(r, p.at)) { best = p; break; } }
        m.d.put(best); m.b = m.d.body; m.held = 0;
    }
    /// a boat that sits on the bank goes into the nearest water that carries it, with the bow away from the land
    void off_the_bank(int r) {
        Machine& m = mach(r); const auto carries = [&](double x, double y) { const Touch t = v->world.down({x, y, lake.level + 4}, 40); return t.ok && t.at.z < lake.level - .9 && y > 1800; };
        for (double d = 3; d < 60; d += 3) for (int i = 0; i < 16; ++i) {
            const double a = i * kPi / 8, x = m.b.at.x + d * std::sin(a), y = m.b.at.y + d * std::cos(a); bool ok = room(r, {x, y, lake.level}); for (int k = 0; k < 9 && ok; ++k) ok = carries(x + 2.4 * (k % 3 - 1), y + 2.4 * (k / 3 - 1));
            if (ok) { m.d.put(floating(sheet(r), lake, x, y, a, .145, clock)); m.b = m.d.body; m.held = m.sunk = 0; return; }
        }
    }

    /// boats that nobody drives: they follow the waves, the sails go round
    void float_boats() {
        const V3 e = eye(); for (Mooring& m : moorings) { V3 at = m.berth; double yaw = m.yaw; if (std::abs(m.round) > 0) { const double a = clock * 2.1 / m.round; const V3 f = yaw_forward(yaw), r(f.y, -f.x, 0); at = m.berth + r * m.round * (1 - std::cos(a)) + f * m.round * std::sin(a); yaw += a; } if (length(at - e) > 900) { m.at = level_pose({at.x, at.y, lake.level}, yaw); } else m.at = floating(m.s, lake, at.x, at.y, yaw, m.model[0] == 's' ? 0 : .145, clock); if (std::abs(m.round) > 0) { const double h = .10 + .10 * lake.wind; m.at.up = unit(m.at.up - m.at.left * h); m.at.left = cross(m.at.up, m.at.forward); } }
    }
    void find_boxes() {
        boxes.clear(); for (const Mooring& m : moorings) if (std::abs(m.round) <= 0) { MovingBox b; b.at = m.at; b.at.at = from_ride(m.at, m.s.mid); b.half = m.s.half; boxes.push_back(b); } for (int r = 0; r < static_cast<int>(rides()); ++r) { Pose p; if (!pose(r, p)) continue; if (const int i = rail.index(r); i >= 0) p = rail.calm(static_cast<std::size_t>(i)); const RideSheet& s = sheet(r); MovingBox b; b.id = r; b.at = p; b.at.at = from_ride(p, s.mid); b.half = s.half; b.speed = velocity(r); if (mach(r).there) { b.spin = mach(r).b.spin; b.mass = s.mass(); } boxes.push_back(b); }
        for (std::size_t i = 0; i < v->things.things.size() && i < moved.size(); ++i) { const Thing& t = v->things.things[i]; if (t.boxes.empty() || !t.on.empty() || !there(t)) continue; const Pose p = t.pose(moved[i]); if (nearest_player(p.at) > 60) continue; for (const Thing::Box& k : t.boxes) { MovingBox b; b.id = -2; b.at = p; b.at.at = from_ride(p, k.at); b.half = k.half; boxes.push_back(b); } }      // gates and doors of the story
    }
    /// is there room for a person?
    bool roomy(const V3& at) const {
        bool ok = true; v->world.touching(at + V3(0, 0, .62), at + V3(0, 0, 1.5), .24, [&](const V3&, const V3&, const V3&, Ground) { ok = false; }); if (!ok) return false; for (const MovingBox& b : boxes) { const V3 q = to_ride(b.at, at + V3(0, 0, .9)); if (std::abs(q.x) < b.half.x + .22 && std::abs(q.y) < b.half.y + .22 && std::abs(q.z) < b.half.z + .6) return false; } return true;
    }
    /// ground under a point, not too far from the height that is wanted
    bool ground(const V3& w, double most, V3& out) const { const Touch t = v->world.down(w + V3(0, 0, most), 2 * most); if (!t.ok || t.n.z < .6) return false; out = V3(w.x, w.y, w.z + most - t.t); return true; }
    /// where somebody can stand who gets out
    bool beside(int r, int k, V3& out) const {
        Pose p; if (!pose(r, p)) return false; const RideSheet& s = sheet(r); std::vector<V3> c; const V3 d = s.seats[static_cast<std::size_t>(k)].door;
        if (s.kind == RideKind::Boat) { for (const double far : {.7, 1.3, 2., 2.8}) for (int i = 0; i < 12; ++i) { const double a = i * kPi / 6; c.push_back({std::sin(a) * (s.half.x + far), std::cos(a) * (s.half.y * .7 + far), .5}); } }
        else { for (const double m : {1., -1.}) for (const double y : {0., -.9, .9}) { c.push_back({d.x * m, d.y + y, 0}); c.push_back({d.x * m * 1.3, d.y + y, 0}); } if (s.kind == RideKind::Car) { c.push_back({0, -s.half.y - .6, 0}); c.push_back({0, s.half.y + .6, 0}); } }
        for (const V3& q : c) { const V3 w = from_ride(p, q); V3 g; if (!ground(w, s.kind == RideKind::Car ? 1.2 : 1.7, g)) continue; if (s.kind == RideKind::Boat && g.z < v->water.at(g, lake, clock).surface - .5) continue; if (!roomy(g)) continue; out = g; return true; }
        if (s.kind != RideKind::Boat) return false; const V3 w = from_ride(p, {s.half.x + .55, 0, 0}); out = V3(w.x, w.y, lake.height(w.x, w.y, clock) - 1.4); return true;
    }
    int free_seat_near(int r, const V3& at, double most) const { const auto& s = sheet(r).seats; int o = -1; double best = most; for (std::size_t k = 0; k < s.size(); ++k) { const double d = std::hypot(s[k].at.x - at.x, s[k].at.y - at.y); if (d < best && !taken(r, static_cast<int>(k))) { best = d; o = static_cast<int>(k); } } return o; }

    // ------------------------------------------------------------------ sitting down and getting up
    void set_view(double world_or_ride_yaw, double pitch = 0) { base = now.yaw - world_or_ride_yaw; (void)pitch; }
    /// the picture does not jump: it swings to the new place
    template <class F> void softly(F&& change) { const V3 a = eye(); const double y = look_yaw(); change(); const V3 b = eye(); if (length(a - b) < 3.2) { swing += a - b; swing_yaw += turn_between(look_yaw(), y); } else { swing = V3(); swing_yaw = 0; } }
    V3 eye() const { const Stand& s = own().s; Pose p; const bool in = s.ride >= 0 && pose(s.ride, p); if (s.seat >= 0) { const V3 q = s.at + above(s); return in ? from_ride(p, q) : q; } const V3 q(walk.at.x, walk.at.y, walk.view_set ? walk.eyes() : walk.at.z + walk.eye); return in ? from_ride(p, q) : q; }
    double look_yaw() const { return yaw_of(look(own().s)); }
    void sit(int r, int k) {
        softly([&] { Stand& s = own().s; const Seat& q = sheet(r).seats[static_cast<std::size_t>(k)]; s.ride = r; s.seat = k; s.at = q.at; set_view(q.yaw); s.yaw = q.yaw; walk.view_set = false; }); waits = false; own().ride = r; own().seat = k; camera = 0; sat_at = clock;
        if (sheet(r).seats[static_cast<std::size_t>(k)].drives) { if (mach(r).there) { Machine& m = mach(r); m.driver = me; m.d.body = m.b; m.d.wake(); m.moored = mates::tied_up(*this, r); m.parked = length(m.b.speed) < .3; m.trail.clear(); } else if (r == 0) { own().train = rail.t.hands; own().train.emergency = false; air = 0; if (host) rail.driver = me; } }
        const RideKind kind = sheet(r).kind; V3 e = eye(); if (kind == RideKind::Car) bang("car_door", e, .7); else if (kind == RideKind::Coach) bang("land_1", e, .3);
    }
    /// gets up; at: the feet afterwards, in the vehicle if stays, else in the valley
    void rise(bool stays, const V3& at) {
        softly([&] { Person& p = own(); const int r = p.s.ride, k = p.s.seat; const double y = look_yaw(); if (r >= 0 && k >= 0) { leave(r, k); tell_rise(r, k); } if (!stays) p.s.ride = -1; p.s.seat = -1; p.s.at = walk.at = at; walk.speed = V3(); walk.view_set = false; walk.crouched = walk.swims = false; walk.ground = true; Pose q; const double ride_yaw = stays && pose(p.s.ride, q) ? heading(q) : 0; set_view(y - ride_yaw); p.s.yaw = y - ride_yaw; }); camera = 0;
        own().ride = own().seat = -1;
    }
    void tell_rise(int r, int k) { if (host || !send) return; Ask a; a.what = Wish::Rise; a.ride = r; a.seat = k; a.b = mach(r).there ? mach(r).b : Body(); send(a); }
    /// a seat becomes free; whoever drove lets go
    void leave(int r, int k) {
        if (!sheet(r).seats[static_cast<std::size_t>(k)].drives) return; if (r == 0) { if (host && rail.driver == me) rail.driver = -1; return; } Machine& m = mach(r); if (m.driver != me) return; m.driver = -1; m.horn = false; if (host) { m.d.park(); return; }
        m.trail.clear(); m.trail.add(clock, m.b, clock);
    }
    /// host: somebody else has got up or has left
    void free_seat(int who) { Person& p = people[static_cast<std::size_t>(who)]; const int r = p.ride; if (r >= 0 && p.seat >= 0 && sheet(r).seats[static_cast<std::size_t>(p.seat)].drives) { if (r == 0) { if (rail.driver == who) rail.driver = -1; } else if (mach(r).driver == who) { Machine& m = mach(r); m.driver = -1; m.horn = false; m.d.body = m.b; m.d.wake(); m.d.park(); } } p.ride = p.seat = -1; p.mate = MateHands(); }
    /// host: may this person have the seat? Gives it if so
    bool grant(int who, int r, int k) {
        if (r < 0 || static_cast<std::size_t>(r) >= rides() || k < 0 || static_cast<std::size_t>(k) >= sheet(r).seats.size()) return false; Pose p; if (!pose(r, p) || !plot.may_enter(sheet(r).name)) return false; Person& q = people[static_cast<std::size_t>(who)]; if (mates::kept(*this, r, k)) return false;
        for (int i = 0; i < kPlayers; ++i) { const Person& o = people[static_cast<std::size_t>(i)]; if (i != who && o.here && ((o.ride == r && o.seat == k) || (o.s.ride == r && o.s.seat == k))) return false; } if ((sheet(r).kind == RideKind::Coach && full[static_cast<std::size_t>(r)][static_cast<std::size_t>(k)]) || (sheet(r).name == "post_bus" && k == 0) || (r == 0 && k == 0 && !rail.lent)) return false;
        if (length(world(q.s) - from_ride(p, sheet(r).seats[static_cast<std::size_t>(k)].at)) > 14) return false; free_seat(who); q.ride = r; q.seat = k; if (sheet(r).seats[static_cast<std::size_t>(k)].drives) { if (r == 0) { rail.driver = who; q.train = rail.wish = rail.t.hands; } else { mach(r).driver = who; mach(r).moored = mates::tied_up(*this, r); mach(r).trail.clear(); } } return true;
    }
    void ask_seat(int r, int k) { if (host) { if (grant(me, r, k)) sit(r, k); return; } if (waits || !send) return; Ask a; a.what = Wish::Sit; a.ride = r; a.seat = k; waits = true; send(a); }

    // ------------------------------------------------------------------ what the keys do now
    /// the door of a coach near a place in it: its number in the list of the sheet, -1 none
    static int door(int r, const V3& at) { const RideSheet& c = sheet(r); for (std::size_t k = 0; k < c.doors.size(); ++k) if (std::abs(at.y - c.doors[k].y) < .8 && (!c.seats.empty() || c.doors[k].side * at.x > -.1)) return static_cast<int>(k); return -1; }
    /// which vehicle of the train is behind the end of a coach: at the end where y grows (up) or shrinks. -1: none
    int next_coach(int r, bool up) const { const int i = rail.index(r); if (i < 0) return -1; const int j = (rail.back[static_cast<std::size_t>(i)] != 0) == up ? i + 1 : i - 1; return j >= 0 && static_cast<std::size_t>(j) < rail.ride.size() ? j : -1; }
    bool step_off(int r, int k, V3& out) const { Pose p; if (!pose(r, p) || speed(r) > .3) return false; const Door& d = sheet(r).doors[static_cast<std::size_t>(k)]; for (const double x : {1.95, 2.3}) { const V3 w = from_ride(p, {d.side * x, d.y, .1}); if (ground(w, 1.5, out) && out.z < w.z + 1.25) { bool ok = true; v->world.touching(out + V3(0, 0, .7), out + V3(0, 0, 1.5), .2, [&](const V3&, const V3&, const V3&, Ground) { ok = false; }); if (ok) return true; } } return false; }
    /// what the key does: the story first, then doors, vehicles and seats, and where there is nothing of all that one can say hello to somebody. In a coach and in the cab there is a seat everywhere: there he who is looked at straight comes before it
    Offer by_use() const {
        Offer o = by_need(); if (goes || waits || own().s.seat >= 0) return o; const bool seat = o.what == Do::Sit && own().s.ride >= 0 && (sheet(own().s.ride).kind == RideKind::Coach || (sheet(own().s.ride).kind == RideKind::Engine && o.seat > 0)); if (!seat && (o.what != Do::None || !o.hint.empty())) return o; const Plot::Usable h = plot.hello(me); if (h.place.empty() || (seat && h.far > 1.9)) return o;
        Offer t; t.what = Do::Use; t.place = h.place; t.hint = h.hint; return t;
    }
    Offer by_need() const {
        const Stand& s = own().s; Offer o; if (goes || waits || plot.talks(me)) return o; const auto give = [&](Do d, const std::string& hint, int r = -1, int k = -1, const V3& at = V3()) { o.what = d; o.hint = hint; o.ride = r; o.seat = k; o.at = at; return o; };
        const auto u = plot.usable(me); if (!u.empty()) { o.place = u[0].place; return give(Do::Use, u[0].hint); }
        if (s.seat >= 0) {
            const RideSheet& c = sheet(s.ride); if (c.kind == RideKind::Coach) return give(Do::Rise, "Stand up", s.ride, s.seat, V3(0, c.seats[static_cast<std::size_t>(s.seat)].at.y, kCoachFloor));
            if (c.kind == RideKind::Engine) { if (s.seat == 0) return give(Do::Rise, "Leave the driver's seat", 0, taken(0, 1) ? 2 : 1); if (s.seat > 2) { for (int k = 1; k < 3; ++k) if (!taken(0, k)) return give(Do::Sit, "To the driver's cab", 0, k); return o; } return rail.lent && !taken(0, 0) && rail.driver < 0 ? give(Do::Sit, "Take the driver's seat", 0, 0) : o; }
            if (c.name == "post_bus") { if (speed(s.ride) > .3) return give(Do::Halt, "Ask the driver to stop", s.ride); } else if (speed(s.ride) > 2.5) return o; if (s.seat == 0 && mach(s.ride).there && mach(s.ride).held > 3) return give(Do::Free, c.kind == RideKind::Boat ? "Push the boat into the water" : "Back onto the road", s.ride); V3 at; return beside(s.ride, s.seat, at) ? give(Do::Off, "Get out", s.ride, s.seat, at) : o;
        }
        if (s.ride >= 0) {
            const int d = door(s.ride, walk.at); V3 at; if (d >= 0 && step_off(s.ride, d, at)) return give(Do::Off, sheet(s.ride).seats.empty() ? "Climb out" : "Get off the train", s.ride, -1, at); for (const bool up : {true, false}) { if ((up ? walk.at.y : -walk.at.y) < 8.0) continue; const int j = next_coach(s.ride, up); if (j < 0) continue; if (j == 0) { for (const int k : {3, 4}) if (!taken(0, k)) return give(Do::Sit, "Into the engine", 0, k); continue; } const int n = rail.ride[static_cast<std::size_t>(j)]; if (sheet(n).name.compare(0, 6, "coach_") == 0) { const bool same = (rail.back[static_cast<std::size_t>(j)] != 0) == (rail.back[static_cast<std::size_t>(rail.index(s.ride))] != 0); return give(Do::Coach, "Into the next coach", n, -1, V3(0, up == same ? -8.5 : 8.5, kCoachFloor)); } }
            const auto& all = sheet(s.ride).seats; double best = 1.15; int seat = -1; const V3 f = yaw_forward(s.yaw); for (std::size_t k = 0; k < all.size(); ++k) { V3 q = all[k].at - walk.at; q.z = 0; const double n = length(q), w = n - .35 * dot(f, q) / std::max(n, .1); if (n < 1.25 && w < best && !taken(s.ride, static_cast<int>(k))) { best = w; seat = static_cast<int>(k); } } return seat >= 0 ? give(Do::Sit, "Sit down", s.ride, seat) : o;
        }
        double best = 1e9; for (int r = 0; r < static_cast<int>(rides()); ++r) {
            Pose p; if (!pose(r, p) || length(p.at - walk.at) > 14 || speed(r) > (sheet(r).kind == RideKind::Boat ? 1.6 : .4)) continue; const RideSheet& c = sheet(r); if (c.seats.empty() && c.doors.empty()) continue;
            if (c.kind == RideKind::Coach) { for (std::size_t k = 0; k < c.doors.size(); ++k) { V3 at; if (!step_off(r, static_cast<int>(k), at)) continue; const double d = length(at - walk.at); if (d < 1.5 && d < best) { best = d; give(Do::On, c.seats.empty() ? "Climb into " + c.title : "Get on the train", r, static_cast<int>(k), V3(c.doors[k].side * .5, c.doors[k].y, c.floor)); } } continue; }
            const V3 q = to_ride(p, walk.at); if (c.kind == RideKind::Engine) { for (const int k : {3, 4, 1, 2}) { const V3& e = c.seats[static_cast<std::size_t>(k)].door; const double d = std::hypot(e.x - q.x, e.y - q.y); if (d < 1.3 && d < best && std::abs(q.z) < 1.6 && !taken(0, k)) { best = d; give(Do::Sit, "Get into the engine", 0, k); } } continue; }
            const V3 gap(std::max(std::abs(q.x) - c.half.x, 0.), std::max(std::abs(q.y) - c.half.y, 0.), 0); const double d = length(gap); if (d > (c.kind == RideKind::Boat ? 2.0 : 1.4) || std::abs(q.z) > 2.2 || d > best) continue; if (!plot.may_enter(c.name)) { best = d; give(Do::None, c.title + " is locked"); o.hint[0] = static_cast<char>(std::toupper(static_cast<unsigned char>(o.hint[0]))); continue; }
            int seat = -1; if (c.name == "post_bus") { if (q.x > 0 && std::abs(q.y - 3.15) < 1.5) for (std::size_t k = 1; k < c.seats.size() && seat < 0; ++k) if (!taken(r, static_cast<int>(k))) seat = static_cast<int>(k); } else for (std::size_t k = 0; k < c.seats.size() && seat < 0; ++k) if (!taken(r, static_cast<int>(k))) seat = static_cast<int>(k);
            if (seat >= 0) { best = d; give(Do::Sit, (seat == 0 ? c.kind == RideKind::Boat ? "Take " : "Drive " : "Get into ") + c.title, r, seat); } else if (const mates::Kept* const w = mates::kept(*this, r)) { best = d; give(Do::None, std::string("The last seat is for ") + w->who); }
        }
        if (o.what == Do::None && o.hint.empty() && pinned > 14 && length(safe.at - walk.at) > 1.5) give(Do::Climb, "Climb out", -1, -1, safe.at);                    // a pool or a hole between rocks without a way out
        return o;
    }
    Offer by_back() const {
        const Stand& s = own().s; Offer o; if (goes || waits || s.seat < 0) return o; const RideSheet& c = sheet(s.ride); const auto give = [&](Do d, const std::string& hint, int r, int k, const V3& at) { o.what = d; o.hint = hint; o.ride = r; o.seat = k; o.at = at; return o; };
        if (c.kind == RideKind::Coach) return give(Do::Rise, "Stand up", s.ride, s.seat, V3(0, c.seats[static_cast<std::size_t>(s.seat)].at.y, kCoachFloor)); if (c.kind != RideKind::Engine) { V3 at; if (speed(s.ride) > 2.5 || !beside(s.ride, s.seat, at)) return o; return give(Do::Off, "Get out", s.ride, s.seat, at); }
        if (s.seat == 0) return give(Do::Rise, "Leave the driver's seat", 0, taken(0, 1) ? 2 : 1, V3()); V3 at; if (speed(0) < .3 && beside(0, s.seat, at)) return give(Do::Off, "Get out", 0, s.seat, at); if (rail.ride.size() > 1 && sheet(rail.ride[1]).name.compare(0, 6, "coach_") == 0) return give(Do::Coach, "Into the coach", rail.ride[1], -1, V3(0, rail.back[1] ? -8.8 : 8.8, kCoachFloor)); return o;
    }
    /// the doors of the coaches open by themselves when somebody is near: they are heard in gl_stage.h
    void act(const Offer& o) {
        switch (o.what) {
            case Do::Use: if (host) plot.use(me, o.place); else if (send) { Ask a; a.what = Wish::Use; a.place = o.place; send(a); } break;
            case Do::Sit: ask_seat(o.ride, o.seat); break;
            case Do::Rise: if (o.ride == 0) ask_seat(0, o.seat); else rise(true, o.at); break;
            case Do::Off: if (sheet(o.ride).kind == RideKind::Car) bang("car_door", o.at, .7); else if (sheet(o.ride).kind == RideKind::Coach) bang("step_metal_1", o.at, .6); step_out(o.at); break;
            case Do::On: bang("step_metal_1", walk.at, .6); step_in(o.ride, o.at, -sheet(o.ride).doors[static_cast<std::size_t>(o.seat)].side * kPi / 2); break;
            case Do::Coach: bang("step_metal_2", eye(), .4); step_in(o.ride, o.at, o.at.y < 0 ? 0 : kPi); break;
            case Do::Halt: if (host) { const int i = traffic.index(o.ride); if (i >= 0) traffic.car[static_cast<std::size_t>(i)].halt = 1; } else if (send) { Ask a; a.what = Wish::Halt; a.ride = o.ride; send(a); } break;
            case Do::Climb: pinned = 0; go(safe); break;
            case Do::Free: black = 1; if (sheet(o.ride).kind == RideKind::Boat) off_the_bank(o.ride); else roadside(o.ride); bang("land_1", mach(o.ride).b.at, .4); break;
            default: break;
        }
    }
    void step_out(const V3& at) { if (own().s.seat >= 0) { rise(false, at); return; } softly([&] { Stand& s = own().s; const double y = look_yaw(); s.ride = -1; s.at = walk.at = at; walk.speed = V3(); walk.view_set = false; walk.ground = true; set_view(y); s.yaw = y; }); }
    void step_in(int r, const V3& at, double yaw) { if (own().s.seat >= 0) { const int was_ = own().s.ride; if (was_ >= 0) rise(true, own().s.at); } softly([&] { Stand& s = own().s; s.ride = r; s.seat = -1; s.at = walk.at = at; walk.speed = V3(); walk.view_set = false; walk.crouched = walk.swims = false; walk.ground = true; set_view(yaw); s.yaw = yaw; }); }

    // ------------------------------------------------------------------ the own body
    /// somebody is put somewhere: the picture goes black for a moment
    void go(const Stand& s) { to = s; goes = true; }
    void hurt() { if (goes) return; bang("land_3", eye(), .8, 1, 3, 40, true); shake = 1; Stand t = safe; if (deep > .5 && flood() >= 0) if (const Spot* s = v->places.find("siding_end")) { t = Stand(); t.at = s->at; t.yaw = s->yaw; free_place(s->at, me, t.at); } go(t); }                     // the water in the gallery carries everybody back to the siding
    void arrive() {
        goes = false; Person& p = own(); if (p.s.seat >= 0 && p.s.ride >= 0) { leave(p.s.ride, p.s.seat); tell_rise(p.s.ride, p.s.seat); } swing = V3(); swing_yaw = 0; fall = 0; if (host) free_seat(me); if (to.seat >= 0) { own().s.ride = to.ride; own().s.at = sheet(to.ride).seats[static_cast<std::size_t>(to.seat)].at; if (!host || grant(me, to.ride, to.seat)) { sit(to.ride, to.seat); swing = V3(); swing_yaw = 0; return; } { V3 g; if (sheet(to.ride).kind == RideKind::Car && beside(to.ride, to.seat, g)) { to.ride = -1; to.at = g; } } to.seat = -1; }
        p.s.ride = to.ride; p.s.seat = -1; p.s.at = walk.at = to.at; walk.speed = V3(); walk.view_set = false; walk.ground = true; walk.fell = 0; walk.crouched = walk.swims = false; set_view(to.yaw); p.s.yaw = to.yaw; rail_at = 1e30; p.ride = p.seat = -1;
    }
    WaterLook water(const V3& p) const {
        WaterLook o = v->water.at(p, lake, clock); for (std::size_t i = 0; i < v->things.things.size() && i < moved.size(); ++i) { const Thing& t = v->things.things[i]; if (t.wet.empty() || !there(t)) continue; const double z = t.pose(moved[i]).at.z; if (z < p.z - 40 || z > p.z + 8) continue; for (const Thing::Area& a : t.wet) if (p.x > a.x0 && p.x < a.x1 && p.y > a.y0 && p.y < a.y1) { o.surface = z; o.flow = V3(); } } return o;
    }
    void live(double dt) {
        Person& p = own(); Stand& s = p.s; p.mate = MateHands(); if (plot.talks(me) && clock - sat_at < 12) sat_at += dt; const auto press = [](bool a, bool b) { return a && !b; }; const double keep = std::exp(-dt / .11); swing = swing * keep; swing_yaw *= keep; shake *= std::exp(-dt / .3); if (const double c = credits(); c >= 0) { black = c < 1.7 ? std::max(black, soft(0, 1.6, c)) : c < 2.4 ? 1 : std::max(1 - soft(2.4, 4, c), soft(kCredits - 1.7, kCredits - .2, c)); if (goes && black >= 1) arrive(); use_ = back_ = Offer(); s.speed = 0; return; }                                     // the end of the story: nobody has anything to do
        if (goes) { black += dt / .3; if (black >= 1) { black = 1; arrive(); } } else black = std::max(0., black - dt / .9); if (hold > 0) { hold -= dt; black = 1; }
        Pose q; if (s.ride >= 0 && !pose(s.ride, q)) { Stand n; n.at = safe.at; n.yaw = safe.yaw; s.ride = s.seat = -1; walk.at = s.at = safe.at; p.ride = p.seat = -1; }                                     // the vehicle does not exist any more
        head(dt); s.yaw = std::remainder(now.yaw - base + (behind ? kPi : 0), 2 * kPi); s.pitch = clamp(now.pitch, -1.5, 1.5); if (press(now.lamps, was.lamps)) { if (s.seat >= 0 && mach(s.ride).there && mach(s.ride).driver == me) mach(s.ride).lamps = !mach(s.ride).lamps; else s.lamp = !s.lamp; bang("switch_click", eye(), .5); }
        if (press(now.camera, was.camera)) camera = s.seat >= 0 ? (camera + 1) % 3 : 0; use_ = by_use(); back_ = by_back();
        if (use_.what == Do::Use && use_.place.compare(0, 6, "hello:") == 0) { hello_ = use_; hello_at = clock; } else if (use_.what == Do::None && use_.hint.empty() && clock >= hello_at && clock - hello_at < .3 && !plot.talks(me) && !plot.aside(me) && !goes && !plot.waits(me)) use_ = hello_;          // whoever walks is hidden for a moment now and then: the words do not flicker
        if (plot.talks(me)) { if (press(now.next, was.next) || press(now.use, was.use)) { if (host) plot.next(me); else if (send) { Ask a; a.what = Wish::Next; send(a); } } if (now.answer > 0 && was.answer != now.answer) { if (host) plot.answer(me, now.answer - 1); else if (send) { Ask a; a.what = Wish::Answer; a.number = now.answer - 1; send(a); } } }
        else if (press(now.use, was.use) && (use_.what != Do::None || !plot.aside(me))) act(use_); else if (press(now.back, was.back)) act(back_);
        else if (plot.aside(me)) { if (press(now.next, was.next) || press(now.use, was.use)) { if (host) plot.next(me); else if (send) { Ask a; a.what = Wish::Next; send(a); } } if (now.answer > 0 && was.answer != now.answer) { if (host) plot.answer(me, now.answer - 1); else if (send) { Ask a; a.what = Wish::Answer; a.number = now.answer - 1; send(a); } } }          // small talk never takes the key away from anything
        if (s.seat >= 0) { const Seat& c = sheet(s.ride).seats[static_cast<std::size_t>(s.seat)]; s.at = c.at; s.speed = 0; s.act = c.drives ? Act::Drive : c.stands ? Act::Stand : Act::Sit; walk.view_set = false; walk.at = s.at; p.mate.sand = now.sand; p.mate.horn = now.horn; p.mate.brake = now.emergency; p.mate.bail = now.hand_brake; p.mate = mates::may(sheet(s.ride), s.seat, p.mate); if (s.ride == 0 && s.seat == 0) drive_train(dt); gait.move(0, 1, 0, 0, dt); remember(dt); return; }
        WalkHands w; w.ahead = clamp(now.ahead, -1, 1); w.side = clamp(now.side, -1, 1); w.yaw = s.yaw; w.run = now.run; w.jump = now.jump; w.crouch = now.crouch; if (goes) w = WalkHands(); const bool stood = walk.ground; const double falling = -walk.speed.z, walked = walk.walked;
        walk.radius = s.ride >= 0 ? .17 : .26; if (s.ride >= 0) { w.run = false; const RideSheet& c = sheet(s.ride); const bool old = c.seats.empty(); walk.move(old ? v->mail : v->coach, w, dt);                        // the aisle between the seats is narrow: one turns the shoulders
            const double far = old ? 1.15 : 1.05; if (std::abs(walk.at.x) > far) {                                  // out through the door, if it is open: the train stands and there is something to step onto
                const int d = door(s.ride, walk.at); V3 at; if (d >= 0 && c.doors[static_cast<std::size_t>(d)].side * walk.at.x > 0 && step_off(s.ride, d, at)) { if (std::abs(walk.at.x) > 1.18) step_out(at); } else { walk.at.x = clamp(walk.at.x, -far, far); walk.speed.x = 0; } }
            if (s.ride >= 0) { cross_over(); if (walk.at.z < c.floor - .5 || walk.at.z > c.floor + 1.2 || std::abs(walk.at.x) > 1.3) { walk.at = V3(0, clamp(walk.at.y, .55 - c.end, c.end - .55), c.floor); walk.speed = V3(); } } }
        else { walk.move(v->world, w, dt, [this](const V3& c) { return water(c); }); push_away(dt); if (walk.ground && !stood) { if (walk.fell > 8) hurt(); else if (walk.fell > 2.5) shake = std::max(shake, walk.fell / 8); } if (!stood && walk.swims && falling > 6) bang("splash", walk.at, clamp(falling / 14, .3, 1)); fall = walk.ground || walk.swims ? 0 : fall + dt; if (walk.at.z < -80 || fall > 9 || (fall > .7 && std::floor(fall * 4) != std::floor((fall - dt) * 4) && !v->world.down(walk.at + V3(0, 0, 1), 2000).ok)) hurt();      // nothing below any more: whoever got under the world comes back to where he stood
            const double top = walk.at.z + walk.tall() - .14; under = walk.depth > 0 && water(walk.at).surface > top ? under + dt : 0; if (under > (deep > .5 ? 3 : 20)) { under = 0; hurt(); } }
        if (s.ride >= 0 || std::hypot(walk.at.x - pinned_at.x, walk.at.y - pinned_at.y) > 3.5) { pinned = 0; pinned_at = walk.at; } else if (std::abs(w.ahead) + std::abs(w.side) > .3) pinned += dt;                    // pinned: seconds that somebody walks and gets nowhere
        s.at = walk.at; s.speed = std::hypot(walk.speed.x, walk.speed.y); s.act = walk.swims ? Act::Swim : !walk.ground ? Act::Fall : walk.crouched ? Act::Crouch : s.speed > 2.4 ? Act::Run : s.speed > .15 ? Act::Walk : Act::Stand; steps(dt); if (walk.ground && !stood && !goes) { touch_down(walk.fell); walk.fell = 0; } gait.move(std::max(walk.walked - walked, 0.), stride(), clamp((walk.walked - own().legs) / stride(), 0, 1), walk.ground && !walk.swims && !goes && !plot.talks(me) ? Gait::high(s.speed) : 0, dt); remember(dt);
    }
    /// from one coach into the next
    /// from one coach into the next one. Where none follows the glass door in the end wall (y 9.04) stays shut
    void cross_over() {
        Stand& s = own().s; const double stop = sheet(s.ride).seats.empty() ? sheet(s.ride).end - .25 : 8.84; for (const bool up : {true, false}) { const double y = up ? walk.at.y : -walk.at.y; if (y < stop) continue; const int j = next_coach(s.ride, up); const bool open = j > 0 && sheet(rail.ride[static_cast<std::size_t>(j)]).name.compare(0, 6, "coach_") == 0; if (!open || sheet(s.ride).seats.empty()) { walk.at.y = up ? stop : -stop; walk.speed.y = 0; continue; } if (y < kCoachEnd) continue;
            Pose a, b; const int r = rail.ride[static_cast<std::size_t>(j)]; if (!pose(s.ride, a) || !pose(r, b)) continue; const double turn = turn_between(heading(a), heading(b)); V3 q = to_ride(b, from_ride(a, walk.at)); q.z = walk.at.z; q.y = clamp(q.y, -kCoachEnd + .02, kCoachEnd - .02); const bool flip = std::abs(turn) > kPi / 2; walk.view += 0; walk.at = q; if (flip) { walk.speed.x = -walk.speed.x; walk.speed.y = -walk.speed.y; } base += turn; s.yaw = std::remainder(s.yaw - turn, 2 * kPi); s.ride = r; return; }
    }
    /// vehicles push whoever stands in their way, fast ones knock over
    void push_away(double dt) {
        (void)dt; const double h = walk.tall(); for (const MovingBox& b : boxes) {
            const V3 e = walk.at - b.at.at; if (std::abs(e.x) + std::abs(e.y) > 24 || std::abs(e.z) > 8) continue; const V3 q = to_ride(b.at, walk.at + V3(0, 0, h / 2)); const double dx = b.half.x + walk.radius - std::abs(q.x), dy = b.half.y + walk.radius - std::abs(q.y), dz = b.half.z + h / 2 - std::abs(q.z); if (dx <= 0 || dy <= 0 || dz <= .3) continue;
            const V3 n = dx < dy ? -b.at.left * (q.x < 0 ? -1. : 1.) : b.at.forward * (q.y < 0 ? -1. : 1.); const V3 flat = unit(V3(n.x, n.y, 0)); const double hit = dot(b.speed, flat); { const double far = std::min(dx < dy ? dx : dy, .6); const Touch wall = v->world.ray(walk.at + V3(0, 0, std::min(.6, h - .3)), flat, far + .1); if (wall.ok && !wall.back) { walk.at += flat * std::max(0., wall.t - .1); if (hit > 1) { hurt(); return; } } else walk.at += flat * far; }      // never through a wall; between a wall and something that moves nobody can stay
            const double k = dot(walk.speed, flat); if (k < 0) walk.speed -= flat * k; if (hit > 3.6) { hurt(); return; }
        }
    }
    /// metres of one step
    double stride() const { const Act a = own().s.act; return a == Act::Run ? 1.12 : a == Act::Crouch ? .55 : .74; }
    /// both feet come down after a jump or from a ledge. Whoever only walks down a step hears his steps
    void touch_down(double fell) { if (fell < .12 || fell > 8) return; gait.land(fell); own().legs = walk.walked; foot(clamp(.35 + .3 * fell, 0, .9)); bang(fell > 1.1 ? "land_2" : "land_1", eye() - V3(0, 0, 1.4), clamp(.2 + .45 * fell, 0, 1), .96 + .08 * ((dice >> 8) & 255) / 255., 1.5, 40); }
    /// The head of a driver. Looks back as long as the key is held; and whoever has turned his head at the wheel of a car or a boat and then leaves the mouse alone looks at the road again, a little into the bend. Never for a passenger, never in the train, never when standing or going backward
    void head(double dt) {
        const Stand& s = own().s; const bool seat = s.seat >= 0 && s.ride >= 0, back = now.behind && seat && !goes; if (back != behind) { behind = back; swing_yaw += back ? -kPi : kPi; } if (std::abs(now.yaw - yaw_seen) + std::abs(now.pitch - pitch_seen) > .008) { yaw_seen = now.yaw; pitch_seen = now.pitch; calm = 0; } else calm = back ? 0 : calm + dt;
        const Machine* const m = seat && s.seat == 0 && mach(s.ride).there && mach(s.ride).driver == me ? &mach(s.ride) : nullptr; if (!likes.follow || !m || calm < 1.5 || dot(m->b.speed, m->b.turn.turn({1, 0, 0})) < 10 / 3.6) { ease_back = 0; return; }
        ease_back = std::min(1., ease_back + dt / .35); const double y = std::remainder(now.yaw - base, 2 * kPi), want = clamp(-.45 * m->steer, -.2, .2); base += std::remainder(y - want, 2 * kPi) * (1 - std::exp(-dt * ease_back / .38));
    }
    void steps(double dt) {
        (void)dt; const Stand& s = own().s; if (s.speed < .3 || s.act == Act::Swim || s.act == Act::Fall) { own().legs = walk.walked; return; } if (walk.walked - own().legs < stride()) return; own().legs = walk.walked; foot(s.act == Act::Run ? .8 : s.act == Act::Crouch ? .2 : .5);
    }
    /// one foot comes down on what is there
    void foot(double loud) {
        const Stand& s = own().s;
        static const char* const kind[] = {"stone", "grass", "gravel", "asphalt", "stone", "wood", "metal", "snow", "forest", "mud"}; Ground g = s.ride >= 0 ? Ground::Wood : v->surface(walk.at, walk.kind); const std::string n = walk.depth > .06 ? "water" : kind[std::min<std::size_t>(static_cast<std::size_t>(g), 9)]; dice = dice * 1664525u + 1013904223u; bang("step_" + n + "_" + std::to_string(1 + (dice >> 16) % 5), eye() - V3(0, 0, 1.4), loud, .96 + .08 * ((dice >> 8) & 255) / 255., 1.5, 30);
    }
    /// the last place where nothing can happen to anybody
    void remember(double dt) {
        if ((tick -= dt) > 0 || goes) return; tick = 1; const Stand& s = own().s; if (s.ride >= 0) { if (sheet(s.ride).kind != RideKind::Boat && sheet(s.ride).kind != RideKind::Car) safe = s; return; } if (!walk.ground || walk.normal.z < .85 || walk.depth > .4) return;
        rail_at = v->rail.nearest(walk.at, rail_at, 60); const V3 d = walk.at - v->rail.at(rail_at); if (std::hypot(d.x, d.y) < 3 && std::abs(d.z) < 3) return; for (const MovingBox& b : boxes) if (b.id != -2 && length(b.at.at - walk.at) < 6) return; safe = s;
    }
    void drive_train(double dt) {
        TrainHands& t = own().train; const auto press = [](bool a, bool b) { return a && !b; }; const double k = clamp(now.lever + now.ahead + now.gas - now.brake, -1, 1); if (std::abs(k) < .05) notch = 0;
        if (notch == 0 && std::abs(k) >= .05) { const double a = t.lever; t.lever = clamp(a + k * dt * .42, -1, 1); if (a * t.lever < 0) { t.lever = 0; notch = 1; } }                                             // the lever stops at nothing: press again to go on
        air = clamp(air + now.air * dt * .6, 0, 1); t.air = now.hand_brake ? 1 : air; t.sand = now.sand; t.emergency = now.emergency; if (rail.tripped) t.lever = std::min(t.lever, 0.); t.current = true; if (press(now.change, was.change) && std::abs(rail.t.speed) < .3) { t.reverser = t.reverser > 0 ? -1 : 1; bang("lever_click", eye(), .8); } own().horn = now.horn; if (std::abs(k) >= .05 && press(true, std::abs(was.lever + was.ahead) >= .05)) bang("lever_click", eye(), .5);
    }

    // ------------------------------------------------------------------ cars and boats
    void shove(int r, const V3& at, const V3& impulse) { if (r < 0 || static_cast<std::size_t>(r) >= rides() || !mach(r).there) return; if (mine(r)) { mach(r).d.shoves.push_back({at, impulse}); if (mach(r).moored && length(impulse) > 40) { mach(r).moored = false; mach(r).d.body = mach(r).b; mach(r).d.wake(); } } else if (host) { if (push_on) push_on(mach(r).driver, r, at, impulse); } else if (send) { Ask a; a.what = Wish::Push; a.ride = r; a.at = at; a.impulse = impulse; send(a); } }
    std::function<void(int, int, const V3&, const V3&)> push_on;                                                       // host: a push for a car that a guest drives
    void machines(double dt) {
        for (int r = 0; r < static_cast<int>(rides()); ++r) {
            Machine& m = mach(r); if (!m.there) continue; const RideSheet& s = sheet(r); const bool hands_on = m.driver == me && own().s.ride == r && own().s.seat == 0;
            if (m.moored && !(hands_on && mates::casts_off(*this, r, now, dt))) { const Body b = body_at(s, floating(s, lake, m.berth.x, m.berth.y, m.yaw, .145, clock)); m.ease = std::min(1., m.ease + dt / 1.5); m.b = m.ease < 1 ? mix(m.from, b, soft(0, 1, m.ease), 0) : b; m.b.speed = m.b.spin = V3(); m.rpm = m.gas = 0; continue; }
            if (!mine(r)) { Body b; if (m.trail.at(clock, b)) m.b = b; if (s.kind == RideKind::Car) m.roll += dot(m.b.speed, m.b.turn.turn({1, 0, 0})) * dt / s.car.radius; continue; }
            if (hands_on) { const bool pad = std::abs(now.gas) + std::abs(now.brake) > .02; const double want = pad ? now.gas - now.brake : now.ahead; m.d.drive(want, std::abs(now.steer) > .02 ? now.steer : now.side, now.hand_brake || mates::still_parked(m, want), dt); if (std::hypot(m.b.at.x - m.held_at.x, m.b.at.y - m.held_at.y) > 1.2) { m.held = 0; m.held_at = m.b.at; } else if (std::abs(want) > .3 && !now.hand_brake && !m.dead && length(m.b.speed) < .5) m.held += dt; if (m.dead) { m.d.oars.gas = 0; m.d.hands.gas = 0; } m.horn = now.horn; } else m.d.park(); if (m.d.boat) m.d.oars.bail += mates::bailing(*this, r);
            std::vector<MovingBox> near; for (const MovingBox& b : boxes) if (b.id != r && !(b.id >= 0 && b.id == m.hit_by && clock < m.hit_until) && length(b.at.at - m.b.at) < length(b.half) + s.half.y + 4 + length(b.speed - m.b.speed) * dt) near.push_back(b); double kg = 0; for (const Person& p : people) if (p.here && p.s.ride == r) kg += 75;
            m.d.step(*v, lake, clock, dt, weather.wet, near, kg, hands_on); for (const auto& q : m.d.crash.pushes) { Machine& o = mach(q.id); if (!o.moored && !mine(q.id)) continue; shove(q.id, q.at, q.impulse); if (mine(q.id)) { o.hit_by = r; o.hit_until = clock + .1; } }                    // a car of another computer feels the crash there by itself: a push on top of that would count it twice
            if (m.d.bump > .8) { const V3 at = m.d.crash.blow.at; bang("land_2", at, clamp(m.d.bump / 7, .1, 1), .8, 4, 200); if (own().s.ride == r) shake = std::max(shake, clamp(m.d.bump / 8, 0, 1)); } m.d.bump = 0;
            if (m.d.car) {                                                                                                  // between the train and a parapet there is no room for a car, and under the world nobody drives
                bool in = false; for (const MovingBox& b : near) if (rail.index(b.id) >= 0 && length(b.speed) > .3) { const Pose c = m.d.pose(); const V3 q = to_ride(b.at, from_ride(c, s.mid)); const double k = std::abs(dot(c.forward, b.at.left)); const double o = std::sqrt(std::max(0., 1 - k * k)); in = in || (std::abs(q.z) < b.half.z + .3 && b.half.x + s.half.y * k + s.half.x * o - std::abs(q.x) > .5 && b.half.y + s.half.y * o + s.half.x * k - std::abs(q.y) > .5); }
                m.jam = in || m.d.under ? m.jam + dt : 0; if (m.d.body.at.z < -60 || (m.d.body.speed.z < -8 && !v->world.down(m.d.body.at + V3(0, 0, 1), 2000).ok)) m.jam = 1; if (m.jam > .8) { m.jam = 0; if (own().s.ride == r) { shake = 1; black = 1; } roadside(r); bang("land_1", m.b.at, .6); }
            }
            if (m.d.car) { m.rpm = m.d.car->rpm; m.gas = m.d.hands.gas - m.d.hands.brake; m.steer = m.d.car->steer_now; m.roll += m.d.speed() * dt / s.car.radius; if (m.d.over > 3 || m.d.drowned > 2.5) { if (own().s.ride == r) { shake = 1; black = 1; } roadside(r); bang("land_1", m.b.at, .6); } }
            else { m.rpm = m.d.boat->rpm; m.gas = m.dead ? 0 : std::abs(m.d.oars.gas); m.steer = m.d.oars.steer; { const BoatSetup& w = m.d.boat->c; m.water = clamp(m.d.boat->water / std::max(1., w.length * w.beam * w.side * 420), 0, 1); } m.sunk = m.d.boat->swamped || m.d.over > 3 ? m.sunk + dt : 0; if (m.sunk > 4) { if (own().s.ride == r) hurt(); else if (host) home(r); if (hands_on) { m.sunk = 0; m.d.put(floating(s, lake, m.b.at.x, m.b.at.y, 0, .145, clock)); } if (!m.there) continue; }
                if (!hands_on && length(m.d.body.speed) < .35 && m.sunk <= 0) { const Pose p = m.d.pose(); m.moored = true; m.berth = p.at; m.yaw = heading(p); m.from = m.d.body; m.ease = 0; ++news; } }
            m.b = m.d.body;
        }
    }

    // ------------------------------------------------------------------ the host: train, traffic, story
    std::vector<Obstacle> in_the_way() const {
        std::vector<Obstacle> o; for (const Person& p : people) if (p.here && p.s.ride < 0) { Obstacle q; q.at = p.s.at; o.push_back(q); } for (const MovingBox& b : boxes) { if (b.id < 0 || sheet(b.id).kind == RideKind::Boat) continue; Obstacle q; q.at = b.at.at - b.at.up * b.half.z; q.ahead = b.at.forward; q.lng = b.half.y; q.wide = b.half.x; q.speed = dot(b.speed, b.at.forward); q.ride = b.id; o.push_back(q); } return o;
    }
    double nearest_player(const V3& at) const { double o = 1e9; for (const Person& p : people) if (p.here) o = std::min(o, length(world(p.s) - at)); return o; }
    enum class Silver : std::uint8_t { None, Leaves, Hunts, Gone } silver = Silver::None;
    double metre(const std::string& place, double other) const { const Spot* s = v->places.find(place); return s && (s->line == "rail" || s->line == "siding") ? s->metre : other; }
    double along(double m) const { return rail.uphill ? -m : m; }
    // ------------------------------------------------------------------ the last pull (gl_pull.h, Railway::mountain)
    pull::Calls calls; double run_at = 0;
    /// a blow that the whole train and everybody near it hears
    void blow(const V3& at, double loud, double pitch) { Bang q; q.key = (std::uint64_t{99} << 40) + ++count; q.sound = "buffer_bang"; q.at = at; q.loud = loud; q.pitch = pitch; q.near = 8; q.far = 400; q.until = clock + .6; bangs.push_back(q); if (shout) shout(q); }
    /// too fast at the hook: it does not close, the engine bounces off the buffers
    void bounce(double x) { const double fast = -rail.t.speed; rail.t.x = x + .04; rail.t.speed = fast * pull::kBounce; ++rail.knocks; Pose q; if (pose(0, q)) blow(from_ride(q, {0, -6.6, 1}), clamp(.45 + fast / 6, 0, 1), 1.05); }
    /// she has rolled into the end of the siding: a dark moment, then the train stands coupled where it stood
    void start_again() {
        Pose q; if (pose(rail.ride.back(), q)) blow(q.at, 1, .82); const TrainHands h = rail.t.hands; rail.crashed = false; rail.place(-metre("mail_1974", 312) + mail_carriage().length / 2 + engine614().length, true, true); rail.t.hands = h; rail.t.hands.lever = 0; rail.t.hands.emergency = false; rail.t.hands.air = rail.t.pipe = 1; for (Vehicle& c : rail.t.v) c.cylinder = c.brakes_work ? 1 : 0; rail.tripped = false; rail.firm = true; ++rail.crashes; ++rail.turns; ++news;
    }
    /// what Beat and Tomas call out. Small talk: no step waits for it, and a conversation of the story goes first
    void shouts(double dt) {
        if (!host || plot.now().chapter != "c7" || !rail.side || rail.ride.empty() || plot.now().done.count("c7_out")) return; const Train& t = rail.t; pull::Seen s; s.driven = rail.driver >= 0; s.coupled = rail.last_pull(); s.firm = rail.firm; s.slips = t.slipping; s.sand = t.hands.sand; s.battery = t.battery; s.speed = t.speed; s.back = std::max(rail.highest - t.x, 0.); s.metre = std::abs(t.middle(0)) + 2.2; s.knocks = rail.knocks; s.catches = rail.catches; s.crashes = rail.crashes;
        const auto m = fixed.find(ride_number("mail_1974")); if (!s.coupled && m != fixed.end()) s.gap = t.x - t.length() - rail.line().nearest(m->second.at) - mail_carriage().length / 2; const std::string c = calls.look(s, clock, dt); if (c.empty()) return;
        int who = rail.driver; double best = 1e9; if (who < 0) for (int i = 0; i < kPlayers; ++i) if (people[static_cast<std::size_t>(i)].here) { const double d = length(world(people[static_cast<std::size_t>(i)].s) - train_place()); if (d < best) { best = d; who = i; } } if (who >= 0 && plot.call(who, c, calls.urgent)) calls.done(s, clock);
    }
    V3 train_place() const { Pose q; return pose(0, q) ? q.at : V3(); }
    /// everybody in the train feels a sudden stop
    void jolt() { const int r = own().s.ride; const double d = std::abs(rail.t.speed - run_at); run_at = rail.t.speed; if (r >= 0 && rail.index(r) >= 0 && d > .4 && black < .9) shake = std::max(shake, clamp(d / 2.2, .3, 1)); }
    void run_world(double dt) {
        for (const Person& p : people) if (p.here && rail.driver >= 0 && &p == &people[static_cast<std::size_t>(rail.driver)]) { rail.wish = p.train; rail.horn = p.horn; } if (rail.driver < 0) rail.horn = false; mates::at_the_lever(*this); rail.step(dt, weather.wet); if (rail.crashed) start_again();
        const auto mail = fixed.find(ride_number("mail_1974")); if (mail != fixed.end() && rail.uphill && rail.ride.size() == 1) { const double buffer = rail.line().nearest(mail->second.at) + mail_carriage().length / 2; if (rail.t.x - rail.t.length() < buffer + .03 && (rail.t.x > buffer || rail.side)) { if (rail.t.speed < -pull::kGentle) bounce(buffer + rail.t.length()); else { const double x = buffer + rail.t.length(), s = rail.t.speed; const Vehicle engine = rail.t.v[0]; const int r = mail->first; const TrainHands h = rail.t.hands; fixed.erase(mail); rail.compose({0, r}); rail.t.x = x; rail.t.speed = s * .8; rail.t.hands = h; rail.t.v[0] = engine; rail.firm = rail.side; ++news; } } }
        const auto way = in_the_way(); for (Cruise& c : traffic.car) { Pose p; pose(c.ride, p); const double ahead = c.give_way(routes, sheet(c.ride), way, dt); const Line& l = routes.road[static_cast<std::size_t>(c.route)]; const double here = nearest_player(p.at); c.rest = std::abs(c.speed) < .01 && (c.x < 12 || c.x > l.end() - 12) ? c.rest + dt : 0;
            if (c.stands_at_stops) { if (c.wait > 1.5) c.patience = 14; else if (c.wait > 0 && c.patience > 0 && at_the_door(p, c.ride)) { c.wait += dt; c.patience -= dt; } }
            c.step(routes, sheet(c.ride), dt, ahead, here > 220 || (c.stands_at_stops && c.rest > 20 && nobody_outside(p.at, 60))); }                    // with passengers inside the bus turns too: they see it as a cut (step)
        silver_car(dt); bring_back(dt); bring_engine(dt); mates::clear_kept(*this); mates::lend(*this, lender, dt);
    }
    /// somebody on foot who is about to get in
    bool at_the_door(const Pose& p, int r) const { const V3 door = from_ride(p, sheet(r).seats[1].door); for (const Person& q : people) if (q.here && q.s.ride < 0 && std::hypot(q.s.at.x - door.x, q.s.at.y - door.y) < 7 && std::abs(q.s.at.z - door.z) < 2) return true; return false; }
    bool nobody_outside(const V3& at, double far) const { for (const Person& q : people) if (q.here && q.s.ride < 0 && length(q.s.at - at) < far) return false; return true; }
    /// a boat or a car that the story needs now and that everybody has left where nobody gets to it on foot: after a while it is back at the landing stage, or on the road near the players
    double given_up = 0; mates::Lender lender; double sat_at = -1e9;                                  // sat_at: when this player sat down
    void bring_back(double dt) {
        int r = -1; const std::string& c = plot.chapter(); const Chapter* const h = plot.told().chapter(plot.now().chapter); if (!h || c == "letters" || plot.over()) return; for (const Step& q : h->steps) if (r < 0 && !q.extra && !plot.now().done.count(q.id)) for (const std::string& e : q.on) { const auto w = gl::words(e); const Spot* s = v->places.find(w.back()); if (!s) continue; const int k = ride_number(w[0] == "enter" ? s->name : s->in); if (k >= 0 && (sheet(k).kind == RideKind::Car || sheet(k).kind == RideKind::Boat)) r = k; }
        if (r < 0 || traffic.index(r) >= 0) { given_up = 0; return; } const Machine& m = mach(r); const bool boat = sheet(r).kind == RideKind::Boat; bool needed = m.driver < 0; double near = 1e9; V3 who;
        for (const Person& p : people) if (p.here) { const V3 w = world(p.s); const double d = length(w - m.b.at); needed = needed && p.s.ride != r && (p.s.act != Act::Swim || d > 400); if (d < near) { near = d; who = w; } }
        needed = needed && (!m.there || near > (boat ? 60 : 500)); if (needed && m.there && boat && near < 500) for (int i = 0; i < 24 && needed; ++i) { V3 g; const double a = i * kPi / 6, d = i < 12 ? 3 : 8; if (ground(m.b.at + V3(d * std::sin(a), d * std::cos(a), 0), 1.7, g) && g.z > lake.level - .5) needed = false; }
        given_up = needed ? given_up + dt : 0; if (given_up < 20) return; given_up = 0; V3 at; double yaw = 0, best = 1e9; const bool dead = m.dead;
        for (const char* n : {"motor_boat", "boathouse_slip", "river_mouth", "blue_car", "ruedi_house", "lake_road_bridge", "green_car", "farm_yard"}) {
            const Spot* s = v->places.find(n); if (!s) continue; const std::string k = n; const bool wet = k == "motor_boat" || k == "boathouse_slip" || k == "river_mouth"; if (wet != boat) continue; V3 to_ = s->at; double y = s->yaw; if (k == "river_mouth") to_ = V3(150, 2456, 0); else if (!boat && s->kind != SpotKind::Vehicle) { const Pose p = v->road(s->at, yaw_forward(s->yaw)); to_ = p.at - p.left * 1.42 + p.up * .25; y = yaw_of(p.forward); }
            const double d = length(to_ - who); if (d < best && d > 12 && room(r, to_)) { best = d; at = to_; yaw = y; }
        }
        if (best < 1e8 && (!m.there || best < near - 100 || (boat && best < near + 1500))) { put(r, at, yaw); mach(r).dead = dead; ++news; }
    }
    /// the engine that somebody has driven away without the lost carriage and left somewhere: after a while it stands at the points again
    double engine_gone = 0;
    void bring_engine(double dt) {
        const std::string& c = plot.now().chapter; const bool lost = c == "c7" && rail.ride.size() == 1 && fixed.count(ride_number("mail_1974")) && rail.driver < 0 && std::abs(rail.t.speed) < .1 && (!rail.uphill || !rail.side || std::abs(rail.metre() - 247) > 150); bool alone = lost; Pose e;
        if (lost && pose(0, e)) for (const Person& p : people) if (p.here && (p.s.ride == 0 || length(world(p.s) - e.at) < 60)) alone = false;
        engine_gone = alone ? engine_gone + dt : 0; if (engine_gone < 20) return; engine_gone = 0; rail.place(-metre("siding_points", 254) + 7, true, true); ++news;
    }
    void silver_car(double) {
        const int r = ride_number("silver_car"), i = traffic.index(r); if (i < 0) return; Cruise& c = traffic.car[static_cast<std::size_t>(i)]; const Spot* s = v->places.find("silver_car"); const double hide = s ? routes.road[0].nearest(s->at) : routes.road[0].end() - 60;
        if (silver == Silver::Hunts) { const int blue = ride_number("blue_car"); Pose p; if (pose(blue, p)) { const double x = routes.road[0].nearest(p.at, c.x, 400), gap = (x - c.x) * c.way, b = dot(velocity(blue), routes.road[0].along(x)) * c.way; c.push = 1.22; c.top = clamp(b + (gap - 13) * .35, 0, 21); if (gap < -25 && nearest_player(c.at(routes.road[0], c.x)) > 60) c.way = -c.way; } if (plot.now().done.count("c3_escape")) { silver = Silver::Leaves; c.push = 1; c.top = 14; } }
        else if (silver == Silver::Leaves && c.x > hide - 3 && c.way > 0) { const V3 at = s ? s->at : c.at(routes.road[0], c.x); put(r, at, yaw_of(routes.road[0].along(hide))); silver = Silver::Gone; ++news; }
        else if (silver == Silver::Leaves && c.way < 0 && nearest_player(c.at(routes.road[0], c.x)) > 170) c.way = 1;
    }
    /// a dry, free place on the ground near another one; person: number, so that they do not all choose the same
    bool free_place(const V3& mid, int person, V3& out) const { for (int k = person; k < person + 24; ++k) { const double a = k * 2.4, d = k == 0 ? 0 : 1.1 + .22 * k; V3 g; if (ground(mid + V3(std::sin(a) * d, std::cos(a) * d, .4), k < person + 12 ? 1.1 : 2.2, g) && roomy(g)) { out = g; return true; } } return false; }
    /// puts everybody to a place of the story who is not near it
    void gather(const std::string& place, bool all) {
        const Spot* s = v->places.find(place); if (s && s->planned) s = v->places.find(s->instead); if (!s) return; find_boxes(); Pose c; V3 mid = s->at; if (!s->in.empty()) { const int r = ride_number(s->in); if (!pose(r, c)) return; mid = from_ride(c, s->at); } std::set<int> given;
        for (int i = 0; i < kPlayers; ++i) {
            Person& p = people[static_cast<std::size_t>(i)]; if (!p.here || (!all && length(world(p.s) - mid) < 130)) continue; Stand t; t.yaw = s->yaw;
            if (!s->in.empty()) { const int r = ride_number(s->in); t.ride = r; const auto& seats = sheet(r).seats; double best = 1e9; for (std::size_t k = 0; k < seats.size(); ++k) { const double d = length(seats[k].at - s->at) + (seats[k].stands ? 0 : 0); if (d < best && !given.count(static_cast<int>(k)) && !(sheet(r).kind == RideKind::Coach && full[static_cast<std::size_t>(r)][k])) { best = d; t.seat = static_cast<int>(k); } } given.insert(t.seat); t.at = s->at; if (t.seat >= 0) { t.at = seats[static_cast<std::size_t>(t.seat)].at; t.yaw = seats[static_cast<std::size_t>(t.seat)].yaw; } }
            else { bool ok = false; const int vehicle = s->kind == SpotKind::Vehicle ? ride_number(s->name) : -1; if (vehicle >= 0 && pose(vehicle, c)) ok = beside(vehicle, 0, t.at); if (!ok && !free_place(mid, i, t.at)) t.at = mid; }
            if (i == me) go(t); else if (move) { free_seat(i); p.ride = t.seat >= 0 ? t.ride : -1; p.seat = t.seat; move(i, t); }
        }
    }
    /// the world at the beginning of a chapter
    void arrange(const std::string& id, double hour, const std::string& sky, const std::string& place, bool all) {
        weather.hour = hour > 0 ? hour : weather.hour; if (!sky.empty()) weather.set(sky, true); weather.by_itself = id.empty() || id == "letters"; weather.speed = weather.by_itself ? 15 : 4; for (auto i = on.begin(); i != on.end();) { if (i->compare(0, 5, "open ") == 0 || i->compare(0, 6, "light ") == 0 || i->compare(0, 5, "used ") == 0 || *i == "other_light") ++i; else i = on.erase(i); }
        if (weather.by_itself) {                                                                                                // the open valley, also after the story: the train goes round again
            if (rail.story || rail.side || rail.ride.size() != 5) { rail.compose({0, 1, 2, 3, 4}); rail.place(3750, false); rail.t.speed = 9; } fixed.clear(); rail.story = rail.halt = false; rail.lent = true; rail.goal = 1e30; rail.cap = 1e9; mach(ride_number("motor_boat")).dead = false; on.insert("open bridge_signal");
            if (silver != Silver::None) { const int r = ride_number("silver_car"); traffic.remove(r); home(r); silver = Silver::None; } ++news; return;
        }
        const int n = id.size() > 1 ? id[1] - '0' : 0, silver_ = ride_number("silver_car"), blue = ride_number("blue_car"), boat = ride_number("motor_boat"), green = ride_number("green_car"), mail = ride_number("mail_1974"); rail.story = n == 1 || n >= 6; rail.lent = n != 1; rail.cap = 1e9; rail.halt = false; rail.goal = 1e30;
        if (n == 1) { rail.compose({0, 1, 2, 3, 4}); rail.place(-1160, false); rail.lent = false; rail.cap = 18 / 3.6; }
        else if (n == 2 && std::abs(rail.metre() - 4520) > 120) { rail.compose({0, 1, 2, 3, 4}); rail.place(4540, false); }
        else if (n == 6) { if (rail.ride.size() != 5) rail.compose({0, 1, 2, 3, 4}); rail.place(4540, false); }
        const auto park = [&](int r, const char* spot) { const Spot* s = v->places.find(spot); if (s && mach(r).driver < 0 && (all || nearest_player(mach(r).b.at) > 90)) put(r, s->at, s->yaw); };
        if (n == 2 || (n == 3 && all)) park(blue, "blue_car"); if (n == 2) { traffic.remove(silver_); home(silver_); silver = Silver::None; } if (n >= 3 && silver != Silver::Gone && all) { const Spot* s = v->places.find("silver_car"); traffic.remove(silver_); if (s) put(silver_, s->at, s->yaw); silver = Silver::Gone; } if (n == 4) { park(boat, "motor_boat"); mach(boat).dead = false; }
        if (n == 5) { if (green >= 0) park(green, "green_car"); if (all) put(boat, V3(150, 2456, 0), 0); mach(boat).dead = false; }
        fixed.clear(); if (n == 6 || n == 7) { const double m = metre("mail_1974", 312); fixed[mail] = (v->side_up.empty() ? v->up : v->side_up).body(-m + 4.1, -m - 4.1); } if (n == 7) { rail.compose({0}); rail.place(-255, true, true); rail.lent = true; rail.cap = 30 / 3.6; }
        gather(place, all); ++news;
    }
    void cue(const Cue& c, bool all) {
        const std::string a = c.args.empty() ? "" : c.args[0], b = c.args.size() > 1 ? c.args[1] : ""; ++news;
        if (c.what == "chapter") arrange(a, std::atof(b.c_str()), c.args.size() > 2 ? c.args[2] : "", c.args.size() > 3 ? c.args[3] : "", all);
        else if (c.what == "weather") weather.set(a); else if (c.what == "save") { ++saves; }
        else if (c.what == "train") {
            if (a == "go") { rail.story = true; rail.halt = false; rail.goal = along(metre(b, 0)) - 1.5; } else if (a == "stop") { if (b.empty() || b == "here") rail.halt = true; else { rail.cap = 1e9; rail.goal = along(metre(b, 0)) - 1.5; rail.story = true; } }
            else if (a == "free") { rail.halt = false; rail.lent = true; rail.goal = 1e30; rail.cap = std::max(5., std::atof(b.c_str())) / 3.6; } else if (a == "place" && rail.ride.size() == 1) { rail.place(-metre(b, 254) + 7, true, true); }
        }
        else if (c.what == "silver_car") {
            const int r = ride_number("silver_car"); const Line& l = routes.road[0]; Cruise k; k.ride = r; k.top = 60 / 3.6; k.polite = false; if (a == "leave") { Pose p; if (!pose(r, p)) { home(r); pose(r, p); } mach(r).there = false; k.x = l.nearest(p.at); k.way = 1; silver = Silver::Leaves; } else { Pose p; if (!pose(ride_number("blue_car"), p)) return; const double x = l.nearest(p.at); mach(r).there = false; k.x = clamp(x + 95, 20, l.end() - 20); k.way = -1; k.speed = 8; silver = Silver::Hunts; } traffic.remove(r); traffic.car.push_back(k);
        }
        else if (c.what == "boat") mach(ride_number("motor_boat")).dead = a == "motor_dies"; else if (c.what == "phone" || c.what == "concrete" || c.what == "other_light") on.insert(c.what); else if (c.what == "water") { double since = clock; const auto i = on.lower_bound("flood "); if (i != on.end() && i->compare(0, 6, "flood ") == 0) { since = std::atof(i->c_str() + 6); on.erase(i); } else if (a == "slow") since -= 120; on.erase("water rise"); on.erase("water slow"); on.insert("water " + a); char b2[60]; std::snprintf(b2, sizeof b2, a == "slow" ? "flood %.2f %.2f" : "flood %.2f", since, clock); on.insert(b2); }
        else if (c.what == "credits") { char b2[40]; std::snprintf(b2, sizeof b2, "credits %.2f", clock); on.insert(b2); } else if (c.what == "open" || c.what == "light") on.insert(c.what + " " + a); else if (c.what == "band") on.insert("band stops"); else if (c.what == "beat") on.insert("beat " + b);
        else if (c.what == "used") { if (a == "boathouse_phone") on.erase("phone"); last_used = a; }
        else if (c.what == "sound") { static const std::map<std::string, std::string> name{{"chain_falls", "chain_falls"}, {"motor_starts", "car_start"}, {"coupling", "coupling"}}; const auto n = name.find(a); const Spot* s = v->places.find(last_used); V3 at = world(own().s); Pose p; if (a == "coupling" && pose(0, p)) at = from_ride(p, {0, -6.6, .8}); else if (s && s->in.empty()) at = s->at; Bang q; q.key = (std::uint64_t{99} << 40) + ++count; q.sound = n == name.end() ? a : n->second; q.at = at; q.until = clock + .6; q.far = 250; bangs.push_back(q); if (shout) shout(q); }
    }
    std::string last_used;
    void find_facts() {
        facts.clock = clock; facts.folk = folk; facts.hour = weather.hour; facts.cloud = weather.cloud; facts.rain = weather.rain; facts.storm = weather.storm; facts.people.clear(); for (int i = 0; i < kPlayers; ++i) { const Person& p = people[static_cast<std::size_t>(i)]; if (!p.here) continue; Facts::Person q; q.number = i; q.name = p.name; q.role = p.role; q.part = p.part; q.at = p.s.at; if (p.s.ride >= 0) q.in = sheet(p.s.ride).name; q.eye = world(p.s, above(p.s)); q.look = look(p.s); q.doing = p.s.seat < 0 ? Doing::Foot : sheet(p.s.ride).seats[static_cast<std::size_t>(p.s.seat)].drives ? Doing::Driver : Doing::Passenger; facts.people.push_back(q); }
        facts.rides.clear(); for (int r = 0; r < static_cast<int>(rides()); ++r) { Facts::Ride q; if (!pose(r, q.at)) continue; q.speed = speed(r); facts.rides[sheet(r).name] = q; } facts.train.ok = !rail.ride.empty(); const double a = rail.t.x, b = rail.t.x - rail.t.length(); facts.train.front = rail.uphill ? -a : a; facts.train.back = rail.uphill ? -b : b; facts.train.speed = rail.t.speed; facts.train.cars.clear(); for (const int r : rail.ride) facts.train.cars.push_back(sheet(r).name);
        if (!facts.free) { const Hull* h = &v->world; facts.free = [h](const V3& p, const V3& q) { return h->free(p, q); }; }
    }
    void story(bool all = false) { find_facts(); plot.look(facts); if (host) { for (const Cue& c : plot.take()) cue(c, all); recall(); } }
    /// what was used stays used in the list, also after loading and for guests who come later
    void recall() { if (plot.version() == told) return; told = plot.version(); for (const std::string& w : kept) if (w.compare(0, 5, "gift ") == 0) { if (!on.count(w) && plot.presented(w.substr(5))) { on.insert(w); ++news; } } else if (!on.count("used " + w) && plot.used(w.compare(0, 10, "rope_ring_") == 0 ? "rope_ring_3" : w)) { on.insert("used " + w); ++news; } }

    // ------------------------------------------------------------------ the things of the story (gl_things.h), the dark of the mountain
    /// an entry of the list `on`, or "talk NAME": this conversation is going on
    bool happened(const std::string& w) const { return on.count(w) || (w.compare(0, 5, "talk ") == 0 && plot.telling(w.substr(5))) || (w == "water rise" && on.count("water slow")); }
    template <class T> bool there(const T& t) const { return t.gone.empty() || !happened(t.gone); }
    bool there(const Thing& t) const { return (t.gone.empty() || !happened(t.gone)) && (t.shown.empty() || happened(t.shown)); }
    /// how many seconds the water in the mountain has been rising with its full speed, -1: it does not. After the valve is open it rises five times more slowly
    double flood() const { const auto i = on.lower_bound("flood "); double a = 0, b = 0; if (i == on.end() || i->compare(0, 6, "flood ") != 0) return -1; const int n = std::sscanf(i->c_str() + 6, "%lf %lf", &a, &b); return n < 1 ? -1 : std::max(n < 2 ? clock - a : std::min(clock, b) - a + std::max(clock - b, 0.) * .2, 0.); }
    /// every computer moves the things by itself; only the list of what has happened comes from the host
    void move_things(double dt) {
        const auto& all = v->things.things; const bool at_once = moved.size() != all.size() || black > .95; if (moved.size() != all.size()) moved.assign(all.size(), 0);
        for (std::size_t i = 0; i < all.size(); ++i) {
            const Thing& t = all[i]; if (!t.moves()) continue; double& w = moved[i]; if (!t.wet.empty()) { const double f = flood(), goal = f < 0 ? 0 : clamp(f / t.seconds(), 0, 1); w = at_once ? goal : towards(w, goal, dt * 5 / t.seconds()); continue; }
            const double goal = happened(t.when) ? 1 : 0; if (at_once) w = goal; if (std::abs(w - goal) < 1e-12) continue; if ((w <= 0 || w >= 1) && !t.sound.empty()) { V3 at = t.at.at; Pose p; const int r = t.on.empty() ? -1 : ride_number(t.on); if (r >= 0 && pose(r, p)) at = from_ride(p, at); bang(t.sound, at, 1, 1, 4, 140); } w = towards(w, goal, dt / t.seconds());
        }
    }
    /// how deep in the mountain a place is: 0 under the sky or near a mouth, 1 where nothing is heard of the valley
    double cave(const V3& at) const {
        double o = 0; for (const Line* l : {&v->rail, &v->side}) { if (l->empty()) continue; const double x = l->nearest(at); const V3 d = at - l->at(x); if (std::hypot(d.x, d.y) > 4.5 || d.z < -3 || d.z > 8 || !l->is(x, Line::Tunnel)) continue; double far = 60; for (double k = 2; k < 60; k += 2) if ((x - k > l->begin() && !l->is(x - k, Line::Tunnel)) || (x + k < l->end() && !l->is(x + k, Line::Tunnel))) { far = k; break; } o = std::max(o, soft(0, 50, far)); }
        if (const Line* g = v->line("path_gallery")) { const double x = g->nearest(at); const V3 d = at - g->at(x); if (std::hypot(d.x, d.y) < 2.5 && std::abs(d.z) < 3.5) o = std::max(o, soft(3, 60, x)); } return o;
    }
    void look_around(double dt) {
        const Stand& s = own().s; const int i = s.ride >= 0 ? rail.index(s.ride) : -1; if (i >= 0) { deep_goal = rail.line().is(rail.t.middle(static_cast<std::size_t>(i)), Line::Tunnel) ? 1 : 0; deep_wait = 0; } else if ((deep_wait -= dt) <= 0) { deep_wait = .4; deep_goal = cave(world(s)); } deep = black > .95 ? deep_goal : towards(deep, deep_goal, dt / .6);
    }

    // ------------------------------------------------------------------ the end of the story: the last picture, and the next morning
    static constexpr double kCredits = 52;
    /// seconds since the last picture has begun, -1: it is not that far
    double credits() const { const auto i = on.lower_bound("credits "); return i == on.end() || i->compare(0, 8, "credits ") != 0 ? -1 : std::max(0., clock - std::atof(i->c_str() + 8)); }
    void finale() {
        const double c = credits(), before = shown; shown = c; if (c < 0) { if (before >= 0) { black = 1; hold = .6; } return; } if (!host) return;
        if (before < 1.7 && c >= 1.7) {                                                                                        // it is dark now: a night some weeks later, the train goes down over the great bridge
            for (int i = 0; i < kPlayers; ++i) if (people[static_cast<std::size_t>(i)].here) { free_seat(i); to_start(i); } rail.driver = -1; weather.set("evening", true); weather.hour = 21.6; weather.speed = 1; rail.compose({0, 1, 2, 3, 4}); rail.place(-118, false); rail.t.speed = 4; rail.story = true; rail.lent = rail.halt = false; rail.goal = 1000; rail.cap = 15 / 3.6; fixed.clear(); ++news;
        }
        const auto press = [](bool a, bool b) { return a && !b; }; if (c < kCredits && (c < 8 || !(press(now.use, was.use) || press(now.next, was.next) || press(now.back, was.back)))) return;
        on.erase(on.lower_bound("credits ")); weather.set("fair", true); weather.hour = 8.6; ++weather.day; plot.begin(""); told = ~0u; ++news; ++saves;
    }
    void to_start(int i) { const Stand s = spawn_place(i); if (i == me) { to = s; arrive(); black = 1; } else if (move) { Person& p = people[static_cast<std::size_t>(i)]; p.ride = p.seat = -1; move(i, s); } }

    // ------------------------------------------------------------------ one step
    void step(double dt) {
        clock += dt; weather.step(dt, clock, host); lake.wind = weather.wind; float_boats(); move_things(dt); find_boxes(); if (host) run_world(dt); else { rail.follow(dt, clock); traffic.follow(dt, clock); } jolt();
        if (rail.turns != turned) { turned = rail.turns; turned_at = clock; if (rail.side && rail.index(own().s.ride) > 0) black = 1; if (own().s.ride == 0) { black = 1; own().train = TrainHands(); if (rail.side) { air = 0; hold = std::max(hold, .9); } } }                 // the engine has gone round to the other end of the train
        { const int c = own().s.ride >= 0 ? traffic.index(own().s.ride) : -1; const double w = c < 0 ? 0 : traffic.car[static_cast<std::size_t>(c)].way; if (w * bus_way < 0) { black = 1; hold = std::max(hold, .8); } bus_way = w; }                 // the bus has turned round at the end of the road
        finale(); if (hold > 0) { now.ahead = now.side = now.gas = now.brake = now.steer = 0; now.run = now.jump = false; if (own().s.ride >= 0 && sheet(own().s.ride).kind == RideKind::Car) now.hand_brake = true; }                     // nobody drives with closed eyes
        cast::keys(*this, dt); cast::roll(*this); signs::keys(*this, dt); machines(dt); live(dt); look_around(dt); for (int i = 0; i < kPlayers; ++i) { Person& p = people[static_cast<std::size_t>(i)]; if (i == me || !p.here) continue; Stand s; if (p.trail.at(clock, s)) { const double was_ = p.s.speed; p.s = s; p.legs += (was_ + s.speed) / 2 * dt; } } signs::step(*this); story(); if (host && keeper.look(*this, dt)) ++saves; shouts(dt);
        if (hour_seen >= 0 && std::abs(std::remainder(weather.hour - hour_seen, 24)) > .05 && deep < .9) { black = 1; hold = std::max(hold, 1.2); } hour_seen = weather.hour; was = now;                                                                     // the clock was put forward: a cut, so that nobody sees the sun jump
        for (std::size_t i = bangs.size(); i-- > 0;) if (bangs[i].until < clock) bangs.erase(bangs.begin() + static_cast<std::ptrdiff_t>(i));
    }
    /// the host begins
    void begin(const std::string& chapter) { Person& p = own(); p.here = true; spawn(me); float_boats(); find_boxes(); plot.begin(chapter); story(true); if (goes) { arrive(); black = 1; } }
    /// goes on where a saved story was. false: this is not a saved story
    bool start_from(const std::string& text) { Person& p = own(); p.here = true; spawn(me); float_boats(); find_boxes(); if (!plot.from(text)) return false; if (plot.over()) plot.begin(""); story(true); if (goes) { arrive(); black = 1; } return true; }
    void place_me(const Stand& s) { goes = false; Person& p = own(); p.s = safe = s; p.s.ride = p.s.seat = p.ride = p.seat = -1; walk = Walker(); walk.at = s.at; walk.ground = true; set_view(s.yaw); black = 1; }
    /// where a guest comes into the game: beside the host, if he stands somewhere
    Stand spawn_near(int i) const { const Person& h = people[0]; if (h.s.ride < 0 && h.s.act != Act::Swim && h.s.act != Act::Fall) { Stand s; s.yaw = h.s.yaw; for (int k = i; k < i + 24; ++k) { const double a = k * 2.4, d = 1.1 + .18 * k; V3 g; if (ground(h.s.at + V3(std::sin(a) * d, std::cos(a) * d, .4), 1.6, g) && roomy(g)) { s.at = g; return s; } } } if (h.s.ride >= 0) { V3 g; if (h.s.seat >= 0 && speed(h.s.ride) < .5 && beside(h.s.ride, h.s.seat, g)) { Stand s; s.at = g; s.yaw = .5; return s; } } return spawn_place(i); }
    Stand spawn_place(int i) const { Stand s; s.yaw = .55; const V3 mid(-168.5, 2741.5, 1.45); for (int k = i; k < i + 20; ++k) { const double a = k * 2.4, d = k ? 1.1 + .2 * k : 0; V3 g; if (ground(mid + V3(std::sin(a) * d, std::cos(a) * d, 0), 2.5, g) && roomy(g)) { s.at = g; return s; } } s.at = mid; return s; }
    void spawn(int i) { Person& p = people[static_cast<std::size_t>(i)]; p.s = safe = spawn_place(i); p.ride = p.seat = -1; if (i == me) { walk = Walker(); walk.at = p.s.at; walk.ground = true; set_view(p.s.yaw); } }

private:
    std::uint32_t dice = 4711; double air = 0;
};

}  // namespace gl
