// Friends who ride along: seats that wait for somebody of the story, and the second car or boat when one is not enough.
// Everything here works on the game of gl_play.h (P is gl::Play) and only the host decides; who may sit where is reckoned alike on every computer.
#pragma once
#include <set>
#include <sstream>
#include <type_traits>

#include "gl_show.h"
#include "gl_traffic.h"
#include "gl_trail.h"

namespace gl {

/// what somebody does who sits beside the driver: in the engine sand, horn and emergency brake, in a boat he bails. The keys are those of the driver, who keeps all of them
struct MateHands {
    bool sand = false, horn = false, brake = false, bail = false;
    std::uint32_t bits() const { return (sand ? 1u : 0u) | (horn ? 2u : 0u) | (brake ? 4u : 0u) | (bail ? 8u : 0u); }
    static MateHands of(std::uint32_t b) { MateHands h; h.sand = (b & 1u) != 0; h.horn = (b & 2u) != 0; h.brake = (b & 4u) != 0; h.bail = (b & 8u) != 0; return h; }
};

namespace mates {

/// what the hands can reach from this seat: number 1 in the cab stands at the valves for sand and horn, number 2 at the red handle of the brake; in a boat everybody but the one at the tiller has a can
inline MateHands may(const RideSheet& c, int seat, const MateHands& h) { MateHands o; const bool cab = c.kind == RideKind::Engine; o.sand = h.sand && cab && seat == 1; o.horn = h.horn && cab && seat == 1; o.brake = h.brake && cab && seat == 2; o.bail = h.bail && c.kind == RideKind::Boat && seat > 0; return o; }
template <class P> MateHands of(const P&, const typename P::Someone& q, int r) { return q.here && q.s.ride == r && q.s.seat >= 0 ? may(P::sheet(r), q.s.seat, q.mate) : MateHands(); }
/// how many bail in this boat besides the one at the tiller
template <class P> int bailing(const P& p, int r) { int n = 0; for (const auto& q : p.people) n += of(p, q, r).bail; return n; }
/// host: the hands of the others in the cab are added to those of the player who drives
template <class P> void at_the_lever(P& p) {
    if (p.rail.driver < 0) return; for (const auto& q : p.people) { if (q.ride != 0 || q.seat != q.s.seat) continue; const MateHands h = of(p, q, 0); p.rail.wish.sand = p.rail.wish.sand || h.sand; p.rail.wish.emergency = p.rail.wish.emergency || h.brake; p.rail.horn = p.rail.horn || h.horn; }
}
/// the keys of this seat for the lower edge of the screen: for some seconds after sitting down, and again when they are needed
template <class P> std::string hint(const P& p) {
    const auto& q = p.own(); if (q.s.ride < 0 || q.s.seat < 1 || p.plot.talks(p.me)) return ""; const RideSheet& c = P::sheet(q.s.ride); const double since = p.clock - p.sat_at; const bool new_ = since >= 0 && since < 12;
    if (c.kind == RideKind::Engine) { bool driven = false; for (const auto& o : p.people) driven = driven || (o.here && o.s.ride == 0 && o.s.seat == 0); if (!driven) return ""; if (q.s.seat == 1) return new_ ? "{sand} Sand      {train_horn} Horn" : p.rail.t.slipping ? "{sand} Sand" : ""; return q.s.seat == 2 && new_ ? "{emergency} Emergency brake" : ""; }
    if (c.kind != RideKind::Boat || !p.mach(q.s.ride).there || p.mach(q.s.ride).driver < 0) return ""; return new_ || (p.lake.wind > .5 && !q.mate.bail && std::fmod(since, 40) < 6) ? "{bail} Bail" : "";
}

/// is this boat tied up? It lies still, and a jetty, a quay or a slip is so near that a rope reaches it. Out on the lake and at a beach there is nothing to tie it to. Reckoned from its berth alone, so it is the same on every computer
template <class P> bool tied_up(const P& p, int r) {
    if (r < 0 || P::sheet(r).kind != RideKind::Boat || !p.mach(r).there || !p.mach(r).moored) return false; const RideSheet& c = P::sheet(r); const Pose o = level_pose({p.mach(r).berth.x, p.mach(r).berth.y, p.lake.level}, p.mach(r).yaw);
    for (const double rope : {.4, 1., 1.7}) for (int i = 0; i < 24; ++i) {
        const double a = i * kPi / 12, x = std::sin(a), y = std::cos(a), k = std::max(std::abs(x), std::abs(y)); const Touch t = p.v->world.down(from_ride(o, {x / k * (c.half.x + rope), y / k * (c.half.y + rope), 1.9}), 1.8);
        if (t.ok && t.n.z > .6 && (t.kind == Ground::Stone || t.kind == Ground::Wood || t.kind == Ground::Asphalt || t.kind == Ground::Metal)) return true;
    }
    return false;
}
/// somebody sits at the tiller of a boat that is tied up. It stays at its berth and rocks there until he gives gas for the first time, so that the others find the time to get in; steering, horn and bailing work already. True: the rope is off
template <class P> bool casts_off(P& p, int r, const Hands& h, double dt) {
    auto& m = p.mach(r); if (!m.d.boat) return true; const bool pad = std::abs(h.gas) + std::abs(h.brake) > .02;
    if (std::abs(pad ? h.gas - h.brake : h.ahead) > .05) { m.moored = false; m.d.body = m.b; m.d.wake(); m.held = 0; m.held_at = m.b.at; if (p.host) ++p.news; return true; }
    m.d.drive(0, std::abs(h.steer) > .02 ? h.steer : h.side, h.hand_brake, dt); m.d.oars.bail += bailing(p, r); m.d.boat->water = std::max(0., m.d.boat->water - 5.5 * m.d.oars.bail * dt); m.steer = m.d.oars.steer; m.horn = h.horn; return false;
}
/// the same for a car: whoever parked it has pulled the hand brake, and it holds until the driver gives gas or brakes for the first time. On a slope it would roll away from the others
template <class M> bool still_parked(M& m, double pull) { m.parked = m.parked && m.d.car && std::abs(pull) < .05 && length(m.b.speed) < 1; return m.parked; }

/// a back seat that stays free while somebody of the story rides along in this chapter. who: his name for the hint
struct Kept { const char *chapter, *until, *ride; int seat; const char* who; };
inline const std::vector<Kept>& kept_seats() { static const std::vector<Kept> k{{"c3", "c3_back", "blue_car", 3, "Ruedi"}, {"c5", "c5_up", "green_car", 4, "Sepp"}}; return k; }
template <class P> const Kept* kept(const P& p, int r) { for (const Kept& k : kept_seats()) if (r >= 0 && P::sheet(r).name == k.ride && p.plot.chapter() == k.chapter && !p.plot.now().done.count(k.until)) return &k; return nullptr; }
template <class P> bool kept(const P& p, int r, int seat) { const Kept* const k = kept(p, r); return k && k->seat == seat; }

/// host: the chapter begins, and a player still sits on the seat that is kept now. As soon as the car stands he gets another one, or he stands beside it
template <class P> void clear_kept(P& p) {
    for (const Kept& k : kept_seats()) {
        const int r = ride_number(k.ride); if (!kept(p, r) || p.speed(r) > .3) continue;
        for (std::size_t i = 0; i < p.people.size(); ++i) {
            auto& q = p.people[i]; const int n = static_cast<int>(i); if (!q.here || q.ride != r || q.seat != k.seat || (n == p.me && p.goes)) continue;
            Stand t; t.ride = r; const auto& all = P::sheet(r).seats; for (std::size_t s = 1; s < all.size() && t.seat < 0; ++s) if (!p.taken(r, static_cast<int>(s))) t.seat = static_cast<int>(s);
            if (t.seat >= 0) { t.at = all[static_cast<std::size_t>(t.seat)].at; t.yaw = all[static_cast<std::size_t>(t.seat)].yaw; } else { t.ride = -1; if (!p.beside(r, k.seat, t.at)) continue; }
            if (n == p.me) p.go(t); else if (p.move) { p.free_seat(n); q.ride = t.seat >= 0 ? r : -1; q.seat = t.seat; p.move(n, t); }
        }
    }
}

/// a second car or boat for many friends (from: so many players, everybody of the story counts for a seat too): it stands ready at `at` in these chapters, until this step is done. home: what it does otherwise, "road" (it drives by itself) or "" (where it belongs)
struct Spare { int from; const char *chapters, *until, *ride; V3 at; double yaw; const char* home; };
inline const std::vector<Spare>& spares() {
    static const std::vector<Spare> s{{4, "c2 c3", "c3_drive", "white_car", {-159.85, 2739.12, 1.6}, 81, "road"}, {8, "c2 c3", "c3_drive", "red_car", {-134.48, 2745.16, 1.6}, 81, "road"}, {4, "c4", "c4_middle", "lake_boat", {-157.5, 2772.2, 0}, -4, ""}, {4, "c5", "c5_up", "farm_car", {107.2, 2439.5, 4.6}, 185, ""}}; return s;
}
/// does one of the players see this place?
template <class P> bool seen(const P& p, const V3& w) {
    for (const auto& q : p.people) { if (!q.here) continue; const V3 e = p.world(q.s, P::above(q.s)), d = w + V3(0, 0, 1) - e; const double n = length(d); if (n < 6) return true; if (n > 260 || dot(d / n, p.look(q.s)) < .5) continue; if (p.v->world.free(e, w + V3(0, 0, 1.6)) || p.v->world.free(e, w + V3(0, 0, .7))) return true; }
    return false;
}
/// does nothing else stand where this car or boat would come? Its middle line, half its breadth to each side, against the boxes of the others
template <class P> bool fits(const P& p, int r, const V3& at, double yaw) {
    const RideSheet& c = P::sheet(r); const V3 f(std::sin(yaw), std::cos(yaw), 0); const double wide = c.half.x + .1;
    for (const auto& b : p.boxes) { if (b.id == r || std::abs(b.at.at.z - at.z) > b.half.z + 3) continue; for (int i = -4; i <= 4; ++i) { const V3 q = to_ride(b.at, at + f * (c.half.y * i / 4.)); if (std::abs(q.x) < b.half.x + wide && std::abs(q.y) < b.half.y + wide) return false; } }
    return true;
}
struct Lender { double wait = 0, later = 0; std::set<int> lent; };                       // wait: until it is looked at again; later: seconds that somebody has looked at the place all the time; lent: what stands somewhere else because of this
template <class P> void lend(P& p, Lender& l, double dt) {
    if ((l.wait -= dt) > 0) return; const double gone = 1 - l.wait; l.wait = 1; int n = 0; for (const auto& q : p.people) n += q.here;
    for (const Spare& s : spares()) {
        const int r = ride_number(s.ride); if (r < 0) continue; bool inside = false; for (const auto& q : p.people) inside = inside || (q.here && (q.s.ride == r || q.ride == r)); if (inside) continue;
        bool now = false; { std::istringstream f(s.chapters); std::string c; while (f >> c) now = now || c == p.plot.chapter(); } Pose at; const bool is = p.pose(r, at); const std::string home = s.home; const int t = p.traffic.index(r);
        if (now && !p.plot.now().done.count(s.until)) {
            if (n < s.from || (is && length(at.at - s.at) < 30 && t < 0)) continue; if (!fits(p, r, s.at, s.yaw * kPi / 180)) continue; l.later += gone; if (l.later < 25 && (seen(p, s.at) || (is && seen(p, at.at)))) continue; bool near_it = false; for (const auto& q : p.people) near_it = near_it || (q.here && length(p.world(q.s) - s.at) < 4); if (near_it) continue;
            l.later = 0; l.lent.insert(r); p.put(r, s.at, s.yaw * kPi / 180); ++p.news; continue;
        }
        if (now || !is || seen(p, at.at) || p.nearest_player(at.at) < 60) continue;       // its time is over: it goes back when nobody looks
        if (home == "road") { if (t >= 0) continue; Traffic usual; usual.start(p.routes); for (const Cruise& c : usual.car) if (c.ride == r) { p.mach(r) = typename std::remove_reference<decltype(p.mach(r))>::type(); p.traffic.car.push_back(c); ++p.news; } } else if (l.lent.erase(r) || length(at.at - s.at) < 3) { p.home(r); ++p.news; }          // after loading nobody knows that it was lent, but there it still stands
    }
}

}  // namespace mates
}  // namespace gl
