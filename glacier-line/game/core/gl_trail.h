// How things move here that another computer moves. Its words come late and not evenly, so they are shown a moment later than they were true: then there is always a next place to go to.
#pragma once
#include <deque>

#include "gl_wire.h"

namespace gl {

/// what a person does with the body
enum class Act : std::uint8_t { Stand, Walk, Run, Crouch, Swim, Fall, Sit, Drive };
/// where a person is. ride -1: in the valley, otherwise at is a place in the model of that vehicle and yaw is seen from it. seat -1: on foot
struct Stand { int ride = -1, seat = -1; V3 at; double yaw = 0, pitch = 0, speed = 0; Act act = Act::Stand; bool lamp = false; std::uint8_t sign = 0; double sign_for = 0; };          // sign: gl_sign.h, 0 none; sign_for: seconds that it has lasted
/// not while swimming, falling or driving
inline bool can_sign(const Stand& s) { return s.act != Act::Swim && s.act != Act::Fall && s.act != Act::Drive; }

inline double turn_between(double a, double b) { return std::remainder(b - a, 2 * kPi); }
inline V3 curve(const V3& a, const V3& va, const V3& b, const V3& vb, double u, double h) { const double u2 = u * u, u3 = u2 * u; return a * (2 * u3 - 3 * u2 + 1) + va * ((u3 - 2 * u2 + u) * h) + b * (3 * u2 - 2 * u3) + vb * ((u3 - u2) * h); }
inline Quat turn_mix(const Quat& a, Quat b, double u) { if (a.w * b.w + a.x * b.x + a.y * b.y + a.z * b.z < 0) { b.w = -b.w; b.x = -b.x; b.y = -b.y; b.z = -b.z; } Quat q; q.w = lerp(a.w, b.w, u); q.x = lerp(a.x, b.x, u); q.y = lerp(a.y, b.y, u); q.z = lerp(a.z, b.z, u); q.tidy(); return q; }

inline Body mix(const Body& a, const Body& b, double u, double h) { Body o; o.at = curve(a.at, a.speed, b.at, b.speed, u, h); o.speed = lerp(a.speed, b.speed, u); o.spin = lerp(a.spin, b.spin, u); o.turn = turn_mix(a.turn, b.turn, u); return o; }
inline Body onward(const Body& a, double s) { Body o = a; o.at += a.speed * s; o.turn.spin(a.spin, s); return o; }
inline bool jumped(const Body& a, const Body& b, double h) { return length(b.at - a.at) > 3 + 2 * (length(a.speed) + length(b.speed)) * h; }

inline Stand mix(const Stand& a, const Stand& b, double u, double) { if (a.ride != b.ride || a.seat != b.seat) return u < .5 ? a : b; Stand o = b; o.at = lerp(a.at, b.at, u); o.yaw = a.yaw + turn_between(a.yaw, b.yaw) * u; o.pitch = lerp(a.pitch, b.pitch, u); o.speed = lerp(a.speed, b.speed, u); if (a.sign && a.sign == b.sign && a.sign_for <= b.sign_for) o.sign_for = lerp(a.sign_for, b.sign_for, u); return o; }
inline Stand onward(const Stand& a, double) { return a; }
inline bool jumped(const Stand& a, const Stand& b, double h) { return a.ride == b.ride && length(b.at - a.at) > 3 + 20 * h; }

template <class T> struct Trail {
    double late = .12;
    void clear() { m.clear(); }
    bool empty() const { return m.empty(); }
    double newest() const { return m.empty() ? -1e9 : m.back().t; }
    const T& last() const { return m.back().v; }
    /// t: when it was true, now: the same clock here
    void add(double t, const T& v, double now) {
        if (!m.empty() && t <= m.back().t + 1e-4) return; if (!m.empty() && (t > m.back().t + 1.5 || jumped(m.back().v, v, t - m.back().t))) m.clear(); m.push_back({t, v}); while (m.size() > 60) m.pop_front();
        const double l = clamp(now - t + .07, .08, .7); late += (l - late) * (l > late ? .3 : .015);
    }
    bool at(double now, T& o) const {
        if (m.empty()) return false; const double t = now - late; if (t <= m.front().t) { o = m.front().v; return true; } if (t >= m.back().t) { o = onward(m.back().v, std::min(t - m.back().t, .25)); return true; }
        for (std::size_t i = m.size() - 1; i > 0; --i) if (m[i - 1].t <= t) { const double h = m[i].t - m[i - 1].t; o = mix(m[i - 1].v, m[i].v, (t - m[i - 1].t) / h, h); return true; } o = m.front().v; return true;
    }
private:
    struct Point { double t; T v; }; std::deque<Point> m;
};

inline void write(Pack& p, const Body& b, bool moves) { p.place(b.at); p.turn(b.turn); if (moves) { p.vector(b.speed, 60); p.vector(b.spin, 12); } }
inline Body read_body(Unpack& u, bool moves) { Body b; b.at = u.place(); b.turn = u.turn(); if (moves) { b.speed = u.vector(60); b.spin = u.vector(12); } return b; }
inline void write(Pack& p, const Stand& s) { p.u8(static_cast<std::uint32_t>(s.ride + 1)); p.u8(static_cast<std::uint32_t>(s.seat + 1)); p.place(s.at); p.angle(s.yaw); p.part(s.pitch, 1.6); p.part(s.speed, 20); p.u8(static_cast<std::uint32_t>(s.act) | (s.lamp ? 128u : 0u)); p.u8(s.sign & 7u ? (s.sign & 7u) | (static_cast<std::uint32_t>(clamp(s.sign_for * 10, 0, 31)) << 3) : 0u); }
inline Stand read_stand(Unpack& u) { Stand s; s.ride = static_cast<int>(u.u8()) - 1; s.seat = static_cast<int>(u.u8()) - 1; s.at = u.place(); s.yaw = u.angle(); s.pitch = u.part(1.6); s.speed = u.part(20); const std::uint32_t a = u.u8(); s.act = static_cast<Act>(std::min(a & 127u, 7u)); s.lamp = (a & 128u) != 0; const std::uint32_t b = u.u8(); if ((b & 7u) >= 1 && (b & 7u) <= 5 && can_sign(s)) { s.sign = static_cast<std::uint8_t>(b & 7u); s.sign_for = (b >> 3) / 10.; } return s; }

}  // namespace gl
