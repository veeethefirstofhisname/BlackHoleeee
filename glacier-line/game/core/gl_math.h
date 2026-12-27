// Glacier Line, rules of the game. Plain C++17 without any engine: the same files run inside Unreal and in the tests.
// Units: metres, seconds, kilograms, newtons, radians. Axes: x east, y north, z up (right handed).
// Unreal has centimetres and a left handed world: (x, y, z) here is (100 x, -100 y, 100 z) there.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <functional>
#include <map>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace gl {

constexpr double kPi = 3.14159265358979323846;
constexpr double kGravity = 9.81;

inline double clamp(double x, double lo, double hi) { return x < lo ? lo : (x > hi ? hi : x); }
inline double lerp(double a, double b, double t) { return a + (b - a) * t; }
inline double sign(double x) { return x > 0 ? 1.0 : (x < 0 ? -1.0 : 0.0); }
/// 0 below a, 1 above b, soft in between (also with a > b)
inline double soft(double a, double b, double x) { const double t = clamp((x - a) / (b - a), 0.0, 1.0); return t * t * (3.0 - 2.0 * t); }
/// moves x towards the goal, at most step far
inline double towards(double x, double goal, double step) { return x < goal ? std::min(x + step, goal) : std::max(x - step, goal); }

struct V3 {
    double x = 0, y = 0, z = 0;
    V3() = default;
    V3(double x_, double y_, double z_) : x(x_), y(y_), z(z_) {}
    V3 operator+(const V3& b) const { return {x + b.x, y + b.y, z + b.z}; }
    V3 operator-(const V3& b) const { return {x - b.x, y - b.y, z - b.z}; }
    V3 operator-() const { return {-x, -y, -z}; }
    V3 operator*(double k) const { return {x * k, y * k, z * k}; }
    V3 operator/(double k) const { return {x / k, y / k, z / k}; }
    V3& operator+=(const V3& b) { x += b.x; y += b.y; z += b.z; return *this; }
    V3& operator-=(const V3& b) { x -= b.x; y -= b.y; z -= b.z; return *this; }
    V3& operator*=(double k) { x *= k; y *= k; z *= k; return *this; }
};
inline V3 operator*(double k, const V3& a) { return a * k; }
inline double dot(const V3& a, const V3& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline V3 cross(const V3& a, const V3& b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline double length(const V3& a) { return std::sqrt(dot(a, a)); }
inline V3 unit(const V3& a) { const double n = length(a); return n > 1e-12 ? a / n : V3(0, 0, 0); }
inline V3 lerp(const V3& a, const V3& b, double t) { return a + (b - a) * t; }

/// turn in space
struct Quat {
    double w = 1, x = 0, y = 0, z = 0;
    V3 turn(const V3& v) const { const V3 q(x, y, z), t = cross(q, v) * 2.0; return v + t * w + cross(q, t); }
    V3 back(const V3& v) const { return Quat{w, -x, -y, -z}.turn(v); }
    Quat operator*(const Quat& b) const {
        return {w * b.w - x * b.x - y * b.y - z * b.z, w * b.x + x * b.w + y * b.z - z * b.y,
                w * b.y - x * b.z + y * b.w + z * b.x, w * b.z + x * b.y - y * b.x + z * b.w};
    }
    void tidy() { const double n = std::sqrt(w * w + x * x + y * y + z * z); w /= n; x /= n; y /= n; z /= n; }
    /// turns on with the angular speed om (in the world) for dt seconds
    void spin(const V3& om, double dt) { const Quat d = Quat{0, om.x, om.y, om.z} * *this; w += .5 * dt * d.w; x += .5 * dt * d.x; y += .5 * dt * d.y; z += .5 * dt * d.z; tidy(); }
    static Quat about(const V3& axis, double angle) { const V3 a = unit(axis) * std::sin(angle / 2); return {std::cos(angle / 2), a.x, a.y, a.z}; }
    /// from three axes: forward, left, up
    static Quat axes(const V3& f, const V3& l, const V3& u) {
        const double t = f.x + l.y + u.z; Quat q;
        if (t > 0) { const double s = std::sqrt(t + 1.0) * 2; q = {.25 * s, (l.z - u.y) / s, (u.x - f.z) / s, (f.y - l.x) / s}; }
        else if (f.x > l.y && f.x > u.z) { const double s = std::sqrt(1.0 + f.x - l.y - u.z) * 2; q = {(l.z - u.y) / s, .25 * s, (l.x + f.y) / s, (u.x + f.z) / s}; }
        else if (l.y > u.z) { const double s = std::sqrt(1.0 + l.y - f.x - u.z) * 2; q = {(u.x - f.z) / s, (l.x + f.y) / s, .25 * s, (u.y + l.z) / s}; }
        else { const double s = std::sqrt(1.0 + u.z - f.x - l.y) * 2; q = {(f.y - l.x) / s, (u.x + f.z) / s, (u.y + l.z) / s, .25 * s}; }
        q.tidy(); return q;
    }
};

/// a body that moves freely: place of its centre of mass, speed, spin in the world, turn
struct Body { V3 at, speed, spin; Quat turn; };

/// place and direction of a thing: axes forward, left, up
struct Pose {
    V3 at; V3 forward{1, 0, 0}, left{0, 1, 0}, up{0, 0, 1};
    V3 out(const V3& local) const { return at + forward * local.x + left * local.y + up * local.z; }
};

/// random numbers that every computer finds alike
inline std::uint32_t square_hash(std::int32_t i, std::int32_t j, std::uint32_t k) {
    std::uint32_t h = static_cast<std::uint32_t>(i) * 0x8da6b343u ^ static_cast<std::uint32_t>(j) * 0xd8163841u ^ k * 0xcb1ab31fu;
    h ^= h >> 15; h *= 0x2c1b3c6du; h ^= h >> 12; h *= 0x297a2d39u; return h ^ (h >> 15);
}
inline double square_random(std::uint32_t h, std::uint32_t k) {
    std::uint32_t q = h + k * 0x9e3779b9u; q ^= q >> 16; q *= 0x85ebca6bu; q ^= q >> 13; q *= 0xc2b2ae35u; q ^= q >> 16; return (q >> 8) / 16777216.0;
}

/// table with straight lines between the entries
struct Curve {
    std::vector<std::pair<double, double>> p;
    Curve() = default;
    Curve(std::initializer_list<std::pair<double, double>> q) : p(q) {}
    double operator()(double x) const {
        if (p.empty()) return 0;
        if (x <= p.front().first) return p.front().second;
        if (x >= p.back().first) return p.back().second;
        for (std::size_t i = 1; i < p.size(); ++i) if (x <= p[i].first) return lerp(p[i - 1].second, p[i].second, (x - p[i - 1].first) / (p[i].first - p[i - 1].first));
        return p.back().second;
    }
};

}  // namespace gl
