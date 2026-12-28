// The wake behind boats: are these the waves of deep water, do they calm down, how long does a step take. "test_wake FILE KMH SECONDS TURN" writes the water as numbers for a picture
#include <ctime>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <thread>
#include "../gl_wake.h"
#include "../gl_game.h"
#include "check.h"
using namespace gl;
#define RIGHT(...) CHECK((__VA_ARGS__), "-")

namespace {
struct Trip {
    Wake wake; V3 at{1000, 3000, 0}; double yaw = .4, steps = 0, took = 0; explicit Trip(int n) : wake(n) {}
    void run(double speed, double turn, double seconds, double dt, bool there = true) {
        for (double t = 0; t < seconds; t += dt) {
            yaw += turn * dt; Swell w; w.ahead = {std::sin(yaw), std::cos(yaw), 0}; at.x += w.ahead.x * speed * dt; at.y += w.ahead.y * speed * dt; w.at = at; w.speed = speed; w.wash = 1; w.depth = .19 * soft(0, 1.5, t); w.length = 4.6; w.width = 1.5;
            const std::clock_t a = std::clock(); wake.step(at, there ? std::vector<Swell>{w} : std::vector<Swell>{}, dt); took += double(std::clock() - a) / CLOCKS_PER_SEC; ++steps;      // time of the processor, whatever else runs
        }
    }
    const Wake::Cell& cell(double along, double across) const {      // metres ahead of the boat and to its right
        const double x = at.x + std::sin(yaw) * along + std::cos(yaw) * across, y = at.y + std::cos(yaw) * along - std::sin(yaw) * across; const int n = wake.cells();
        return wake.picture()[std::size_t((int(std::floor(y / Wake::kCell)) & (n - 1)) * n + (int(std::floor(x / Wake::kCell)) & (n - 1)))];
    }
};
}

int main(int argc, char** argv) {
    if (argc > 3) {
        Trip t(512); t.run(std::atof(argv[2]) / 3.6, argc > 4 ? std::atof(argv[4]) : 0, std::atof(argv[3]), 1 / 60.);
        std::ofstream f(argv[1], std::ios::binary); const double head[8] = {double(t.wake.cells()), Wake::kCell, t.wake.middle_x(), t.wake.middle_y(), t.at.x, t.at.y, t.yaw, t.wake.half()};
        f.write(reinterpret_cast<const char*>(head), sizeof head); f.write(reinterpret_cast<const char*>(t.wake.picture().data()), std::streamsize(t.wake.picture().size() * sizeof(Wake::Cell))); std::printf("%.2f ms a step\n", t.took / t.steps * 1000); return 0;
    }
    Trip a(256); a.run(4, 0, 12, 1 / 60.); double most = 0, even = 0, all = 0;
    for (double u = -24; u < 4; u += .25) for (double v = .25; v < 20; v += .25) { const double r = a.cell(u, v).height, l = a.cell(u, -v).height; most = std::max({most, std::abs(r), std::abs(l)}); even += (r - l) * (r - l); all += r * r + l * l; }
    std::printf("boat with 4 m/s: highest wave %.3f m, left against right %.2f, %.2f ms a step (256 cells)\n", most, std::sqrt(even / all), a.took / a.steps * 1000);
    RIGHT(most > .03 && most < .45); RIGHT(even < .10 * all);
    // the lines behind a ship on deep water: outside of 19.5 degrees (and half a boat) there is nearly nothing
    double in = 0, beyond = 0; int cells = 0, far = 0; const double lean = std::tan(19.47 * kPi / 180);
    for (double u = -22; u < -8; u += .25) for (double v = -24; v < 24; v += .25) { const double e = a.cell(u, v).height, w = std::abs(v); if (w < lean * (2.3 - u) + .8) { in += e * e; ++cells; } else if (w > lean * (2.3 - u) + 3.2) { beyond += e * e; ++far; } }
    std::printf("mean height inside the lines %.4f, outside %.4f m\n", std::sqrt(in / cells), std::sqrt(beyond / std::max(far, 1))); RIGHT(beyond / std::max(far, 1) < .05 * in / cells);
    // the wide waves across run as fast as the boat: 2 pi v v / g long
    double best = 0, length = 0; for (double l = 6; l < 16; l += .25) { double c = 0, s = 0; for (double u = -26; u < -5; u += .25) for (double v = -1; v < 1.1; v += .25) { const double q = a.cell(u, v).height; c += q * std::cos(2 * kPi * u / l); s += q * std::sin(2 * kPi * u / l); } if (c * c + s * s > best) { best = c * c + s * s; length = l; } }
    std::printf("waves across: %.2f m long, theory %.2f m\n", length, 2 * kPi * 16 / kGravity); RIGHT(std::abs(length - 2 * kPi * 16 / kGravity) < 1.6);
    RIGHT(a.cell(-4, 0).foam > .3); RIGHT(a.cell(8, 0).foam < .01); RIGHT(a.cell(-20, 0).foam > .05 && a.cell(-20, 0).foam < a.cell(-4, 0).foam);
    Trip b(256); b.run(4, 0, 12, 1 / 24.); double other = 0; for (double u = -24; u < 4; u += .25) for (double v = -20; v < 20; v += .25) other = std::max(other, std::abs(double(b.cell(u, v).height)));
    std::printf("with 24 pictures a second: highest wave %.3f m\n", other); RIGHT(std::abs(other - most) < .35 * most);
    a.run(4, .5, 6, 1 / 60.); double wild = 0; for (const Wake::Cell& c : a.wake.picture()) { wild = std::max(wild, std::abs(double(c.height))); RIGHT(std::isfinite(c.east) && std::isfinite(c.north) && std::isfinite(c.foam) && c.foam >= 0 && c.foam <= 1.01); } RIGHT(wild < .6);
    // the numbers for the graphics card say the same
    const auto whole = [](std::uint16_t v) { const int e = (v >> 10) & 31, m = v & 1023; const double x = e ? std::ldexp(1024 + m, e - 25) : std::ldexp(m, -24); return v & 0x8000 ? -x : x; }; double off = 0;
    for (std::size_t i = 0; i < a.wake.picture().size(); ++i) { const Wake::Cell& c = a.wake.picture()[i]; const std::uint16_t* q = &a.wake.halves()[4 * i]; off = std::max({off, std::abs(whole(q[0]) - c.east), std::abs(whole(q[1]) - c.north), std::abs(whole(q[2]) - c.height), std::abs(whole(q[3]) - c.foam)}); }
    std::printf("numbers of 16 bits: %.5f away at most\n", off); RIGHT(off < .0006);
    { Trip j(256), l(256); l.wake.spread = [](int n, const std::function<void(int)>& f) { std::vector<std::thread> q; for (int i = 0; i < n; ++i) q.emplace_back(f, i); for (std::thread& x : q) x.join(); };       // with more threads it is the same water
      j.run(5, .1, 2, 1 / 30.); l.run(5, .1, 2, 1 / 30.); RIGHT(j.wake.halves() == l.wake.halves()); }
    { Trip j(256); j.run(5, 0, 4, 1 / 60.); j.at.x += 64; const V3 was = j.at; j.wake.step(was, {}, 1 / 60.); RIGHT(j.wake.still()); }           // after a jump of the eye the old wake is gone
    a.run(0, 0, 90, 1 / 20., false); std::printf("90 s after the boat: %s\n", a.wake.still() ? "still" : "not still"); RIGHT(a.wake.still());
    const double before = a.steps, was = a.took; a.run(0, 0, 2, 1 / 60., false); std::printf("asleep: %.4f ms a step\n", (a.took - was) / (a.steps - before) * 1000); RIGHT((a.took - was) / (a.steps - before) < 5e-5);
    // found in what is drawn
    Swells look; Show s; s.view.at = {0, 0, 1.5}; Drawn d; d.key = 5; d.model = "boat_b"; d.at = level_pose({0, 0, .1}, .3); std::vector<Swell> w;
    for (int i = 0; i < 90; ++i) { d.at.at.x += 5. / 60; s.things = {d}; w = look.look(s, 1 / 60.); } RIGHT(w.size() == 1 && std::abs(w[0].speed - 5) < .1 && w[0].wash == 1); if (!w.empty()) RIGHT(w[0].ahead.x > 0);
    for (int i = 0; i < 90; ++i) w = look.look(s, 1 / 60.); RIGHT(w.empty());
    d.at.at.x += 500; s.things = {d}; s.view.at.x += 500; w = look.look(s, 1 / 60.); RIGHT(w.empty());
    return done("wake");
}
