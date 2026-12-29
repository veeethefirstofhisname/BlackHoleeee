// Clock, light of the day and weather. Only the host decides; it sends a handful of numbers and everybody lets the sky move softly towards them.
#pragma once
#include "gl_show.h"
#include "gl_wire.h"

namespace gl {

/// how one kind of weather looks once it has fully come
struct Mood { const char* name; double cloud, rain, fog, wind, storm; };
inline const std::vector<Mood>& moods() {
    static const std::vector<Mood> m{{"fair", .28, 0, .10, .14, 0}, {"blue", .08, 0, .06, .08, 0}, {"dawn", .22, 0, .30, .06, 0}, {"morning", .30, 0, .14, .12, 0}, {"clouds", .74, 0, .16, .28, 0}, {"wind", .62, 0, .10, .55, .10}, {"rain", .95, .55, .34, .36, .10}, {"storm", 1., 1., .42, 1., 1.}, {"clearing", .55, .06, .24, .30, 0}, {"evening", .36, 0, .12, .16, 0}, {"mist", .60, 0, .80, .04, 0}, {"inside", .60, .10, .20, .25, 0}};
    return m;
}
inline const Mood& mood(const std::string& n) { for (const Mood& m : moods()) if (n == m.name) return m; return moods()[0]; }

struct Weather {
    double hour = 10.5, speed = 15, quick = 1; int day = 0; bool still = false;                 // hour of the day; speed: game time against real time; still: the clock stands (story)
    std::string now = "fair"; double cloud = .28, rain = 0, fog = .1, wind = .14, storm = 0, wet = 0, heading = .6, turn_to = .6, next = 420, bolt = 30;
    bool by_itself = true; std::uint32_t dice = 77;                                            // by_itself: changes every some minutes (open valley)
    struct Flash { double at = -100; V3 where; double strong = 1; }; Flash flash;              // the last lightning, on the clock of the host

    double random() { dice = dice * 1664525u + 1013904223u; return (dice >> 8) / 16777216.; }
    void set(const std::string& n, bool at_once = false) { now = mood(n).name; if (at_once) { const Mood& m = mood(n); cloud = m.cloud; rain = m.rain; fog = m.fog; wind = m.wind; storm = m.storm; wet = m.rain > .2 ? 1 : 0; } }
    static double daylight(double h) { return soft(5.2, 7.0, h) * soft(20.9, 19.4, h); }
    /// everybody: sky moves on. host: decides as well
    void step(double dt, double clock, bool host) {
        // nights pass three times as fast
        if (!still) { hour += dt / 3600 * speed * lerp(3, 1, daylight(hour)); if (hour >= 24) { hour -= 24; ++day; } }
        const Mood& m = mood(now); const double a = 1 - std::exp(-dt * quick / 45), b = 1 - std::exp(-dt * quick / 25); cloud += (m.cloud - cloud) * a; fog += (m.fog - fog) * a; wind += (m.wind - wind) * b; storm += (m.storm - storm) * b; rain += (m.rain * soft(.45, .85, cloud) - rain) * b;
        wet = towards(wet, rain > .03 ? 1 : 0, dt * (rain > .03 ? .02 + .05 * rain : .0045 * (.4 + daylight(hour)))); double d = turn_to - heading; d -= 2 * kPi * std::floor((d + kPi) / (2 * kPi)); heading += d * (1 - std::exp(-dt / 90));
        if (!host) return;
        if (by_itself && (next -= dt) < 0) { next = 300 + 420 * random(); turn_to = 2 * kPi * random(); const double r = random(); const std::string was = now; now = r < .34 ? "fair" : r < .48 ? "blue" : r < .66 ? "clouds" : r < .76 ? "wind" : r < .88 ? "rain" : r < .93 ? "mist" : r < .97 ? "storm" : "clearing"; if (was == "storm" || was == "rain") now = "clearing"; }
        if (storm > .5 && (bolt -= dt) < 0) { bolt = 7 + 22 * random(); const double q = 2 * kPi * random(), r = 700 + 3800 * random(); flash = {clock, V3(std::cos(q) * r, 2600 + std::sin(q) * r, 900), .5 + .5 * random()}; }
    }
    /// light of the last lightning: two short strokes
    double lit(double clock) const { const double t = clock - flash.at; return t < 0 || t > .7 ? 0 : flash.strong * (std::exp(-t * 22) + (t > .13 ? .8 * std::exp(-(t - .13) * 14) : 0)); }
    void fill(Air& a, double clock) const { a.clock = hour; a.day = day; a.cloud = cloud; a.rain = rain; a.fog = fog; a.wind = wind; a.wind_heading = heading; a.wet = wet; a.storm = storm; a.flash = lit(clock); }
    bool dark() const { return daylight(hour) < .35 || storm > .6; }
    /// the time in which the lamps of a train burn: until an hour after sunrise, from an hour before sunset, in thick weather
    bool dusk() const { return hour < 7.7 || hour > 18.9 || storm > .35 || fog > .45; }

    void write(Pack& p) const { p.f32(hour); p.u16(static_cast<std::uint32_t>(day)); p.f32(speed); p.u8(still); p.f32(quick); std::uint32_t k = 0; for (std::size_t i = 0; i < moods().size(); ++i) if (now == moods()[i].name) k = static_cast<std::uint32_t>(i); p.u8(k); for (const double x : {cloud, rain, fog, wind, storm, wet}) p.share(x); p.angle(heading); p.angle(turn_to); p.f64(flash.at); p.place(flash.where); p.share(flash.strong); }
    /// a guest takes over what the host says; the clock is only pushed if it is clearly wrong
    void read(Unpack& u, bool all) {
        const double h = u.f32(); const int d = static_cast<int>(u.u16()); const double s = u.f32(); const bool st = u.u8() != 0; const double qk = u.f32(); const std::size_t k = u.u8(); double x[6]; for (double& v : x) v = u.share(); const double a = u.angle(), b = u.angle(); Flash f; f.at = u.f64(); f.where = u.place(); f.strong = u.share(); if (!u.ok) return;
        double away = h - hour; away -= 24 * std::floor((away + 12) / 24); if (all || std::abs(away) > .05) hour = clamp(h, 0, 23.9999); else hour += away * .1; if (hour < 0) hour += 24; if (hour >= 24) hour -= 24; day = d; speed = clamp(s, 0, 2000); still = st; quick = clamp(qk, .1, 100); now = moods()[std::min(k, moods().size() - 1)].name;
        double* own[6] = {&cloud, &rain, &fog, &wind, &storm, &wet}; for (int i = 0; i < 6; ++i) if (all) *own[i] = x[i]; else *own[i] += (x[i] - *own[i]) * .1; if (all) heading = a; turn_to = b; flash = f;
    }
};

}  // namespace gl
