// the insides of the cars: steering wheels where the hands of the drivers are, needles on their scales, the same list whatever the panel says
// test_cabin poses MODEL KMH RPM TURNS LAMPS [GAS BRAKE]: prints every model with its place (3 x 4: right, ahead, up, place), for the pictures of tool/st_cars_look.py
#include <cstdlib>
#include <cstring>

#include "gl_cabin.h"
#include "gl_stage.h"
#include "check.h"
using namespace gl;

int main(int n, char** a) {
    if (n > 6 && !std::strcmp(a[1], "poses")) {
        cabin::Panel p; p.speed_kmh = std::atof(a[3]); p.rpm = std::atof(a[4]); p.steer = std::atof(a[5]); p.lamps = p.dark = std::atoi(a[6]) != 0; if (n > 8) { p.gas = std::atof(a[7]); p.brake = std::atof(a[8]); }
        for (const Gear& g : cabin::show(a[2], p)) { const Pose& q = g.at; const V3 r = -q.left; std::printf("%s", g.model); for (const auto& m : {std::array<double, 4>{r.x, q.forward.x, q.up.x, q.at.x}, {r.y, q.forward.y, q.up.y, q.at.y}, {r.z, q.forward.z, q.up.z, q.at.z}}) std::printf(" %.6f %.6f %.6f %.6f", m[0], m[1], m[2], m[3]); std::printf("\n"); }
        return 0;
    }
    int cars = 0;
    for (const RideSheet& s : ride_sheets()) {
        const Rim* w = rim(s); const cabin::Cabin* c = cabin::of(s.model); CHECK((w != nullptr) == (c != nullptr), "%s", s.model.c_str()); if (!w || !c) continue; ++cars;
        // the wheel stands where the hands hold it, and turns about that axis
        const Pose& q = c->wheel.at; CHECK(length(q.at - w->at) < 1e-9, "%s: middle of the wheel", s.model.c_str()); CHECK(length(q.forward + w->axis) < 2e-3, "%s: axis %.4f", s.model.c_str(), length(q.forward + w->axis));
        const auto find = [&](const cabin::Panel& p, const char* m, int k) -> Pose { for (const Gear& g : cabin::show(s.model, p)) if (!std::strcmp(g.model, m) && !k--) return g.at; CHECK(false, "%s has no %s", s.model.c_str(), m); return Pose(); };
        cabin::Panel p; const Pose a0 = find(p, c->wheel.model, 0); p.steer = .1; const Pose a1 = find(p, c->wheel.model, 0); CHECK(length(a0.forward - a1.forward) < 1e-9, "axis moves"); CHECK(a1.up.x > .5, "%s: a turn to the right has to carry the upper edge to the right (%.2f)", s.model.c_str(), a1.up.x);
        // needles: to the left at zero, upright in the middle of the scale, to the right at the end, and they look at the driver
        for (const cabin::Dial* d : {&c->speed, &c->rpm, &c->fuel, &c->heat}) { if (!*d->needle) continue; const double end = std::abs(2 * d->zero / d->per); const Pose lo = d->shows(0).at, mid = d->shows(end / 2).at, hi = d->shows(end).at, more = d->shows(1e9).at; CHECK(lo.up.x < -.5 && hi.up.x > .5 && std::abs(mid.up.x) < 1e-6 && mid.up.z > .8, "%s: needle %.2f %.2f %.2f", s.model.c_str(), lo.up.x, mid.up.x, hi.up.x); CHECK(more.up.x > .5, "runs past its stop"); CHECK(mid.forward.y > .8 && mid.forward.z < 0, "looks away"); }
        // the same number of parts at every moment, no part twice at the same place, brake and gas move
        const std::vector<Gear> still = cabin::show(s.model, cabin::Panel()); cabin::Panel f; f.speed_kmh = 90; f.rpm = 3000; f.steer = -.4; f.gas = f.brake = 1; f.lamps = f.dark = true; const std::vector<Gear> run = cabin::show(s.model, f); CHECK(still.size() == run.size(), "%zu %zu", still.size(), run.size());
        for (std::size_t i = 0; i < still.size(); ++i) { CHECK(!std::strncmp(still[i].model, "story/car_", 10), "%s", still[i].model); for (std::size_t j = 0; j < i; ++j) CHECK(std::strcmp(still[i].model, still[j].model) || length(still[i].at.at - still[j].at.at) > (std::strstr(still[i].model, "_digit_") ? .003 : .01), "%s twice", still[i].model); }
        // the clocks show the time from left to right, upright and turned to whoever reads them, and the bus names a stop
        for (const auto& hm : std::initializer_list<std::pair<double, const char*>>{{6.95, "06:57"}, {23.9999, "23:59"}, {0, "00:00"}, {24.5, "00:30"}, {11.85, "11:51"}}) {
            cabin::Panel t; t.hour = hm.first; t.next = 3; std::string read; double before = -1e9; bool named = false; for (const Gear& g : cabin::show(s.model, t)) { if (!std::strcmp(g.model, "story/car_bus_next_3")) named = true; if (std::strncmp(g.model, "story/car_digit_", 16)) continue; const int figure = std::atoi(g.model + 18); read += figure == 10 ? ':' : static_cast<char>('0' + figure); if (read.size() % 5 != 1) CHECK(g.at.at.x > before, "%s: digits from left to right", s.model.c_str()); before = g.at.at.x; CHECK(g.at.forward.y > .9 && g.at.up.z > .9 && g.at.left.x < -.99, "%s: a digit looks away", s.model.c_str()); }
            CHECK(read.size() == 5 * c->clocks.size() && (read.empty() || read.substr(0, 5) == hm.second) && (read.size() < 10 || read.substr(5) == hm.second), "%s shows %s instead of %s", s.model.c_str(), read.c_str(), hm.second); CHECK(named == (s.model == "bus_body"), "%s: name of the stop", s.model.c_str());
        }
        for (const Gear* g : {&c->brake, &c->gas}) { const Pose u = find(cabin::Panel(), g->model, 0), d = find(f, g->model, 0); const V3 pad = V3(0, -.04, s.model == "bus_body" ? .20 : -.25), way = from_ride(d, pad) - from_ride(u, pad); CHECK(way.y > .02 && way.y < .08, "%s: pedal goes %.3f m ahead", g->model, way.y); }
        // everybody sits inside, with the eye where the rules have it
        const auto seats = cabin::places(s.model); CHECK(seats.size() >= s.seats.size(), "%s: %zu places for %zu seats", s.model.c_str(), seats.size(), s.seats.size());
        const V3 eye = seats[0].at + V3(0, seats[0].ahead, seats[0].eye), want = s.model == "bus_body" ? V3(-.55, 3.05, 1.83) : s.model == "jeep_body" ? V3(-.38, -.19, 1.52) : V3(-.42, -.05, 1.06); CHECK(length(eye - want) < 1e-9, "%s: eye %.3f %.3f %.3f", s.model.c_str(), eye.x, eye.y, eye.z);
    }
    CHECK(cars >= 4, "%d cars", cars); CHECK(cabin::show("loco", cabin::Panel()).empty(), "engine"); CHECK(cabin::show("coupe_blue", {}).size() == cabin::show("coupe_red", {}).size() + 1, "Klara's things");
    return done("cabin");
}
