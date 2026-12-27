// Bytes that travel between the computers of the players, and into a saved game. Little endian.
// What comes in was written by somebody else: every reader checks the length, throws away numbers that are not numbers, and cuts what is too large.
#pragma once
#include "gl_math.h"

namespace gl {

struct Pack {
    std::vector<std::uint8_t> b;
    template <class T> void raw(T v) { std::uint8_t q[sizeof(T)]; std::memcpy(q, &v, sizeof(T)); b.insert(b.end(), q, q + sizeof(T)); }
    void u8(std::uint32_t v) { raw(static_cast<std::uint8_t>(v)); }
    void u16(std::uint32_t v) { raw(static_cast<std::uint16_t>(v)); }
    void u32(std::uint32_t v) { raw(v); }
    void f32(double v) { raw(static_cast<float>(v)); }
    void f64(double v) { raw(v); }
    /// a number between -most and most in two bytes
    void part(double v, double most) { raw(static_cast<std::int16_t>(std::lround(clamp(v / most, -1, 1) * 32767))); }
    void share(double v) { u8(static_cast<std::uint32_t>(std::lround(clamp(v, 0, 1) * 255))); }
    /// place in the valley: millimetres
    void place(const V3& v) { for (const double x : {v.x, v.y, v.z}) raw(static_cast<std::int32_t>(std::lround(clamp(x, -2e6, 2e6) * 1000))); }
    void vector(const V3& v, double most) { part(v.x, most); part(v.y, most); part(v.z, most); }
    void turn(const Quat& q) { part(q.w, 1); part(q.x, 1); part(q.y, 1); part(q.z, 1); }
    void angle(double a) { u16(static_cast<std::uint32_t>(std::lround((a / (2 * kPi) - std::floor(a / (2 * kPi))) * 65535.))); }
    void text(const std::string& s) { const std::size_t n = std::min<std::size_t>(s.size(), 65535); u16(static_cast<std::uint32_t>(n)); b.insert(b.end(), s.begin(), s.begin() + static_cast<std::ptrdiff_t>(n)); }
};

struct Unpack {
    const std::uint8_t* p; const std::uint8_t* e; bool ok = true;
    Unpack(const std::uint8_t* d, std::size_t n) : p(d), e(d + n) {}
    std::size_t left() const { return static_cast<std::size_t>(e - p); }
    template <class T> T raw() { T v{}; if (!ok || left() < sizeof(T)) { ok = false; return v; } std::memcpy(&v, p, sizeof(T)); p += sizeof(T); return v; }
    std::uint32_t u8() { return raw<std::uint8_t>(); }
    std::uint32_t u16() { return raw<std::uint16_t>(); }
    std::uint32_t u32() { return raw<std::uint32_t>(); }
    double f32() { const double v = static_cast<double>(raw<float>()); if (!std::isfinite(v)) { ok = false; return 0; } return v; }
    double f64() { const double v = raw<double>(); if (!std::isfinite(v)) { ok = false; return 0; } return v; }
    double part(double most) { return raw<std::int16_t>() / 32767. * most; }
    double share() { return u8() / 255.; }
    V3 place() { const double x = raw<std::int32_t>() * .001, y = raw<std::int32_t>() * .001, z = raw<std::int32_t>() * .001; return {x, y, z}; }
    V3 vector(double most) { const double x = part(most), y = part(most), z = part(most); return {x, y, z}; }
    Quat turn() { Quat q; q.w = part(1); q.x = part(1); q.y = part(1); q.z = part(1); const double n = q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z; if (n < .5 || n > 1.5) { ok = false; return Quat(); } q.tidy(); return q; }
    double angle() { return u16() / 65535. * 2 * kPi; }
    std::string text(std::size_t most = 4000) { const std::size_t n = u16(); if (!ok || n > most || left() < n) { ok = false; return {}; } std::string s(reinterpret_cast<const char*>(p), n); p += n; return s; }
};

/// a name that a player typed: one short line, nothing strange in it
inline std::string tidy_name(const std::string& s) { std::string o; for (const char c : s) { const auto u = static_cast<unsigned char>(c); if (u >= 32 && u != 127) o += c; } while (!o.empty() && o.front() == ' ') o.erase(0, 1); if (o.size() > 24) { std::size_t n = 24; while (n > 0 && (static_cast<unsigned char>(o[n]) & 0xC0) == 0x80) --n; o.resize(n); } while (!o.empty() && o.back() == ' ') o.pop_back(); return o.empty() ? "Player" : o; }

}  // namespace gl
