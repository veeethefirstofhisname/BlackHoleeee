// the people whom the computer plays: everybody of the story has a place, the friends keep up on foot, in cars, boats and trains, and nobody stands in somebody else. words: story follow rides two
#include "actor.h"
#include "check.h"
#include "watch.h"
using namespace gl;

int main(int argc, char** argv) {
    std::vector<std::string> err; const auto v = read_valley(load_file, err); if (!v) return 1; const std::string only = argc > 1 ? argv[1] : ""; const auto part = [&](const char* n) { return only.empty() || only == n; };
    if (part("story")) {
        // every place exists, stands on the ground, and nobody has it twice at the same time
        std::set<std::string> names; for (const Station& s : stations()) { names.insert(s.who); const auto w = gl::words(s.where); if (w[0] == "at") { const Spot* q = v->places.find(w[1]); CHECK(q, "%s has no place %s", s.who, w[1].c_str()); if (q && q->in.empty()) { const double from = std::string(s.act).compare(0, 3, "sit") == 0 ? .3 : .5; const Touch t = v->world.down(q->at + V3(0, 0, from), 1.2); CHECK(t.ok && std::abs(t.t - from) < .3, "%s: no ground at %s", s.who, w[1].c_str()); if (from < .5) { const Touch c = v->world.down(q->at + V3(0, 0, .8), .8); CHECK(c.ok && std::abs(c.at.z - q->at.z - .46) < .06, "%s: no chair at %s", s.who, w[1].c_str()); } } } else if (w.size() > 1) CHECK(ride_number(w[1]) >= 0, "%s: no vehicle %s", s.who, w[1].c_str()); for (const std::string& c : gl::words(s.chapters)) CHECK(c == "letters" || v->story.chapter(c), "%s: no chapter %s", s.who, c.c_str()); }
        // everybody who says something is somebody whom one can see (radio, telephone and letters are voices only)
        for (const auto& t : v->story.talks) for (const auto& p : t.second.parts) for (const auto& l : p.second.lines) { const std::string& w = l.who; if (w == "you" || w == "radio" || w == "letter" || w.empty() || t.first.find("_phone") != std::string::npos || t.first.find("_radio") != std::string::npos) continue; CHECK(names.count(w), "%s speaks in %s and is nobody", w.c_str(), t.first.c_str()); const std::string c = t.first.substr(0, 2); bool there = c[0] != 'c' || !v->story.chapter(c); for (const Station& s : stations()) if (s.who == w && (" " + std::string(s.chapters) + " ").find(" " + c + " ") != std::string::npos) there = true; CHECK(there, "%s speaks in %s but has no place in that chapter", w.c_str(), t.first.c_str()); }
    }
    if (part("follow")) {
        // a walk through the village: over the quay, up the street, round the café, stopping in between
        Session s(v, {"Jonas", true, "c2", ""}); Actor a(s); a.quiet = true; Watch w; a.other = [&](double dt) { w.look(s, a.t, dt); }; a.wait(1.5); Company& c = s.stage.company; const auto friends = [&] { int n = 0; for (const Extra& e : c.people) if (e.here && e.job && std::string(e.job->where) == "with") ++n; return n; };
        CHECK(friends() == 3, "%d go along at the beginning (mira, tomas, beat)", friends()); double far = 0; a.talk(); const std::vector<V3> way{{-218.88, 2392.73, 0}, {-218.81, 2394.93, 0}, {-218.62, 2400.73, 0}, {-218.55, 2402.93, 0}, {-214.90, 2407.41, 0}, {-212.96, 2408.60, 0}, {-212.86, 2426.59, 0}, {-219.0, 2437.0, 0}};
        for (std::size_t i = 0; i < way.size(); ++i) { a.walk_to(way[i], .4, 25, i > 5); if (i % 3 == 2) a.wait(2.5); for (const Extra& e : c.people) if (e.here && e.job && std::string(e.job->where) == "with") far = std::max(far, length(Company::feet_of(s.play, e) - a.feet())); }
        a.wait(6); for (const Extra& e : c.people) if (e.here && e.job && std::string(e.job->where) == "with") { const double d = length(Company::feet_of(s.play, e) - a.feet()); CHECK(d > .8 && d < 4.5, "%s stands %.1f m away after a rest", e.who.c_str(), d); CHECK(e.v < .05, "%s does not stand still", e.who.c_str()); }
        CHECK(far < 14, "one was %.1f m behind", far); CHECK(w.report() == 0, "see above");
    }
    if (part("rides")) {
        // into the blue car and out again, then into the rowing boat; everybody has a seat of his own
        for (const char* n : {"blue_car", "green_car", "motor_boat", "coach_2"}) {
            Session s(v, {"Jonas", true, "c7", ""}); Actor a(s); a.quiet = true; Watch w; a.other = [&](double dt) { w.look(s, a.t, dt); }; a.wait(1.5); Play& p = s.play; Company& c = s.stage.company; const int r = ride_number(n); if (r >= 1 && r <= 4) { p.rail.compose({0, 1, 2, 3, 4}); p.rail.place(4520, false); a.wait(.2); }
            Stand t; t.ride = r; t.seat = r <= 4 ? 20 : 0; t.at = Play::sheet(r).seats[static_cast<std::size_t>(t.seat)].at; if (!p.mach(r).there && r > 4) p.home(r); p.go(t); p.black = 1; a.wait(3); int in = 0, all = 0; std::vector<V3> at{p.own().s.at}; for (const Extra& e : c.people) if (e.here && e.job && std::string(e.job->where) == "with") { ++all; if (e.s.ride == r) { ++in; for (const V3& q : at) CHECK(length(q - e.s.at) > .4, "%s: %s sits on somebody", n, e.who.c_str()); at.push_back(e.s.at); } }
            CHECK(p.own().s.ride == r, "%s: the player does not sit", n); const int room = static_cast<int>(berths(r, {}).size()) - (r > 4 && Play::sheet(r).kind == RideKind::Car ? 0 : 0); CHECK(in == std::min(all, room), "%s: %d of %d are in, room for %d", n, in, all, room);
            a.back("Get out"); a.back("Stand up"); a.wait(7); int near = 0; for (const Extra& e : c.people) if (e.here && e.job && std::string(e.job->where) == "with") if (length(Company::feet_of(p, e) - a.feet()) < 9 && (e.s.ride < 0 || r <= 4)) ++near; if (p.own().s.seat < 0) CHECK(near == all, "%s: %d of %d are out again", n, near, all);
        }
    }
    if (part("two")) {
        // a second player has the part of Mira: then the computer does not play her
        Session s(v, {"Jonas", true, "c2", ""}); Bot a(s); a.quiet = true; a.wait(1); Person& q = s.play.people[1]; q.here = true; q.role = "mira"; q.name = "Friend"; q.s = s.play.people[0].s; q.s.at.x += 1; a.wait(2); for (const Extra& e : s.stage.company.people) if (e.who == "mira") CHECK(!e.job, "Mira is there twice"); V3 w; CHECK(s.stage.company.head(s.play, "mira", w), "nobody speaks for Mira"); int drawn = 0; for (const Drawn& d : a.show.things) if (d.model == "people/mira") ++drawn; CHECK(drawn == 1, "%d times Mira", drawn);
    }
    return done("company");
}
