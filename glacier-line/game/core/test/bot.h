// a player played by a program: only presses keys, like a person
#pragma once
#include "gl_game.h"
#include <chrono>
#include <cstdarg>
#include <cstdio>
#include <fstream>
using namespace gl;
/// GL_WORLD: a folder whose files go before those of the project, for things that are not finished yet
#if defined(__GLIBC__)
#include <malloc.h>
/// big arrays go back to the computer as soon as they are freed: a test program that has read the valley keeps 180 MB instead of 640, so more of them can run side by side
inline const bool kGivesBack = mallopt(M_MMAP_THRESHOLD, 131072) + mallopt(M_TRIM_THRESHOLD, 262144) > 0;
#endif
inline bool load_file(const std::string& n, std::vector<std::uint8_t>& o) { const char *w = std::getenv("GL_WORLD"), *r = std::getenv("GL_GAME"); const std::string g = r ? r : "/home/user/BlackHoleeee/glacier-line/game/"; for (const std::string& d : {w ? std::string(w) + "/" : g + "data/", g + "data/", g + "story/"}) { std::ifstream f(d + n, std::ios::binary); if (f) { o.assign(std::istreambuf_iterator<char>(f), {}); return true; } } return false; }
inline bool load_text(const std::string& n, std::string& o) { std::vector<std::uint8_t> b; if (!load_file(n, b)) return false; o.assign(b.begin(), b.end()); return true; }
struct Bot {
    Session& s; Hands h; double t = 0, dt = 1 / 60.; Show show; std::function<void(double)> other; bool quiet = false; long bad = 0;
    explicit Bot(Session& q) : s(q) { h.yaw = 0; }
    Play& p() { return s.play; } const Stand& me() { return s.play.own().s; }
    V3 feet() { return p().world(me()); }
    static bool fine(const V3& a) { return std::isfinite(a.x + a.y + a.z) && length(a) < 3e4; }
    void look_at() { s.show(show); for (const auto& d : show.things) if (!fine(d.at.at) || !fine(d.at.forward) || !fine(d.at.up) || std::abs(length(d.at.forward) - 1) > 1e-3 || std::abs(length(d.at.up) - 1) > 1e-3 || std::abs(dot(d.at.forward, d.at.up)) > 1e-3) { if (bad++ < 5) std::printf("   BAD thing %s key %llu\n", d.model.c_str(), static_cast<unsigned long long>(d.key)); } for (const auto& d : show.lights) if (!fine(d.at)) ++bad; for (const auto& d : show.sounds) if (!fine(d.at) || !std::isfinite(d.volume + d.pitch)) { if (bad++ < 5) std::printf("   BAD sound %s\n", d.sound.c_str()); } if (!fine(show.view.at) || !std::isfinite(show.view.yaw + show.view.pitch + show.view.roll)) { if (bad++ < 5) std::printf("   BAD view\n"); } }
    void tick() { s.hands(h); s.step(dt); if (other) other(dt); t += dt; h.use = h.back = h.next = h.camera = h.lamps = h.change = false; h.answer = 0; if (static_cast<long>(t / dt) % 6 == 0) look_at(); }
    void wait(double sec) { for (double e = t + sec; t < e;) tick(); }
    void say(const char* f, ...) { if (quiet) return; va_list a; va_start(a, f); std::printf("%7.1f ", t); std::vprintf(f, a); std::printf("\n"); va_end(a); }
    void where(const char* w) { const V3 q = feet(); static const char* const n[] = {"stand", "walk", "run", "crouch", "swim", "fall", "sit", "drive"}; say("%-26s at (%.1f,%.1f,%.1f) ride %d seat %d %s hint '%s' / '%s'", w, q.x, q.y, q.z, me().ride, me().seat, n[static_cast<int>(me().act)], p().use_.hint.c_str(), p().back_.hint.c_str()); }
    /// turns the look towards a place of the world
    void turn_to(const V3& w) { const V3 e = p().eye(), d = w - e; double y = yaw_of(d); Pose q; if (me().ride >= 0 && p().pose(me().ride, q)) y -= Play::heading(q); h.yaw = p().base + y; h.pitch = std::atan2(d.z, std::hypot(d.x, d.y)); }
    bool walk_to(const V3& w, double near, double most, bool run = false) { const double e = t + most; double last = 1e9, stuck = 0; while (t < e) { const V3 q = feet(); const double d = std::hypot(w.x - q.x, w.y - q.y); if (d < near) { h.ahead = h.side = 0; h.run = false; h.jump = false; return true; } turn_to({w.x, w.y, p().eye().z}); h.ahead = 1; h.run = run; if (d > last - .01) stuck += dt; else stuck = 0; last = d; h.side = stuck > .5 ? (static_cast<int>(t / 1.5) % 2 ? 1 : -1) : 0; h.jump = stuck > 1 && static_cast<int>(t * 4) % 4 == 0; tick(); } h.ahead = h.side = 0; h.run = h.jump = false; return false; }
    bool use(const char* want) { tick(); tick(); if (p().use_.hint.find(want) == std::string::npos) { say("!! wanted '%s' but the key says '%s'", want, p().use_.hint.c_str()); return false; } h.use = true; tick(); wait(.3); return true; }
    bool back(const char* want) { tick(); tick(); if (p().back_.hint.find(want) == std::string::npos) { say("!! wanted '%s' on Q but it says '%s'", want, p().back_.hint.c_str()); return false; } h.back = true; tick(); wait(.3); return true; }
    /// walks in a coach to a place of the coach: first into the middle, then along the aisle. false: did not get there
    bool aisle(double y, double most, bool through = false) { const int r = me().ride; const double e = t + most; while (t < e) { if (me().ride != r) { h.ahead = 0; return true; } const V3 a = me().at; if (!through && std::abs(a.y - y) < .12) break; Pose q; p().pose(r, q); const V3 goal(0, std::abs(a.x) > .1 ? a.y + clamp(y - a.y, -.15, .15) : a.y + clamp(y - a.y, -1.5, 1.5), a.z); const V3 w = from_ride(q, goal); turn_to({w.x, w.y, p().eye().z}); h.ahead = clamp(length(goal - a) * 2.5, .25, 1); tick(); } h.ahead = 0; return !through && std::abs(me().at.y - y) < .3; }
    /// through the whole train to the front or the back until this vehicle is reached
    bool to_coach(int want) { for (int k = 0; k < 8 && me().ride != want; ++k) { const int i = p().rail.index(me().ride), j = p().rail.index(want); if (i < 0 || j < 0) return false; const bool forward = j < i, up = (p().rail.back[static_cast<std::size_t>(i)] != 0) != forward; if (!aisle(up ? 8.6 : -8.6, 40) || !use("Into the next coach")) { where("stuck in the aisle"); return false; } } return me().ride == want; }
    /// what stands near: vehicles, moving things, people
    void around(double reach) { if (quiet) return; Pose q; const V3 c = p().pose(me().ride, q) ? q.at : feet(); for (const MovingBox& b : p().boxes) if (b.id != me().ride && std::hypot(b.at.at.x - c.x, b.at.at.y - c.y) < reach + b.half.y) say("   near: %s at %.1f %.1f, %.1f m away, %.1f km/h", b.id >= 0 ? ride_sheets()[static_cast<std::size_t>(b.id)].name.c_str() : "a thing", b.at.at.x, b.at.at.y, std::hypot(b.at.at.x - c.x, b.at.at.y - c.y), length(b.speed) * 3.6); for (int i = 0; i < kPlayers; ++i) if (i != p().me && p().people[static_cast<std::size_t>(i)].here) say("   person %d", i); }
    /// follows a line with the car or boat the player sits in: slower before a bend (it looks 60 m ahead), a few metres back when something holds it. backs: how often that happened. freed: how often it needed the key that puts it back onto the road
    int backs = 0, freed = 0;
    bool drive(const std::function<V3(double)>& way, double from, double to, double kmh, double most, double ahead = 9) {
        const int r = me().ride; const double e = t + most, sgn = to > from ? 1 : -1; double x = from, held = 0; Pose q;
        const auto bend = [&](double k) { const V3 a = way(k - 4), b = way(k), c = way(k + 4); const double g = std::abs(turn_between(std::atan2(b.y - a.y, b.x - a.x), std::atan2(c.y - b.y, c.x - b.x))); return std::sqrt(2.6 * 4 / std::max(g, .002)); };
        while (t < e) {
            p().pose(r, q); double best = 1e9;
            for (double k = x - 3 * sgn, i = 0; i < 40; ++i, k += sgn * .5) { const V3 a = way(k); const double d = std::hypot(a.x - q.at.x, a.y - q.at.y); if (d < best) { best = d; x = k; } }
            if ((to - x) * sgn < 3) { h.ahead = h.steer = h.gas = h.brake = 0; return true; }
            const double v = p().speed(r), far = ahead * .7 + v * .5; const V3 d = way(x + sgn * far) - q.at; const double ang = std::atan2(-dot(d, q.left), dot(d, q.forward)); { const CarSetup& cs = p().mach(r).d.car ? p().mach(r).d.car->c : CarSetup{}; const double av = std::abs(v), most_ = cs.steer * lerp(1.0, .16, soft(6, 42, av)), l = std::hypot(d.x, d.y), curve = 2 * std::sin(ang) / std::max(l, 2.); h.steer = clamp(std::atan(cs.wheelbase * curve * (1 + av * av * .0022)) / most_, -1, 1); }      // the circle through the point ahead
            double want = std::min(kmh / 3.6, std::sqrt(5 * std::max(std::abs(to - x) - 3, 0.))) * (1 - .55 * clamp(std::abs(ang) * 1.6, 0, 1));
            for (double g = 0; g < 60; g += 3) want = std::min(want, std::sqrt(std::pow(bend(x + sgn * g), 2) + 2 * 2.2 * g));
            h.gas = clamp((want - v) * .5, 0, 1); h.brake = clamp((v - want) * .35, 0, 1); tick();
            held = std::abs(v) < .4 && want > 1 ? held + dt : 0;
            if (held > 2.5 && p().use_.what == Do::Free) { ++freed; where("stuck"); h.gas = h.steer = 0; h.use = true; tick(); wait(1.2); held = 0; }
            if (held > 2.5) { ++backs; where("held, goes back"); around(7); const double s0 = h.steer; h.gas = 0; for (double g = 0; g < 2.6; g += dt) { h.brake = .8; h.steer = -s0; tick(); } h.brake = h.steer = 0; wait(.4); held = 0; }
        }
        h.steer = h.gas = h.brake = 0; return false;
    }
};
