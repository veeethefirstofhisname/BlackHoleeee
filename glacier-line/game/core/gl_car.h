// Cars that really drive: four wheels on springs that feel the ground, tyres that grip and slide, an engine with gears.
// The body itself (falling, hitting walls) belongs to the physics of the engine; here are the forces. For the tests there is a small body, too.
#pragma once
#include "gl_math.h"

namespace gl {

struct GroundHit { bool hit = false; double distance = 0; V3 normal{0, 0, 1}; double grip = 1.0; double rough = 0; };   // grip: 1 dry asphalt, .7 wet, .6 gravel, .45 grass
using GroundRay = std::function<GroundHit(const V3& from, const V3& direction, double reach)>;

struct CarSetup {
    std::string model;
    double mass = 1450; V3 inertia{560, 2250, 2500};     // about forward, left, up
    double wheelbase = 2.70, track = 1.56, front = 1.28;  // front: from the centre of mass to the front axle
    double height = .52;                                  // centre of mass above the ground at rest
    double model_front = 1.28;                            // in the model the front axle lies this far before its origin (which is on the ground)
    double radius = .33, wheel_inertia = 1.25;
    double spring = 38000, damper = 3600, bar = 14000, travel = .22;
    double grip = 1.05, stiff_long = 95000, stiff_side = 72000;   // tyre at the load of a quarter of the car
    double steer = .62, steer_speed = 1.9;                // greatest angle of the front wheels, how fast it turns
    double drive_front = 1.0;                             // 1 front wheels, 0 rear wheels, .5 all
    double top_torque = 245, idle = 850, red = 6200; Curve torque{{800, .55}, {1600, .90}, {2400, 1.0}, {4400, .97}, {5600, .80}, {6400, .55}};
    std::vector<double> gears{3.62, 2.02, 1.34, .98, .77, .63}; double back_gear = 3.4, axle = 3.95;
    double brake = 5200, brake_front = .62, hand_brake = 3600;     // newton metres for all wheels together
    double drag = .5 * 1.2 * 2.15 * .30, roll = .013;
};
/// the sizes are those of the models: axles, track and wheels stand where the pictures have them
inline CarSetup silver_coupe() { CarSetup c; c.model = "coupe_silver"; c.mass = 1560; c.inertia = {600, 2450, 2720}; c.wheelbase = 2.664; c.track = 1.516; c.front = 1.30; c.model_front = 1.4315; c.height = .49; c.radius = .346; c.spring = 46000; c.damper = 4300; c.bar = 21000; c.travel = .18; c.grip = 1.12; c.drive_front = 0; c.top_torque = 370; return c; }
inline CarSetup blue_coupe() { CarSetup c = silver_coupe(); c.model = "coupe_blue"; c.mass = 1430; c.top_torque = 230; c.drive_front = 1; c.grip = 1.04; return c; }
inline CarSetup farm_jeep() {      // tall and narrow: its tyres let go before it falls over
    CarSetup c; c.model = "jeep_body"; c.mass = 1780; c.inertia = {880, 2700, 2900}; c.wheelbase = 2.45; c.track = 1.47; c.front = 1.14; c.model_front = 1.33; c.height = .70; c.radius = .375; c.wheel_inertia = 2.1; c.spring = 42000; c.damper = 4600; c.bar = 17000; c.travel = .30; c.grip = .84;
    c.drive_front = .5; c.top_torque = 330; c.red = 4300; c.torque = {{700, .70}, {1400, 1.0}, {2600, .96}, {3800, .70}, {4400, .45}}; c.gears = {4.1, 2.3, 1.45, 1.0, .80}; c.axle = 4.3; c.idle = 750; c.drag = .5 * 1.2 * 2.7 * .52; return c;
}
inline CarSetup post_bus() {
    CarSetup c; c.model = "bus_body"; c.mass = 9400; c.inertia = {9200, 61000, 63000}; c.wheelbase = 4.47; c.track = 1.95; c.front = 2.75; c.model_front = 1.92; c.height = 1.02; c.radius = .405; c.wheel_inertia = 9; c.spring = 190000; c.damper = 21000; c.bar = 160000; c.travel = .20; c.grip = .80; c.stiff_long = 420000; c.stiff_side = 330000; c.steer = .78; c.steer_speed = 1.3;
    c.drive_front = 0; c.top_torque = 1050; c.red = 2500; c.idle = 600; c.torque = {{500, .60}, {1000, 1.0}, {1700, 1.0}, {2200, .84}, {2500, .55}}; c.gears = {4.6, 2.8, 1.75, 1.22, .90, .70}; c.back_gear = 4.4; c.axle = 4.6; c.brake = 34000; c.brake_front = .55; c.hand_brake = 22000; c.drag = .5 * 1.2 * 7.4 * .62; c.roll = .008; return c;
}

struct CarHands { double gas = 0, brake = 0, steer = 0; bool hand_brake = false; int want_gear = 1; };    // steer +1 left; want_gear 1 forward, 0 neutral, -1 back


struct Wheel {
    double angle = 0, omega = 0, turned = 0;                   // steering angle, speed of rotation, place of the turning wheel for the picture
    double length = 0, load = 0, slip = 0, side_slip = 0, spin_speed = 0; bool ground = false; V3 contact, normal{0, 0, 1};
    double u = 0, w = 0;                                       // how far the tread is bent, along and across
};

struct Car {
    CarSetup c; std::array<Wheel, 4> wheel;                    // front left, front right, rear left, rear right
    int gear = 1; double rpm = 850, shift = 0, steer_now = 0, clutch = 0; bool stability = true;
    explicit Car(CarSetup s = CarSetup()) : c(std::move(s)) { for (auto& q : wheel) q.length = c.travel * .5; }
    double speed_kmh(const Body& b) const { return dot(b.speed, b.turn.turn({1, 0, 0})) * 3.6; }
    /// upper end of the spring, seen from the centre of mass
    V3 mount(int i) const { const bool f = i < 2, l = i % 2 == 0; return {f ? c.front : c.front - c.wheelbase, l ? c.track / 2 : -c.track / 2, c.radius + c.travel * .5 + rest() - c.height}; }
    double share(int i) const { return (i < 2 ? c.wheelbase - c.front : c.front) / c.wheelbase / 2; }
    double rest() const { return .02; }
    /// origin of the model, seen from the centre of mass
    V3 model() const { return {c.front - c.model_front, 0, -c.height}; }
    /// middle of the wheel, seen from the centre of mass, for the picture
    V3 hub(int i) const { V3 m = mount(i); m.z -= wheel[static_cast<std::size_t>(i)].length; return m; }

    /// forces on the body during dt; cut dt into parts of 2 to 4 milliseconds
    void forces(const Body& b, const CarHands& h, const GroundRay& ray, double dt, V3& force, V3& torque) {
        const V3 F = b.turn.turn({1, 0, 0}), L = b.turn.turn({0, 1, 0}), U = b.turn.turn({0, 0, 1}); const double v = dot(b.speed, F), av = std::abs(v);
        force = V3(); torque = V3();
        // steering: slower and less when fast
        const double most = c.steer * lerp(1.0, .16, soft(6, 42, av)); steer_now = towards(steer_now, clamp(h.steer, -1.0, 1.0) * most, dt * c.steer_speed * lerp(1.0, .45, soft(8, 35, av)));
        for (int i = 0; i < 2; ++i) { double a = steer_now; if (std::abs(a) > 1e-4) { const double r = c.wheelbase / std::tan(a); a = std::atan(c.wheelbase / (r + (i == 0 ? -1 : 1) * c.track / 2)); } wheel[static_cast<std::size_t>(i)].angle = a; }
        // springs
        std::array<double, 4> press{}; std::array<V3, 4> top;
        for (int i = 0; i < 4; ++i) {
            Wheel& q = wheel[static_cast<std::size_t>(i)]; const V3 m = b.at + b.turn.turn(mount(i)); top[static_cast<std::size_t>(i)] = m; const double most_out = c.travel + c.radius; const GroundHit g = ray(m, -U, most_out); const double before = q.length;
            q.ground = g.hit && g.distance < most_out; q.length = q.ground ? std::max(g.distance - c.radius, 0.0) : c.travel; q.normal = g.normal; q.contact = m - U * (q.length + c.radius); const double rate = (before - q.length) / dt; const double in = c.travel - q.length;
            const double still = c.mass * kGravity * share(i), zero = still / c.spring; press[static_cast<std::size_t>(i)] = q.ground ? std::max(c.spring * (in - c.travel * .5 + zero) + c.damper * clamp(rate, -4.0, 4.0) * (rate > 0 ? .75 : 1.2) + (in > c.travel * .92 ? 260000 * (in - c.travel * .92) : 0), 0.0) : 0.0;
        }
        for (int a = 0; a < 4; a += 2) { const double t = c.bar * (wheel[static_cast<std::size_t>(a + 1)].length - wheel[static_cast<std::size_t>(a)].length); if (wheel[static_cast<std::size_t>(a)].ground) press[static_cast<std::size_t>(a)] = std::max(press[static_cast<std::size_t>(a)] + t, 0.0); if (wheel[static_cast<std::size_t>(a + 1)].ground) press[static_cast<std::size_t>(a + 1)] = std::max(press[static_cast<std::size_t>(a + 1)] - t, 0.0); }
        // engine and gears
        const double drive_omega = (wheel[0].omega + wheel[1].omega) * .5 * c.drive_front + (wheel[2].omega + wheel[3].omega) * .5 * (1 - c.drive_front); shift = std::max(shift - dt, 0.0);
        if (h.want_gear <= 0 && av < 1.5) gear = h.want_gear < 0 ? -1 : 0; else if (h.want_gear > 0 && gear < 1 && v > -1.5) gear = 1;
        if (h.want_gear < 0 && gear > 0 && av >= 1.5) {}                                                       // rolls forward: brake first
        double ratio = gear > 0 ? c.gears[static_cast<std::size_t>(gear - 1)] * c.axle : gear < 0 ? -c.back_gear * c.axle : 0; const double turning = std::abs(drive_omega * ratio) * 60 / (2 * kPi);
        if (gear > 0 && shift <= 0) { const double up = lerp(.42, .95, h.gas) * c.red, down = lerp(.24, .48, h.gas) * c.red; if (turning > up && gear < static_cast<int>(c.gears.size())) { ++gear; shift = .28; } else if (turning < down && gear > 1) { --gear; shift = .22; } ratio = c.gears[static_cast<std::size_t>(gear - 1)] * c.axle; }
        const double launch = std::max(turning, c.idle + h.gas * 1500 * soft(6, 0, av)); rpm = towards(rpm, gear == 0 ? c.idle + h.gas * (c.red - c.idle) * .7 : launch, dt * 9000); const double bite = shift > 0 ? 0 : 1; clutch = towards(clutch, bite, dt * 9);
        double gas = h.gas; if (rpm > c.red) gas = 0; double engine = c.top_torque * (c.torque(rpm) * gas - .11 * (rpm / c.red) * (1 - gas) * (turning > c.idle ? 1 : 0)); if (gear == 0) engine = 0; const double axle_torque = engine * ratio * .92 * clutch;
        // when it slides sideways, single wheels brake (as in every modern car)
        std::array<double, 4> help{}; if (stability && av > 7) { const double should = v * std::tan(steer_now) / c.wheelbase / (1 + v * v * .0022), yaw = dot(b.spin, U), e = yaw - clamp(should, -9.0 / av, 9.0 / av); if (std::abs(e) > .10) { const double t = std::min((std::abs(e) - .10) * 5200, 1700.0); if (e > 0) help[yaw > 0 ? 1 : 3] = t; else help[yaw < 0 ? 0 : 2] = t; } }
        for (int i = 0; i < 4; ++i) {
            Wheel& q = wheel[static_cast<std::size_t>(i)]; const double fz = press[static_cast<std::size_t>(i)]; q.load = fz; const bool front = i < 2; const double wd = (front ? c.drive_front : 1 - c.drive_front) * .5;
            double brake = (front ? c.brake_front : 1 - c.brake_front) * .5 * c.brake * h.brake + help[static_cast<std::size_t>(i)]; const bool lock = !front && h.hand_brake; if (lock) brake += c.hand_brake * .5;
            double fx = 0, fy = 0;
            if (q.ground && fz > 0) {
                const V3 n = q.normal; V3 f = F * std::cos(q.angle) + L * std::sin(q.angle); f = unit(f - n * dot(f, n)); const V3 s = cross(n, f); const V3 r = q.contact - b.at, p = b.speed + cross(b.spin, r); const double vx = dot(p, f), vy = dot(p, s); const GroundHit g = ray(top[static_cast<std::size_t>(i)], -U, c.travel + c.radius); const double mu = c.grip * g.grip;
                const double quarter = c.mass * kGravity / 4, soft_load = std::pow(clamp(fz / quarter, .05, 3.0), .82), kx = c.stiff_long * soft_load, ky = c.stiff_side * soft_load, relax_x = .16, relax_y = .30;
                // the wheel turns: its speed and the bending of the tread are solved together, that keeps it calm also while standing
                double tb = brake; if (h.brake > 0 && av > 3 && !lock) { const double sl = (q.omega * c.radius - vx) / std::max(std::abs(vx), 1.0); if (sl * sign(vx) < -.13) tb *= .25; }                      // anti lock
                double td = axle_torque * wd; if (stability && td * sign(ratio) > 0) { const double sl = (q.omega * c.radius - vx) * sign(ratio) / std::max(std::abs(vx), 2.0); if (sl > .14) td *= clamp(1 - (sl - .14) * 6, .12, 1.0); }
                const double carry = std::abs(vx) / relax_x, a11 = 1 + dt * carry, k1 = kx / relax_x; const double inert = c.wheel_inertia + (td != 0 ? .16 * ratio * ratio * wd * 1.0 : 0) * clutch;
                // implicit step for omega with the tyre as a spring
                const double om0 = q.omega, A = inert + dt * dt * c.radius * c.radius * k1 / a11, B = inert * om0 + dt * td - dt * c.radius * k1 / a11 * (q.u - dt * vx); double om = B / A; const double most_b = dt * (tb + c.roll * fz * c.radius) / A; om = std::abs(om) <= most_b ? 0 : om - sign(om) * most_b; q.u = (q.u + dt * (om * c.radius - vx)) / a11; q.omega = om;
                q.w = (q.w - dt * vy) / (1 + dt * std::abs(vx) / relax_y); fx = k1 * q.u + 14 * std::sqrt(k1) * 0; fy = ky / relax_y * q.w; const double slide = std::hypot(om * c.radius - vx, vy); const double limit = mu * fz * (.80 + .20 * std::exp(-slide / 3.5)); const double e = std::hypot(fx, fy);
                if (e > limit) { const double k = limit / e; const double over = fx - fx * k; fx *= k; fy *= k; q.u *= k; q.w *= k; q.omega += dt * over * c.radius / inert; if (tb * dt > std::abs(q.omega) * inert && h.brake + (lock ? 1 : 0) > 0) q.omega = 0; }                          // slides
                q.slip = (q.omega * c.radius - vx) / std::max(std::abs(vx), 1.0); q.side_slip = std::atan2(vy, std::max(std::abs(vx), .5)); q.spin_speed = slide;
                const V3 total = n * fz * std::max(dot(n, U), .2) + f * fx + s * fy; force += total; torque += cross(r, total);
            } else { q.u = q.w = 0; const double t = dt * (brake + 4) / c.wheel_inertia; q.omega += dt * axle_torque * wd / (c.wheel_inertia + .16 * ratio * ratio * wd * clutch); q.omega = std::abs(q.omega) <= t ? 0 : q.omega - sign(q.omega) * t; }
            q.turned += q.omega * dt;
        }
        force += b.speed * (-c.drag * length(b.speed));
    }
    /// the small body for the tests
    static void move(Body& b, const V3& force, const V3& torque, const CarSetup& c, double dt) {
        b.speed += (force / c.mass + V3(0, 0, -kGravity)) * dt; b.at += b.speed * dt;
        const V3 t = b.turn.back(torque), w = b.turn.back(b.spin); V3 a{(t.x - (c.inertia.z - c.inertia.y) * w.y * w.z) / c.inertia.x, (t.y - (c.inertia.x - c.inertia.z) * w.z * w.x) / c.inertia.y, (t.z - (c.inertia.y - c.inertia.x) * w.x * w.y) / c.inertia.z}; b.spin = b.turn.turn(w + a * dt); b.turn.spin(b.spin, dt);
    }
};

}  // namespace gl
