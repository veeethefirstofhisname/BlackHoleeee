// Cars and the post bus that drive by themselves along the roads. They follow a line and need no physics, so a metre and a speed are enough to send.
#pragma once
#include "gl_rides.h"
#include "gl_valley.h"
#include "gl_wire.h"

namespace gl {

struct Routes {
    std::vector<Line> road; std::vector<std::vector<double>> limit, stops;      // limit: speed at every metre, from the bends. stops: where the post bus stands
    std::vector<int> sign;                                                      // which stop every one of road 0 is: 0 hotel, 1 village, 2 canyon, 3 Ruedi's house, 4 fishing houses (texts: STOPS in tool/st_cars_art.py)
    explicit Routes(const Valley& v) {
        road.push_back(v.join({{"road_west", 1e9, 0}, {"lane_water", 0, 326}, {"road_corner", 0, 1e9}, {"road_east", 22, 1e9}}));       // along the lake
        road.push_back(v.join({{"road_gorge", 1e9, 0}, {"road_hill", 0, 1e9}, {"road_east", 267, 1e9}}));                    // farm, canyon, village, lake
        for (const Line& l : road) { const std::size_t n = l.p.size(); std::vector<double> q(n, 62 / 3.6); for (std::size_t i = 0; i < n; ++i) { double k = 0; for (std::size_t j = i < 6 ? 0 : i - 6; j < std::min(n, i + 7); ++j) k = std::max(k, std::abs(static_cast<double>(l.bend[j]))); q[i] = std::min(q[i], std::sqrt(1.9 / std::max(k, 1e-4))); if (i < 8 || i + 8 >= n) q[i] = 3; } limit.push_back(q); }
        stops.resize(road.size()); int number = -1; for (const char* n : {"post_bus", "bus_village", "bus_canyon", "ruedi_house", "demir_house"}) { ++number; if (const Spot* s = v.places.find(n)) if (!road[0].empty()) { const double x = road[0].nearest(s->at); const V3 d = road[0].at(x) - s->at; if (std::hypot(d.x, d.y) < 25) { stops[0].push_back(x); sign.push_back(number); } } }
    }
    /// the stop that the post bus comes to next, from metre x of road 0 in the direction way; 5: the end of the road
    int next_stop(double x, double way) const { int best = 5; double most = 1e9; for (std::size_t i = 0; i < sign.size(); ++i) { const double d = (stops[0][i] - x) * way; if (d > -2 && d < most) { most = d; best = sign[i]; } } return best; }
    double speed(int r, double x) const { const auto& q = limit[static_cast<std::size_t>(r)]; return q.empty() ? 0 : q[static_cast<std::size_t>(clamp(x, 0, static_cast<double>(q.size()) - 1))]; }
    /// how far right of the middle a car drives. Between the big houses at the lake there is only room for one, further to the middle; the other way it goes round the blue car, which is parked there
    static double side(int route, double x, double way) { if (route != 0) return 1.42; if (way < 0) return lerp(1.42, .68, soft(3590, 3612, x) * soft(3664, 3642, x)); const double a = lerp(1.42, -.25, soft(3530, 3558, x) * soft(3666, 3640, x)); return a - .45 * soft(3700, 3714, x) * soft(3742, 3728, x); }
    struct Narrow { int route; double from, to; };
    static const std::vector<Narrow>& narrows() { static const std::vector<Narrow> n{{0, 3544, 3654}, {0, 3828, 3870}}; return n; }                              // between the big houses; the sharp bend from the village to the lake road
};

/// somebody or something that may be in the way: lng, wide are half its size
struct Obstacle { V3 at, ahead{0, 1, 0}; double lng = .3, wide = .3, speed = 0; int ride = -1; };

/// one car that drives by itself
struct Cruise {
    int ride = -1, route = 0; double x = 0, way = 1, speed = 0, top = 50 / 3.6, push = 1, turned = 0, wait = 0, angry = 0, halt = 0; bool stands_at_stops = false, horn = false; double last_stop = -1e9;
    bool polite = true; double aside = 0, goal = 0, lean = 0, back = 0, yield = 0, seen = 0, rest = 0, patience = 0;                       // polite: makes room for others. aside: metres to the left of its lane, goal: where it wants to be, lean: change per metre; back: metres it still goes backwards, yield: seconds it stays there; seen: seconds that something has stood ahead; rest: seconds at the end of the road; patience: seconds that the bus still waits for people at its door
    // way: +1 or -1 along the line; push: how much faster than the bends allow comfortably; wait: seconds left at a stop; halt: somebody inside asked to stop

    /// the middle between the wheels on its lane
    V3 at(const Line& l, double s) const { const Pose p = l.pose(s); return p.at - p.left * ((Routes::side(route, s, way) - aside - lean * (s - x) * way) * way); }
    Pose pose(const Routes& r, const RideSheet& c) const {
        const Line& l = r.road[static_cast<std::size_t>(route)]; const double f = c.car.model_front, b = f - c.car.wheelbase; const V3 u = at(l, clamp(x + way * f, 0, l.end())), w = at(l, clamp(x + way * b, 0, l.end())); Pose p; p.forward = unit(u - w); p.left = unit(cross({0, 0, 1}, p.forward)); p.up = cross(p.forward, p.left); p.at = w - p.forward * b + p.up * .01; return p;
    }
    V3 velocity(const Routes& r) const { return r.road[static_cast<std::size_t>(route)].along(x) * (way * speed); }
    double bend(const Routes& r) const { const Line& l = r.road[static_cast<std::size_t>(route)]; return l.curvature(clamp(x + way * 1.2, 0, l.end())) * way; }
    /// what is on the road. free, behind: metres until something; end: metres to the far end of what is ahead; vehicle, stands, against: what it is and does; narrow: metres to leave a place with room for one backwards, -1 outside of it
    struct Look { double free = 1e9, behind = 1e9, end = 0, narrow = -1; bool vehicle = false, stands = false, against = false, beside = false; };
    static constexpr double kLean = .2;
    /// the road as it will be if the car drives `to` metres to the left of its lane; it gets there within the next metres
    Look look(const Routes& r, const RideSheet& c, const std::vector<Obstacle>& all, double to) const {
        const Line& l = r.road[static_cast<std::size_t>(route)]; const V3 here = l.at(x); Look o; double gate = 1e9; bool taken = false; const Routes::Narrow* n = nullptr;
        for (const Routes::Narrow& q : Routes::narrows()) if (q.route == route) { const double in = way > 0 ? q.from : q.to, d = (in - x) * way; if (d > -1 && d < 70) { n = &q; gate = d; } if (d <= 9 && x > q.from - 9 && x < q.to + 9) o.narrow = std::max(0., 13 + 1.7 * c.half.y - d); }
        for (const Obstacle& t : all) {
            if (t.ride == ride && ride >= 0) continue; const V3 e = t.at - here; if (std::abs(e.x) + std::abs(e.y) > 190 || std::abs(e.z) > 14) continue; const double s = l.nearest(t.at, x + way * 30, n ? 130 : 45); const Pose p = l.pose(s); const V3 f = t.at - p.at; if (std::abs(f.z) > 4) continue;
            const double lat = -dot(f, p.left) * way, turn = dot(t.ahead, p.forward) * way, k = std::abs(turn), q = std::sqrt(std::max(0., 1 - k * k)), d = (s - x) * way, across = t.wide * k + t.lng * q, along = t.lng * k + t.wide * q, gap = d - along - c.half.y;
            const double turns = kLean * .85 * std::max(gap - 2.5, 0.), there = aside + clamp(to - aside, -turns, turns), lane = Routes::side(route, s, way) - there; const bool against = turn < -.5 && t.speed > 1;
            if (std::abs(lat - lane) < c.half.x + across + (t.lng < 1 && gap < 0 ? .04 : .3)) {                    // somebody who stands beside the front does not keep it from leaving
                const double g = gap - (against && to != 0 ? t.speed * 7 : 0); if (d > .5 && g < o.free) { o.free = g; o.end = d + along + c.half.y; o.vehicle = t.lng > 1; o.stands = std::abs(t.speed) < .4; o.against = turn < -.5; }
            }
            if (t.lng > 1 && std::abs(d) < along + c.half.y + 1.5 && std::abs(lat - Routes::side(route, s, way) + aside) < c.half.x + across + 1.2) o.beside = true;
            if (d < -.5 && std::abs(lat - Routes::side(route, s, way) + aside) < c.half.x + across + .3) o.behind = std::min(o.behind, -d - along - c.half.y);
            if (n && turn < 0 && std::abs(lat) < 2.6 && t.lng > 1) { const double in = way > 0 ? n->to : n->from, before = (s - in) * way; if (s > n->from - 2 && s < n->to + 2) taken = true; else if (before > 0 && before < gate && t.speed > -1) taken = true; }                    // somebody comes from the other side: who is nearer goes first
        }
        if (taken) o.free = std::min(o.free, gate + 1.5); return o;
    }
    /// nobody beside the car or close ahead on its own lane: it can go back there
    bool clear(const Routes& r, const RideSheet& c, const std::vector<Obstacle>& all) const {
        const Line& l = r.road[static_cast<std::size_t>(route)]; const V3 here = l.at(x);
        for (const Obstacle& t : all) { if (t.ride == ride && ride >= 0) continue; const V3 e = t.at - here; if (std::abs(e.x) + std::abs(e.y) > 90 || std::abs(e.z) > 9) continue; const double s = l.nearest(t.at, x, 45); const Pose p = l.pose(s); const double k = std::abs(dot(t.ahead, p.forward)), q = std::sqrt(std::max(0., 1 - k * k)), d = (s - x) * way, along = t.lng * k + t.wide * q; if (d > -c.half.y - along - 1 && d < c.half.y + along + (std::abs(t.speed) < .4 ? 26 : 5) && std::abs(-dot(t.at - p.at, p.left) * way - Routes::side(route, s, way)) < c.half.x + t.wide * k + t.lng * q + .35) return false; }
        return true;
    }
    double free(const Routes& r, const RideSheet& c, const std::vector<Obstacle>& all) const { return look(r, c, all, goal).free; }
    /// makes room: round something that stands in the lane, or backwards when somebody comes where there is only room for one. Returns the metres of free road ahead
    double give_way(const Routes& r, const RideSheet& c, const std::vector<Obstacle>& all, double dt) {
        Look o = look(r, c, all, goal); if (!polite) return o.free; const bool bus = c.mass() > 5000;
        if (yield > 0) { yield -= dt; if (o.free > 45) yield = back = 0; } if (o.beside && (yield > 0 || back > 0)) yield = std::max(yield, .3);                    // a long bus swings out in a bend: it waits until the other one is past
        if (goal != 0 && clear(r, c, all)) goal = 0;
        if (back > 0) { if (o.behind < 2.4 && yield <= 0) { back = 0; yield = 6; } return o.free; }
        seen = o.free < 40 && o.vehicle && o.stands && wait <= 0 ? seen + dt : 0;
        if (seen > 1.2 && o.narrow < 0 && goal == 0) for (const double a : {.5, 1., 1.5, 2., 2.4, 2.7, 3., 3.2, -.4}) {
            const double lane = Routes::side(route, x, way) - a; if (std::abs(lane) > 2.82 - c.half.x) continue; const Look q = look(r, c, all, a); if (q.free < o.end + c.half.y + 8) { const double swing = std::abs(a) / (kLean * .85) + 3.5; if (o.free < swing && o.behind > swing + 4 && seen > 3) { back = swing - o.free + 1; goal = a; break; } continue; } goal = a; seen = 0; break;
        }
        if (goal == 0 && back <= 0 && o.vehicle && o.against && o.free < 7 && speed < .3 && angry > (way > 0 ? 4 : 7) && o.behind > 8) { back = o.narrow >= 0 ? o.narrow : 12; if (bus) back = std::min(back, 60.); }
        return o.free;
    }
    /// free: metres of free road ahead. alone: nobody near sees it turn round
    void step(const Routes& r, const RideSheet& c, double dt, double ahead, bool alone) {
        const auto bus = [](const RideSheet& q) { return q.mass() > 5000; }; const Line& l = r.road[static_cast<std::size_t>(route)]; const double brake = bus(c) ? 1.5 : 2.4; double aim = top; for (double d = 0; d < 60; d += 3) aim = std::min(aim, std::sqrt(std::pow(push * r.speed(route, x + way * d), 2) + 2 * brake * .7 * d));
        const double slope = l.along(clamp(x, 0, l.end())).z * way; aim *= 1 - .5 * clamp(slope / .14, 0, 1) * (c.mass() > 5000 ? .7 : .3); aim = std::min(aim, std::sqrt(2 * brake * .7 * std::max(ahead - 3.2, 0.)));
        if (stands_at_stops) for (const double s : r.stops[static_cast<std::size_t>(route)]) { const double d = (s - x) * way; if (std::abs(s - last_stop) > .5 && d > -.4 && d < 80) { aim = std::min(aim, std::sqrt(2 * brake * .6 * std::max(d - .1, 0.))); if (speed < .3 && d < (ahead < 4 ? 7 : .6)) { wait = 40; last_stop = s; } } }
        if (halt > 0) { aim = 0; if (speed < .05) { wait = std::max(wait, 14.); halt = 0; } } if (wait > 0) { wait -= dt; aim = 0; } if (std::abs(aside) > .15 || goal != 0) aim = std::min(aim, 5.5); angry = ahead < 7 && std::abs(speed) < .3 && wait <= 0 && back <= 0 ? angry + dt : 0; horn = angry > 14 && std::fmod(angry, 31) < .9;
        if (back > 0 && yield <= 0) { aim = -std::min(bus(c) ? 2.2 : 3.2, std::sqrt(1.4 * back) + .15); speed = towards(speed, aim, dt * (bus(c) ? .7 : 1.3)); if (speed < 0) back += speed * dt; if (back <= .05) { back = 0; yield = goal != 0 ? .5 : 9; } } else if (yield > 0 || speed < 0) { speed = towards(speed, 0, dt * 2.5); }
        else if (aim > speed) speed = std::min(aim, speed + dt * (c.mass() > 5000 ? .9 : 1.9) * push); else speed = std::max(aim, speed - dt * brake * 1.6); if (std::abs(speed) < .02 && aim <= .05 && back <= 0) speed = 0;
        const double go = speed * dt, rate = go < 0 ? 0 : clamp((goal - aside) / 2.2, -kLean, kLean); lean = towards(lean, rate, .14 * std::abs(go) + (std::abs(goal - aside) < .02 ? .2 * std::abs(go) : 0)); aside += lean * go; if (std::abs(goal - aside) < .01 && std::abs(lean) < .01) { aside = goal; lean = 0; }
        x += way * go; turned += speed * dt / c.car.radius; if ((way > 0 && x > l.end() - 12) || (way < 0 && x < 12)) { speed = std::min(speed, 1.5); if (alone) { way = -way; last_stop = -1e9; } else { speed = 0; x = clamp(x, 11, l.end() - 11); } }
    }
};

/// everything that drives by itself. The host moves it, the guests follow
struct Traffic {
    std::vector<Cruise> car;
    void start(const Routes& r) {
        car.clear(); const auto add = [&](const char* n, int route, double share, double way, double top) { Cruise c; c.ride = ride_number(n); c.route = route; c.x = r.road[static_cast<std::size_t>(route)].end() * share; c.way = way; c.top = top / 3.6; car.push_back(c); };
        add("post_bus", 0, .28, 1, 48); car.back().stands_at_stops = true; add("red_car", 0, .72, -1, 58); add("white_car", 1, .30, 1, 52);
    }
    int index(int ride) const { for (std::size_t i = 0; i < car.size(); ++i) if (car[i].ride == ride) return static_cast<int>(i); return -1; }
    void remove(int ride) { const int i = index(ride); if (i >= 0) car.erase(car.begin() + i); }

    void write(Pack& p) const { p.u8(static_cast<std::uint32_t>(car.size())); for (const Cruise& c : car) { p.u8(static_cast<std::uint32_t>(c.ride)); p.u8(static_cast<std::uint32_t>(c.route) | (c.way > 0 ? 16u : 0u) | (c.horn ? 32u : 0u) | (c.wait > 0 ? 64u : 0u)); p.f32(c.x); p.part(c.speed, 40); p.part(c.aside, 4); p.part(c.lean, .5); } }
    /// guests: the word of the host about a moment on its clock
    void read(Unpack& u, double when, double now, const Routes& r) {
        const std::uint32_t n = u.u8(); std::vector<Cruise> o; for (std::uint32_t i = 0; i < n && u.ok; ++i) { Cruise c; c.ride = static_cast<int>(u.u8()); const std::uint32_t f = u.u8(); c.route = static_cast<int>(f & 15); c.way = f & 16 ? 1 : -1; c.horn = f & 32; c.wait = f & 64 ? 1 : 0; c.x = u.f32(); c.speed = u.part(40); c.goal = c.aside = u.part(4); c.lean = u.part(.5); if (static_cast<std::size_t>(c.ride) >= ride_sheets().size() || ride_sheets()[static_cast<std::size_t>(c.ride)].kind != RideKind::Car || static_cast<std::size_t>(c.route) >= r.road.size()) { u.ok = false; break; } o.push_back(c); }
        if (!u.ok || when < stamp) return; stamp = when; for (Cruise& c : o) { c.last_stop = c.x; const double seen = c.x + c.way * c.speed * clamp(now - when, 0, 1.); const int i = index(c.ride); if (i >= 0) { const Cruise& q = car[static_cast<std::size_t>(i)]; c.turned = q.turned; c.aside = q.aside; if (q.route == c.route && q.way == c.way && std::abs(q.x - seen) < 15) c.angry = q.x - seen; c.x = q.route == c.route && q.way == c.way && std::abs(q.x - seen) < 15 ? q.x : seen; } else c.x = seen; c.halt = when; } car.swap(o);
    }
    /// guests: last_stop is the metre that the host named, halt the moment of it, angry how far the picture is away from it
    void follow(double dt, double now) { for (Cruise& c : car) { c.angry *= std::exp(-dt / .35); c.aside += (c.goal - c.aside) * (1 - std::exp(-dt / .12)); c.x = c.last_stop + c.way * c.speed * clamp(now - c.halt, 0, 1.) + c.angry; c.turned += c.speed * dt / ride_sheets()[static_cast<std::size_t>(c.ride)].car.radius; } }
private:
    double stamp = -1e9;
};

}  // namespace gl
