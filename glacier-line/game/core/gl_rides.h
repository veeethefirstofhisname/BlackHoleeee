// Everything that carries people: sizes, seats, doors, and the balls and boxes that meet walls.
// Places in a vehicle are places in its model: x right, y ahead, z up, metres.
#pragma once
#include "gl_boat.h"
#include "gl_car.h"
#include "gl_crash.h"
#include "gl_places.h"

namespace gl {

enum class RideKind : std::uint8_t { Engine, Coach, Car, Boat };
/// at: the floor under the hips (for places to stand: under the feet); yaw: 0 looks ahead, grows to the right; eye: height of the eyes above at, ahead: how far they are in front of it, as the bodies of gl_body.h really sit; door: where one stands before getting in; high: the cushion above at
struct Seat { V3 at; double yaw = 0, eye = 1.25; bool drives = false, stands = false; V3 door; double ahead = 0, high = .46; double feet_from = -9, feet_to = 9, feet_side = 0; };       // feet: where the ankles have room, metres ahead of at (behind the front seats); feet_side: how far to the right of where they would stand (beside the wheel arches)
/// a door of a coach: side +1 on the right, -1 on the left; y: where along the vehicle
struct Door { double side = 1, y = 0; };
struct RideSheet {
    std::string name, model, title, wheel; RideKind kind = RideKind::Car; std::vector<Seat> seats; V3 half{1, 2, .7}, mid{0, 0, .75}; std::vector<Ball> balls; CarSetup car; BoatSetup boat;        // half, mid: box around it
    std::vector<V3> front, rear; bool closed = true, turned = false;                                             // lamps; closed: a roof and windows keep wind and rain out; turned: the bow of the model looks to -y (the boats). In the rules y always grows ahead, only the picture turns (gl_stage.h)
    std::vector<Door> doors; double floor = 1.02, end = 9.45;                                                    // what one can walk about in: doors, height of the floor, where it ends
    V3 centre() const { return kind == RideKind::Boat ? boat.centre : V3(car.model_front - car.front, 0, car.height); }                                      // centre of mass seen from the origin of the model: ahead, left, up
    double mass() const { return kind == RideKind::Boat ? boat.mass : car.mass; }
};
/// a point of the model as a point of the body
inline V3 model_to_body(const RideSheet& s, const V3& q) { const V3 c = s.centre(); return {q.y - c.x, -q.x - c.y, q.z - c.z}; }
inline Pose model_pose(const RideSheet& s, const Body& b) { Pose p; p.forward = b.turn.turn({1, 0, 0}); p.left = b.turn.turn({0, 1, 0}); p.up = b.turn.turn({0, 0, 1}); p.at = b.at - b.turn.turn(s.centre()); return p; }
inline Body body_at(const RideSheet& s, const Pose& p) { Body b; b.turn = Quat::axes(p.forward, p.left, p.up); b.at = p.at + b.turn.turn(s.centre()); return b; }
/// a pose on level ground: yaw 0 looks to +y, grows towards +x
inline Pose level_pose(const V3& at, double yaw) { Pose p; p.at = at; p.forward = yaw_forward(yaw); p.left = V3(-p.forward.y, p.forward.x, 0); p.up = V3(0, 0, 1); return p; }

namespace sheets {
inline void ring(RideSheet& s, double x, double front, double back, int n, double z, double r) { for (int i = 0; i < n; ++i) { const double y = lerp(back, front, static_cast<double>(i) / (n - 1)); for (const double k : {-1., 1.}) s.balls.push_back({V3(k * x, y, z), r}); } s.balls.push_back({V3(0, front + .04, z), r}); s.balls.push_back({V3(0, back - .04, z), r}); }
inline RideSheet coupe(const std::string& name, const std::string& model, const std::string& title, CarSetup c) {
    RideSheet s; s.name = name; s.model = model; s.title = title; s.wheel = "coupe_wheel"; c.model = model; s.car = c; s.seats = {{{-.42, -.14, .215}, 0, .845, true, false, {-1.42, -.15, 0}, .09, .08}, {{.40, -.14, .215}, 0, .845, false, false, {1.42, -.15, 0}, .09, .08}, {{-.34, -.92, .235}, 0, .90, false, false, {-1.42, -.15, 0}, .03, .15, .33, .36}, {{.305, -.92, .235}, 0, .90, false, false, {1.42, -.15, 0}, .03, .15, .33, .36}}; s.half = {.96, 2.21, .63}; s.mid = {0, .03, .81}; ring(s, .66, 1.90, -1.84, 5, .54, .28);
    for (const double x : {-.42, .42}) { s.balls.push_back({V3(x, .28, 1.22), .18}); s.balls.push_back({V3(x, -.75, 1.22), .18}); } s.front = {{-.60, 1.98, .67}, {.60, 1.98, .67}}; s.rear = {{-.62, -1.95, .89}, {.62, -1.95, .89}}; return s;
}
inline RideSheet jeep(const std::string& name, const std::string& title) {
    RideSheet s; s.name = name; s.model = "jeep_body"; s.title = title; s.wheel = "jeep_wheel"; s.car = farm_jeep(); s.seats = {{{-.38, -.30, .585}, 0, .935, true, false, {-1.5, -.2, 0}, .11, .18}, {{.38, -.30, .585}, 0, .935, false, false, {1.5, -.2, 0}, .11, .18}, {{-.405, -1.24, .585}, 0, 1.10, false, false, {-1.5, -.2, 0}, .03, .30, -9, 9, .09}, {{.405, -1.24, .585}, 0, 1.10, false, false, {1.5, -.2, 0}, .03, .30, -9, 9, -.09}, {{0, -1.24, .585}, 0, 1.10, false, false, {1.5, -.2, 0}, .03, .30}}; s.half = {1.04, 2.28, .95}; s.mid = {0, -.03, 1.2}; ring(s, .72, 1.95, -1.98, 5, .74, .30);
    for (const double x : {-.6, .6}) { s.balls.push_back({V3(x, .45, 1.93), .18}); s.balls.push_back({V3(x, -1.8, 1.93), .18}); } s.front = {{-.60, 2.12, .86}, {.60, 2.12, .86}}; s.rear = {{-.72, -2.12, .86}, {.72, -2.12, .86}}; return s;
}
inline RideSheet bus() {
    RideSheet s; s.name = "post_bus"; s.model = "bus_body"; s.title = "the post bus"; s.wheel = "bus_wheel"; s.car = post_bus(); const V3 door(1.85, 3.15, 0); s.seats.push_back({{-.55, 3.10, .64}, 0, 1.19, true, false, {-1.8, 3.0, 0}, -.05, .40});
    const auto place = [&](double x, double y, double z) { s.seats.push_back({{x, y, z}, 0, 1.24, false, false, door, .03, .46}); }; for (const auto& q : std::initializer_list<std::pair<double, double>>{{.62, .50}, {-.15, .50}, {-.92, .50}, {-1.69, .50}, {-2.47, .72}, {-3.74, .50}}) for (const double x : {-.86, -.42}) place(x, q.first, q.second); for (const auto& q : std::initializer_list<std::pair<double, double>>{{.76, .50}, {-1.55, .50}, {-2.40, .72}, {-3.74, .50}}) place(.83, q.first, q.second);
    s.half = {1.32, 4.40, 1.55}; s.mid = {0, .01, 1.73}; ring(s, .92, 3.98, -3.96, 7, .86, .40); for (const double x : {-.98, .98}) for (const double y : {3.9, 1.3, -1.3, -3.9}) s.balls.push_back({V3(x, y, 2.90), .30}); s.front = {{-.85, 4.33, .72}, {.85, 4.33, .72}}; s.rear = {{-1.03, -4.42, 1.12}, {1.03, -4.42, 1.12}}; return s;
}
inline RideSheet boat(const std::string& name, const std::string& model, const std::string& title, double longer) {
    RideSheet s; s.name = name; s.model = model; s.title = title; s.kind = RideKind::Boat; s.closed = false; s.turned = true; s.boat = dinghy(); s.boat.model = model; if (longer > 1) { BoatSetup& b = s.boat; b.length = 4.82; b.beam = 1.62; b.side = .81; b.mass = 330; b.centre = {-.70, 0, .37}; b.inertia = {80, 460, 500}; b.thrust = 1150; b.top = 9.0; b.people = 3; }
    const double L = s.boat.length / 2, B = s.boat.beam / 2; const bool rows = model == "boat_a"; s.seats = {{{rows ? 0. : -.32, -L + .78, .16}, 0, 1.10, true, false, {}, rows ? .30 : .10, .30}, {{-.34, .10, .16}, 0, 1.10, false, false, {}, .02, .30}, {{0, 1.0, .20}, 0, 1.10, false, false, {}, .02, .30}, {{.34, .10, .16}, 0, 1.10, false, false, {}, .02, .30}}; s.half = {B, L, .42}; s.mid = {0, 0, .40};
    s.balls = {{V3(0, L - .32, .52), .28}}; for (const double k : {-1., 1.}) for (const auto& q : std::initializer_list<std::pair<double, double>>{{.62, .40}, {.22, .66}, {-.30, .68}, {-.80, .60}}) s.balls.push_back({V3(k * q.second * (B - .05), q.first * L, .46), .28}); return s;
}
inline RideSheet engine() {
    RideSheet s; s.name = "loco"; s.model = "loco"; s.title = "the engine"; s.kind = RideKind::Engine; s.half = {1.46, 6.62, 1.95}; s.mid = {0, 0, 1.98};
    s.seats = {{{-.42, 4.77, 1.398}, 0, 1.30, true, false, {-2.0, 5.3, 0}, .06, .50}, {{.58, 4.78, 1.36}, 0, 1.64, false, true, {2.0, 5.3, 0}}, {{.14, 4.38, 1.36}, 0, 1.64, false, true, {2.0, 5.3, 0}}, {{-.58, -4.78, 1.36}, kPi, 1.64, false, true, {-2.0, -5.3, 0}}, {{-.14, -4.38, 1.36}, kPi, 1.64, false, true, {2.0, -5.3, 0}}};
    s.front = {{0, 6.06, 3.55}, {.86, 6.25, 1.66}, {-.86, 6.25, 1.66}}; s.rear = {{0, -6.06, 3.55}, {.86, -6.25, 1.66}, {-.86, -6.25, 1.66}}; return s;
}
/// a coach: 64 seats, doors on the right near the front and on the left near the rear
inline RideSheet coach(int number) {
    RideSheet s; s.name = "coach_" + std::to_string(number); s.model = "coach"; s.title = "the train"; s.kind = RideKind::Coach; s.half = {1.37, 9.47, 1.75}; s.mid = {0, 0, 1.83}; s.doors = {{1, 7.43}, {-1, -7.43}};
    for (int i = 0; i < 8; ++i) { const double y0 = 5.60 - 1.60 * i; for (const double x : {-1.005, -.52, .52, 1.005}) for (const double k : {-1., 1.}) s.seats.push_back({{x, y0 + k * .545, 1.02}, k < 0 ? 0 : kPi, 1.25, false, false, {}, .02, .46}); } return s;
}
/// the mail carriage of 1974: nobody sits in it. Its wide sliding door on the right side stands open
inline RideSheet mail() { RideSheet s; s.name = "mail_1974"; s.model = "story/mail_1974"; s.title = "the mail carriage"; s.kind = RideKind::Coach; s.half = {1.30, 6.83, 1.70}; s.mid = {0, 0, 1.80}; s.doors = {{1, .70}}; s.floor = 1.05; s.end = 6.30; return s; }
}  // namespace sheets
constexpr double kCoachEnd = 9.45, kCoachFloor = 1.02, kCoachDoor = 7.43;       // where one coach ends and the next begins; floor; the doors: right side at +7.43, left side at -7.43

/// all vehicles of the valley, in the same order on every computer
inline const std::vector<RideSheet>& ride_sheets() {
    static const std::vector<RideSheet> all = [] {
        std::vector<RideSheet> o; o.push_back(sheets::engine()); for (int i = 1; i <= 4; ++i) o.push_back(sheets::coach(i));
        o.push_back(sheets::coupe("blue_car", "coupe_blue", "the blue car", blue_coupe())); o.push_back(sheets::coupe("silver_car", "coupe_silver", "the silver car", silver_coupe())); o.push_back(sheets::coupe("red_car", "coupe_red", "the red car", blue_coupe())); o.push_back(sheets::coupe("white_car", "coupe_white", "the white car", blue_coupe()));
        o.push_back(sheets::jeep("green_car", "the green car")); o.push_back(sheets::jeep("farm_car", "Sepp's car")); o.push_back(sheets::bus());
        o.push_back(sheets::boat("motor_boat", "boat_b", "the motor boat", 2)); o.push_back(sheets::boat("lake_boat", "boat_b", "the boat", 2)); o.push_back(sheets::boat("boat_1", "boat_a", "the rowing boat", 1)); o.push_back(sheets::boat("boat_2", "boat_a", "the rowing boat", 1)); o.push_back(sheets::mail()); return o;
    }();
    return all;
}
inline int ride_number(const std::string& n) { const auto& a = ride_sheets(); for (std::size_t i = 0; i < a.size(); ++i) if (a[i].name == n) return static_cast<int>(i); return -1; }

}  // namespace gl
