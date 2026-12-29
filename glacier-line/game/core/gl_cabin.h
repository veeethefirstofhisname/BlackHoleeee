// The insides of the cars: which models belong into a car and where they are, with wheel, needles and pedals in the position that the panel tells.
// Every part is a model of its own and hangs on its car: all places are places in the model of the car (x right, y ahead, z up, metres), angles are those of Things::placed (degrees).
// What turns has its zero point on its axis: wheels and needles turn by roll (their own +y looks away from the driver), pedals and levers tilt by pitch.
// The numbers are those of tool/st_cars_coupe.py, st_cars_jeep.py and st_cars_bus.py, which build the models.
#pragma once
#include <string>
#include <vector>

#include "gl_parts.h"

namespace gl {
namespace cabin {

/// what a dashboard shows. steer: turns of the steering wheel, + to the right; gas and brake 0 to 1; lamps: the driving lamps burn, so scales and switches glow; dark: it is dark outside (the lamps in the saloon of the bus burn)
struct Panel { double speed_kmh = 0, rpm = 0, steer = 0, gas = 0, brake = 0; bool lamps = false, dark = false; /// fuel, heat: 0 to 1; wiper: 0 rests, 1 is up
    double fuel = .62, heat = .5, wiper = 0; };

/// the scale of one instrument: where the needle is at zero, how many degrees it turns for one unit, and where it stops
struct Dial { const char* needle; V3 at; double pitch, zero, per, most; double angle(double v) const { return zero + per * clamp(v, 0, most); } Gear shows(double v) const { return {needle, parts::put(at.x, at.y, at.z, 0, pitch, angle(v))}; } };
/// somebody's place: the floor under the hips, the seat above it, the eye above it and ahead of it as the rules have it
struct Place { V3 at; double seat, eye, ahead; };

struct Cabin {
    std::vector<Gear> fixed;                                // stands still. The first is the cabin itself
    const char *dials, *lit; Pose dials_at;                 // everything printed: by day, and the same with its light on
    Gear wheel; double wheel_pitch;                         // straight ahead
    Dial speed, rpm, fuel, heat;                            // an instrument that a car does not have has the needle ""
    Gear clutch, brake, gas; double tread;                  // degrees that a pedal turns when it is pressed down
    std::vector<Gear> loose;                                // what somebody has left behind
    std::vector<Gear> wipers = {};                          // only if the car has none outside; they rest, and p.wiper turns them up
    const char *saloon = "", *saloon_lit = "";              // lamps at the ceiling
};

namespace make {
using parts::put;
inline Cabin coupe(bool klara) {
    constexpr double kN = -13.0634, y = .61164, z = .90026; Cabin c{{}, "story/car_coupe_dials", "story/car_coupe_dials_lit", put(0, 0, 0), {"story/car_coupe_wheel", put(-.42, .38, .72, 0, -24.0168)}, -24.0168,
        {"story/car_coupe_needle", {-.508, y, z}, kN, -125, 250. / 240, 246}, {"story/car_coupe_needle", {-.332, y, z}, kN, -125, 250. / 7000, 7100}, {"story/car_coupe_needle_small", {-.508, y - .00678, z - .02922}, kN, -60, 120, 1.02}, {"story/car_coupe_needle_small", {-.332, y - .00678, z - .02922}, kN, -60, 120, 1.02},
        {"story/car_coupe_clutch", put(-.545, .750, .590)}, {"story/car_coupe_brake", put(-.400, .750, .590)}, {"story/car_coupe_gas", put(-.285, .756, .582)}, 11, {}};
    c.fixed = {{"story/car_coupe", put(0, 0, 0)}, {"story/car_coupe_seat", put(-.42, -.14, .215)}, {"story/car_coupe_seat", put(.42, -.14, .215)}, {"story/car_coupe_lever", put(0, .285, .470)}, {"story/car_mirror", put(0, .360, 1.235, 22.3, 9)}, {"story/car_mirror_glass", put(0, .360, 1.235, 22.3, 9)}};
    c.wipers = {{"story/car_coupe_wiper_left", put(-.50, 1.018, .972, 0, 64.4624)}, {"story/car_coupe_wiper_right", put(.06, 1.045, .998, 0, 64.4624)}};
    if (klara) c.loose = {{"story/car_klara", put(0, 0, 0)}};
    return c;
}
inline Cabin jeep() {
    constexpr double kN = -7, y = .4290; Cabin c{{}, "story/car_jeep_dials", "story/car_jeep_dials_lit", put(0, 0, 0), {"story/car_jeep_wheel", put(-.38, .275, 1.10, 0, -38.0240)}, -38.0240,
        {"story/car_jeep_needle", {-.38, y - .0040, 1.1305}, kN, -130, 260. / 120, 124}, {"", {}, 0, 0, 0, 0}, {"story/car_jeep_needle_small", {-.19, y - .00032, 1.1605}, kN, -60, 120, 1.02}, {"story/car_jeep_needle_small", {-.115, y - .00032, 1.1605}, kN, -60, 120, 1.02},
        {"story/car_jeep_clutch", put(-.520, .492, .985)}, {"story/car_jeep_brake", put(-.390, .492, .985)}, {"story/car_jeep_gas", put(-.265, .492, .985)}, 9, {{"story/car_jeep_things", put(0, 0, 0)}}};
    c.fixed = {{"story/car_jeep", put(0, 0, 0)}, {"story/car_jeep_seat", put(-.38, -.30, .585)}, {"story/car_jeep_seat", put(.38, -.30, .585)}, {"story/car_jeep_lever", put(-.02, .26, .700)}, {"story/car_jeep_transfer", put(.075, .16, .700)}, {"story/car_jeep_transfer", put(.120, .16, .700, 0, -14)}, {"story/car_jeep_needle_small", put(-.04, y - .00032, 1.1605, 0, kN, 6)}, {"story/car_mirror", put(0, .285, 1.715, 19, -5)}, {"story/car_mirror_glass", put(0, .285, 1.715, 19, -5)}};
    return c;
}
/// the places of the passengers of the bus (floor under the hips), in the order of gl_rides.h: six rows of two on the left, then the four single ones on the right
inline const std::vector<V3>& bus_seats() { static const std::vector<V3> s{{-.86, .62, .50}, {-.42, .62, .50}, {-.86, -.15, .50}, {-.42, -.15, .50}, {-.86, -.92, .50}, {-.42, -.92, .50}, {-.86, -1.69, .50}, {-.42, -1.69, .50}, {-.86, -2.47, .72}, {-.42, -2.47, .72}, {-.86, -3.74, .50}, {-.42, -3.74, .50}, {.83, .76, .50}, {.83, -1.55, .50}, {.83, -2.40, .72}, {.83, -3.74, .50}}; return s; }
inline Cabin bus() {
    constexpr double kN = -25.8486, y = 3.9850, z = 1.3550; Cabin c{{}, "story/car_bus_dials", "story/car_bus_dials_lit", put(0, 0, 0), {"story/car_bus_wheel", put(-.55, 3.62, 1.45, 0, -57.0347)}, -57.0347,
        {"story/car_bus_needle", {-.6325, y, z}, kN, -125, 2.5, 102}, {"story/car_bus_needle", {-.4675, y, z}, kN, -125, 250. / 3000, 3050}, {"story/car_bus_needle_small", {-.55, y + .01264, z + .02610}, kN, -60, 120, 1.02}, {"story/car_bus_needle_small", {-.55, y - .01264, z - .02610}, kN, -60, 120, 1.02},
        {"", {}}, {"story/car_bus_brake", put(-.485, 3.665, .660)}, {"story/car_bus_gas", put(-.330, 3.665, .660)}, -12, {}};
    c.fixed = {{"story/car_bus", put(0, 0, 0)}, {"story/car_bus_driver", put(-.55, 3.10, .64)}}; for (const V3& p : bus_seats()) c.fixed.push_back({"story/car_bus_seat", put(p.x, p.y, p.z)}); c.saloon = "story/car_bus_lamps"; c.saloon_lit = "story/car_bus_lamps_lit"; return c;
}
}  // namespace make

/// the inside of a car by the name of its model ("coupe_blue" is Klara's); nothing for a model that has none
inline const Cabin* of(const std::string& model) {
    static const Cabin klara = make::coupe(true), other = make::coupe(false), jeep = make::jeep(), bus = make::bus();
    return model == "coupe_blue" ? &klara : model.compare(0, 6, "coupe_") == 0 && model != "coupe_wheel" ? &other : model == "jeep_body" ? &jeep : model == "bus_body" ? &bus : nullptr;
}
/// everything in a car with its place in the car: first what stands still, always in the same order and number for one car
inline void show(std::vector<Gear>& o, const std::string& model, const Panel& p) {
    const Cabin* c = of(model); if (!c) return; for (const Gear& g : c->fixed) o.push_back(g); for (const Gear& g : c->loose) o.push_back(g);
    o.push_back({p.lamps ? c->lit : c->dials, c->dials_at}); if (*c->saloon) o.push_back({p.dark ? c->saloon_lit : c->saloon, parts::put(0, 0, 0)});
    const V3& w = c->wheel.at.at; o.push_back({c->wheel.model, parts::put(w.x, w.y, w.z, 0, c->wheel_pitch, 360 * p.steer)});
    for (const auto& d : std::initializer_list<std::pair<const Dial*, double>>{{&c->speed, std::abs(p.speed_kmh)}, {&c->rpm, p.rpm}, {&c->fuel, p.fuel}, {&c->heat, p.heat}}) if (*d.first->needle) o.push_back(d.first->shows(d.second));
    for (const Gear& g : c->wipers) o.push_back({g.model, parts::put(g.at.at.x, g.at.at.y, g.at.at.z, 0, 64.4624, -95 * clamp(p.wiper, 0, 1))});
    const auto pedal = [&](const Gear& g, double k) { if (*g.model) o.push_back({g.model, parts::put(g.at.at.x, g.at.at.y, g.at.at.z, 0, c->tread * clamp(k, 0, 1))}); }; pedal(c->clutch, 0); pedal(c->brake, p.brake); pedal(c->gas, p.gas);
}
inline std::vector<Gear> show(const std::string& model, const Panel& p) { std::vector<Gear> o; show(o, model, p); return o; }

/// where people sit, measured with the bodies of the game (tool/st_cars_sit.py). number: as in the ride sheets; the extra places of the rear benches follow after them
inline std::vector<Place> places(const std::string& model) {
    if (model.compare(0, 6, "coupe_") == 0) return {{{-.42, -.14, .215}, .08, .845, .09}, {{.40, -.14, .215}, .08, .845, .09}, {{-.34, -.92, .235}, .15, .90, .03}, {{.305, -.92, .235}, .15, .90, .03}};
    if (model == "jeep_body") return {{{-.38, -.30, .585}, .18, .935, .11}, {{.38, -.30, .585}, .18, .935, .11}, {{-.405, -1.24, .585}, .30, 1.10, .03}, {{.405, -1.24, .585}, .30, 1.10, .03}, {{0, -1.24, .585}, .30, 1.10, .03}};
    if (model == "bus_body") { std::vector<Place> o{{{-.55, 3.10, .64}, .40, 1.19, -.05}}; for (const V3& p : make::bus_seats()) o.push_back({p, .46, 1.24, .03}); return o; }
    return {};
}

}  // namespace cabin
}  // namespace gl
