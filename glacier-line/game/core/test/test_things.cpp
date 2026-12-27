// The things of the story: places, doors that turn, gates that slide, hands of clocks, water that rises, and the real file
#include "../gl_things.h"
#include "../gl_rides.h"
#include "check.h"
using namespace gl;

static bool same(const V3& a, const V3& b, double e = 1e-6) { return length(a - b) < e; }
int main() {
    { // the axes as the builders of the models use them (tool/st_lib.py, at): yaw 90 looks to +x, pitch lifts the front, roll lowers the right side
        Pose p = Things::placed({1, 2, 3}, 0, 0, 0); CHECK(same(p.forward, {0, 1, 0}) && same(p.left, {-1, 0, 0}) && same(p.up, {0, 0, 1}), "straight ahead"); p = Things::placed({}, 90, 0, 0); CHECK(same(p.forward, {1, 0, 0}) && same(p.left, {0, 1, 0}), "to the right"); p = Things::placed({}, 0, 30, 0); CHECK(p.forward.z > .49 && p.up.y < -.49, "front up"); p = Things::placed({}, 0, 0, 30); CHECK(p.left.z > .49 && p.up.x > .49, "right side down");
        for (int i = 0; i < 200; ++i) { p = Things::placed({}, i * 37., i * 13. - 700, i * 7. - 300); CHECK(std::abs(dot(p.forward, p.left)) < 1e-9 && same(cross(p.forward, p.left), p.up, 1e-9), "right angles"); }
    }
    Things t; const bool ok = t.read(R"(
thing door
  model story/door
  on world
  at 10 20 1 90 0 0
  turn 0 0 1 90 2
  when open door
  sound gate
  box 0 0 0 1 .1 2

thing gate
  model story/gate
  on world
  at 0 0 0 0 0 0
  slide 3 0 0 4
  when open gate
  gone used gate

thing long_hand
  model story/hand
  on world
  at 0 0 5 180 0 0
  clock minute

thing short_hand
  model story/hand
  on world
  at 0 0 5 180 0 0
  clock hour

thing pool
  model story/pool
  on world
  at 0 0 2 0 0 0
  slide 0 0 2 100
  when water rise
  wet -5 -5 5 5
  wet 8 8 6 6

lamp hall
  on world
  at 1 2 3
  to 0 0 -2
  light 1 .9 .8 800 12 .5 .9 .1 1
  when light hall

loop engine
  on motor_boat
  at 0 0 1
  play boat_motor .5 30 1.2
  when light hall
)"); for (const auto& e : t.errors) CHECK(false, "%s", e.c_str()); CHECK(ok && t.things.size() == 5 && t.lamps.size() == 1 && t.loops.size() == 1, "%zu %zu %zu", t.things.size(), t.lamps.size(), t.loops.size()); if (t.things.size() != 5) return done("things");
    const Thing &door = t.things[0], &gate = t.things[1], &lng = t.things[2], &shrt = t.things[3], &pool = t.things[4];
    { const Pose a = door.pose(0), b = door.pose(1), m = door.pose(.5); CHECK(same(a.forward, {1, 0, 0}) && same(b.forward, {0, 1, 0}) && same(b.at, {10, 20, 1}), "a door that looks to +x turns against the clock seen from above: %.2f %.2f", b.forward.x, b.forward.y); CHECK(std::abs(std::atan2(m.forward.y, m.forward.x) - kPi / 4) < 1e-6 && std::abs(door.seconds() - 2) < 1e-9 && door.moves(), "half open in the middle"); }
    { const Pose b = gate.pose(1); CHECK(same(b.at, {3, 0, 0}) && same(b.forward, {0, 1, 0}), "the gate slides to the right"); CHECK(gate.gone == "used gate" && t.waits_for().count("gate") == 1 && t.waits_for().size() == 1, "what has to stay in the list"); }
    { const Pose p = lng.at_hour(9.25), q = shrt.at_hour(9), r = shrt.at_hour(3), n = lng.at_hour(12), s = lng.at_hour(14 + 59.99 / 60); // the face looks to -y: whoever stands in front of it looks to +y and has +x on the right
      CHECK(same(p.up, {1, 0, 0}, 1e-3) && same(q.up, {-1, 0, 0}, 1e-3) && same(r.up, {1, 0, 0}, 1e-3) && same(n.up, {0, 0, 1}, 1e-3), "a quarter past: %.2f %.2f, nine: %.2f, three: %.2f, twelve: %.2f", p.up.x, p.up.z, q.up.x, r.up.x, n.up.z); CHECK(s.up.x < 0 && s.up.z > .99, "one minute to"); CHECK(same(p.forward, {0, -1, 0}) && same(cross(p.forward, p.left), p.up, 1e-9), "stays in its plane"); }
    { double last = -1; for (int i = 0; i <= 100; ++i) { const double z = pool.pose(i / 100.).at.z; CHECK(z > last, "water only rises"); last = z; } CHECK(std::abs(pool.pose(0).at.z - 2) < 1e-9 && std::abs(last - 4) < 1e-9 && pool.pose(.5).at.z > 3.2, "quickly at first: %.2f", pool.pose(.5).at.z); CHECK(pool.wet.size() == 2 && pool.wet[1].x0 == 6 && pool.wet[1].y1 == 8, "corners in any order"); }
    CHECK(t.lamps[0].dark && same(t.lamps[0].to, {0, 0, -1}) && t.lamps[0].lumen == 800 && t.loops[0].on == "motor_boat" && t.loops[0].pitch == 1.2, "lamp and sound");
    { Things w; CHECK(!w.read("  model x\nthing\nthing a\n  at 1 2\n  turn 0 0 0 5 1\n  fly 3\nlamp b\n  light 1 2 x\n") && w.errors.size() >= 6, "%zu mistakes found", w.errors.size()); }
    { // the real file: known vehicles, nothing far outside, everything that waits for something waits for a word of the story
        const auto b = read_file(data_dir() + "things.txt"); Things r; r.read(std::string(b.begin(), b.end())); for (const auto& e : r.errors) CHECK(false, "%s", e.c_str());
        const auto place = [&](const std::string& n, const std::string& on, const V3& a) { if (on.empty()) CHECK(std::abs(a.x) < 4000 && a.y > -2700 && a.y < 5700 && a.z > -20 && a.z < 1000, "%s at %.1f %.1f %.1f", n.c_str(), a.x, a.y, a.z); else { const int v = ride_number(on); CHECK(v >= 0, "%s on %s", n.c_str(), on.c_str()); if (v >= 0) { const RideSheet& s = ride_sheets()[static_cast<std::size_t>(v)]; CHECK(std::abs(a.x) < s.half.x + 1 && std::abs(a.y) < s.half.y + 1.5 && a.z > -.5 && a.z < 6, "%s outside of %s: %.2f %.2f %.2f", n.c_str(), on.c_str(), a.x, a.y, a.z); } } };
        std::set<std::string> names; for (const Thing& q : r.things) { CHECK(names.insert(q.name).second, "%s twice", q.name.c_str()); place(q.name, q.on, q.at.at); CHECK(!q.moves() || !q.when.empty(), "%s moves, but nobody says when", q.name.c_str()); for (const Thing::Box& x : q.boxes) CHECK(x.half.x > .005 && x.half.y > .005 && x.half.z > .005 && length(x.half) < 12, "box of %s", q.name.c_str()); } for (const StoryLamp& q : r.lamps) { place(q.name, q.on, q.at); CHECK(q.lumen > 0 && q.lumen < 2e4 && q.reach > .5 && q.inner <= q.outer && q.outer < 1.58, "lamp %s", q.name.c_str()); } for (const StoryLoop& q : r.loops) { place(q.name, q.on, q.at); CHECK(!q.sound.empty(), "loop %s", q.name.c_str()); }
        std::printf("  %zu things, %zu lamps, %zu sounds in the real file\n", r.things.size(), r.lamps.size(), r.loops.size());
    }
    return done("things");
}
