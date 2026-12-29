// What moves on the train besides the carriages themselves: bogies and wheels, the collector on the roof, levers, needles and wipers in the cabs, the doors.
// Every part is a model of its own and hangs on its vehicle: all places are places in the model of the vehicle (x right, y ahead, z up, metres), angles are those of Things::placed (degrees).
// The numbers are the ones that the builders of the models wrote down: tool/st_coach_parts.py (engine and coach) and tool/st_mail_out.py (mail carriage).
#pragma once
#include <array>

#include "gl_things.h"
#include "gl_train.h"

namespace gl {

struct Gear { const char* model = ""; Pose at; };

/// what the desk of a cab shows. Levers, hand brake and wiper 0 to 1; direction 1 ahead, 0, -1 back; km/h, bar, kilonewton (pulls: +)
struct Desk { double power = 0, electric = 0, air = 0, direction = 0, speed = 0, pipe = 5, cylinder = 0, force = 0, hand_brake = 0, wiper = 0; };
/// how far the doors of a coach stand open, 0 to 1. Order: entrance on the right near the front, entrance on the left near the rear, glass doors in the end walls (front, rear), glass doors behind the entrance (front, rear)
using CoachDoors = std::array<double, 6>;

namespace parts {

constexpr double kWire = 5.95, kWireTunnel = 4.95, kWireRise = .016, kFolded = 4.193;                            // height of the wire above the rails: outside, in tunnels; how fast it comes down in front of them; the collector when it lies on the roof
constexpr double kEngineWheel = .535, kCoachWheel = .375, kMailWheel = .375;                                     // radius

/// b is a place in a: the same place outside of a
inline Pose in(const Pose& a, const Pose& b) { const auto out = [&](const V3& d) { return a.forward * d.y - a.left * d.x + a.up * d.z; }; Pose o; o.at = from_ride(a, b.at); o.forward = out(b.forward); o.left = out(b.left); o.up = out(b.up); return o; }
/// w is a place in the valley: the same place seen from a
inline Pose seen(const Pose& a, const Pose& w) { const auto in_ = [&](const V3& d) { return V3(-dot(d, a.left), dot(d, a.forward), dot(d, a.up)); }; Pose o; o.at = to_ride(a, w.at); o.forward = in_(w.forward); o.left = in_(w.left); o.up = in_(w.up); return o; }
inline Pose put(double x, double y, double z, double yaw = 0, double pitch = 0, double roll = 0) { return Things::placed({x, y, z}, yaw, pitch, roll); }

/// a bogie stands on the rails at its own place, so it turns under the body in every bend. back: the model of the vehicle looks against the way of growing metres
inline Pose bogie(const Line& l, double metre, const Pose& body, bool back) { Pose r = l.pose(metre); if (back) { r.forward = -r.forward; r.left = -r.left; } return seen(body, r); }
/// an axle in its bogie, y ahead of the middle; way: metres rolled ahead
inline Pose axle(const Pose& bogie, double y, double radius, double way) { return in(bogie, put(0, y, radius, 0, -std::fmod(way / radius, 2 * kPi) * 180 / kPi)); }

/// how high the wire hangs at a metre of the line
inline double wire(const Line& l, double metre) { for (int k = 0; k <= 62; ++k) if (l.is(metre + k, Line::Tunnel) || l.is(metre - k, Line::Tunnel)) return std::min(kWire, kWireTunnel + k * kWireRise); return kWire; }

/// the collector: lower arm, upper arm, head. The knee and the head follow from the two angles, so the arms never part
inline void collector(std::vector<Gear>& o, double height) {
    struct Row { double wire, low, top; }; static const Row t[] = {{4.193, 3.018, -2.071}, {4.380, 3.595, 3.512}, {4.570, 4.181, 9.220}, {4.760, 4.768, 15.022}, {4.95, 5.354, 20.988}, {5.20, 8.114, 27.263}, {5.45, 11.398, 33.394}, {5.70, 15.797, 38.809}, {5.95, 20.943, 43.927}};
    constexpr double kFootY = -2.240, kFootZ = 4.060, kLow = 1.550, kTop = 1.760; const double w = clamp(height, t[0].wire, t[8].wire); int i = 0; while (i < 7 && t[i + 1].wire <= w) ++i;
    const double k = (w - t[i].wire) / (t[i + 1].wire - t[i].wire), p = lerp(t[i].low, t[i + 1].low, k), q = lerp(t[i].top, t[i + 1].top, k), a = p * kPi / 180, b = q * kPi / 180;
    const double y = kFootY - kLow * std::cos(a), z = kFootZ + kLow * std::sin(a); o.push_back({"loco_panto_low", put(0, kFootY, kFootZ, 180, p)}); o.push_back({"loco_panto_top", put(0, y, z, 0, q)}); o.push_back({"loco_panto_head", put(0, y + kTop * std::cos(b), z + kTop * std::sin(b))});
}

/// everything that moves in one cab. rear: the same cab at the other end, turned by half a circle
inline double lever_pitch(double v) { return 25 - 70 * clamp(v, 0, 1); }
/// a handle that somebody holds: its middle, the direction along it, and how far the fingers close
struct Handle { V3 at, along; double tight = .5; };
/// where the driver's hands lie: the left one on the red handle of the air brake, the right one on the power lever. While the electric brake works, the right hand is on that lever instead
inline std::array<Handle, 2> handles(const Desk& d) {
    const auto on = [](double x, double v, const V3& q, const V3& a, double tight) { const Pose c = put(x, 5.430, 2.203, 0, lever_pitch(v)); const auto way = [&](const V3& w) { return c.left * -w.x + c.forward * w.y + c.up * w.z; }; Handle h; h.at = c.at + way(q); h.along = way(a); h.tight = tight; return h; };
    const Handle power = on(-.068, d.power, {0, 0, .190}, {1, 0, 0}, .45), brake = on(.042, d.electric, {0, 0, .170}, {1, 0, 0}, .55); const double k = soft(0, .06, d.electric); Handle right = k < .5 ? power : brake; right.at = lerp(power.at, brake.at, k) + V3(0, 0, .035 * std::sin(kPi * k)); return {on(-.795, d.air, {0, -.070, .210}, {0, -.90, .44}, .60), right};
}
inline void cab(std::vector<Gear>& o, const Desk& d, bool rear) {
    const auto dial = [](double v, double lo, double hi) { return -135 + 270 * (clamp(v, lo, hi) - lo) / (hi - lo); }; const auto lever = lever_pitch; constexpr double kN = -40;
    const auto add = [&](const char* m, double x, double y, double z, double yaw, double pitch, double roll) { o.push_back({m, rear ? put(-x, -y, z, yaw + 180, pitch, roll) : put(x, y, z, yaw, pitch, roll)}); };
    add("loco_lever_air", -.795, 5.430, 2.203, 0, lever(d.air), 0); add("loco_lever_power", -.068, 5.430, 2.203, 0, lever(d.power), 0); add("loco_lever_brake", .042, 5.430, 2.203, 0, lever(d.electric), 0);
    add("loco_reverser", .170, 5.421, 2.2145, -48 * d.direction, 0, 0); add("loco_handbrake", .815, 4.1085, 2.260, 0, 0, -1080 * d.hand_brake);
    add("loco_needle_speed", -.420, 5.5920, 2.3185, 0, kN, dial(d.speed, 0, 120)); add("loco_needle", -.6915, 5.6003, 2.3284, 0, kN, dial(d.pipe, 0, 8)); add("loco_needle", -.568, 5.6003, 2.3284, 0, kN, dial(d.cylinder, 0, 6)); add("loco_needle", -.272, 5.6003, 2.3284, 0, kN, dial(d.force, -200, 200));
    add("loco_wiper_right", .3929, 6.0146, 3.433, 3.408, 8.501, -50 * d.wiper); add("loco_wiper_left", -.6528, 5.9998, 3.433, -3.408, 8.501, 35 * d.wiper);
}

/// where the doors of a coach are (middle of the opening, on the floor), in the order of CoachDoors
inline const std::array<V3, 6>& coach_doors() { static const std::array<V3, 6> d{V3(1.25, 7.43, 1.02), V3(-1.25, -7.43, 1.02), V3(0, 9.041, 1.02), V3(0, -9.041, 1.02), V3(0, 6.78, 1.02), V3(0, -6.78, 1.02)}; return d; }
/// the leaves. An entrance first comes out of the wall (the first .12 of the way), then slides back along it
inline void doors(std::vector<Gear>& o, const CoachDoors& d) {
    const auto out = [](double k) { return .055 * std::min(k / .12, 1.); }; const auto along = [](double k) { return -.80 * std::max((k - .12) / .88, 0.); };
    o.push_back({"coach_side_door", put(out(d[0]), 7.43 + along(d[0]), 0)}); o.push_back({"coach_side_door", put(-out(d[1]), -7.43 - along(d[1]), 0, 180)});
    for (const int e : {0, 1}) { const double y = e ? -9.041 : 9.041, k = d[static_cast<std::size_t>(2 + e)]; o.push_back({"coach_end_door", put(-.235 - .45 * k, y, 1.020)}); o.push_back({"coach_end_door", put(.235 + .45 * k, y, 1.020, 180)}); }
    o.push_back({"coach_inner_door", put(.82 * d[4], 6.78, 1.020)}); o.push_back({"coach_inner_door", put(-.82 * d[5], -6.78, 1.020, 180)});
}

/// bogies and wheels of a vehicle of the train. metre: its middle on the line, body: its place in the valley, way: metres rolled towards the front of its model
inline void running(std::vector<Gear>& o, const Vehicle& v, const Line& l, double metre, const Pose& body, bool back, double way) {
    const bool e = v.engine, m = v.model == "story/mail_1974"; const double half = v.bogies / 2, a = e ? 1.15 : .90, r = e ? kEngineWheel : m ? kMailWheel : kCoachWheel; const char *frame = e ? "loco_bogie" : m ? "story/mail_bogie" : "coach_bogie", *wheels = e ? "loco_wheels" : m ? "story/mail_wheels" : "coach_wheels"; int n = 0;
    for (const double s : {1., -1.}) {
        const Pose b = bogie(l, metre + (back ? -s : s) * half, body, back); o.push_back({frame, !e && s < 0 ? in(b, put(0, 0, 0, 180)) : b});                                               // the rear bogie of a carriage is the front one turned round
        for (const double k : {a, -a}) o.push_back({wheels, axle(b, k, r, way + .31 * n++)});
    }
}

}  // namespace parts
}  // namespace gl
