// Water at a place: how high it stands and how it pulls. Big lake with its waves, mountain lake, stream. Data made by tool/waters.py
#pragma once
#include "gl_boat.h"
#include "gl_walk.h"

namespace gl {

struct WaterMap {
    struct Square { float z0 = 0; std::array<std::uint16_t, 256> z{}; std::array<std::int8_t, 256> x{}, y{}; };
    struct Voice { V3 at; double loud = 0; bool fall = false; };
    double tarn = 333; std::vector<Voice> voices;

    bool read(const std::vector<std::uint8_t>& d) {
        const std::uint8_t* p = d.data(); const std::uint8_t* const e = p + d.size(); const auto left = [&] { return static_cast<std::size_t>(e - p); }; if (d.size() < 16 || std::memcmp(p, "GLA1", 4) != 0) return false; std::uint32_t n; std::memcpy(&tarn, p + 4, 8); std::memcpy(&n, p + 12, 4); p += 16;
        if (left() < std::size_t{n} * 4 + 4) return false; for (std::uint32_t i = 0; i < n; ++i, p += 4) { std::int16_t q[2]; std::memcpy(q, p, 4); high[{q[0], q[1]}] = 1; }
        std::memcpy(&n, p, 4); p += 4; if (left() < std::size_t{n} * 1032 + 4) return false; squares.resize(n);
        for (std::uint32_t i = 0; i < n; ++i, p += 1032) { std::int16_t q[2]; std::memcpy(q, p, 4); Square& s = squares[i]; std::memcpy(&s.z0, p + 4, 4); std::memcpy(s.z.data(), p + 8, 512); std::memcpy(s.x.data(), p + 520, 256); std::memcpy(s.y.data(), p + 776, 256); where[{q[0], q[1]}] = i; }
        std::memcpy(&n, p, 4); p += 4; if (left() < std::size_t{n} * 20) return false; for (std::uint32_t i = 0; i < n; ++i, p += 20) { float q[5]; std::memcpy(q, p, 20); voices.push_back({V3(q[0], q[1], q[2]), q[3], q[4] > .5f}); } return true;
    }
    /// water of the stream or the mountain lake (no waves); surface far below everything if there is none
    WaterLook still(const V3& p) const {
        WaterLook o; const int x = static_cast<int>(std::floor(p.x)), y = static_cast<int>(std::floor(p.y)), a = x >> 4, b = y >> 4; if (high.count({a, b})) o.surface = tarn;
        const auto i = where.find({a, b}); if (i != where.end()) { const Square& s = squares[i->second]; const auto k = static_cast<std::size_t>((y & 15) * 16 + (x & 15)); if (s.z[k]) { o.surface = static_cast<double>(s.z0) + (s.z[k] - 1) * .01; o.flow = V3(s.x[k] * .05, s.y[k] * .05, 0); } }
        return o;
    }
    WaterLook at(const V3& p, const Lake& l, double t) const { WaterLook o = still(p); if (p.z < l.level + 2 && p.y > 1800) { const double h = l.height(p.x, p.y, t); if (h > o.surface) { o.surface = h; const V3 f = l.flow(p.x, p.y, t); o.flow = V3(f.x, f.y, 0) * .5; } } return o; }
private:
    std::map<std::pair<int, int>, std::uint32_t> where; std::map<std::pair<int, int>, char> high; std::vector<Square> squares;
};

}  // namespace gl
