// A person on foot: walks, runs, climbs over stones and stairs, slides, falls, wades and swims.
// Works in the frame of whatever carries the person: the valley, or a coach that moves.
#pragma once
#include "gl_hull.h"

namespace gl {

struct WalkHands { double ahead = 0, side = 0; double yaw = 0; bool run = false, jump = false, crouch = false; };          // yaw: 0 looks to +y, grows towards +x (clockwise from above)
/// water at a place: height of the surface, how fast it flows
struct WaterLook { double surface = -1e9; V3 flow; };
using Waters = std::function<WaterLook(const V3&)>;

/// the floor under a ball of radius R that comes down from above
struct Floor { bool ok = false; double z = 0; V3 n{0, 0, 1}; Ground kind = Ground::Rock; };
inline Floor find_floor(const Hull& h, const V3& feet, double R, double up, double down) {
    Floor o; o.z = -1e18; double sx = 0, sy = 0, sz = 0, sxx = 0, syy = 0, sxz = 0, syz = 0; int m = 0;
    const auto probe = [&](double a, double r, bool stand) {
        const double x = std::cos(a) * r, y = std::sin(a) * r; const Touch t = h.down({feet.x + x, feet.y + y, feet.z + up}, up + down + r); if (!t.ok) return; const double z = feet.z + up - t.t;
        if (stand) { const double s = z - (R - std::sqrt(std::max(R * R - r * r, 0.))); if (s > o.z) { o.z = s; o.kind = t.kind; o.ok = true; } } ++m; sx += x; sy += y; sz += z; sxx += x * x; syy += y * y; sxz += x * z; syz += y * z;
    };
    probe(0, 0, true); for (int i = 0; i < 6; ++i) probe(i * kPi / 3, R * .55, true); for (int i = 0; i < 8; ++i) probe(i * kPi / 4 + .2, R * .92, true); if (o.ok && o.z < feet.z - down) o.ok = false;
    for (int i = 0; i < 6; ++i) probe(i * kPi / 3 + .4, .42, false);
    if (m > 8) { const double a = (sxz - sx * sz / m) / std::max(sxx - sx * sx / m, 1e-6), b = (syz - sy * sz / m) / std::max(syy - sy * sy / m, 1e-6); o.n = unit({-a, -b, 1}); }
    return o;
}

struct Walker {
    double radius = .26, height = 1.78, eye = 1.66, step = .42, down = .45, steep = std::cos(51 * kPi / 180);
    V3 at, speed; bool ground = false, swims = false, crouched = false, blocked = false; Ground kind = Ground::Rock; V3 normal{0, 0, 1}; double fell = 0, top = -1e18, depth = 0, walked = 0, view = 0; bool view_set = false;

    double bent = 0;                                        // 0 upright, 1 crouching, on the way in between: only for the eyes

    double tall() const { return crouched ? 1.18 : height; }
    /// where the eyes are: follows stairs softly
    double eyes() const { return view + lerp(eye, 1.05, bent < .2 ? bent * bent / .32 : bent > .8 ? 1 - (1 - bent) * (1 - bent) / .32 : (bent - .1) / .8); }
    static constexpr double kCrouch = .36;                  // seconds from upright to crouching. Faster than this the eye would jump

    void move(const Hull& h, const WalkHands& w, double dt, const Waters& water = {}) {
        const int n = std::max(1, static_cast<int>(std::ceil(std::max(dt / .02, (length(speed) + 3) * dt / .09)))); for (int i = 0; i < n; ++i) small(h, w, dt / n, water, i == 0);
        bent = view_set ? towards(bent, crouched ? 1 : 0, dt / kCrouch) : crouched ? 1 : 0;
        if (!view_set || std::abs(view - at.z) > 1.2) { view = at.z; view_set = true; } else { const double way = (at.z - view) * (1 - std::exp(-dt / (ground ? .07 : .015))), most = (1.5 + .45 * std::hypot(speed.x, speed.y)) * dt; view += ground ? clamp(way, -most, most) : way; }      // down a ledge of half a metre the feet go at once, the eyes not
    }
private:
    void small(const Hull& h, const WalkHands& w, double dt, const Waters& water, bool first) {
        const V3 f(std::sin(w.yaw), std::cos(w.yaw), 0), r(std::cos(w.yaw), -std::sin(w.yaw), 0); V3 want = f * w.ahead + r * w.side; const double l = length(want); if (l > 1) want = want / l;
        const WaterLook wl = water ? water(at) : WaterLook{}; depth = std::max(0., wl.surface - at.z); const bool swam = swims; swims = depth > (swam ? 1.1 : 1.3);
        duck = std::max(0., duck - dt); if (w.crouch || duck > 0) crouched = true; else if (crouched) { bool ok = true; h.touching(at + V3(0, 0, 1.18), at + V3(0, 0, height - radius), radius * .9, [&](const V3&, const V3&, const V3&, Ground) { ok = false; }); crouched = !ok; }
        double top_speed = swims ? (w.run ? 1.35 : .95) : crouched ? .85 : w.run ? 4.5 : 1.55; if (w.ahead < -.1) top_speed *= .72; if (!swims) top_speed *= 1 - .6 * clamp(depth / 1.2, 0, 1);
        if (ground) { const double up = -(normal.x * want.x + normal.y * want.y) / std::max(normal.z, .3); if (up > 0) top_speed *= 1 - .55 * clamp(up / 1.1, 0, 1); if (kind == Ground::Snow) top_speed *= .7; }
        const V3 flow = depth > .15 ? wl.flow * clamp((depth - .15) / .9, 0, 1) : V3(); const V3 goal = want * top_speed + V3(flow.x, flow.y, 0); const double grip = swims ? 2.2 : ground ? (l > .05 ? 11 : 14) : 2.; V3 dv(goal.x - speed.x, goal.y - speed.y, 0); const double q = length(dv), a = grip * dt; if (ground || swims || l > .05) { if (q > a) dv = dv * (a / q); speed += dv; }
        const bool slips = ground && normal.z < steep; if (slips) { const V3 fall = V3(normal.x, normal.y, 0) * (kGravity * .75 * normal.z * dt); speed.x += fall.x; speed.y += fall.y; const double up = speed.x * normal.x + speed.y * normal.y, nn = normal.x * normal.x + normal.y * normal.y; if (up < 0) { speed.x -= normal.x * up / nn; speed.y -= normal.y * up / nn; } }
        if (first && w.jump && ground && !slips && !crouched && !swims) { speed.z = 3.35 + clamp(-(normal.x * speed.x + normal.y * speed.y) / std::max(normal.z, .5), -.8, 1); ground = false; top = at.z; }      // who runs uphill takes the climb along into the jump
        const V3 before = at; blocked = held = false;
        if (swims) { const double z = wl.surface - 1.42; speed.z += ((z - at.z) * 9 - speed.z * 4.5) * dt; at += speed * dt; ground = false; top = at.z; }
        else if (ground) { speed.z = 0; at.x += speed.x * dt; at.y += speed.y * dt; }
        else { speed.z -= kGravity * dt; speed.z = std::max(speed.z, -55.); at += speed * dt; top = std::max(top, at.z); }
        const double sank = speed.z; push(h, before);
        // feet. Whoever comes down between a wall and a slope, or into a gap between rocks, is held up by something that is no floor under his middle: that is a landing too, or he would hang there for ever
        const bool rests = !ground && !swims && held && sank <= 0 && speed.z > -.6;
        const double reach = ground || rests ? down : std::max(.06, -speed.z * dt + .06); const Floor o = find_floor(h, at, .2, ground ? step : .3, reach);
        if (o.ok && (ground || speed.z <= 0 || dot(speed, o.n) < 0) && !(swims && o.z < at.z - .02)) {      // uphill the slope itself carries the feet up: what counts is whether they come nearer to it
            if (!ground) { fell = std::max(0., top - o.z); speed.z = 0; } ground = !swims || o.z >= at.z - .02; const double z = ground && o.z > at.z ? std::min(o.z, at.z + 5.5 * dt + .004) : std::max(o.z, at.z - 7 * dt - .004);
            if (z > at.z + 1e-4 && roof(h, V3(at.x, at.y, z)) > std::max(roof(h, at), kTouch) + 1e-6) { at.x = before.x; at.y = before.y; speed.x *= .2; speed.y *= .2; blocked = true; if (l > .05) pressed += dt; if (pressed > .2 && !crouched) { crouched = true; duck = .8; pressed = 0; } } else { at.z = z; pressed = std::max(0., pressed - dt); }      // nobody climbs with his head into the ceiling; who tries it for a moment ducks
            normal = o.n; kind = o.kind; top = at.z;
        } else if (ground) { ground = false; top = at.z; }
        else if (rests) { ground = true; fell = std::max(0., top - at.z); speed.z = 0; normal = V3(0, 0, 1); top = at.z; }
        walked += std::hypot(at.x - before.x, at.y - before.y);
    }
    /// out of walls and rocks
    void push(const Hull& h, const V3& before) {
        const V3 goal = at; double low = 0; bool clear = false;
        for (int k = 0; k < 5; ++k) {
            const double from = (ground ? step : 0) + radius; const V3 a = at + V3(0, 0, std::min(from, tall() - radius)), b = at + V3(0, 0, tall() - radius); double most = 1e-4; V3 out; low = 0;
            h.touching(a, b, radius, [&](const V3& p, const V3& q, const V3& n, Ground) {
                V3 d = p - q; double e = length(d); if (e < 1e-6) { d = dot(before - at, n) >= 0 ? n : -n; e = 0; } else d = d / e; double depth_ = radius - e;
                if (ground) { if (d.z > .72) return; const double s = std::hypot(d.x, d.y); if (s < .2) { low = std::max(low, depth_); return; } depth_ = std::min(depth_ / s, radius); d = V3(d.x / s, d.y / s, 0); }
                if (depth_ > most) { most = depth_; out = d; } });
            if (most <= 1e-4) { clear = true; break; }
            at += out * most; held |= out.z > .25; const double v = dot(speed, out); if (v < 0) speed -= out * v;
        }
        const auto stay = [&] { at.x = before.x; at.y = before.y; speed.x *= .2; speed.y *= .2; blocked = true; };
        if (!clear || (ground && low > 0)) {      // between walls that stand too close, or with the head under something: never in any deeper, but always out of it
            V3 wall; const double was = tight(h, before, &wall), over = std::max(roof(h, before), kTouch) + 1e-6; if (!clear) { at.x = goal.x; at.y = goal.y; }
            const auto worse = [&] { return tight(h, at) > was + .002 || roof(h, at) > over; };      // a fixed limit for the head: with one for every step it would creep through a sloping ceiling
            if (worse()) {      // not that way; perhaps along the wall that is nearest
                const double s = std::hypot(wall.x, wall.y); const V3 n = s > .2 ? V3(wall.x / s, wall.y / s, 0) : V3(), way(at.x - before.x, at.y - before.y, 0), along = way - n * dot(way, n);
                at.x = before.x + along.x; at.y = before.y + along.y; if (s > .2 && !worse()) speed -= n * dot(speed, n); else stay();
            }
            if (ground && low > .02 && was > .02) crouched = true;
        }
        // whatever pushes: the middle of the body never gets through the front of a surface (thin walls; stones from which somebody jumps against them)
        const double high = tall() - radius, knee = std::min(ground ? step + .5 * radius : radius, high); const auto through = [&](const V3& p, const V3& q) {
            const V3 d = q - p; const double l = length(d); if (l < 1e-5) return false; for (const double z : {knee, high}) { const Touch t = h.ray(p + V3(0, 0, z), d, l + .01); if (t.ok && !t.back) return true; } return false; };
        if (through(before, at)) { stay(); if (std::abs(at.z - before.z) > 1e-4 && through(before, at)) { at.z = before.z; speed.z = std::min(speed.z, 0.); } }
    }
    /// how deep somebody who stands there would stick in walls and ceilings
    double tight(const Hull& h, const V3& there, V3* wall = nullptr) const {
        double most = 0; h.touching(there + V3(0, 0, std::min((ground ? step : 0) + radius, tall() - radius)), there + V3(0, 0, tall() - radius), radius, [&](const V3& p, const V3& q, const V3&, Ground) { const V3 d = p - q; const double e = length(d); if (d.z > .72 * e || radius - e <= most) return; most = radius - e; if (wall && e > 1e-6) *wall = d / e; }); return most;
    }
    /// how deep the head sticks in what is above it
    double roof(const Hull& h, const V3& there) const {
        const V3 head = there + V3(0, 0, tall() - radius); double most = 0; h.touching(head, head + V3(0, 0, .001), radius, [&](const V3& p, const V3& q, const V3&, Ground) { const V3 d = p - q; const double e = length(d); if (d.z < -.6 * e) most = std::max(most, radius - e); }); return most;
    }
    static constexpr double kTouch = .02;                   // so deep the hair may be in the ceiling
    bool held = false; double pressed = 0, duck = 0;       // seconds: how long the head has been in the way, how long he still ducks because of it
};

/// The own head while walking: a little up and down with every step, half as much to the side over two steps, and into the knees after a jump. phase counts steps, at every whole number a foot comes down (Play::steps plays the sound then), and there the head is lowest.
struct Gait {
    double phase = 0, size = 0, dip = 0, sinks = 0;                                       // size: metres up and down; dip: metres into the knees, sinks: how fast that grows
    static double high(double speed) { return speed < 1.55 ? .012 * clamp(speed / 1.55, 0, 1) : lerp(.012, .025, clamp((speed - 1.55) / 2.95, 0, 1)); }
    /// way: metres since the last picture; stride: metres of one step; part: how much of the running step is over, 0 to 1; want: size that fits now
    void move(double way, double stride, double part, double want, double dt) {
        phase += way / stride; phase += std::remainder(part - phase, 1.) * (1 - std::exp(-dt / .12)); phase = std::fmod(phase + 2, 2.); size += (want - size) * (1 - std::exp(-dt / .18));
        const double w = 15, x = dip, u = sinks + w * x, k = std::exp(-w * dt); dip = (x + u * dt) * k; sinks = (sinks - w * u * dt) * k; if (std::abs(dip) + std::abs(sinks) < 1e-5) dip = sinks = 0;      // a spring that comes to rest without swinging
    }
    /// fell: metres. Not quite half of the speed goes into the knees: 3 cm at least, 4 cm after a jump, 10 cm at most
    void land(double fell) { sinks += clamp(.42 * std::sqrt(2 * kGravity * std::max(fell, 0.)), 1.25, 4); }
    /// where the eye is besides its usual place; yaw: where it looks
    V3 eye(double yaw) const { const double side = .5 * size * std::sin(kPi * phase); return {std::cos(yaw) * side, -std::sin(yaw) * side, -size * std::cos(2 * kPi * phase) - dip}; }
};

}  // namespace gl
