// The train on its rails: how a body rolls and dips, when an axle knocks over a joint, and how the head of whoever rides in a vehicle gives way.
// Everything about the train comes out of its metre and its speed alone, so all friends see the same without one byte more.
#pragma once
#include <vector>

#include "gl_line.h"

namespace gl {

constexpr double kRail = 15;                                                             // length of one rail: there is a joint at every multiple of it

/// how a body leaves the straight pose of its line. roll, nod in radians (roll: right side down, nod: front up), side and up in metres
struct Sway { double roll = 0, side = 0, up = 0, nod = 0; };
namespace rock {
constexpr double kRoll = .35 * kPi / 180, kSide = .008, kUp = .005;                      // never more than this
/// the dip of a bogie behind the joint that it has just passed: down, up, over after a third of a second
inline double kick(double metre, double speed) { const double v = std::abs(speed); if (v < .05) return 0; const double k = metre / kRail, d = (speed > 0 ? k - std::floor(k) : std::ceil(k) - k) * kRail, t = d / v; return t > .8 ? 0 : -std::exp(-t / .10) * std::sin(2 * kPi * 5.2 * t); }
inline double within(double x, double most) { return most * std::tanh(x / most); }
}  // namespace rock
/// metre: middle of the vehicle; half: from there to each bogie, axle: from a bogie to each of its axles; stiff: 1 a coach, less for the heavy engine
inline Sway sway(double metre, double speed, double half, double axle, double stiff = 1) {
    Sway o; const double v = std::abs(speed); if (v < .02) return o; const double a = soft(0, 1.6, v) * (.5 + .5 * soft(4, 16, v)) * stiff, b = soft(.3, 3, v) * (.55 + .45 * soft(3, 16, v)) * stiff;
    // the track is a little uneven in waves of every length. The springs answer to those that come about 1.2 times in a second, so which ones count depends on the speed
    double r = 0, s = 0, u = 0, wave = .56; for (int k = 0; k < 10; ++k, wave *= 1.5) { const double q = std::log(v / wave / 1.2) / .30, w = std::exp(-q * q); if (w < .01) continue; const double x = 2 * kPi * metre / wave; r += w * std::sin(x + 1.7 * k); s += w * std::sin(x * .93 + 2.9 * k + 1); u += w * std::sin(x * 1.07 + 4.1 * k + 2); }
    double f = 0, h = 0; for (const double c : {axle, -axle}) { f += .5 * rock::kick(metre + half + c, speed); h += .5 * rock::kick(metre - half + c, speed); }
    o.roll = rock::within((.0042 * r * a) + .0012 * b * (f - h), rock::kRoll); o.side = rock::within(.0052 * s * a + .0012 * b * (f - h), rock::kSide); o.up = rock::within(.0021 * u * a + .0034 * b * (f + h) / 2, rock::kUp); o.nod = clamp(.0034 * b * (f - h) / std::max(2 * half, 1.), -.002, .002); return o;
}
/// the same pose with this sway; it turns about a line .6 m above the rails. share: 0 to 1, the setting "Shaking"
inline Pose swayed(const Pose& p, const Sway& s, double share = 1) {
    if (share <= 0 || (s.roll == 0 && s.side == 0 && s.up == 0 && s.nod == 0)) return p; const double r = s.roll * share, n = s.nod * share; Pose o = p;
    o.forward = unit(p.forward * std::cos(n) + p.up * std::sin(n)); const V3 u = unit(cross(o.forward, p.left)); o.up = unit(u * std::cos(r) - p.left * std::sin(r)); o.left = cross(o.up, o.forward); o.at = p.at + p.up * (.6 + s.up * share) - o.up * .6 - p.left * (s.side * share); return o;
}

/// which wheels have just knocked over a joint. It is asked once in every step with the place of each axle
struct Knocks {
    struct Blow { std::size_t axle = 0; bool hard = false; };
    std::vector<double> was; std::vector<double> hard;                                    // hard: metres with a heavy double blow (points, both ends of a bridge)
    void step(const std::vector<double>& now, bool other, std::vector<Blow>& out) {        // other: the train has been put somewhere else
        out.clear(); if (other || was.size() != now.size()) { was = now; return; }
        for (std::size_t i = 0; i < now.size(); ++i) { const double a = was[i], b = now[i]; was[i] = b; if (std::abs(b - a) > 4) continue; bool h = false; for (const double m : hard) h = h || (a < m) != (b < m); if (h || std::floor(a / kRail) < std::floor(b / kRail) || std::floor(a / kRail) > std::floor(b / kRail)) out.push_back({i, h}); }
    }
};

/// the head of somebody in a vehicle: a mass on a spring. push: how the vehicle speeds up, x right, y ahead, z up, m/s2
struct Nod {
    static constexpr double kMost = .04, kTurn = 1.5 * kPi / 180;
    V3 x, v;
    void step(const V3& push, double dt) { const int n = std::max(1, static_cast<int>(std::ceil(dt / .01 - 1e-9))); const double h = dt / n; const V3 a(push.x, push.y, push.z * .4); for (int i = 0; i < n; ++i) { v = v - (a + x * 25. + v * 6.) * h; x = x + v * h; } if (length(x) > .5) x = x * (.5 / length(x)); if (length(x) < 1e-7 && length(v) < 1e-7) x = v = V3(); }
    /// where the head is, metres; never further than 4 cm
    V3 lean() const { const double n = length(x); return n < 1e-9 ? V3() : x * (kMost * std::tanh(n / kMost) / n); }
    /// turns a direction as the neck does: towards where the head has gone. right, ahead, up: axes of the vehicle; share: the setting "Shaking"
    static V3 turned(const V3& d, const V3& to, double a) { const double n = length(to); if (n < 1e-9) return d; const V3 k = to / n; const double c = std::cos(a), s = std::sin(a); return d * c + cross(k, d) * s + k * dot(k, d) * (1 - c); }
};

}  // namespace gl
