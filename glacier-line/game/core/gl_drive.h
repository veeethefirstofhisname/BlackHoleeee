// A car or a boat in the real valley: wheels on the real ground, walls, trees, water, other vehicles.
#pragma once
#include "gl_rides.h"
#include "gl_valley.h"

namespace gl {

/// how well tyres hold on a kind of ground (1: dry asphalt)
inline double tyre_grip(Ground g, double wet) { static const double k[] = {.75, .45, .60, 1.0, .90, .80, .60, .30, .50, .40}, w[] = {.80, .72, .92, .72, .70, .55, .55, 1.0, .80, .75}; const std::size_t i = static_cast<std::size_t>(g); return i < 10 ? k[i] * lerp(1, w[i], wet) : .7; }
/// how much the ground shakes and slows a wheel
inline double roughness(Ground g) { static const double k[] = {.9, .7, .45, 0, .15, .1, 0, .5, .9, 1.}; const std::size_t i = static_cast<std::size_t>(g); return i < 10 ? k[i] : 0; }

struct Drive {
    const RideSheet* s = nullptr; Body body; std::unique_ptr<Car> car; std::unique_ptr<Boat> boat; CarHands hands; BoatHands oars; bool asleep = false, under = false; double still = 0, over = 0, drowned = 0, depth = 0; Crash crash; Ground ground = Ground::Asphalt;
    double bump = 0, skid = 0, water = 0;                                             // for the ears and the camera: the hardest blow since it was asked, how much the tyres slide
    struct Shove { V3 at, impulse; }; std::vector<Shove> shoves;                      // what others did to it since the last step

    void make(const RideSheet& sheet) {
        s = &sheet; crash = Crash(); crash.mass = sheet.mass(); for (const Ball& b : sheet.balls) crash.balls.push_back({model_to_body(sheet, b.at), b.r});
        if (sheet.kind == RideKind::Boat) { boat = std::make_unique<Boat>(sheet.boat); car.reset(); crash.inertia = sheet.boat.inertia * 1.25; crash.slide = .3; crash.bounce = .2; } else { car = std::make_unique<Car>(sheet.car); boat.reset(); crash.inertia = sheet.car.inertia; }
    }
    Pose pose() const { return model_pose(*s, body); }
    void put(const Pose& p) { body = body_at(*s, p); asleep = false; still = over = drowned = 0; shoves.clear(); if (car) *car = Car(s->car); if (boat) { boat->water = 0; boat->swamped = false; } }
    void wake() { asleep = false; still = 0; }
    double speed() const { return dot(body.speed, body.turn.turn({1, 0, 0})); }
    GroundRay eyes(const Valley& v, const Nearby& w, double wet) const { return [&v, &w, wet](const V3& from, const V3& d, double reach) { const Touch t = w.ray(from, d, reach); GroundHit g; g.hit = t.ok; if (t.ok) { const Ground k = v.surface(from + d * t.t, t.kind); g.distance = t.t; g.normal = t.n; g.grip = tyre_grip(k, wet); g.rough = roughness(k); } return g; }; }

    /// people: kilograms inside (boats)
    void step(const Valley& v, const Lake& lake, double clock, double dt, double wet, const std::vector<MovingBox>& others, double people, bool used) {
        if (asleep) for (const MovingBox& m : others) if (length(m.speed) > .05 && length(m.at.at - body.at) < length(m.half) + length(s->half) + .3) wake();                    // what rolls against it wakes it up
        if (asleep && shoves.empty() && !used) return; if (!shoves.empty() || used) wake();
        for (const Shove& q : shoves) { const V3 r = q.at - body.at, t = body.turn.back(cross(r, q.impulse)); body.speed += q.impulse / crash.mass; body.spin += body.turn.turn({t.x / crash.inertia.x, t.y / crash.inertia.y, t.z / crash.inertia.z}); } shoves.clear();
        const double big = length(s->half) + 1.5; Nearby w; w.gather(v.world, body.at, big + length(body.speed) * dt + .5); crash.blow = Blow(); crash.pushes.clear(); if (boat) boat->load = people;
        const double h = boat ? .005 : .0025; const int n = std::max(1, static_cast<int>(std::ceil(dt / h - 1e-6))); const double e = dt / n; const GroundRay ray = eyes(v, w, wet); double slide = 0;
        for (int i = 0; i < n; ++i) {
            if (car) { V3 f, t; const V3 low = body.at + body.turn.turn({0, 0, -.35 * s->car.height}); if (i % 8 == 0) depth = std::max(0., v.water.at(low, lake, clock).surface - low.z); car->forces(body, hands, ray, e, f, t); if (depth > 0) { const double d = std::min(depth, 1.6), a = s->half.y * s->half.x * 4 * 1000 * kGravity * d * .45; f += V3(0, 0, std::min(a, s->car.mass * kGravity * .9)) - body.speed * (s->car.mass * 1.6 * std::min(d, 1.)); t += body.spin * (-s->car.mass * 1.2 * std::min(d, 1.)); } Car::move(body, f, t, s->car, e); }
            else { boat->step(body, oars, lake, clock + i * e, e); }
            if (i % 2 == 0 || i + 1 == n) crash.step(body, w, others);
        }
        if (car) { int m = 0; for (const Wheel& q : car->wheel) if (q.ground) { slide = std::max(slide, q.spin_speed); ++m; } const Touch t = w.ray(body.at, {0, 0, -1}, 1.6); if (t.ok) ground = v.surface(body.at - V3(0, 0, t.t), t.kind); skid = lerp(skid, m ? soft(1.2, 6, slide) : 0, clamp(dt * 10, 0, 1)); } else water = boat->water;
        bump = std::max(bump, crash.blow.speed); const V3 up = body.turn.turn({0, 0, 1}); over = up.z < .4 && length(body.speed) < 2 ? over + dt : 0; drowned = car && depth > .75 ? drowned + dt : 0;
        if (car) { const Touch roof = w.ray(body.at, {0, 0, 1}, 2.5); under = roof.ok && roof.back && !w.ray(body.at, {0, 0, -1}, big).ok; } else under = false;                    // pressed through the ground (gl_play.h brings it back)
        if (!std::isfinite(body.at.x + body.at.y + body.at.z + body.speed.x + body.spin.x)) { over = 1e9; body.speed = body.spin = V3(); }
        still = !used && length(body.speed) < .06 && length(body.spin) < .06 ? still + dt : 0; if (car && still > 1.2 && !under && over <= 0 && drowned <= 0) {                    // on its roof or in the lake it stays awake until somebody puts it back (gl_play.h)
            asleep = true; body.speed = body.spin = V3(); }
    }
    /// what the hands of a driver mean: forward and back with the same keys. ahead: -1 to 1, right: +1
    void drive(double ahead, double right, bool hand_brake, double dt) {
        const double g = clamp(ahead, -1, 1); steer_ = towards(steer_, clamp(right, -1, 1), dt * (std::abs(right) > .01 && right * steer_ >= 0 ? 3.2 : 6));
        if (boat) { oars.gas = g; oars.steer = -steer_; oars.bail = hand_brake ? 1 : 0; return; }
        const double v_ = speed(); hands.steer = -steer_; hands.hand_brake = hand_brake; hands.gas = hands.brake = 0; if (g > 0) { if (v_ < -1) hands.brake = g; else { hands.want_gear = 1; hands.gas = g; } } else if (g < 0) { if (v_ > 1) { hands.want_gear = 1; hands.brake = -g; } else { hands.want_gear = -1; hands.gas = -g * .6; } } else hands.want_gear = car->gear < 0 && v_ < .3 ? -1 : 1;
    }
    /// nobody inside: brakes on
    void park() { hands = CarHands(); hands.brake = .5; hands.hand_brake = true; oars = BoatHands(); steer_ = 0; }
private:
    double steer_ = 0;
};

/// where a boat lies when nobody moves it: it follows the waves
inline Pose floating(const RideSheet& s, const Lake& l, double x, double y, double yaw, double draught, double t) {
    const V3 f = yaw_forward(yaw), r(f.y, -f.x, 0); const double a = s.half.y * .75, b = s.half.x * .8; const auto h = [&](const V3& d) { return l.height(x + d.x, y + d.y, t); }; const double bow = h(f * a), stern = h(-f * a), left = h(-r * b), right = h(r * b);
    Pose p; p.forward = unit(f * (2 * a) + V3(0, 0, (bow - stern) * .85)); const V3 side = unit(-r * (2 * b) + V3(0, 0, (left - right) * .6)); p.up = unit(cross(p.forward, side)); p.left = cross(p.up, p.forward); p.at = V3(x, y, (bow + stern + left + right) * .25 - draught); return p;
}

}  // namespace gl
