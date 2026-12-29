// From the game (gl_play.h) to what one computer draws and plays (gl_show.h): vehicles and their wheels, people, lamps, the eye, every sound, the words on the screen.
// Nothing in here changes the game.
#pragma once
#include "gl_band.h"
#include "gl_boats.h"
#include "gl_cabin.h"
#include "gl_company.h"
#include "gl_ears.h"
#include "gl_feel.h"
#include "gl_hands.h"
#include "gl_lantern.h"
#include "gl_parts.h"
#include "gl_music.h"
#include "gl_play.h"
#include "gl_room.h"
#include "gl_teach.h"

namespace gl {

/// every model of somebody of the story, and one movement of it (to load them early)
struct Figure { std::string who, act; };
inline const std::vector<Figure>& figures() { static const std::vector<Figure> f = [] { std::vector<Figure> o; for (const Station& t : stations()) { bool twice = false; for (const Figure& q : o) twice = twice || q.who == t.model; if (!twice) o.push_back({t.model, gl::words(t.act).front()}); } return o; }(); return f; }
/// where the hands of a driver are: middle of the steering wheel, the way from it to the driver, its radius, and how often it turns for one turn of the front wheels
struct Rim { V3 at, axis; double radius, ratio; };
inline const Rim* rim(const RideSheet& c) { static const Rim coupe{{-.42, .38, .72}, {0, -.914, .407}, .18, 14}, jeep{{-.38, .275, 1.10}, {0, -.788, .616}, .19, 17}, bus{{-.55, 3.62, 1.45}, {0, -.545, .839}, .235, 19}; return c.kind != RideKind::Car ? nullptr : c.name == "post_bus" ? &bus : c.model == "jeep_body" ? &jeep : &coupe; }
/// the players: the host is the grandson, the others are his friends
inline const char* player_model(int number) { static const char* const n[] = {"people/jonas", "people/mira", "people/tomas", "people/aylin", "people/guest_1", "people/guest_2", "people/guest_3", "people/guest_4"}; return n[std::max(0, std::min(number, 7))]; }

struct Stage {
    static constexpr std::uint64_t kRide = 1000, kWheel = 2000, kFixed = 10000, kBoat = 20000, kPerson = 30000, kFriend = 31000, kDriver = 32000, kLight = 40000, kLoop = 50000, kThing = 60000, kPart = 70000, kVoice = std::uint64_t{3} << 60;

    // what has to be remembered from picture to picture
    Score score;                                                                           // which music is heard now
    double hush = 0;                                                                       // 1 while somebody speaks whom one should understand
    double now = -1, turn = 0, away = 0, indoors = 0, forest = 0, shore = 0, look_again = 0, air_flow = 0, pipe = 1, last_speed = 0, wind_at_head = 0, bell_left = 0, bell_wait = 0; int last_hour = -1; bool horned = false; std::map<int, char> horns; std::map<int, double> rpm; V3 shore_at, eye_was; double heard_flash = -100, chimed = 0; std::vector<Bang> bangs; std::uint64_t count = 0;
    band::Band players;                                                                    // the brass band with its instruments
    mutable Lantern other;                                                                 // the lamp of the boat that follows them
    mutable tackle::Fleet fleet;                                                            // rudders, oars and the water in every boat (gl_boats.h)
    hands::Holding holding;                                                                // telephones, books, cups, sticks
    ears::Feet feet; ears::Motors motors; ears::Tick tick;                                 // steps of the others, motors that start and stop, the watch
    rooms::Rooms room; mutable rooms::Walls walls;                                         // the place around the ear; what is behind a wall
    Teach teach; Shudder shudder;                                                          // which keys the player knows; what the gamepad in his hands does
    Knocks knocks; std::vector<double> axles; std::vector<Knocks::Blow> blows; Nod nod; int nods = -1, last_knock = 0, on_line = -1;      // the wheels over the joints of the rails; the head in a vehicle and in which one it is (gl_sway.h)
    Company company; std::vector<V3> went, push;                                                                                                       // everybody whom the computer plays; speed of every vehicle in the last step, and how it changes
    double collector = -1, wipe = 0, swipe = 0, platform_again = 0; std::array<CoachDoors, 4> coach_doors{}; std::array<bool, 8> foot{}, platform{};               // the train: height of the collector, where the wipers are (0 to 1: once over and back), doors, which entrances have ground to step onto, and at which ones it is a platform


    static bool list_has(const char* list, const std::string& w) { std::istringstream f(list); std::string q; while (f >> q) if (q == w) return true; return false; }
    static bool in_vehicle(const Play& p) { return p.own().s.ride >= 0; }
    static bool under_roof(const Play& p) { const int r = p.own().s.ride; return r >= 0 && Play::sheet(r).closed; }
    static bool tunnel(const Play& p, int r) { const int i = p.rail.index(r); return i >= 0 && p.rail.line().is(p.rail.t.middle(static_cast<std::size_t>(i)), Line::Tunnel); }

    // ------------------------------------------------------------------ the eye
    /// yaw, pitch and roll of a head that looks along f, with this direction as up
    static void angles(const V3& f, const V3& up, View& v) { v.pitch = std::asin(clamp(f.z, -1, 1)); v.yaw = yaw_of(f); const V3 r(std::cos(v.yaw), -std::sin(v.yaw), 0), u = cross(r, f); v.roll = std::atan2(dot(up, r), dot(up, u)); }
    static bool outside_view(const Play& p) { return p.camera > 0 && p.own().s.seat >= 0; }
    View view(const Play& p) const {
        View v; const Stand& s = p.own().s; v.shake = p.shake; v.inside = (in_vehicle(p) && Play::sheet(s.ride).kind != RideKind::Boat) || p.deep > .5;
        if (p.credits() >= 1.7) if (const Spot* q = p.v->places.find("bridge_lookout")) { v.at = q->at + V3(0, 0, 1.72); angles(unit(p.v->rail.at(-64) - V3(0, 0, 9) - v.at), {0, 0, 1}, v); v.fov = 44; v.inside = false; v.shake = 0; return v; }                     // the last picture: from the lookout to the great bridge
        Pose q; const bool in = s.ride >= 0 && p.pose(s.ride, q);
        if (outside_view(p) && in) { const V3 d = direction(p, q); angles(d, {0, 0, 1}, v); v.at = middle(p, q) - d * away; v.inside = p.deep > .5; v.fov = 72; }
        else { v.at = p.eye() + p.swing; angles(p.look(s), in ? q.up : V3(0, 0, 1), v); if (in) give_way(p, q, v); v.yaw += p.swing_yaw; if (s.seat < 0) v.at += p.gait.eye(v.yaw) * p.likes.shaking; if (s.act == Act::Drive && in && Play::sheet(s.ride).kind == RideKind::Car) v.fov = 78 + 6 * clamp((p.speed(s.ride) - 10) / 12, 0, 1); }
        const WaterLook w = p.water(v.at); v.under_water = w.surface > v.at.z && w.surface - v.at.z < 60 && !in; return v;
    }
    /// the head gives way when the vehicle brakes, leans into a bend or jumps. The setting "Shaking" says how much
    void give_way(const Play& p, const Pose& q, View& v) const {
        const V3 o = nod.lean() * clamp(p.rail.shaking, 0, 1); if (dot(o, o) < 1e-12) return; v.at = v.at + q.forward * o.y - q.left * o.x + q.up * o.z; const V3 to = q.forward * o.y - q.left * o.x; const double a = std::hypot(o.x, o.y) / Nod::kMost * Nod::kTurn; if (a < 1e-7) return;
        const V3 axis = cross(q.up, to); angles(unit(Nod::turned(p.look(p.own().s), axis, a)), unit(Nod::turned(q.up, axis, a)), v);
    }
    V3 middle(const Play& p, const Pose& q) const { const RideSheet& c = Play::sheet(p.own().s.ride); return from_ride(q, {0, 0, c.mid.z + c.half.z * .55 + .2}); }
    V3 direction(const Play& p, const Pose&) const { const Stand& s = p.own().s; const double y = turn + s.yaw, h = clamp(s.pitch - .16, -1.3, .8); return {std::sin(y) * std::cos(h), std::cos(y) * std::cos(h), std::sin(h)}; }

    /// once per step
    void move(const Play& p, double dt) {
        now = p.clock; const Stand& s = p.own().s; Pose q; const bool in = s.ride >= 0 && p.pose(s.ride, q); indoors = towards(indoors, v_inside(p) ? 1 : 0, dt / .25); for (std::size_t i = bangs.size(); i-- > 0;) if (bangs[i].until < now) bangs.erase(bangs.begin() + static_cast<std::ptrdiff_t>(i));
        if (outside_view(p) && in) {
            const double h = Play::heading(q); if (away <= 0) turn = h; turn += turn_between(turn, h) * (1 - std::exp(-dt / .28)); const RideSheet& c = Play::sheet(s.ride); const bool rail = c.kind == RideKind::Engine || c.kind == RideKind::Coach; const double want = rail ? (p.camera == 1 ? 15 : 34) : c.half.y * 2 + (p.camera == 1 ? 1.8 : 6.5);
            const V3 m = middle(p, q), d = direction(p, q); double o = want; const Touch t = p.v->world.ray(m, -d, want + .35); if (t.ok) o = std::max(t.t - .35, .4); for (const double k : {.35, .7, 1.}) { const V3 a = m - d * (o * k); const double w = p.lake.height(a.x, a.y, p.clock); if (a.y > 2300 && a.z < w + .25 && a.z > w - 8 && d.z > 0) o = std::min(o, o * k * .8); } away = away <= 0 || o < away ? o : towards(away, o, dt * 9);
        } else away = 0;
        const V3 e = view(p).at; const V3 v = dt > 0 && length(e - eye_was) < 40 * std::max(dt, .02) + 1 ? (e - eye_was) / std::max(dt, 1e-3) : V3(); eye_was = e; wind_at_head += (std::min(length(v), 60.) - wind_at_head) * (1 - std::exp(-dt / .2));
        if ((look_again -= dt) < 0) surroundings(p, e);
        const Train& t = p.rail.t; air_flow += (clamp(std::abs(t.pipe - pipe) / std::max(dt, 1e-3) * 4, 0, 1) - air_flow) * (1 - std::exp(-dt / .12)); pipe = t.pipe; if (std::abs(last_speed) > .12 && std::abs(t.speed) <= .12) hear(p, "air_release", train_at(p, 0), .8, 1, 4, 120); last_speed = t.speed;
        if (p.rail.horn && !horned) hear(p, p.deep > .5 && tunnel(p, 0) ? "loco_horn_tunnel" : "loco_horn", train_at(p, 0), 1, 1, 25, 2600); horned = p.rail.horn; const double left = p.rail.leaves(); if (left >= 0 && left < 5 && now - chimed > 20) { chimed = now; for (std::size_t i = 1; i < p.rail.ride.size(); ++i) hear(p, "door_chime", train_at(p, i), .7, 1, 4, 45); }
        for (int r = 5; r < static_cast<int>(Play::rides()); ++r) { bool h = p.mach(r).there && p.mach(r).horn; const int c = p.traffic.index(r); if (c >= 0) h = p.traffic.car[static_cast<std::size_t>(c)].horn; char& was = horns[r]; Pose k; if (h && !was && p.pose(r, k)) hear(p, "car_horn", k.at + V3(0, 0, .8), 1, Play::sheet(r).name == "post_bus" ? .74 : 1, 8, 600); was = h; if (p.mach(r).there && Play::sheet(r).kind == RideKind::Boat && p.mine(r) && p.mach(r).d.boat && p.mach(r).d.boat->slam > .55) { double& at = rpm[1000 + r]; if (now - at > .5) { at = now; hear(p, "boat_slam", p.mach(r).b.at, p.mach(r).d.boat->slam, .95 + .1 * roll(), 3, 120); } } }
        thunder(p); bells(p, dt); train_parts(p, dt); company.move(p, view(p), dt); company.make_way(p, dt); holding.move(p, company, eye_was, dt); bool talk = false; for (const Plot::Voice& v2 : company.voices) if (const Spoken* const k = v2.waits ? nullptr : p.v->story.voice(v2.record)) { V3 at; double r = 0; talk = talk || (company.said_for(v2.chat) < k->takes && (v2.all || std::find(v2.people.begin(), v2.people.end(), p.me) != v2.people.end() || (speaker_at(p, v2, at, r) && length(at - e) < 12))); } hush = towards(hush, talk ? 1 : 0, dt / (talk ? .25 : .8)); score.move(p, dt, talk); players.move(p, company, score.band_plays, score.band_age, dt); if (score.band_plays) score.band_at = band::middle(p, score.band_at);
        went.resize(Play::rides()); push.resize(Play::rides()); for (std::size_t r = 0; r < went.size(); ++r) { const V3 u = p.velocity(static_cast<int>(r)); V3 a = dt > 0 ? (u - went[r]) / std::max(dt, 1e-3) : V3(); if (length(a) > 30) a = V3(); push[r] += (a - push[r]) * (1 - std::exp(-dt / .22)); went[r] = u; }
        around(p, e, dt); teach.move(p, dt); shudder.move(p, bangs, eye_was, dt);
        const int r = in && !outside_view(p) ? s.ride : -1; if (r != nods) { nods = r; if (r < 0) nod = Nod(); } const V3 a = r >= 0 ? push[static_cast<std::size_t>(r)] : V3(); nod.step(r >= 0 ? V3(-dot(a, q.left), dot(a, q.forward), dot(a, q.up)) : V3(), dt); rails(p, e);
    }
    /// every axle near the ear knocks over every joint: 15 m from one to the next, however fast the train runs
    void rails(const Play& p, const V3& e) {
        const Railway& q = p.rail; const Line& l = q.line(); if (knocks.hard.empty()) { bool was = false; const Line& r = p.v->rail; knocks.hard.push_back(254); for (double x = r.begin(); x < r.end(); x += .5) { const bool b = r.is(x, Line::Bridge); if (b != was) knocks.hard.push_back(x); was = b; } }
        const auto place = [&](std::size_t i, std::size_t n) { const Vehicle& c = q.t.v[i]; return q.t.middle(i) + (n < 2 ? .5 : -.5) * c.bogies + (n % 2 ? -1 : 1) * (c.engine ? 1.15 : .90); };
        axles.clear(); for (std::size_t i = 0; i < q.t.v.size(); ++i) for (std::size_t n = 0; n < 4; ++n) { const double x = place(i, n); axles.push_back(q.uphill ? -x : x); }
        const int now_ = q.turns * 4 + (q.uphill ? 1 : 0) + (q.side ? 2 : 0); knocks.step(axles, now_ != on_line, blows); on_line = now_; const double v = std::abs(q.t.speed), k = v / (40 / 3.6), slow = soft(80, 60, v * 3.6); if (blows.empty() || v < .12 || slow <= 0) return;
        // only the four bogies nearest to the ear: further away the blows run into each other
        std::vector<double> far; for (std::size_t b = 0; b * 2 < axles.size(); ++b) far.push_back(length(l.at((q.uphill ? -.5 : .5) * (axles[2 * b] + axles[2 * b + 1])) - e)); std::vector<double> order = far; std::sort(order.begin(), order.end()); const double most = order.size() > 4 ? order[3] : 1e9; const bool aboard = p.own().s.ride >= 0 && q.index(p.own().s.ride) >= 0 && !outside_view(p); if (q.hidden() && !aboard) return;
        for (const Knocks::Blow& b : blows) {
            if (far[b.axle / 2] > most + 1e-9) continue; int n = static_cast<int>(roll() * (b.hard ? 2 : 4)); if (!b.hard && n >= last_knock) ++n; if (!b.hard) last_knock = n; const std::string name = (b.hard ? "joint_hard_" : "joint_") + std::to_string(n + 1); const V3 at = l.at(q.uphill ? -axles[b.axle] : axles[b.axle]) + V3(0, 0, .25);
            hear(p, name, at, slow * clamp(.30 + .62 * k, 0, 1) * (aboard ? 1 : 1 - .72 * indoors), (b.axle < 4 ? .95 : 1) * (.97 + .06 * roll()), 4, 380);
        }
    }
    /// collector, wipers and doors of the train. The wire of the hidden siding ends at its gate
    void train_parts(const Play& p, double dt) {
        const Railway& q = p.rail; if (q.ride.empty()) return; const double m = q.t.middle(0) - 2.2, high = (q.side && std::abs(m) > pull::kWire) || !q.t.hands.current ? parts::kFolded : parts::wire(q.line(), m); collector = collector < 0 ? high : towards(collector, high, dt * .45);
        const bool rain = p.weather.rain > .04 && !tunnel(p, 0); if (rain || wipe > 0) { wipe += dt / (p.weather.rain > .5 ? 1. : 1.6); if (wipe >= 1) wipe = rain ? wipe - 1 : 0; }
        if (p.weather.rain > .04 || swipe > 0) { swipe += dt / (p.weather.rain > .5 ? .9 : 1.4); if (swipe >= 1) swipe = p.weather.rain > .04 ? swipe - 1 : 0; }      // the wipers of the cars
        const bool still = std::abs(q.t.speed) < .05, look = still && (platform_again -= dt) < 0; if (look) platform_again = 1; if (!still) { platform_again = 0; foot.fill(false); platform.fill(false); } const double leaves = q.leaves();
        for (std::size_t i = 1; i < q.ride.size(); ++i) {
            const int r = q.ride[i]; if (r < 1 || r > 4) continue; const Pose c = q.pose(i); CoachDoors& d = coach_doors[static_cast<std::size_t>(r - 1)];
            for (std::size_t k = 0; k < 6; ++k) {
                const bool entrance = k < 2; const V3 w = from_ride(c, parts::coach_doors()[k]); const std::size_t n = static_cast<std::size_t>(r - 1) * 2 + k; if (entrance && look) { V3 at; const bool ground = p.step_off(r, static_cast<int>(k), at); foot[n] = ground; platform[n] = ground && to_ride(c, at).z > -.3; } bool open = entrance && still && platform[n] && leaves > 2.6;      // on the open line only for somebody who stands there
                const int next = k == 2 || k == 3 ? p.next_coach(r, k == 2) : 1; const bool leads = next > 0 && q.ride[static_cast<std::size_t>(next)] > 0 && q.ride[static_cast<std::size_t>(next)] < 5;      // the door in the end wall stays shut where no coach follows
                if ((!entrance && leads) || (still && foot[n] && entrance)) for (const Person& h : p.people) if (h.here && h.s.seat < 0 && length(p.world(h.s, V3()) - w) < (d[k] > .5 ? 1.9 : 1.45)) open = true;
                const double was = d[k]; d[k] = towards(was, open ? 1 : 0, dt / (entrance ? 1.9 : .8)); if ((open && was <= 0) || (!open && was >= 1)) hear(p, "door_slide", w + V3(0, 0, 1), entrance ? .7 : .3, open ? 1 : .93, 2, entrance ? 35 : 14);
            }
        }
    }

private:
    std::uint32_t dice = 99;
    double roll() { dice = dice * 1664525u + 1013904223u; return (dice >> 8) / 16777216.; }
    static bool v_inside(const Play& p) { return under_roof(p) && !outside_view(p); }
    void hear(const Play& p, const std::string& n, const V3& at, double loud, double pitch, double near, double far, bool head = false) { Bang b; b.key = (std::uint64_t{50} << 40) + ++count; b.sound = n; b.at = at; b.loud = loud; b.pitch = pitch; b.near = near; b.far = far; b.until = p.clock + .6; b.head = head; bangs.push_back(b); }
    static V3 train_at(const Play& p, std::size_t i) { return p.rail.pose(i).at + V3(0, 0, 1.5); }

    /// the room, the feet of the others, motors, the watch and the village at the bridge
    void around(const Play& p, const V3& e, double dt) {
        const bool inside = v_inside(p); const ears::Hear say = [&](const std::string& n, const V3& at, double loud, double pitch, double near_, double far_) { hear(p, n, at, loud, pitch, near_, far_); }; room.move(p, e, inside, inside && Play::sheet(p.own().s.ride).kind != RideKind::Car, p.black > .95, dt);
        feet.move(p, company, e, indoors, say); motors.move(p, e, dt, say); tick.move(p, dt); for (const Bang& b : company.crowd.now) hear(p, b.sound, b.at, b.loud, b.pitch, b.near, b.far);
    }
    /// woods, shore: looked at twice a second
    void surroundings(const Play& p, const V3& e) {
        look_again = .5; int n = 0; p.v->world.posts_near(e.x, e.y, 24, [&](const Post&) { ++n; }); forest += (clamp(n / 34., 0, 1) - forest) * .5; int w = 0; V3 sum; if (e.y > 2200 && e.z < p.lake.level + 25) for (int i = 0; i < 12; ++i) { const double a = i * kPi / 6, r = i % 2 ? 9 : 22; const V3 q(e.x + std::cos(a) * r, e.y + std::sin(a) * r, p.lake.level + 1.5); const Touch t = p.v->world.down(q, 12); if (!t.ok || t.at.z < p.lake.level - .05) { ++w; sum += q; } }
        const double high = clamp(1 - (e.z - p.lake.level) / 22, 0, 1); shore += (clamp(w / 5., 0, 1) * high - shore) * .5; if (w) shore_at = sum / w;
    }
    void thunder(const Play& p) {
        const Weather::Flash& f = p.weather.flash; if (f.at <= heard_flash || p.clock < f.at) return; const double far = length(f.where - eye_was); if (p.clock < f.at + far / 340) return; heard_flash = f.at; if (p.clock > f.at + far / 340 + 3) return; hear(p, far < 1100 ? "thunder_1" : far < 2400 ? "thunder_2" : "thunder_3", f.where, clamp(1.25 - far / 5200, .25, 1) * f.strong, .94 + .12 * roll(), 2000, 9000, true);
    }
    /// the bells of the church count the hours, at noon and at six they ring
    void bells(const Play& p, double dt) {
        const int h = static_cast<int>(p.weather.hour); if (last_hour < 0) last_hour = h; if (h != last_hour) { last_hour = h; if (h >= 6 && h <= 22) { bell_left = (h + 11) % 12 + 1; bell_wait = 0; } } if (bell_left > 0 && (bell_wait -= dt) <= 0) { bell_wait = 1.7; --bell_left; hear(p, "bell_hour", church(), .9, 1, 30, 2600); if (bell_left <= 0 && (last_hour == 12 || last_hour == 18)) hear(p, "church_bell", church(), .9, 1, 30, 2600); }
    }
    static V3 church() { return {-134.6, 2698.8, 27}; }

public:
    // ------------------------------------------------------------------ everything together
    void fill(const Play& p, Show& s) const {
        s.time = p.clock; s.saves = p.saves; s.things.clear(); s.lights.clear(); s.sounds.clear(); s.view = view(p); p.weather.fill(s.air, p.clock); for (int i = 0; i < 8; ++i) { const auto k = static_cast<std::size_t>(i); s.lake.height[k] = p.lake.size(i); s.lake.phase[k] = p.lake.phase(i, p.clock); s.lake.number[k] = Lake::number(p.lake.waves[k]); s.lake.heading[k] = p.lake.heading + p.lake.waves[k].heading; }
        things(p, s); people(p, s); lamps(p, s); sounds(p, s); speech(p, s); s.room = room.now; walls.fill(p, s.view.at, v_inside(p), s.sounds); score.fill(s.sounds); words(p, s); s.feel = shudder.now;
    }

    // ------------------------------------------------------------------ vehicles
    static Pose wheel(const Pose& c, const V3& hub, double steer, double turned, bool left) {
        const V3 f = c.forward * std::cos(steer) + c.left * std::sin(steer), l = c.left * std::cos(steer) - c.forward * std::sin(steer), a = f * std::cos(turned) - c.up * std::sin(turned); Pose w; w.at = hub; w.up = c.up * std::cos(turned) + f * std::sin(turned); w.forward = left ? -a : a; w.left = left ? -l : l; return w;
    }
    static bool lit(const Play& p, int r) { const Machine& m = p.mach(r); return p.traffic.index(r) >= 0 ? p.weather.dark() || p.weather.rain > .2 || p.weather.fog > .5 : m.there && (m.lamps || (m.driver >= 0 && p.weather.dark())); }
    /// the boats are drawn with the bow at -y: the same place, half a turn round
    static Pose about_turn(Pose q) { q.forward = -q.forward; q.left = -q.left; return q; }
    /// a place in a vehicle as the rules count it, for the model that is drawn
    static Pose in_model(int r, Pose q) { if (!Play::sheet(r).turned) return q; for (V3* a : {&q.at, &q.forward, &q.left, &q.up}) { a->x = -a->x; a->y = -a->y; } return q; }
    /// how the levers of the engine stand
    static Desk desk(const Train& t) { Desk a; a.power = std::max(t.hands.lever, 0.); a.electric = std::max(-t.hands.lever, 0.); a.air = std::max(t.hands.air, t.hands.emergency ? 1. : 0.); a.direction = t.hands.reverser; return a; }
    /// what moves on a vehicle of the train (gl_parts.h), also on the mail carriage while it stands alone in the mountain
    void train(const Play& p, int r, const Drawn& d, Show& s) const {
        const Railway& q = p.rail; const int i = q.index(r); std::vector<Gear> o; const double far = length(d.at.at - s.view.at);
        if (i >= 0) { const auto k = static_cast<std::size_t>(i); parts::running(o, q.t.v[k], q.line(), q.t.middle(k), d.at, q.back[k] != 0, q.back[k] ? -q.t.x : q.t.x); }
        else { const Line& l = p.v->side_up.empty() ? p.v->up : p.v->side_up; parts::running(o, mail_carriage(), l, l.nearest(d.at.at), d.at, false, 0); }
        if (r == 0) {
            parts::collector(o, collector); if (far < 60) { const Train& t = q.t; const double v = std::abs(t.speed) * 3.6, press = 5 - (t.hands.emergency ? 5 : 1.6) * t.pipe, cyl = 3.8 * t.pipe; Desk a = desk(t); a.speed = v; a.pipe = press; a.cylinder = cyl; a.force = t.power / 1000 * (t.hands.reverser < 0 ? -1 : 1); a.wiper = .5 - .5 * std::cos(2 * kPi * wipe); parts::cab(o, a, false); Desk b; b.speed = v; b.pipe = press; b.cylinder = cyl; b.hand_brake = 0; parts::cab(o, b, true); }
        } else if (r <= 4) parts::doors(o, coach_doors[static_cast<std::size_t>(r - 1)]);
        for (std::size_t k = 0; k < o.size(); ++k) { Drawn w; w.key = kPart + static_cast<std::uint64_t>(r) * 64 + k; w.on = d.key; w.model = o[k].model; w.at = o[k].at; w.own = d.own; w.lamps = d.lamps; s.things.push_back(w); }
    }
    /// what is inside a car (gl_cabin.h): seats, steering wheel, needles, pedals. From farther away only what stands still, from very far nothing
    void interior(const Play& p, int r, const Drawn& d, double steer, Show& s) const {
        const double far = length(d.at.at - s.view.at); const cabin::Cabin* c = far < 250 ? cabin::of(d.model) : nullptr; if (!c) return;
        const int t = p.traffic.index(r); const Machine& m = p.mach(r); const bool runs = t >= 0 || (m.there && m.driver >= 0 && !m.dead); const RideSheet& k = Play::sheet(r); const Rim* w = rim(k); cabin::Panel a; a.speed_kmh = std::abs(p.speed(r)) * 3.6; a.steer = w ? -steer * w->ratio / (2 * kPi) : 0;
        a.rpm = !runs ? 0 : t >= 0 ? gears(std::abs(p.speed(r))) * (k.name == "post_bus" ? .72 : 1) : m.rpm; a.fuel = runs ? .35 + .05 * r : 0; a.heat = runs ? .5 : 0; a.gas = t >= 0 ? .2 : runs ? std::max(m.gas, 0.) : 0; a.brake = t >= 0 ? (d.lamps & 4 ? .5 : 0) : runs ? std::max(-m.gas, 0.) : 0; a.lamps = (d.lamps & 1) != 0; a.dark = p.weather.dark(); a.hour = p.weather.hour; if (t >= 0 && k.name == "post_bus") { const Cruise& bus = p.traffic.car[static_cast<std::size_t>(t)]; a.next = bus.route == 0 ? p.routes.next_stop(bus.x, bus.way) : 5; } a.wiper = runs ? .5 - .5 * std::cos(2 * kPi * swipe) : 0;
        std::vector<Gear> o; cabin::show(o, d.model, a); if (far > 40) o.resize(std::min(o.size(), c->fixed.size() + c->loose.size() + 1));
        for (std::size_t i = 0; i < o.size(); ++i) { Drawn q; q.key = kPart + static_cast<std::uint64_t>(r) * 64 + i; q.on = d.key; q.model = o[i].model; q.at = o[i].at; q.own = d.own; q.lamps = d.lamps; s.things.push_back(q); }
    }
    /// what belongs to a boat, fixed to it. d: the boat as it is drawn; key: the first of its keys; rides: it is a vehicle of the rules
    void outfit(const Play& p, const Drawn& d, std::uint64_t key, bool cord, bool busy, bool manned, Show& s) const {
        const double metres = length(d.at.at - s.view.at); if (metres > 450) return; std::vector<Gear> o; tackle::fill(o, d.model == "boat_a", fleet.of(key), p.clock, metres, cord, busy, manned);
        for (std::size_t i = 0; i < o.size(); ++i) { Drawn q; q.key = key + i; q.on = d.key; q.model = o[i].model; q.at = half_turn(o[i].at); q.own = d.own; s.things.push_back(q); }
    }
    void boat(const Play& p, int r, const Drawn& d, Show& s) const {
        if (d.model != "boat_a" && d.model != "boat_b") return; const Machine& m = p.mach(r); const std::uint64_t key = tackle::kKeys + static_cast<std::uint64_t>(r) * 32; Pose c; if (!p.pose(r, c)) return;
        fleet.of(key).step(p.clock, m.steer, m.gas, m.driver >= 0 && !m.dead, tackle::Fleet::lean(c), tackle::share(p, r)); outfit(p, d, key, Play::sheet(r).name != "motor_boat", tackle::bailed(p, r), m.driver >= 0, s);
    }
    /// somebody sails the boat: he sits on the side of the wind with the tiller in his right hand and looks where the sails pull
    void skipper(const Play& p, const Mooring& m, std::size_t i, Show& s) const {
        if (length(m.at.at - s.view.at) > 500) return; const bool big = m.model == "sail_0"; const V3 grip_(-.09, big ? -2.28 : -1.68, .862); Drawn d; d.key = kDriver + 910 + i; d.model = big ? "people/man_1" : "people/woman_1"; d.act = "drive"; d.act_time = p.clock;
        d.at = parts::in(m.at, parts::put(big ? -.50 : -.41, grip_.y - .06, .10)); const V3 e = d.at.at + d.at.up * 1.2; alive(p, d, "", -1, d.at.at, yaw_of(d.at.forward), 1.2); Life& l = d.life; l.free = false; l.uneven = false; l.seat = .41; l.doing = "tiller"; l.looks = true; l.look = e + m.at.forward * 20 + m.at.left * (-3 + 5 * std::sin(p.clock * .11 + static_cast<double>(i)));
        l.hold[1].on = true; l.hold[1].at = from_ride(m.at, grip_); l.hold[1].along = unit(m.at.forward - m.at.left * .1); l.hold[1].tight = .70; s.things.push_back(d);
    }
    void things(const Play& p, Show& s) const {
        for (int r = 0; r < static_cast<int>(Play::rides()); ++r) {
            Drawn d; if (!p.pose(r, d.at)) continue; const RideSheet& c = Play::sheet(r); if (c.turned) d.at = about_turn(d.at); d.key = kRide + static_cast<std::uint64_t>(r); d.model = c.model; d.own = p.own().s.ride == r; const Machine& m = p.mach(r); const int t = p.traffic.index(r);
            if (c.kind == RideKind::Engine) d.lamps = 1u | (p.weather.dusk() || tunnel(p, r) ? 8u : 0u) | (p.rail.t.v.size() < 2 ? 2u : 0u); else if (c.kind == RideKind::Coach) d.lamps = 8; else if (c.kind == RideKind::Car) { const bool on = lit(p, r); d.lamps = (on ? 3u : t >= 0 || m.driver >= 0 ? 1u : 0u) | ((t >= 0 ? p.traffic.car[static_cast<std::size_t>(t)].wait > 0 : m.driver >= 0 && m.gas < -.03) ? 4u : 0u) | (c.name == "post_bus" && p.weather.dark() ? 8u : 0u); }
            s.things.push_back(d); if (c.kind == RideKind::Engine || c.kind == RideKind::Coach) train(p, r, d, s); if (c.kind == RideKind::Boat) boat(p, r, d, s); if (c.kind != RideKind::Car) continue;
            const CarSetup& k = c.car; double steer = m.steer, turned = m.roll; if (t >= 0) { const Cruise& q = p.traffic.car[static_cast<std::size_t>(t)]; steer = std::atan(k.wheelbase * q.bend(p.routes)); turned = q.turned; }
            interior(p, r, d, steer, s);
            for (int i = 0; i < 4; ++i) { const bool front = i < 2, left = i % 2 == 0; V3 hub; if (t < 0 && p.mine(r) && m.d.car) hub = m.b.at + m.b.turn.turn(m.d.car->hub(i)); else hub = from_ride(d.at, {left ? -k.track / 2 : k.track / 2, front ? k.model_front : k.model_front - k.wheelbase, k.radius}); Drawn w; w.key = kWheel + static_cast<std::uint64_t>(r * 4 + i); w.model = c.wheel; w.own = d.own; w.at = wheel(d.at, hub, front ? steer : 0, std::fmod(turned, 2 * kPi), left); s.things.push_back(w); }
        }
        for (std::size_t i = 0; i < p.moorings.size(); ++i) { Drawn d; d.key = kBoat + i; d.model = p.moorings[i].model; d.at = about_turn(p.moorings[i].at); s.things.push_back(d); if (i < 56 && (d.model == "boat_a" || d.model == "boat_b")) { fleet.of(tackle::kMoored + i * 32).step(p.clock, 0, 0, false, 0, 0); outfit(p, d, tackle::kMoored + i * 32, true, false, false, s); } if (p.moorings[i].model.compare(0, 5, "sail_") == 0) skipper(p, p.moorings[i], i, s); }
        other.step(p); if (other.there) {
            Drawn d; d.key = kBoat + 900; d.model = "boat_b"; d.at.at = other.point(0, -.12); d.at.forward = yaw_forward(other.yaw); d.at.left = V3(-d.at.forward.y, d.at.forward.x, 0); d.at.up = V3(0, 0, 1); Drawn l = d; d.at = about_turn(d.at); s.things.push_back(d); fleet.of(tackle::kOther).step(p.clock, 0, .6, other.manned, 0, 0); outfit(p, d, tackle::kOther, true, false, true, s); if (other.lit) { l.key = kBoat + 901; l.model = "story/hand_lamp"; l.size = 2; l.at.at = other.point(2., .86); s.things.push_back(l); l.key = kBoat + 902; l.model = "story/hand_lamp_glow"; s.things.push_back(l); }
            if (other.manned) { Drawn m; m.key = kDriver + 900; m.model = "people/kobel"; m.act = "sit"; m.act_time = p.clock; const V3 a = other.point(-1.63, .04) + l.at.left * .32; if (place(p, m, -1, a, other.yaw)) { alive(p, m, "", -1, a, other.yaw, 1.10); m.life.free = false; m.life.seat = .30; m.life.doing = "tiller"; m.act = "drive"; m.life.hold[1] = tiller(fleet.of(tackle::kOther), p.clock, l.at); s.things.push_back(m); } }
        }
        // gates, doors, water and small things of the story
        for (std::size_t i = 0; i < p.v->things.things.size(); ++i) {
            const Thing& t = p.v->things.things[i]; if (!p.there(t)) continue; Drawn d; d.key = kThing + i; d.model = t.model; d.at = t.hand ? t.at_hour(p.weather.hour) : t.pose(i < p.moved.size() ? p.moved[i] : 0);
            if (t.on.empty()) { if (length(d.at.at - s.view.at) > 600) continue; } else { const int r = ride_number(t.on); Pose c; if (r < 0 || !p.pose(r, c)) continue; if (t.name == "boat_motor_cord") d.at = parts::in(tackle::motor(fleet.of(tackle::kKeys + static_cast<std::uint64_t>(r) * 32), p.clock), parts::seen(parts::put(0, tackle::kPin, 0), d.at));          // the handle turns with the motor
                d.on = kRide + static_cast<std::uint64_t>(r); d.at = in_model(r, d.at); } s.things.push_back(d);
        }
    }

    // ------------------------------------------------------------------ people
    /// people look along +y like everything else
    static Pose person(const V3& feet, double yaw) { return level_pose(feet, yaw); }
    static const char* act_name(Act a) { static const char* const n[] = {"stand", "walk", "run", "crouch", "swim", "fall", "sit", "drive"}; return n[std::min<std::size_t>(static_cast<std::size_t>(a), 7)]; }
    /// puts somebody into the frame of the vehicle that carries him, or into the valley
    static bool place(const Play& p, Drawn& d, int ride, const V3& at, double yaw) { d.at = person(at, yaw); Pose c; if (ride < 0) return true; if (!p.pose(ride, c)) return false; d.on = kRide + static_cast<std::uint64_t>(ride); d.at = in_model(ride, d.at); return true; }
    /// a point of the valley as the drawn person knows it
    static V3 seen_from(const Play& p, int ride, const V3& w) { Pose c; if (ride < 0 || !p.pose(ride, c)) return w; const V3 q = to_ride(c, w); return Play::sheet(ride).turned ? V3(-q.x, -q.y, q.z) : q; }
    /// what he does besides: whom he looks at, what he says, how the vehicle pushes him. who: name in the story, "" for a stranger
    void alive(const Play& p, Drawn& d, const std::string& who, int ride, const V3& at, double yaw, double head) const {
        Life& l = d.life; const V3 my = Company::valley(p, ride, at + V3(0, 0, head)); V3 w; bool speaks = false, hears = false; l.uneven = ride < 0;
        if (who.empty() ? company.glance(p, my, d.key, w) : company.focus(p, who, my, w, speaks, hears)) { l.looks = true; l.look = seen_from(p, ride, w); } l.listens = hears; if (!who.empty()) l.mood = company.mood_of(who);
        if (speaks) for (const Plot::Voice& v : company.voices) if (v.who == who) { l.says = v.said; l.said_for = company.said_for(v.chat); if (const Spoken* const q = p.v->story.voice(v.record)) { l.say_takes = q->takes; l.sounds = q->sounds; } break; }
        Pose c; if (ride >= 0 && static_cast<std::size_t>(ride) < push.size() && p.pose(ride, c)) { const V3& a = push[static_cast<std::size_t>(ride)]; const double x = -dot(a, c.left), y = dot(a, c.forward), si = std::sin(yaw), co = std::cos(yaw); l.push = V3(x * co - y * si, x * si + y * co, dot(a, c.up)); }
    }
    /// where the feet of somebody who sits have room: behind the front seats of a car there is little
    static void foot_room(Life& l, int ride, const V3& at) { if (ride < 0) return; for (const Seat& s : Play::sheet(ride).seats) if (length(s.at - at) < .05) { l.feet_from = s.feet_from; l.feet_to = s.feet_to; l.feet_side = s.feet_side; return; } }
    /// what the hands of a driver hold
    static Pose half_turn(Pose q) { for (V3* a : {&q.at, &q.forward, &q.left, &q.up}) { a->x = -a->x; a->y = -a->y; } return q; }
    /// the hand on the tiller. boat: its place, in the frame in which the hand is wanted
    static Grip tiller(const tackle::State& w, double clock, const Pose& boat) { const Pose m = parts::in(boat, tackle::motor(w, clock)); Grip g; g.on = true; g.at = from_ride(m, tackle::tiller_grip()); g.along = unit(m.forward + m.up * .12); g.tight = .74; return g; }
    void at_the_boat(const Play& p, Life& l, int r, const RideSheet& c) const {
        const tackle::State& w = fleet.of(tackle::kKeys + static_cast<std::uint64_t>(r) * 32); const Pose here = in_model(r, parts::put(0, 0, 0)); if (c.model != "boat_a") { l.doing = "tiller"; l.hold[1] = tiller(w, p.clock, here); return; }
        l.doing = "row"; l.beat = tackle::back_of(lerp(.23, w.beat, w.rows)); const tackle::Stroke k = tackle::stroke(w.beat, w.rows); for (const std::size_t i : {std::size_t{0}, std::size_t{1}}) l.hold[i] = tackle::hand_on(parts::in(here, tackle::oar(i ? 1 : -1, k)));
    }
    /// the can in the hand of somebody who bails: the hand that is nearer to the edge of the boat
    void bails(const Play& p, Drawn& d, int i, Show& s) const {
        if (!tackle::bails(p, i)) return; const Person& q = p.people[static_cast<std::size_t>(i)]; const RideSheet& c = Play::sheet(q.s.ride); const double x = c.seats[static_cast<std::size_t>(q.s.seat)].at.x, out = x < -.05 ? -1 : 1; const Pose at = parts::in(d.at, tackle::scoop(p.clock + .4 * i, out));
        d.life.hold[out > 0 ? 1 : 0] = grip(at, {0, 0, 0}, .72); Drawn t; t.key = tackle::kBail + static_cast<std::uint64_t>(i); t.model = "story/boat_bailer"; t.on = d.on; t.at = at; t.own = d.own; s.things.push_back(t);
    }
    void at_the_wheel(const Play& p, Drawn& d, int r) const {
        const RideSheet& c = Play::sheet(r); Life& l = d.life; l.seat = seat_height(c, 0); if (c.kind == RideKind::Engine) { l.doing = "drive_train"; const auto h = parts::handles(desk(p.rail.t)); for (const std::size_t k : {std::size_t{0}, std::size_t{1}}) { l.hold[k].on = true; l.hold[k].at = h[k].at; l.hold[k].along = h[k].along; l.hold[k].tight = h[k].tight; } return; } if (c.kind == RideKind::Boat) { at_the_boat(p, l, r, c); return; } l.doing = c.name == "post_bus" ? "drive_bus" : "drive_car"; const Rim* w = rim(c); if (!w) return;
        const int t = p.traffic.index(r); const double steer = t >= 0 ? std::atan(c.car.wheelbase * p.traffic.car[static_cast<std::size_t>(t)].bend(p.routes)) : p.mach(r).steer; l.wheel = true; l.hub = w->at; l.axis = w->axis; l.rim = w->radius; l.turned = -steer * w->ratio;
    }
    /// a thing in the frame of a drawn person: x right, y ahead, z up of him; forward and up of the thing likewise
    static Pose held(const Drawn& d, const V3& at, const V3& forward, const V3& up) { const auto way = [&](const V3& q) { return d.at.left * -q.x + d.at.forward * q.y + d.at.up * q.z; }; Pose o; o.at = d.at.at + way(at); o.up = unit(way(up)); const V3 f = way(forward); o.forward = unit(f - o.up * dot(f, o.up)); o.left = cross(o.up, o.forward); return o; }
    static void show_held(const Drawn& d, std::uint64_t n, const std::string& model, const Pose& at, Show& s) { Drawn t; t.key = kThing + 900 + n; t.model = model; t.on = d.on; t.at = at; s.things.push_back(t); }
    static Grip grip(const Pose& c, const V3& at, double tight) { Grip g; g.on = true; g.at = from_ride(c, at); g.along = c.forward; g.tight = tight; return g; }
    /// the old letter in the hands of whoever gets it: he takes it up and reads, then lets it sink and answers, with the paper still in his left hand
    bool letter(const Play& p, Drawn& d, const Extra& e, std::uint64_t n, Show& s) const {
        for (const Plot::Voice& v : company.voices) {
            if (v.line.size() < 12 || v.line.compare(0, 8, "letter_l") != 0 || !v.others.count(e.who)) continue; const bool page = v.who == "letter"; const double t = company.said_for(v.chat), low = page ? 1 - soft(.05, .95, t) : v.line.compare(v.line.size() - 4, 4, ".002") == 0 ? soft(0, .9, t) : 1;
            static const std::array<double, 24> half{{.150, .074, .074, .074, .074, .063, .074, .090, .068, .063, .068, .052, .074, .068, .063, .074, .068, .052, .052, .063, .068, .074, .063, .063}}; const int k = std::atoi(v.line.substr(8, 2).c_str()); if (k < 1 || k > 24) continue; const double w = half[static_cast<std::size_t>(k - 1)] - .006, down = e.sits ? e.high - .45 : 0;
            const V3 at = lerp(e.sits ? V3(0, .38, .93 + down) : V3(0, .40, 1.24), e.sits ? V3(-.16, .32, .74 + down) : V3(-.17, .30, 1.06), low), up = lerp(V3(0, -.62, .78), V3(.26, -.76, .60), low), ahead = lerp(V3(0, .78, .62), V3(.16, .60, .78), low); const Pose c = held(d, at, ahead, up);
            d.life.hold[0] = grip(c, {-w - .006, -.030, -.012}, -.04); if (low < .30) d.life.hold[1] = grip(c, {w + .006, -.030, -.012}, -.04);         // fingers flat behind the paper, thumbs in front of it
            if (page) { if (t > .5) d.life.doing = e.sits ? "sit_read" : "read"; d.life.looks = true; d.life.look = c.at + c.forward * (.04 * std::cos(.9 * t)); } show_held(d, n, "story/letter_" + v.line.substr(8, 2), c, s); (void)p; return true;
        }
        return false;
    }
    /// the hand lamp in the right hand, its light is made in lamps()
    static void lamp_in_hand(Drawn& d, std::uint64_t n, double z, Show& s) { const Pose c = held(d, {.27, .24, z}, {-.04, 1, -.16}, {0, .16, 1}); d.life.hold[1] = grip(c, {0, -.016, .084}, .60); show_held(d, n, "story/hand_lamp", c, s); show_held(d, n + 1, "story/hand_lamp_glow", c, s); }
    void people(const Play& p, Show& s) const {
        const auto on = [&](int r) { return kRide + static_cast<std::uint64_t>(r); }; const auto busy = [&](int r, int k) { for (const Person& q : p.people) if (q.here && q.s.ride == r && q.s.seat == k) return true; return false; };
        // who sits in the train, and what lies on the tables
        for (std::size_t i = 0; i < p.v->stands.fixed.size(); ++i) { const Stands::Fixed& f = p.v->stands.fixed[i]; const int r = p.fixed_ride[i]; if (r < 0) continue; if (p.rail.index(r) < 0) continue; Drawn d; d.key = kFixed + i; d.on = on(r); d.model = f.model; d.at = level_pose(f.at, f.yaw); if (f.model.compare(0, 7, "people/") == 0) { d.act = "sit"; d.act_time = p.clock + static_cast<double>(i) * 3.7; d.life.seat = seat_height(Play::sheet(r), 1); alive(p, d, "", r, f.at, f.yaw, 1.2); } s.things.push_back(d); }
        for (int i = 0; i < kPlayers; ++i) {
            const Person& q = p.people[static_cast<std::size_t>(i)]; if (!q.here) continue; Drawn d; d.key = kPerson + static_cast<std::uint64_t>(i); d.model = player_model(q.part < 0 ? i : q.part); d.act = act_name(q.s.act); d.act_time = q.s.act == Act::Walk || q.s.act == Act::Run || q.s.act == Act::Crouch ? (i == p.me ? p.walk.walked : q.legs) : p.clock; d.own = i == p.me && !outside_view(p); const bool seat = q.s.ride >= 0 && q.s.seat >= 0;
            const double yaw = seat ? Play::sheet(q.s.ride).seats[static_cast<std::size_t>(q.s.seat)].yaw : q.s.yaw; if (!place(p, d, q.s.ride, q.s.at, yaw)) continue; alive(p, d, (q.part < 0 ? i : q.part) == 0 ? "you" : q.role, q.s.ride, q.s.at, yaw, Play::tall(q.s)); d.life.free = false; if (seat) d.life.seat = seat_height(Play::sheet(q.s.ride), q.s.seat); if (seat) foot_room(d.life, q.s.ride, q.s.at); if (q.s.act == Act::Drive) at_the_wheel(p, d, q.s.ride); if (seat) bails(p, d, i, s);
            d.life.looks = true; V3 look = p.world(q.s, Play::above(q.s)) + p.look(q.s) * 9; signs::show(p, i, d.life, look); d.life.look = seen_from(p, q.s.ride, look); if (q.s.lamp && !q.s.sign && !seat && q.s.act != Act::Swim && q.s.act != Act::Fall) lamp_in_hand(d, 2 * static_cast<std::uint64_t>(i), q.s.act == Act::Crouch ? .62 : 1.02, s); s.things.push_back(d);
        }
        // everybody of the story whom the computer plays
        for (std::size_t i = 0; i < company.people.size(); ++i) {
            const Extra& e = company.people[i]; if (!e.here || !e.job) continue; Drawn d; d.key = kFriend + i; d.model = std::string("people/") + e.job->model; d.act = act_name(e.s.act); d.act_time = e.s.act == Act::Walk || e.s.act == Act::Run || e.s.act == Act::Crouch ? e.legs : p.clock + e.phase; if (!place(p, d, e.s.ride, e.s.at, e.s.yaw)) continue;
            alive(p, d, e.who, e.s.ride, e.s.at, e.s.yaw, Company::head_height(e)); d.life.free = false; d.life.doing = e.doing; if (d.life.doing == "clap") d.life.beat = company.crowd.beat(e.who); if (e.sits) d.life.seat = e.high; if (e.sits) foot_room(d.life, e.s.ride, e.s.at); if (e.drives) at_the_wheel(p, d, e.s.ride); else if (e.lamp && !e.sits) lamp_in_hand(d, 20 + 2 * i, e.s.act == Act::Crouch ? .55 : .84, s); else { std::vector<Drawn> has; const bool reads = letter(p, d, e, 20 + 2 * i, s); if (!players.show(p, e, i, d, reads, s, has)) holding.show(p, e, i, d, reads, s, has); s.things.push_back(d); s.things.insert(s.things.end(), has.begin(), has.end()); continue; } s.things.push_back(d);
        }
        // the other drivers
        for (const Cruise& c : p.traffic.car) { const std::string& n = Play::sheet(c.ride).name; if (busy(c.ride, 0)) continue; Drawn d; d.key = kDriver + static_cast<std::uint64_t>(c.ride); d.model = n == "post_bus" ? "people/bus_driver" : n == "silver_car" ? "people/kobel" : n == "red_car" ? "people/man_1" : "people/woman_1"; d.act = "drive"; d.act_time = p.clock; const V3& at = Play::sheet(c.ride).seats[0].at; if (!place(p, d, c.ride, at, 0)) continue; const bool talks = n == "post_bus" && std::any_of(company.voices.begin(), company.voices.end(), [](const Plot::Voice& v) { return v.others.count("bus_driver") > 0; }); alive(p, d, talks ? "bus_driver" : "", c.ride, at, 0, 1.2); at_the_wheel(p, d, c.ride); s.things.push_back(d); }
    }

    // ------------------------------------------------------------------ lamps
    static Shining beam(std::uint64_t key, const Pose& c, const V3& at, double down, double lumen, double reach, double inner, double outer, bool shadow) { Shining l; l.key = key; l.at = from_ride(c, at); l.to = unit(c.forward - c.up * down); l.r = 1; l.g = .92; l.b = .80; l.lumen = lumen; l.reach = reach; l.inner = inner; l.outer = outer; l.size = .06; l.shadow = shadow; return l; }
    void lamps(const Play& p, Show& s) const {
        const V3 e = s.view.at; for (int r = 0; r < static_cast<int>(Play::rides()); ++r) {
            Pose c; if (!p.pose(r, c)) continue; const double far = length(c.at - e); if (far > 700) continue; const RideSheet& k = Play::sheet(r); const std::uint64_t key = kLight + static_cast<std::uint64_t>(r * 16); const bool dim = p.weather.dusk() || tunnel(p, r);
            if (k.kind == RideKind::Engine) { if (dim) for (std::size_t i = 0; i < k.front.size(); ++i) s.lights.push_back(beam(key + i, c, k.front[i], .045, i ? 5200 : 2600, 240, .07, i ? .26 : .40, i == 1)); if (dim && far < 60) { Shining l; l.key = key + 9; l.at = from_ride(c, {.3, 4.9, 3.2}); l.r = 1; l.g = .85; l.b = .65; l.lumen = 60; l.reach = 4; s.lights.push_back(l); } }
            else if (k.kind == RideKind::Coach) { if (k.name != "mail_1974" && far < 55 && dim) for (int i = 0; i < 6; ++i) { Shining l; l.key = key + static_cast<std::uint64_t>(i); static const double lamp_y[] = {-6.2, -2.1, 2.1, 6.0, -7.9, 7.9}; const bool hall = i > 3; l.at = from_ride(c, {0, lamp_y[i], hall ? 3.35 : 3.30}); l.to = -c.up; l.r = 1; l.g = .89; l.b = .74; l.lumen = hall ? 500 : 950; l.reach = hall ? 4 : 7.5; l.inner = .9; l.outer = 1.45; l.size = hall ? .15 : .35; s.lights.push_back(l); } }
            else if (k.kind == RideKind::Car && lit(p, r)) { const bool bus = k.name == "post_bus"; for (std::size_t i = 0; i < k.front.size(); ++i) s.lights.push_back(beam(key + i, c, k.front[i], .055, bus ? 1900 : 1300, 90, .20, .60, p.own().s.ride == r || far < 40)); if (far < 80) for (std::size_t i = 0; i < k.rear.size(); ++i) { Shining l; l.key = key + 4 + i; l.at = from_ride(c, k.rear[i]); l.to = -c.forward; l.r = 1; l.g = .03; l.b = .01; l.lumen = p.mach(r).gas < -.03 ? 90 : 22; l.reach = 7; l.inner = .6; l.outer = 1.3; l.size = .05; s.lights.push_back(l); } }
        }
        for (int i = 0; i < kPlayers; ++i) { const Person& q = p.people[static_cast<std::size_t>(i)]; if (!q.here || !q.s.lamp) continue; const V3 d = p.look(q.s); const double y = yaw_of(d); Shining l; l.key = kLight + 900 + static_cast<std::uint64_t>(i); l.at = p.world(q.s, V3(0, 0, q.s.seat >= 0 ? .95 : 1.28)) + V3(std::cos(y) * .22, -std::sin(y) * .22, 0) + yaw_forward(y) * .25; l.to = d; l.r = 1; l.g = .95; l.b = .86; l.lumen = 620; l.reach = 55; l.inner = .13; l.outer = .42; l.size = .02; l.shadow = i == p.me; s.lights.push_back(l); }
        for (std::size_t i = 0; i < company.people.size(); ++i) { const Extra& x = company.people[i]; if (!x.here || !x.lamp) continue; const double y = x.s.yaw; const V3 at = Company::feet_of(p, x); if (length(at - e) > 260) continue; Shining l; l.key = kLight + 960 + i; l.at = at + V3(std::cos(y) * .30, -std::sin(y) * .30, .78) + yaw_forward(y) * .22; l.to = unit(yaw_forward(y) - V3(0, 0, .30)); l.r = 1; l.g = .93; l.b = .80; l.lumen = 520; l.reach = 45; l.inner = .16; l.outer = .55; l.size = .03; l.shadow = length(at - e) < 45; s.lights.push_back(l); }
        const auto lamp = [&](std::uint64_t n, const V3& at, double lumen, double reach, bool shadow) { Shining l; l.key = kLight + 950 + n; l.at = at; l.r = 1; l.g = .80; l.b = .55; l.lumen = lumen; l.reach = reach; l.size = .05; l.shadow = shadow; s.lights.push_back(l); };
        bool own_lamps = false; for (std::size_t i = 0; i < p.v->things.lamps.size(); ++i) {
            const StoryLamp& t = p.v->things.lamps[i]; own_lamps = own_lamps || t.when == "light boathouse"; if (!p.there(t) || (!t.when.empty() && !p.happened(t.when)) || (t.dark && !p.weather.dark())) continue; Shining l; l.key = kLight + 2000 + i; l.at = t.at; l.to = t.to; if (!t.on.empty()) { const int r = ride_number(t.on); Pose c; if (r < 0 || !p.pose(r, c)) continue; l.at = from_ride(c, t.at); l.to = c.forward * t.to.y - c.left * t.to.x + c.up * t.to.z; }
            const double far = length(l.at - e); if (far > 60 + 4 * t.reach) continue; l.r = t.r; l.g = t.g; l.b = t.b; l.lumen = t.lumen; l.reach = t.reach; l.inner = t.inner; l.outer = t.outer; l.size = t.size; l.shadow = far < 25; s.lights.push_back(l);
        }
        if (!own_lamps && p.on.count("light boathouse")) if (const Spot* b = p.v->places.find("boathouse_room")) lamp(0, b->at + V3(0, 0, 2.6), 900, 14, true); other.step(p); if (other.lit) lamp(1, other.point(2.4, .95), 1800, 60, false);
    }

    // ------------------------------------------------------------------ sounds
    static double gears(double v) { static const double top[] = {4.6, 8.8, 13.2, 18.5, 60}; double lo = 0; for (const double t : top) { if (v < t) return lerp(lo > 0 ? 1500 : 900, 2700, (v - lo * .55) / (t - lo * .55)); lo = t; } return 2700; }
    void loop(Show& s, std::uint64_t n, const char* name, const V3& at, double volume, double pitch, double near, double far, bool head = false) const { volume *= 1 - .45 * hush; if (volume < .004) return; if (!head && length(at - s.view.at) > far * 1.15) return; Heard h; h.key = kLoop + n; h.sound = name; h.at = at; h.volume = clamp(volume, 0, 1); h.pitch = clamp(pitch, .1, 4); h.near = near; h.far = far; h.head = head; s.sounds.push_back(h); }
    /// the cafe is full in the afternoon and empty at night; boats at their ropes are heard when it is quiet, a stove burns in the morning and in the evening
    static double hours(const std::string& n, double h) { return n == "cafe_room" ? soft(6.5, 8.5, h) * soft(22.5, 21, h) : n == "stove" ? .6 + .4 * std::max(soft(11, 8, h), soft(16, 19, h)) : 1; }
    void sounds(const Play& p, Show& s) const {
        const V3 e = s.view.at; const Stand& me = p.own().s; const double in = indoors, out = 1 - .72 * in, under = std::max(in, room.closed), air = 1 - .72 * under, rock = 1 - .93 * p.deep; const Train& t = p.rail.t; const bool aboard = me.ride >= 0 && p.rail.index(me.ride) >= 0 && !outside_view(p), below = aboard && tunnel(p, me.ride); const Weather& w = p.weather;
        // the train: the wheels are heard at the nearest place of the train
        if (!p.rail.ride.empty()) {
            const double v = std::abs(t.speed), k = v / (40 / 3.6); V3 near_ = train_at(p, 0); double best = 1e18; for (std::size_t i = 0; i < t.v.size(); ++i) { const Pose c = p.rail.pose(i); const double y = clamp(dot(e - c.at, c.forward), -t.v[i].length / 2, t.v[i].length / 2); const V3 q = c.at + c.forward * y + V3(0, 0, .5); const double d = length(e - q); if (d < best) { best = d; near_ = q; } }
            const double far = p.rail.hidden() && !aboard ? .05 : 1; loop(s, 1, "rail_roll", near_, far * out * clamp(k * 1.1, 0, 1), clamp(.55 + .45 * k, .5, 1.6), 7, 900); loop(s, 2, "rail_joints", near_, far * soft(60, 80, v * 3.6) * (aboard ? .55 : out) * clamp(k * 2.4, 0, 1), clamp(k, .12, 2), 6, 420); const double bend = std::abs(p.rail.line().curvature(t.middle(0))); loop(s, 3, "rail_squeal", train_at(p, 0), far * out * clamp((bend * 95 - .32) * 1.6, 0, 1) * clamp(k * 1.7, 0, 1) * (1 - .8 * w.wet), .96 + .08 * k, 10, 700);
            const V3 L = train_at(p, 0); loop(s, 4, "loco_hum", L, far * .8 * out, 1, 4, 110); loop(s, 5, "loco_motor", L, far * out * clamp(k * 3, 0, 1) * (.35 + .65 * clamp(std::abs(t.hands.lever) * 1.4, 0, 1)), clamp(k, .15, 2.4), 6, 420); loop(s, 6, "loco_brake_air", L, far * out * air_flow, 1, 4, 90); const double braking = clamp(std::max(t.hands.air, t.hands.emergency ? 1. : 0.) * 1.3 + std::max(-t.hands.lever, 0.) * .4, 0, 1); loop(s, 7, "brake_squeal", near_, far * out * braking * soft(.25, .8, v) * soft(7, 2.2, v) * (1 - .5 * w.wet), 1, 8, 500);
            if (aboard) { loop(s, 8, "coach_inside", e, clamp(.16 + .84 * k, 0, 1) * in, clamp(.7 + .3 * k, .6, 1.35), 1, 5, true); if (below) loop(s, 9, "tunnel_rumble", e, clamp(k * 1.1, 0, 1), clamp(.75 + .25 * k, .6, 1.3), 1, 5, true); }
        }
        // cars and boats
        for (int r = 5; r < static_cast<int>(Play::rides()); ++r) {
            Pose c; if (!p.pose(r, c)) continue; const double d = length(c.at - e); if (d > 420) continue; const RideSheet& k = Play::sheet(r); const Machine& m = p.mach(r); const std::uint64_t n = 100 + static_cast<std::uint64_t>(r) * 8; const double v = p.speed(r), mute = me.ride == r && !outside_view(p) ? 1 : out * rock; const V3 at = c.at + c.up * .6;
            if (k.kind == RideKind::Car) {
                const int q = p.traffic.index(r); const bool runs = q >= 0 || m.driver >= 0; double turns = q >= 0 ? gears(v) : m.rpm, load = q >= 0 ? .45 : std::max(m.gas, 0.); if (q >= 0 && k.name == "post_bus") turns *= .72; const char* engine = k.name == "post_bus" ? "bus_engine" : k.model == "jeep_body" ? "jeep_engine" : "car_engine"; const double normal = k.name == "post_bus" ? 1400 : k.model == "jeep_body" ? 2000 : 2500, up = soft(950, 1500, turns);
                if (runs) { loop(s, n, engine, at, motors.level(r) * mute * (.40 + .60 * load) * (k.model == "bus_body" ? 1 : up), turns / normal, 3.5, 330); if (k.model != "bus_body") loop(s, n + 1, "car_idle", at, motors.level(r) * mute * .8 * (1 - up), turns / 850, 2.5, 70); } bool loose = false; if (q < 0) loose = m.d.s && p.mine(r) ? m.d.ground != Ground::Asphalt && m.d.ground != Ground::Stone : p.v->surface(c.at, Ground::Asphalt) != Ground::Asphalt; loop(s, n + 2, loose ? "gravel_roll" : "car_roll", at, mute * clamp(v / 15, 0, 1), loose ? clamp(.75 + v / 28, .7, 1.4) : clamp(.8 + v / 80, .8, 1.2), 3.5, 260); if (q < 0 && p.mine(r)) loop(s, n + 3, "tyre_skid", at, mute * m.d.skid * (loose ? .15 : 1), 1, 5, 260);
            } else if (k.kind == RideKind::Boat) { const double g = std::abs(m.rpm); if (m.driver >= 0 && !m.dead) loop(s, n, "boat_motor", from_ride(c, {0, -k.half.y, .5}), mute * (.35 + .65 * clamp(g, 0, 1)), .34 + .66 * g, 3, 500); if (m.there && !m.moored) loop(s, n + 1, "boat_wash", at, mute * clamp((v - .4) / 5, 0, 1), clamp(.7 + v / 20, .7, 1.4), 3, 160); }
        }
        // water
        loop(s, 20, "water_lap", shore_at, shore * std::min(out, 1 - .5 * room.closed) * rock * (.45 + .55 * w.wind), 1, 14, 60); { std::array<std::pair<double, std::size_t>, 4> best; best.fill({0, 0}); const auto& all = p.v->water.voices; for (std::size_t i = 0; i < all.size(); ++i) { const double d = std::max(length(all[i].at - e), 4.), x = all[i].loud / (d * d) * (all[i].fall ? 30 : 1); std::size_t k = 4; while (k > 0 && x > best[k - 1].first) --k; if (k < 4) { for (std::size_t j = 3; j > k; --j) best[j] = best[j - 1]; best[k] = {x, i}; } } for (const auto& b : best) if (b.first > 0) { const auto& q = all[b.second]; loop(s, 3000 + b.second, q.fall ? "waterfall" : "stream", q.at, out * rock * (q.fall ? 1 : clamp(.25 + .75 * q.loud, 0, 1)), q.fall ? 1 : .92 + .16 * ((b.second * 37 % 100) / 100.), q.fall ? 22 : 5, q.fall ? 1300 : 130); } }
        // air, rain, animals. Deep in the mountain nothing of it is heard
        const double sky = 1 - p.deep, day = Weather::daylight(w.hour), calm = (1 - clamp(w.rain * 2.2, 0, 1)) * (1 - .6 * w.wind), high = clamp((e.z - 200) / 500, 0, 1); loop(s, 30, "wind_open", e, sky * air * clamp((.18 + 1.05 * w.wind) * (.35 + .65 * std::max(high, 1 - forest)), 0, 1), .9 + .25 * w.wind, 1, 5, true); loop(s, 31, "wind_trees", e, sky * air * forest * clamp(.12 + 1.2 * w.wind, 0, 1), .92 + .2 * w.wind, 1, 5, true);
        const bool open = me.ride < 0 || Play::sheet(me.ride).kind == RideKind::Boat || outside_view(p); if (open) loop(s, 32, "wind_head", e, (1 - room.closed) * clamp((wind_at_head - 3.5) / 22, 0, 1), .8 + wind_at_head / 60, 1, 5, true); loop(s, 33, "rain", e, sky * w.rain * (1 - .97 * under), 1, 1, 5, true); loop(s, 34, "rain_roof", e, sky * w.rain * std::max(in, room.rain_above(p)), 1, 1, 5, true); loop(s, 35, "storm_wind", e, sky * w.storm * air, 1, 1, 5, true);
        const double lake_ = p.lake.level + 2 > e.z && shore > .95 && forest < .02 ? .35 : 1, land = sky * air * calm * lake_ * (e.z < 1500 ? 1 : 0); loop(s, 36, "birds_day", e, land * day * soft(20.2, 18.6, w.hour) * (.35 + .65 * forest), 1, 1, 5, true); const double dusk = std::max(soft(4.4, 5.4, w.hour) * soft(7.6, 6.4, w.hour), soft(17.8, 19, w.hour) * soft(21.3, 20.4, w.hour)); loop(s, 37, "birds_evening", e, land * dusk, 1, 1, 5, true); loop(s, 38, "crickets", e, land * std::max(1 - day, dusk * .5) * (e.z < 700 ? 1 : 0) * (1 - forest * .6), 1, 1, 5, true); loop(s, 39, "cowbells", {-330, 470, 300}, out * rock * calm * std::max(day, .15), 1, 50, 950);
        // things of the story
        const auto spot = [&](const char* n, V3& at) { const Spot* q = p.v->places.find(n); if (!q || !q->in.empty()) return false; at = q->at; return true; }; V3 at; if (p.on.count("phone") && spot("boathouse_phone", at)) loop(s, 40, "phone_ring", at, 1, 1, 3, 160); if (p.on.count("concrete")) loop(s, 41, "concrete_pump", p.v->rail.at(842), out, 1, 12, 700); if (spot("mast_telephone", at)) loop(s, 42, "telegraph_hum", at + V3(0, 0, 1.5), .7 * out, 1, 1.5, 14);
        for (std::size_t i = 0; i < p.v->things.loops.size(); ++i) { const StoryLoop& q = p.v->things.loops[i]; if (!p.there(q) || (!q.when.empty() && !p.happened(q.when))) continue; V3 a = q.at; if (!q.on.empty()) { const int r = ride_number(q.on); Pose c; if (r < 0 || !p.pose(r, c)) continue; a = from_ride(c, a); } loop(s, 500 + i, q.sound.c_str(), a, out * q.volume * (q.sound == "cafe_room" || q.sound == "moorings" || q.sound == "stove" ? hours(q.sound, w.hour) : 1), q.pitch, clamp(q.reach * .08, .6, 12), q.reach); }
        tick.fill(p, e, kLoop + 60, hush, s.sounds); { const Crowd& c = company.crowd; const auto many = [&](std::uint64_t n, const char* name, double volume, double near_) { if (volume < .004 || length(c.at - e) > Crowd::kFar) return; Heard h; h.key = kLoop + n; h.sound = name; h.at = c.at; h.volume = clamp(volume * c.less() * out, 0, 1); h.near = near_; h.far = Crowd::kFar; s.sounds.push_back(h); }; if (c.on) { many(61, "crowd_murmur", c.murmur, 9); many(62, "clap_all", c.all * (1 - p.black), 9); } }
        for (const std::vector<Bang>* q : {&p.bangs, &bangs}) for (const Bang& b : *q) { Heard h; h.key = b.key; h.sound = b.sound; h.at = b.at; h.volume = b.loud * (b.head ? lerp(1, .6, in) : 1); h.pitch = b.pitch; h.near = b.near; h.far = b.far; h.loop = false; h.head = b.head; s.sounds.push_back(h); }
    }

    /// the recorded voices: at the head of whoever speaks, the own one in the ears, the radio at the desk of the engine or at the belt of somebody, the telephone at the ear
    void speech(const Play& p, Show& s) const {
        for (const Plot::Voice& v : company.voices) {
            const Spoken* const q = v.waits ? nullptr : p.v->story.voice(v.record); if (!q) continue; const double t = company.said_for(v.chat); if (t > q->takes) continue; Heard h; h.key = kVoice + (static_cast<std::uint64_t>(v.chat) << 32) + square_id(v.record); h.sound = "voice_" + v.record; std::replace(h.sound.begin(), h.sound.end(), '.', '_'); h.loop = false; h.stops = true; h.from = t; h.near = 1.8; h.far = 42; h.volume = 1;
            const bool mine = v.all || std::find(v.people.begin(), v.people.end(), p.me) != v.people.end(); if (v.who == "letter") { if (mine) { h.head = true; h.at = s.view.at; h.volume = .9; s.sounds.push_back(h); } continue; }          // whoever reads an old letter hears the one who wrote it
            bool there = speaker_at(p, v, h.at, h.near); if (p.own().part == 0 ? v.who == "you" : !p.own().role.empty() && p.own().role == v.who) { h.head = true; h.volume = .8; } else if (mine && (!there || length(h.at - s.view.at) > 16)) { h.head = true; h.volume = .5; there = true; }          // who takes part in it understands every word, also when the speaker is far away
            if (!h.head && (!there || length(h.at - s.view.at) > h.far)) continue; if (h.head) h.at = s.view.at; s.sounds.push_back(h);
        }
    }
    static std::uint64_t square_id(const std::string& w) { std::uint32_t h = 2166136261u; for (const char c : w) h = (h ^ static_cast<unsigned char>(c)) * 16777619u; return h; }
    /// where a voice comes from. near: how close one hears it at full strength
    bool speaker_at(const Play& p, const Plot::Voice& v, V3& at, double& near_) const {
        const std::string talk = v.line.substr(0, v.line.find('.')); if (talk.size() > 6 && talk.compare(talk.size() - 6, 6, "_phone") == 0 && v.who != "you") { near_ = .5; if (const Spot* const q = p.v->places.find("boathouse_phone")) { at = q->at; return true; } return false; }
        if (v.who == "radio" || (talk.size() > 6 && talk.compare(talk.size() - 6, 6, "_radio") == 0 && v.who == "beat")) { near_ = 1.2; Pose c; if (p.own().s.ride == 0 && p.pose(0, c)) { at = from_ride(c, {.10, 5.35, 2.35}); return true; } V3 w; if (company.head(p, "tomas", w)) { at = w - V3(0, 0, .62); return true; } return false; }
        return company.head(p, v.who, at);
    }

    // ------------------------------------------------------------------ words
    /// the end of the story: one line after the other over the last picture
    static void last_words(const Play& p, double c, Words& w) {
        w = Words(); w.black = p.black; const std::string& e = p.plot.ending(); struct Two { const char *a, *b; }; const Two all[] = {{"The Lost Carriage", "Glacier Line"},
            e == "a" ? Two{"Her story was in every newspaper the next morning.", "The hotel is closed. The caf\u00e9 is looking for a new house."} : e == "c" ? Two{"The house belongs to the workers' fund now.", "The rent did not go up."} : Two{"No newspaper ever printed the story.", "The village knows it by heart."},
            {"The mail carriage stands in the railway museum.", "Anna Rieder no longer has to dust it alone."}, {"The concrete in the tunnel was scraped out again.", "The old line still runs. One train a day, three minutes late."}, {"The watch of Jakob Steiner is still running.", "It is wound in the evening. Not in the morning."}, {"Twenty four letters from 1974 are still in the mail bag.", "Somebody has to deliver them."}, {"Thank you for playing.", ""}};
        const double each = 6.4, t = c - 4; const int i = static_cast<int>(std::floor(t / each)); if (t < 0 || i >= static_cast<int>(std::size(all))) return; const double left = each - .5 - (t - i * each); if (left > 0) { w.title = all[i].a; w.under_title = all[i].b; w.title_left = left; }
    }
    void words(const Play& p, Show& s) const {
        Words& w = s.words; w.lesson.clear(); p.plot.words(p.me, w); if (w.said.empty() && w.answers.empty() && w.page.empty()) w.lesson = teach.line; const Stand& me = p.own().s; if (const double c = p.credits(); c >= 0) { last_words(p, c, w); return; }
        if (!p.plot.talks(p.me)) { const bool told = !w.hint.empty(); if (!told) w.hint = (p.use_.what != Do::None ? "E  " : "") + p.use_.hint; if (p.back_.what != Do::None && (told || p.back_.what != p.use_.what)) w.hint += (w.hint.empty() ? "Q  " : "      Q  ") + p.back_.hint; } { const std::string more = mates::hint(p); if (!more.empty()) w.hint += (w.hint.empty() ? "" : "      ") + more; } w.black = p.black; w.names.clear(); if (w.goal.empty() && w.title.empty() && !p.plot.meeting && !p.plot.talks(p.me) && p.rail.story && std::abs(p.rail.t.speed) > .3 && me.ride >= 0 && p.rail.index(me.ride) >= 0) w.goal = p.rail.metre() < -140 ? "The train is rolling towards the great bridge." : "The train is rolling down to the village by the lake.";
        signs::words(p, w); cast::words(p, w); for (int i = 0; i < kPlayers; ++i) { const Person& q = p.people[static_cast<std::size_t>(i)]; if (i == p.me || !q.here) continue; const V3 at = p.world(q.s, V3(0, 0, Play::tall(q.s) + .34)); if (length(at - s.view.at) < 90) w.names.emplace_back(q.name + (p.absent[static_cast<std::size_t>(i)] ? " (away)" : ""), at); }
        w.ride.clear(); w.kmh = w.limit = w.lever = w.air = w.gas = w.rpm = 0; w.gear = 0; w.hand_brake = w.slipping = false; if (me.act != Act::Drive || me.ride < 0) return; const RideSheet& c = Play::sheet(me.ride); const Machine& m = p.mach(me.ride);
        if (c.kind == RideKind::Engine) { const Train& t = p.rail.t; w.ride = "train"; w.kmh = std::abs(t.speed) * 3.6; w.limit = p.rail.limit(t.x) * 3.6; w.lever = p.own().train.lever; w.air = p.own().train.air; w.gear = p.own().train.reverser < 0 ? -1 : 1; w.slipping = t.slipping; if (p.rail.tripped) w.news.insert(w.news.begin(), p.rail.last_pull() && t.speed < .02 ? "Beat has pulled the emergency brake." : "Too fast: the safety brake is on. It lets go when the train is slow enough."); else if (p.rail.held_for_you() && p.own().train.air < .5) w.news.insert(w.news.begin(), p.own().train.reverser < 0 ? "The direction lever still points into the mountain: {change}." : "Beat holds the brake until you pull."); if (t.slipping && std::abs(t.speed) < 2.5 && p.own().s.seat == 0) w.news.insert(w.news.begin(), "The wheels slip: less power, or {sand} for sand on the rails."); if (p.clock - p.turned_at < 8 && !p.rail.side) w.news.insert(w.news.begin(), "End of the line. The engine has gone round to the other end of the train."); }
        else { w.ride = c.kind == RideKind::Boat ? "boat" : "car"; w.kmh = std::abs(m.there ? dot(m.b.speed, m.b.turn.turn({1, 0, 0})) : 0) * 3.6; w.gas = m.gas; w.rpm = m.rpm; w.gear = m.d.car ? m.d.car->gear : 0; w.hand_brake = p.now.hand_brake; w.slipping = m.d.skid > .4; if (m.d.boat && m.d.boat->water > .22 * m.d.boat->c.length * m.d.boat->c.beam * m.d.boat->c.side * 420 && !p.now.hand_brake) w.news.insert(w.news.begin(), "The boat is filling up. Hold {bail} to bail the water out."); }
    }
};

}  // namespace gl
