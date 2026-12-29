// The train: engine 614 and what hangs behind it, on a line with 6.5 % slope.
// One mass in motion, but every vehicle feels the slope, the bend and its own brakes where it stands.
#pragma once
#include "gl_line.h"

namespace gl {

struct Vehicle {
    std::string model;            // name of the model
    double length = 18.0;         // over the buffers
    double bogies = 12.0;         // distance between the middles of the bogies
    double mass = 22000;          // with passengers
    double brake = 24000;         // greatest force of its air brake
    bool engine = false;
    bool brakes_work = true;      // a cut off brake pipe behind this vehicle: false
    // what changes
    double cylinder = 0;          // air in the brake cylinder, 0 to 1
    double heat = 15;             // temperature of the brake blocks in degrees
    double fade() const { return 1.0 - .55 * soft(320, 620, heat); }
};

inline Vehicle engine614() { Vehicle v; v.model = "loco"; v.length = 12.9; v.bogies = 6.2; v.mass = 62000; v.brake = 72000; v.engine = true; return v; }
inline Vehicle coach() { Vehicle v; v.model = "coach"; v.length = 18.9; v.bogies = 13.0; v.mass = 21500; v.brake = 24000; return v; }
inline Vehicle mail_carriage() { Vehicle v; v.model = "story/mail_1974"; v.length = 14.0; v.bogies = 8.2; v.mass = 15500; v.brake = 15000; return v; }

/// what the driver's hands do
struct TrainHands {
    double lever = 0;             // -1 full electric brake, 0 nothing, +1 full power
    double air = 0;               // air brake, 0 released, 1 full
    bool emergency = false;
    int reverser = 1;             // +1 towards growing x, -1 back, 0 neutral
    bool sand = false;
    bool current = true;          // pantograph up and main switch on
};

struct Train {
    std::vector<Vehicle> v;
    TrainHands hands;
    double x = 0;                 // front buffer of the first vehicle in the direction of growing x; the others follow at smaller x
    double speed = 0;             // metres per second towards growing x
    double pipe = 0;              // brake demand that has arrived in the pipe, 0 to 1
    double power = 0;             // force of the motors now, newton
    double current_lever = 0;     // the electronics follow the lever slowly
    double pull = 0;              // acceleration now, for the camera and the passengers
    double wet = 0;               // 0 dry rail, 1 wet rail
    bool slipping = false;
    double slime = 0, spin = 0; bool battery = false;                                      // only on the last pull out of the mountain: how slimy the rails are, 0 to 1; how far the wheels have broken loose, 0 to 1; no wire above, the motors live on the battery

    static constexpr double kPower = 2500e3, kStart = 200e3, kElectricBrake = 140e3, kTop = 100 / 3.6;
    static constexpr double kBattery = 1.3 * .065 * 77500 * kGravity, kBatteryPower = 170e3, kSlide = .45;      // the battery gives 1.3 times what engine and mail carriage weigh on the slope: enough, but never quick. kSlide: what is left of the grip when the wheels spin

    double length() const { double s = 0; for (const auto& c : v) s += c.length; return s; }
    double mass() const { double s = 0; for (const auto& c : v) s += c.mass; return s; }
    /// middle of vehicle i on the line
    double middle(std::size_t i) const { double a = x; for (std::size_t k = 0; k < i; ++k) a -= v[k].length; return a - v[i].length / 2; }
    Pose pose(const Line& l, std::size_t i) const { const double m = middle(i); return l.body(m + v[i].bogies / 2, m - v[i].bogies / 2); }
    int engine() const { for (std::size_t i = 0; i < v.size(); ++i) if (v[i].engine) return static_cast<int>(i); return -1; }
    /// highest force between wheel and rail (Curtius and Kniffler)
    double grip() const { const double kmh = std::abs(speed) * 3.6; return (7.5 / (kmh + 44.0) + .161) * lerp(1.0, .62, wet) * (1 - .50 * slime) * (hands.sand ? 1.25 + .5 * slime : 1.0); }

    void step(const Line& l, double dt) {
        const int e = engine(); const double av = std::abs(speed), dir = sign(speed);
        // motors
        current_lever = towards(current_lever, hands.current && e >= 0 ? hands.lever : 0.0, dt * .45);
        double want = 0; slipping = false;
        if (e >= 0 && hands.reverser != 0) {
            const double grip_force = grip() * v[static_cast<std::size_t>(e)].mass * kGravity;
            if (current_lever > 0) { want = current_lever * (battery ? std::min(kBattery, kBatteryPower / std::max(av, .5)) : std::min(kStart, kPower / std::max(av, .5))) * hands.reverser; if (speed * hands.reverser > kTop) want = 0; }
            else if (current_lever < 0) want = current_lever * std::min(kElectricBrake, kPower / std::max(av, .5)) * soft(.6, 2.2, av) * (speed >= 0 ? 1.0 : -1.0);
            if (slime > 0) {                                                                                                                             // wheels that have broken loose do not catch again before the lever comes back a good piece, or sand falls
                const bool loose = std::abs(want) > grip_force * lerp(1, kSlide, spin) * (1 + .12 * spin); spin = towards(spin, loose ? 1 : 0, dt / (loose ? .9 : .45)); const double most = grip_force * lerp(1, kSlide, spin); if (std::abs(want) > most) want = sign(want) * most; slipping = spin > .06;
            } else if (std::abs(want) > grip_force) { want = sign(want) * grip_force * .82; slipping = true; }
        }
        if (slime <= 0 || std::abs(current_lever) < 1e-3) spin = 0;
        power = towards(power, want, dt * 90e3);
        // air: the pressure needs time to run through the pipe, letting go takes longer than braking
        const double demand = hands.emergency ? 1.0 : clamp(hands.air, 0.0, 1.0);
        pipe = towards(pipe, demand, dt * (hands.emergency ? .9 : demand > pipe ? .32 : .16));
        double drive = power, hold = 0, m = 0, a = x;
        for (auto& c : v) {
            const double mid = a - c.length / 2; a -= c.length;
            c.cylinder = towards(c.cylinder, c.brakes_work ? pipe : 0.0, dt * (hands.emergency ? .8 : .45));
            const double block = c.cylinder * c.brake * c.fade(), k = av * 3.6;
            drive -= c.mass * kGravity * l.slope(mid);
            const double bend = std::abs(l.curvature(mid)), curve = bend > 1.0 / 2000 ? 400.0 / std::max(1.0 / bend - 20.0, 40.0) : 0.0;                       // newton per kilonewton
            hold += block + c.mass * kGravity * (2.0 + .02 * k + curve) / 1000 + (c.engine ? .5 * 1.2 * 9.5 * .8 : .5 * 1.2 * 1.6) * av * av;
            c.heat += dt * (block * av / (c.engine ? 210e3 : 95e3) - (c.heat - 15) * (.0016 + .00022 * av));
            m += c.mass * (c.engine ? 1.18 : 1.06);                                                                                                       // the turning wheels count too
        }
        // friction only ever slows down: it cannot push the train back
        double dv = drive / m * dt; const double stop = hold / m * dt, before = speed;
        if (av < .02 && std::abs(drive) <= hold * 1.15) speed = 0;                                                                                      // stands and sticks
        else { double s = speed + dv; const double d = dir != 0 ? dir : sign(dv); if (s * d > stop) s -= stop * d; else if (s * d > 0) s = 0; else s = std::abs(s) > stop ? s - sign(s) * stop : 0; speed = s; }
        pull = lerp(pull, (speed - before) / dt, clamp(dt * 6, 0.0, 1.0));
        x += speed * dt;
        if (x > l.end() - 1) { x = l.end() - 1; speed = std::min(speed, 0.0); }
        if (x - length() < l.begin() + 1) { x = l.begin() + 1 + length(); speed = std::max(speed, 0.0); }
    }
};

/// highest speed that passengers accept, from the bends (seen by every vehicle) and the line itself
struct SpeedLimits {
    double x0 = 0, step = 2; std::vector<double> v;
    void build(const Line& l, double train_length, double side = .85, double top = 60 / 3.6, double brake = .32) {
        x0 = l.begin(); const int n = static_cast<int>((l.end() - x0) / step) + 1; v.assign(static_cast<std::size_t>(n), top);
        for (int i = 0; i < n; ++i) v[static_cast<std::size_t>(i)] = std::min(top, std::sqrt(side / std::max(std::abs(l.curvature(x0 + i * step)), 1e-5)));
        std::vector<double> w = v; const int k = static_cast<int>(train_length / step) + 1;
        for (int i = 0; i < n; ++i) for (int j = std::max(0, i - k); j <= i; ++j) w[static_cast<std::size_t>(i)] = std::min(w[static_cast<std::size_t>(i)], v[static_cast<std::size_t>(j)]);     // the last coach is still in the bend
        v = w; for (int i = 0; i < n; ++i) if (x0 + i * step > l.end() - 14) v[static_cast<std::size_t>(i)] = 0;                                          // the line ends here
        for (int i = n - 2; i >= 0; --i) v[static_cast<std::size_t>(i)] = std::min(v[static_cast<std::size_t>(i)], std::sqrt(v[static_cast<std::size_t>(i + 1)] * v[static_cast<std::size_t>(i + 1)] + 2 * brake * step));
    }
    double at(double x) const { if (v.empty()) return 10; const double u = clamp((x - x0) / step, 0.0, static_cast<double>(v.size()) - 1.001); const std::size_t i = static_cast<std::size_t>(u); return lerp(v[i], v[i + 1], u - static_cast<double>(i)); }
};

/// drives by itself: keeps to the limits and stops at a place
struct TrainPilot {
    double stop_at = 1e30;        // where the front buffer shall stand
    double comfort = .38;         // braking, metres per second squared
    double top = 1e9;             // never faster than this
    double held = 0;              // seconds since it stands there
    bool there = false;
    /// speed that is right at a place: the limit there, and slow enough to stop at the mark
    double goal(const SpeedLimits& s, double x) const { return std::max(std::min(std::min(s.at(x), top) - .4, std::sqrt(2 * comfort * std::max(stop_at - x - .15, 0.0))), 0.0); }
    void hands(Train& t, const SpeedLimits& s, const Line& l, double dt) {
        const double d = stop_at - t.x; there = std::abs(d) < .8 && std::abs(t.speed) < .03; held = there ? held + dt : 0;
        // brakes and motors answer late: aim at the speed that is right a moment from now
        const double ahead = 1.7; double aim = goal(s, t.x + std::max(t.speed, 0.0) * ahead); if (d > .35) aim = std::max(aim, .22);
        double g = 0, m = 0, a = t.x; for (const auto& c : t.v) { g += c.mass * kGravity * l.slope(a - c.length / 2); a -= c.length; m += c.mass; }
        const double want = clamp((aim - t.speed) / 1.5, -.75, .45), f = m * want + g + m * kGravity * .003;                                              // force that is needed for it
        t.hands.reverser = 1; t.hands.emergency = false; t.hands.current = true;
        if (there || (d < .35 && std::abs(t.speed) < .45)) { t.hands.lever = 0; t.hands.air = .7; return; }
        const double av = std::max(std::abs(t.speed), .5);
        if (f >= 0) { t.hands.lever = clamp(f / std::min(Train::kStart, Train::kPower / av), 0.0, 1.0); t.hands.air = 0; }
        else {
            const double e = std::min(Train::kElectricBrake * .8, Train::kPower / av) * soft(.6, 2.2, av), rest = -f - e; t.hands.lever = -clamp(-f / Train::kElectricBrake, 0.0, .8);
            double b = 0; for (const auto& c : t.v) if (c.brakes_work) b += c.brake * c.fade(); t.hands.air = rest > 0 && b > 0 ? clamp(rest / b, .0, 1.0) : 0.0;
        }
    }
};

/// the same journey for everybody: driven once when the game starts, then only looked up by the clock of the host
struct Journey {
    double step = .5; std::vector<double> x, v;
    double duration() const { return x.empty() ? 0 : step * (static_cast<double>(x.size()) - 1); }
    /// from a standing start to the stop; false if the train does not get there within the time
    bool drive(const Line& l, Train t, double from, double to, double longest = 3600) {
        SpeedLimits s; s.build(l, t.length()); TrainPilot p; p.stop_at = to; t.x = from; t.speed = 0; x.assign(1, from); v.assign(1, 0.0); const double dt = 1 / 50.0; double clock = 0, next = step;
        while (clock < longest) { p.hands(t, s, l, dt); t.step(l, dt); clock += dt; if (clock + 1e-9 >= next) { x.push_back(t.x); v.push_back(t.speed); next += step; } if (p.held > 1.5) return true; }
        return false;
    }
    /// place at a time, smooth (speeds at both ends are known)
    double at(double t) const {
        if (x.empty()) return 0;
        const double u = clamp(t / step, 0.0, static_cast<double>(x.size()) - 1.000001); const std::size_t i = static_cast<std::size_t>(u); if (i + 1 >= x.size()) return x.back();
        const double q = u - static_cast<double>(i), a = x[i], b = x[i + 1], c = v[i] * step, d = v[i + 1] * step; return a + q * (c + q * ((3 * (b - a) - 2 * c - d) + q * (2 * (a - b) + c + d)));
    }
    double speed(double t) const { if (x.empty()) return 0; const double u = clamp(t / step, 0.0, static_cast<double>(x.size()) - 1.000001); const std::size_t i = static_cast<std::size_t>(u); return i + 1 >= x.size() ? v.back() : lerp(v[i], v[i + 1], u - static_cast<double>(i)); }
};

}  // namespace gl
