// The lake and the boats. The waves are a sum of a few long crested waves, found from the clock of the host:
// every player sees the same wave under the same boat, and the shader of the lake uses the same table.
#pragma once
#include "gl_math.h"

namespace gl {

struct Wave { double length = 10, height = .1, heading = 0, offset = 0; };          // height: crest above still water in a full storm; heading: where it runs, radians from the wind
struct Lake {
    double level = 0, wind = 0, heading = 0;                                         // wind 0 calm, 1 storm (15 m/s); heading: where the wind blows to
    std::array<Wave, 8> waves{{{19.0, .150, .06, .0}, {15.1, .135, -.22, 1.9}, {12.3, .110, .31, 4.1}, {9.7, .092, -.40, 2.6}, {7.6, .066, .17, 5.3}, {5.9, .047, -.66, .8}, {4.6, .034, .58, 3.4}, {3.7, .025, -.09, 1.2}}};
    /// size of one wave now: a light wind only makes the short ones
    double size(int i) const { const Wave& w = waves[static_cast<std::size_t>(i)]; return w.height * soft(w.length / 24, w.length / 24 + .42, wind) + .006 * (w.length < 8 ? 1 : 0); }
    static double number(const Wave& w) { return 2 * kPi / w.length; }
    /// where the wave is at time t, within one turn (the shader gets this number, so that it stays exact for days)
    double phase(int i, double t) const { const Wave& w = waves[static_cast<std::size_t>(i)]; return std::fmod(std::sqrt(kGravity * number(w)) * t + w.offset, 2 * kPi); }
    double height(double x, double y, double t) const {
        double h = level; for (int i = 0; i < 8; ++i) { const Wave& w = waves[static_cast<std::size_t>(i)]; const double a = heading + w.heading, k = number(w), q = k * (x * std::cos(a) + y * std::sin(a)) - phase(i, t), c = std::cos(q); h += size(i) * (c + .5 * k * size(i) * (2 * c * c - 1)); } return h;     // crests a little sharper than troughs
    }
    /// motion of the water at the surface
    V3 flow(double x, double y, double t) const { V3 v; for (int i = 0; i < 8; ++i) { const Wave& w = waves[static_cast<std::size_t>(i)]; const double a = heading + w.heading, k = number(w), o = std::sqrt(kGravity * k), q = k * (x * std::cos(a) + y * std::sin(a)) - phase(i, t), s = size(i) * o; v += V3(std::cos(a) * s * std::cos(q), std::sin(a) * s * std::cos(q), s * std::sin(q)); } return v; }
    V3 air() const { const double v = 15 * wind; return {std::cos(heading) * v, std::sin(heading) * v, 0}; }
};

struct BoatSetup {
    std::string model;
    double length = 6.4, beam = 2.15, side = 1.02;           // side: keel to gunwale in the middle
    double mass = 980; V3 centre{-1.02, 0, .46};              // centre of mass seen from the origin of the model (keel, middle)
    V3 inertia{420, 2600, 2800};
    double thrust = 3900, back = .45, motor_depth = .34, steer = .55, top = 14.5;      // top: speed of the propeller stream in m/s
    double drag_side = 1.1, windage = 2.6; int people = 4;
};
inline BoatSetup motor_boat() { BoatSetup b; b.model = "motor_boat"; return b; }
/// the small wooden boats at the landing stage, with a little outboard motor
inline BoatSetup dinghy() { BoatSetup b; b.model = "boat_a"; b.length = 4.32; b.beam = 1.52; b.side = .78; b.mass = 265; b.centre = {-.60, 0, .36}; b.inertia = {62, 330, 360}; b.thrust = 560; b.motor_depth = .30; b.top = 6.2; b.windage = 1.2; b.people = 2; return b; }

struct BoatHands { double gas = 0, steer = 0; int bail = 0; };      // steer +1 left; bail: how many people bail

struct Boat {
    BoatSetup c; double steer = 0, thrust = 0, water = 0, rpm = 0, load = 0; V3 load_at;       // water: kilograms inside; load: people
    double slam = 0; bool swamped = false; double wet = 0;                                             // wet: share of the hull in the water, slam: for sound and spray
    struct Cell { V3 at, normal; double area = 0, top = 0; }; std::vector<Cell> hull;
    explicit Boat(BoatSetup s = BoatSetup()) : c(std::move(s)) {
        load_at = {-c.length * .17, 0, .55};                                                          // where people sit: a little behind the middle
        const int nx = 11, ny = 6;
        for (int i = 0; i < nx; ++i) for (int j = 0; j < ny; ++j) {
            const double u = -1 + 2 * (i + .5) / nx, v = -1 + 2 * (j + .5) / ny, e = 1e-3; Cell q; const V3 a = bottom(u, v), du = (bottom(u + e, v) - bottom(u - e, v)), dv = (bottom(u, v + e) - bottom(u, v - e)); V3 n = cross(dv, du); q.normal = unit(n.z > 0 ? -n : n);
            q.at = a; q.area = std::abs((dv.y / (2 * e)) * (c.length / 2)) * (2.0 / nx) * (2.0 / ny); q.top = c.side * (1 + .28 * std::pow(std::max(u, 0.0), 2)); hull.push_back(q);
        }
    }
    /// shape of the hull: u from the stern (-1) to the bow (1), v across; origin at the keel in the middle
    V3 bottom(double u, double v) const { const double half = c.beam / 2 * (1 - .93 * std::pow(clamp((u - .02) / .98, 0.0, 1.0), 2.5)), keel = c.side * .78 * std::pow(clamp((u - .15) / .85, 0.0, 1.0), 2.3), rise = std::tan(lerp(.12, .62, soft(-.4, 1.0, u))); return {u * c.length / 2, v * half, keel + std::abs(v) * half * rise * (.55 + .45 * std::abs(v))}; }
    double mass() const { return c.mass + load + water; }

    /// b: centre of mass of the empty boat
    void step(Body& b, const BoatHands& h, const Lake& l, double t, double dt) {
        const V3 F = b.turn.turn({1, 0, 0}), L = b.turn.turn({0, 1, 0}), U = b.turn.turn({0, 0, 1}); V3 force(0, 0, -c.mass * kGravity), torque; const double rho = 1000;
        const auto push = [&](const V3& at, const V3& f) { force += f; torque += cross(at, f); };
        const auto place = [&](const V3& local) { return b.turn.turn(local - c.centre); };
        slam = towards(slam, 0, dt * 2.5); double in = 0, over = 0;
        for (const Cell& q : hull) {
            const V3 r = place(q.at), w = b.at + r; const double surface = l.height(w.x, w.y, t), deep = surface - w.z; if (deep <= 0 || U.z < .1) { if (U.z < .1) over += deep > 0 ? .02 : 0; continue; }
            const double full = (q.top - q.at.z) * U.z, d = std::min(deep, full); in += 1;
            if (deep > full) over += (deep - full) * q.area;                                                          // water runs over the edge
            push(r + U * (d * .5), V3(0, 0, rho * kGravity * q.area * d));
            // the bottom presses against the water in front of it: that lifts the bow when the boat runs, and brakes it when it falls
            const V3 v = b.speed + cross(b.spin, r) - l.flow(w.x, w.y, t) * .8, n = b.turn.turn(q.normal); const double into = dot(v, n), a = q.area / std::max(-q.normal.z, .25), fast = length(v), s = std::min(d / .10, 1.0);
            if (into > 0) { const double p = rho * a * s * (into * (.42 * fast + 1.35)); push(r, n * -p); if (into > 2.2) slam = std::min(1.0, std::max(slam, (into - 2.2) / 3)); }
            else push(r, n * (-rho * a * s * into * .40));                                                            // suction when it rises
            const V3 along = v - n * into; push(r, along * (-.5 * rho * a * s * .0042 * length(along)));                    // friction of the skin
            const double side = dot(v, L); push(r + U * std::min(d, .3), L * (-rho * c.drag_side * .5 * side * (std::abs(side) + .7) * d * c.length / 11 / 6));
        }
        wet = in / static_cast<double>(hull.size());
        // the wave that every boat pulls behind it: strongest just before the boat starts to glide
        const double ahead = dot(b.speed, F), froude = std::abs(ahead) / std::sqrt(kGravity * c.length * .9); if (wet > .05) push(V3(), F * (-sign(ahead) * mass() * kGravity * (.115 * std::exp(-std::pow((froude - .55) / .24, 2)) + .042 * soft(.6, 1.1, froude) + .012 * std::min(froude * 4, 1.0))));
        // motor: thrust turns with the rudder, gone when the propeller comes out of the water
        steer = towards(steer, clamp(h.steer, -1.0, 1.0) * c.steer, dt * 1.6); const V3 m(-c.length / 2 - .12, 0, -c.motor_depth), r = place(m), w = b.at + r; const double under = l.height(w.x, w.y, t) - w.z, bite = clamp(under / .22, 0.0, 1.0); const V3 d = F * std::cos(steer) - L * std::sin(steer), sd = cross(U, d);
        const double gas = swamped ? 0 : clamp(h.gas, -1.0, 1.0); rpm = towards(rpm, std::abs(gas) * (bite < .5 ? 1.35 : 1.0), dt * 1.8); const V3 vm = b.speed + cross(b.spin, r) - l.flow(w.x, w.y, t); const double flowing = dot(vm, d); const double want = gas >= 0 ? gas * c.thrust * clamp(1.25 - flowing / c.top, 0.0, 1.0) : gas * c.thrust * c.back;
        thrust = towards(thrust, want * bite, dt * c.thrust * 1.6); push(r, d * thrust); push(r, sd * (-.5 * rho * .065 * (std::abs(dot(vm, d)) + .6) * dot(vm, sd) * 3.2 * bite));                       // the leg of the motor works as a rudder
        // people, water inside, wind
        push(place(load_at), V3(0, 0, -load * kGravity)); if (water > 0) { const V3 low = b.turn.back({0, 0, -1}); push(place({c.centre.x - clamp(-low.x * 6, -1.0, 1.0) * c.length * .22, clamp(low.y * 7, -1.0, 1.0) * c.beam * .30, .16}), V3(0, 0, -water * kGravity)); }
        const V3 a = l.air() - b.speed; push(U * (c.side * .5), a * (.5 * 1.2 * c.windage * length(a) * .8));
        // water inside: over the edge, and spray when the bow slams
        const double hold = c.length * c.beam * c.side * 420; water = clamp(water + dt * (over * 900 + slam * l.wind * 13.0 - 5.5 * h.bail - (swamped ? 0 : .25)), 0.0, hold); if (water > hold * .62) swamped = true; else if (water < hold * .25) swamped = false;
        const double M = mass(); b.speed += force * (dt / M); b.at += b.speed * dt; const V3 q = b.turn.back(torque), o = b.turn.back(b.spin); const V3 I = c.inertia * (M / c.mass) * 1.25;                             // water moves with the hull
        const V3 e{(q.x - (I.z - I.y) * o.y * o.z) / I.x, (q.y - (I.x - I.z) * o.z * o.x) / I.y, (q.z - (I.y - I.x) * o.x * o.y) / I.z}; b.spin = b.turn.turn(o + e * dt); b.spin *= 1 - dt * (.25 + .9 * wet); b.turn.spin(b.spin, dt);
    }
};

}  // namespace gl
