// The things of the story that move, come and go, the lamps that somebody switches on and the sounds that start with them: data/things.txt, put together by tool/things.py from what the builders of the models wrote (tool/st_lib.py: thing, lamp, loop).
// What has happened stands in the list `on` of gl_play.h: "open rock_gate", "light boathouse", "used fuse_box", "water rise". Only this list comes from the host, every computer moves the things by itself.
//
//   thing rock_gate
//     model story/rock_gate
//     on world                       or the name of a vehicle: then all places are places in it
//     at x y z yaw pitch roll        degrees; yaw 0 looks to +y and grows towards +x, pitch lifts the front, roll lowers the right side
//     slide dx dy dz seconds         in its own axes: x right, y ahead, z up
//     turn ax ay az degrees seconds  round this axis through its zero point, right hand rule; more than 360 is fine
//     pull dx dy dz seconds          the same, but there and back again: the cord of a motor
//     when talk c4_phone              while a conversation goes on (also for gone and shown)
//     when open rock_gate            moves when this has happened, and back when it has not
//     gone used mail_bag             is not there any more then;     shown ...: is only there then
//     sound gate                     when it starts to move
//     box x0 y0 z0 x1 y1 z1          solid, moves along (several)
//     clock hour 4                   the hand of a clock (hour, minute): shows the time of the game, this one 4 minutes fast. Its face looks to where the +y of the model looks
//     wet x0 y0 x1 y1                the thing is a surface of water: inside these areas of the valley one gets wet below it (several)
//   lamp boathouse_lamp_1            on, at x y z, to dx dy dz, light r g b lumen reach inner outer size dark, when, gone. inner, outer: half angles of the cone, radians, 0 0 shines all around; dark 1: burns only in the dark
//   loop generator                   on, at x y z, play SOUND volume reach pitch, when, gone
#pragma once
#include <sstream>

#include "gl_places.h"

namespace gl {

struct Thing {
    struct Box { V3 at, half; }; struct Area { double x0 = 0, y0 = 0, x1 = 0, y1 = 0; };
    std::string name, model, on, sound, when, gone, shown; Pose at; V3 slide, axis; double slide_time = 0, angle = 0, turn_time = 0; int hand = 0; double fast = 0; bool back = false; std::vector<Box> boxes; std::vector<Area> wet;      // on empty: at is a place in the valley, otherwise in the vehicle
    double seconds() const { return std::max(slide_time, turn_time); }
    bool moves() const { return seconds() > 0; }
    /// its place on the way from closed (0) to open (1), without the vehicle it stands in. Water rises quickly at first and slower later, everything else starts and stops softly
    Pose pose(double way) const {
        const double w = back ? (way < .35 ? soft(0, .35, way) : 1 - soft(.35, 1, way)) : wet.empty() ? soft(0, 1, way) : 1 - std::pow(1 - clamp(way, 0, 1), 2.5); Pose p = at; if (std::abs(angle) > 0) { const Quat q = Quat::about(axis, angle * w); const auto out = [&](const V3& a) { const V3 l = q.turn(a); return at.forward * l.y - at.left * l.x + at.up * l.z; }; p.forward = out({0, 1, 0}); p.left = out({-1, 0, 0}); p.up = out({0, 0, 1}); }
        p.at = from_ride(at, slide * w); return p;
    }
    /// the hand of a clock at this hour of the day; the long one jumps from minute to minute
    Pose at_hour(double hour) const { const double minutes = std::floor(hour * 60 + fast + 1e-6), a = hand == 1 ? minutes / 720 * 2 * kPi : std::fmod(minutes, 60) / 60 * 2 * kPi, c = std::cos(a), s = std::sin(a); Pose p; p.at = at.at; p.forward = at.forward; const V3 up(0, 0, 1), left = unit(cross(up, at.forward)); p.up = up * c + left * s; p.left = left * c - up * s; return p; }
};
struct StoryLamp { std::string name, on, when, gone; V3 at, to{0, 0, -1}; double r = 1, g = 1, b = 1, lumen = 800, reach = 12, inner = 0, outer = 0, size = .05; bool dark = false; };
struct StoryLoop { std::string name, on, when, gone, sound; V3 at; double volume = 1, reach = 20, pitch = 1; };

struct Things {
    std::vector<Thing> things; std::vector<StoryLamp> lamps; std::vector<StoryLoop> loops; std::vector<std::string> errors;

    static Pose placed(const V3& at, double yaw, double pitch, double roll) {
        const double a = yaw * kPi / 180, p = pitch * kPi / 180, r = roll * kPi / 180; Pose o; o.at = at; const V3 q(std::cos(a), -std::sin(a), 0); o.forward = V3(std::sin(a) * std::cos(p), std::cos(a) * std::cos(p), std::sin(p)); const V3 u = cross(q, o.forward); o.left = u * std::sin(r) - q * std::cos(r); o.up = u * std::cos(r) + q * std::sin(r); return o;
    }
    /// false: something was wrong (see errors); everything that could be read is there all the same
    bool read(const std::string& text) {
        things.clear(); lamps.clear(); loops.clear(); errors.clear(); std::istringstream f(text); std::string raw; int n = 0, kind = -1;
        while (std::getline(f, raw)) {
            ++n; const std::string l = trim(raw); if (l.empty() || l[0] == '#') continue; const auto w = words(l); const std::string& k = w[0]; const auto wrong = [&](const std::string& why) { errors.push_back("things line " + std::to_string(n) + ": " + why); };
            if (k == "thing" || k == "lamp" || k == "loop") { kind = k == "thing" ? 0 : k == "lamp" ? 1 : 2; const std::string name = w.size() > 1 ? w[1] : ""; if (name.empty()) wrong(k + " without a name"); if (kind == 0) { things.emplace_back(); things.back().name = name; } else if (kind == 1) { lamps.emplace_back(); lamps.back().name = name; } else { loops.emplace_back(); loops.back().name = name; } continue; }
            if (kind < 0) { wrong("belongs to nothing"); continue; } std::string rest = trim(l.substr(k.size())); if (rest == "other_light on") rest = "other_light"; std::vector<double> v; bool number = true; for (std::size_t i = k == "play" ? 2 : 1; i < w.size(); ++i) { char* e = nullptr; const double x = std::strtod(w[i].c_str(), &e); number = number && *e == 0 && std::isfinite(x); v.push_back(x); } const auto have = [&](std::size_t m) { if (number && v.size() >= m) return true; wrong(k + " needs " + std::to_string(m) + " numbers"); return false; };
            std::string* on = kind == 0 ? &things.back().on : kind == 1 ? &lamps.back().on : &loops.back().on; std::string* when = kind == 0 ? &things.back().when : kind == 1 ? &lamps.back().when : &loops.back().when; std::string* gone = kind == 0 ? &things.back().gone : kind == 1 ? &lamps.back().gone : &loops.back().gone;
            if (k == "on") { *on = rest == "world" ? "" : rest; continue; } if (k == "when") { *when = rest; continue; } if (k == "gone") { *gone = rest; continue; }
            if (kind == 0) {
                Thing& t = things.back(); if (k == "model") t.model = rest; else if (k == "shown") t.shown = rest; else if (k == "sound") t.sound = rest; else if (k == "at") { if (have(6)) t.at = placed({v[0], v[1], v[2]}, v[3], v[4], v[5]); } else if (k == "slide" || k == "pull") { if (have(4)) { t.back = k == "pull"; t.slide = {v[0], v[1], v[2]}; t.slide_time = std::max(v[3], .05); } }
                else if (k == "turn") { if (have(5)) { t.axis = {v[0], v[1], v[2]}; t.angle = v[3] * kPi / 180; t.turn_time = std::max(v[4], .05); if (length(t.axis) < 1e-6) wrong("turn without an axis"); } } else if (k == "box") { if (have(6)) t.boxes.push_back({V3(v[0] + v[3], v[1] + v[4], v[2] + v[5]) * .5, V3(std::abs(v[3] - v[0]), std::abs(v[4] - v[1]), std::abs(v[5] - v[2])) * .5}); }
                else if (k == "clock") { t.hand = w.size() > 1 && w[1] == "minute" ? 2 : 1; t.fast = w.size() > 2 ? std::atof(w[2].c_str()) : 0; } else if (k == "wet") { if (have(4)) t.wet.push_back({std::min(v[0], v[2]), std::min(v[1], v[3]), std::max(v[0], v[2]), std::max(v[1], v[3])}); } else wrong("what is " + k);
            } else if (kind == 1) {
                StoryLamp& t = lamps.back(); if (k == "at") { if (have(3)) t.at = {v[0], v[1], v[2]}; } else if (k == "to") { if (have(3)) t.to = unit({v[0], v[1], v[2]}); } else if (k == "light") { if (have(9)) { t.r = v[0]; t.g = v[1]; t.b = v[2]; t.lumen = v[3]; t.reach = v[4]; t.inner = v[5]; t.outer = v[6]; t.size = v[7]; t.dark = v[8] > .5; } } else wrong("what is " + k);
            } else { StoryLoop& t = loops.back(); if (k == "at") { if (have(3)) t.at = {v[0], v[1], v[2]}; } else if (k == "play") { if (w.size() > 1 && have(3)) { t.sound = w[1]; t.volume = v[0]; t.reach = v[1]; t.pitch = v[2]; } } else wrong("what is " + k); }
        }
        for (const Thing& t : things) if (t.model.empty()) errors.push_back("things: " + t.name + " has no model"); return errors.empty();
    }
    /// every "used X" that something waits for: these words have to stay in the list when the story goes on
    std::set<std::string> waits_for() const { std::set<std::string> o; const auto add = [&](const std::string& w) { if (w.compare(0, 5, "used ") == 0) o.insert(w.substr(5)); else if (w.compare(0, 5, "gift ") == 0) o.insert(w); }; for (const Thing& t : things) { add(t.when); add(t.gone); add(t.shown); } for (const StoryLamp& t : lamps) { add(t.when); add(t.gone); } for (const StoryLoop& t : loops) { add(t.when); add(t.gone); } return o; }
};

}  // namespace gl
