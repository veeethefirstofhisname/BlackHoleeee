// how the bodies of the game sit in the cars: joints of three people at every place of core/gl_cabin.h, for st_cars_sit.py. g++ -std=c++17 -O2 -I../core -o OUT st_cars_sit.cpp; OUT DATA_DIR
#include <cstdio>
#include <fstream>
#include <iterator>

#include "gl_body.h"
#include "gl_cabin.h"
#include "gl_stage.h"
using namespace gl;
int main(int, char** v) {
    const std::string d = v[1]; std::ifstream f(d + "/moves.bin", std::ios::binary); std::vector<std::uint8_t> b((std::istreambuf_iterator<char>(f)), {}); body::Moves m; m.read(b);
    std::ifstream g(d + "/people.json"); std::string t((std::istreambuf_iterator<char>(g)), {}); Json j; std::string e; Json::parse(t, j, e);
    for (const char* car : {"coupe_blue", "jeep_body", "bus_body"}) {
        const Rim* w = nullptr; for (const RideSheet& s : ride_sheets()) if (s.model == car) w = rim(s);
        const auto places = cabin::places(car);
        for (const char* who : {"jonas", "mira", "tomas"}) for (std::size_t i = 0; i < places.size(); ++i) {
            const cabin::Place& q = places[i]; body::Person p(body::Rig::from(j[who]), 3); body::Ask a; a.at = q.at; a.act = i ? Act::Sit : Act::Drive; a.doing = i ? "" : std::string(car) == "bus_body" ? "drive_bus" : "drive_car"; a.seat = q.seat; a.free = false; for (const RideSheet& s : ride_sheets()) if (s.model == car && i < s.seats.size()) { a.feet_from = s.seats[i].feet_from; a.feet_to = s.seats[i].feet_to; a.feet_side = s.seats[i].feet_side; }
            if (!i) for (int s = 0; s < 2; ++s) { const double an = (s ? 1 : -1) * 1.2; V3 up = cross(V3(1, 0, 0), w->axis); if (up.z < 0) up = up * -1.; body::Hold& o = a.hold[s]; o.on = true; o.at = w->at + (V3(1, 0, 0) * std::sin(an) + up * std::cos(an)) * w->radius; o.along = V3(1, 0, 0) * std::cos(an) - up * std::sin(an); }
            for (int k = 0; k < 200; ++k) p.step(m, a, 1 / 60.);
            std::printf("%s %s %zu", car, who, i); const auto o = [&](const char* n, int bone) { const V3 x = p.pose.at[static_cast<std::size_t>(bone)] + q.at; std::printf(" %s %.4f %.4f %.4f", n, x.x, x.y, x.z); };
            o("pelvis", body::b_pelvis); o("chest", body::b_spine_04); o("neck", body::b_neck_01); o("head", body::b_head);
            for (int s = 0; s < 2; ++s) { const int k = s * body::kSide; const std::string l = s ? "r" : "l"; o((l + "eye").c_str(), body::b_eye + k); o((l + "shoulder").c_str(), body::b_upperarm + k); o((l + "elbow").c_str(), body::b_lowerarm + k); o((l + "hand").c_str(), body::b_hand + k); o((l + "hip").c_str(), body::b_thigh + k); o((l + "knee").c_str(), body::b_calf + k); o((l + "ankle").c_str(), body::b_foot + k); o((l + "ball").c_str(), body::b_ball + k); }
            std::printf("\n");
        }
    }
    return 0;
}
