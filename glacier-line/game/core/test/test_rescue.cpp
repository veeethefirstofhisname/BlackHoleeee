// a car that hangs over an edge, lies on its side or stands in the lake, and a boat on the bank: nobody has to give up a game because of that
#include "actor.h"
#include "check.h"

int main() {
    std::vector<std::string> e; const auto v = read_valley(load_file, e); if (!v) return 1;
    const int car = ride_number("blue_car"), boat = ride_number("motor_boat");
    const auto begin = [&] { auto s = std::make_unique<Session>(v, Settings{"Jonas", true, "", ""}); return s; };
    const auto sit = [&](Actor& a, int r) { Stand k; k.ride = r; k.seat = 0; a.p().go(k); a.wait(1.6); CHECK(a.me().ride == r && a.me().seat == 0, "at the wheel of %d", r); };
    const auto lane = [&](Play& p, const V3& at) { const Pose q = v->road(at, p.mach(car).b.turn.turn({1, 0, 0})); return std::make_pair(-dot(at - q.at, q.left), dot(at - q.at, q.up)); };
    { // over the edge where the wall beside the lake begins, with every heading
        int offered = 0, free_again = 0, tries = 0;
        for (const double yaw : {272., 262., 282., 250., 300., 92., 80., 105.}) {
            auto s = begin(); Actor a(*s); a.quiet = true; a.wait(.5); sit(a, car); Play& p = s->play; ++tries;
            Pose q = level_pose({592.1, 2019.35, 2.9}, yaw / 57.29578); p.mach(car).d.put(q); p.mach(car).b = p.mach(car).d.body; a.wait(1.5);
            double most = 0; for (int k = 0; k < 600 && s->play.use_.what != Do::Free; ++k) { a.h.ahead = k % 240 < 120 ? 1 : -1; a.tick(); most = std::max(most, length(p.mach(car).b.speed)); }
            a.h.ahead = 0; a.wait(.12); const bool said = p.use_.what == Do::Free; offered += said; if (said) { CHECK(a.show.words.hint.find("Back onto the road") != std::string::npos, "the hint is '%s'", a.show.words.hint.c_str()); a.h.use = true; a.tick(); a.h.use = false; a.wait(1.2); const auto w = lane(p, p.mach(car).b.at); CHECK(std::abs(w.first - 1.42) < .4 && w.second > .1 && w.second < 1, "yaw %.0f: %.2f m right of the middle, %.2f m above", yaw, w.first, w.second); CHECK(p.mach(car).held == 0 && p.use_.what == Do::Off, "the offer goes away again"); }
            const V3 b = p.mach(car).b.at; for (int k = 0; k < 240; ++k) { a.h.ahead = 1; a.tick(); } bool on = length(p.mach(car).b.at - b) > 8;
            for (int k = 0; k < 300 && !on; ++k) { a.tick(); on = p.use_.what == Do::Free; } free_again += on;                    // or it has met the next edge, straight ahead, and gets help again
        }
        CHECK(free_again == tries, "%d of %d drive on", free_again, tries); CHECK(offered >= 1, "%d of %d were stuck and got help", offered, tries); std::printf("  the edge beside the lake wall: %d of %d cars were stuck there and got the offer, %d drove on\n", offered, tries, free_again);
    }
    { // on the side, and in the lake: goes by itself
        auto s = begin(); Actor a(*s); a.quiet = true; a.wait(.5); sit(a, car); Play& p = s->play;
        Pose q = level_pose({301.6, 2230, 4.2}, 2.2); { const Pose w = v->road(q.at, q.forward); q = level_pose(w.at + V3(0, 0, 1.4), 2.2); } const V3 up = q.up; q.up = q.left; q.left = -up; p.mach(car).d.put(q); a.wait(6); const auto w = lane(p, p.mach(car).b.at); CHECK(p.mach(car).b.turn.turn({0, 0, 1}).z > .97 && std::abs(w.first - 1.42) < .5, "tipped over: stands again %.2f m right of the middle", w.first);
        p.mach(car).d.put(level_pose({-100, 2830, .4}, 0)); a.wait(9); const V3 at = p.mach(car).b.at; const Pose r = v->road(at, {1, 0, 0}); CHECK(at.z > p.lake.level + .5 && std::abs(dot(at - r.at, r.left)) < 2, "out of the lake: at %.1f %.1f %.1f", at.x, at.y, at.z); CHECK(a.me().ride == car, "the driver still sits in it");
    }
    { // two cars at the same place of the road
        auto s = begin(); Actor a(*s); a.quiet = true; a.wait(.5); sit(a, car); Play& p = s->play; const int other = ride_number("silver_car"); const Pose q = v->road({1000, 1920, 4}, {1, 0, 0}); Pose o = q; o.at = q.at - q.left * 1.42 + q.up * .3; p.mach(other).d.put(o); p.mach(other).b = p.mach(other).d.body; Pose m = q; m.at = q.at - q.left * 4.4 + q.up * .4; p.mach(car).d.put(m); p.mach(car).b = p.mach(car).d.body; a.wait(1);
        p.roadside(car); a.wait(1); const double d = length(p.mach(car).b.at - p.mach(other).b.at); CHECK(d > 4.6 && d < 30, "%.1f m between the two", d);
    }
    { // a boat on the bank: some slide back by themselves, the others get help
        int offered = 0, tries = 0, afloat = 0;
        for (const V3& at : {V3(106, 4243.5, 2.6), V3(112, 4249, 3.2), V3(-60, 2793, 3.0), V3(20, 2830, 2.6), V3(-240, 2771, 3.2), V3(300, 2190, 4)}) for (const double yaw : {.2, 2.6}) {
            auto s = begin(); Actor a(*s); a.quiet = true; a.wait(.5); sit(a, boat); Play& p = s->play; const Touch g = v->world.down(at + V3(0, 0, 3), 12); if (!g.ok) continue; ++tries; Pose q = level_pose({at.x, at.y, std::max(g.at.z, p.lake.level) + .5}, yaw); p.mach(boat).moored = false; p.mach(boat).d.put(q); p.mach(boat).b = p.mach(boat).d.body; a.wait(1.5);
            for (int k = 0; k < 900 && p.use_.what != Do::Free; ++k) { a.h.ahead = k % 240 < 120 ? 1 : -1; a.tick(); if (a.me().ride != boat) break; } a.h.ahead = 0;
            if (p.use_.what == Do::Free) { ++offered; a.h.use = true; a.tick(); a.h.use = false; a.wait(1); }
            const V3 b = p.mach(boat).b.at; const Touch t = v->world.down(b, 30); const bool good = t.ok && b.z - t.at.z > .5 && std::abs(b.z - p.lake.level) < .9; afloat += good; CHECK(good, "from %.0f %.0f: at %.1f %.1f %.1f, %.1f m of water", at.x, at.y, b.x, b.y, b.z, t.ok ? b.z - t.at.z : -1.);
            for (int k = 0; k < 300; ++k) { a.h.ahead = 1; a.tick(); } CHECK(length(p.mach(boat).b.at - b) > 5, "from %.0f %.0f: goes on %.1f m", at.x, at.y, length(p.mach(boat).b.at - b));
        }
        std::printf("  boats on the bank: %d of %d stuck there and got the offer, %d swim in the end\n", offered, tries, afloat);
    }
    return done("rescue");
}
