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

    double tall() const { return crouched ? 1.18 : height; }
    /// where the eyes are: follows stairs softly
    double eyes() const { return view + (crouched ? 1.05 : eye); }

    void move(const Hull& h, const WalkHands& w, double dt, const Waters& water = {}) {
        const int n = std::max(1, static_cast<int>(std::ceil(std::max(dt / .02, (length(speed) + 3) * dt / .09)))); for (int i = 0; i < n; ++i) small(h, w, dt / n, water, i == 0);
        if (!view_set || std::abs(view - at.z) > 1.2) { view = at.z; view_set = true; } else view += (at.z - view) * (1 - std::exp(-dt / (ground ? .07 : .015)));
    }
private:
    void small(const Hull& h, const WalkHands& w, double dt, const Waters& water, bool first) {
        const V3 f(std::sin(w.yaw), std::cos(w.yaw), 0), r(std::cos(w.yaw), -std::sin(w.yaw), 0); V3 want = f * w.ahead + r * w.side; const double l = length(want); if (l > 1) want = want / l;
        const WaterLook wl = water ? water(at) : WaterLook{}; depth = std::max(0., wl.surface - at.z); const bool swam = swims; swims = depth > (swam ? 1.1 : 1.3);
        if (w.crouch) crouched = true; else if (crouched) { bool ok = true; h.touching(at + V3(0, 0, 1.18), at + V3(0, 0, height - radius), radius * .9, [&](const V3&, const V3&, const V3&, Ground) { ok = false; }); crouched = !ok; }
        double top_speed = swims ? (w.run ? 1.35 : .95) : crouched ? .85 : w.run ? 4.5 : 1.55; if (w.ahead < -.1) top_speed *= .72; if (!swims) top_speed *= 1 - .6 * clamp(depth / 1.2, 0, 1);
        if (ground) { const double up = -(normal.x * want.x + normal.y * want.y) / std::max(normal.z, .3); if (up > 0) top_speed *= 1 - .55 * clamp(up / 1.1, 0, 1); if (kind == Ground::Snow) top_speed *= .7; }
        const V3 flow = depth > .15 ? wl.flow * clamp((depth - .15) / .9, 0, 1) : V3(); const V3 goal = want * top_speed + V3(flow.x, flow.y, 0); const double grip = swims ? 2.2 : ground ? (l > .05 ? 11 : 14) : 2.; V3 dv(goal.x - speed.x, goal.y - speed.y, 0); const double q = length(dv), a = grip * dt; if (ground || swims || l > .05) { if (q > a) dv = dv * (a / q); speed += dv; }
        const bool slips = ground && normal.z < steep; if (slips) { const V3 fall = V3(normal.x, normal.y, 0) * (kGravity * .75 * normal.z * dt); speed.x += fall.x; speed.y += fall.y; const double up = speed.x * normal.x + speed.y * normal.y, nn = normal.x * normal.x + normal.y * normal.y; if (up < 0) { speed.x -= normal.x * up / nn; speed.y -= normal.y * up / nn; } }
        if (first && w.jump && ground && !slips && !crouched && !swims) { speed.z = 3.35 + clamp(-(normal.x * speed.x + normal.y * speed.y) / std::max(normal.z, .5), -.8, 1); ground = false; top = at.z; }      // who runs uphill takes the climb along into the jump
        const V3 before = at; blocked = false;
        if (swims) { const double z = wl.surface - 1.42; speed.z += ((z - at.z) * 9 - speed.z * 4.5) * dt; at += speed * dt; ground = false; top = at.z; }
        else if (ground) { speed.z = 0; at.x += speed.x * dt; at.y += speed.y * dt; }
        else { speed.z -= kGravity * dt; speed.z = std::max(speed.z, -55.); at += speed * dt; top = std::max(top, at.z); }
        push(h, before);
        // feet
        const double reach = ground ? down : std::max(.06, -speed.z * dt + .06); const Floor o = find_floor(h, at, .2, ground ? step : .3, reach);
        if (o.ok && (ground || speed.z <= 0 || dot(speed, o.n) < 0) && !(swims && o.z < at.z - .02)) {      // uphill the slope itself carries the feet up: what counts is whether they come nearer to it
            if (!ground) { fell = std::max(0., top - o.z); speed.z = 0; } ground = !swims || o.z >= at.z - .02; at.z = ground && o.z > at.z ? std::min(o.z, at.z + 5.5 * dt + .004) : std::max(o.z, at.z - 7 * dt - .004); normal = o.n; kind = o.kind; top = at.z;
        } else if (ground) { ground = false; top = at.z; }
        walked += std::hypot(at.x - before.x, at.y - before.y);
    }
    /// out of walls and rocks
    void push(const Hull& h, const V3& before) {
        for (int k = 0; k < 5; ++k) {
            const double low = (ground ? step : 0) + radius; const V3 a = at + V3(0, 0, std::min(low, tall() - radius)), b = at + V3(0, 0, tall() - radius); double most = 1e-4; V3 out;
            h.touching(a, b, radius, [&](const V3& p, const V3& q, const V3& n, Ground) {
                V3 d = p - q; double e = length(d); if (e < 1e-6) { d = dot(before - at, n) >= 0 ? n : -n; e = 0; } else d = d / e; double depth_ = radius - e;
                if (ground) { if (d.z > .72) return; const double s = std::hypot(d.x, d.y); if (s < .2) { blocked = true; return; } depth_ = std::min(depth_ / s, radius); d = V3(d.x / s, d.y / s, 0); }
                if (depth_ > most) { most = depth_; out = d; } });
            if (most <= 1e-4) break;
            at += out * most; const double v = dot(speed, out); if (v < 0) speed -= out * v; if (k == 4) { at.x = before.x; at.y = before.y; speed.x = speed.y = 0; }
        }
        if (ground && blocked) { at.x = before.x; at.y = before.y; speed.x *= .2; speed.y *= .2; }
    }
};

}  // namespace gl
