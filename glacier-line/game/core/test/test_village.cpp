// the village lives: every round once with ground, walls and road; nobody in anybody; the same clock gives the same place; cars, rain, a player who stands in the way. words: rounds table alike way car rain
#include <chrono>
#include "actor.h"
#include "check.h"
using namespace gl;
using village::Moment; using village::Round;

static double flat(const V3& a, const V3& b) { return std::hypot(a.x - b.x, a.y - b.y); }
static V3 ground_at(const Play& p, const V3& w, bool& ok) { V3 g; ok = p.ground(w, .6, g); return ok ? g : w; }
/// inside of something solid; cars that drive do not count
static bool solid(const Play& p, const V3& at) { bool hit = false; p.v->world.touching(at + V3(0, 0, .62), at + V3(0, 0, 1.5), .24, [&](const V3&, const V3&, const V3&, Ground) { hit = true; }); for (const MovingBox& b : p.boxes) { const V3 q = to_ride(b.at, at + V3(0, 0, .9)); hit = hit || (length(b.speed) < .1 && std::abs(q.x) < b.half.x + .2 && std::abs(q.y) < b.half.y + .2 && std::abs(q.z) < b.half.z + .6); } return hit; }
/// on the part of the road that cars need
static bool on_road(const Play& p, const V3& w) { for (std::size_t r = 0; r < p.routes.road.size(); ++r) { const Line& l = p.routes.road[r]; const double x = l.nearest(w); const Pose q = l.pose(x); const V3 d = w - q.at; const double y = -dot(d, q.left); if (std::abs(dot(d, q.forward)) < 1 && y < Routes::side(static_cast<int>(r), x, 1) + 1.27 && y > -Routes::side(static_cast<int>(r), x, -1) - 1.27) return true; } return false; }
struct Walks { const Station* s; const Round* r; int side; };
static std::vector<Walks> who_walks(const std::string& chapter, bool rain) { std::vector<Walks> o; for (const Station& s : stations()) { const auto w = village::job(s.where); if (w[0] != "walk" || !Company::fits(s.chapters, chapter)) continue; const Round* r = village::round(w[1], rain, 12); if (r) o.push_back({&s, r, w.size() > 2 ? std::atoi(w[2].c_str()) : 0}); } return o; }

int main(int argc, char** argv) {
    std::vector<std::string> err; const auto v = read_valley(load_file, err); if (!v) return 1; const std::string only = argc > 1 ? argv[1] : ""; const auto part = [&](const char* n) { return only.empty() || only == n; };
    Session s(v, {"Jonas", true, "", ""}); Actor a(s); a.wait(1); Play& p = s.play; const double T = village::kLake;
    if (part("rounds")) {
        double most_v = 0, most_a = 0, metres = 0; long looked = 0;
        for (const Round& r : village::rounds()) for (const int side : {-1, 0, 1}) {
            if ((r.tour->pair != 0) != (side != 0)) continue; const char* n = r.tour->name; int bad_ground = 0, bad_wall = 0, bad_step = 0, bad_road = 0, bad_jerk = 0, bad_rail = 0; V3 w0, w1, was, speed; bool any = false; double z = 0, road = 0, best = 0; const double dt = .1; std::string places;
            double sum = 0; for (std::size_t i = 0; i < r.way.size(); ++i) sum += r.halt[i]->stay + r.way[i].takes; CHECK(sum <= r.tour->lasts + .001 && sum > r.tour->lasts - 1.5, "%s: %.2f of %.2f s", n, sum, r.tour->lasts);
            for (double t = 0; t < r.tour->lasts; t += dt) {
                const Moment m = r.at(r.tour->starts + t + 1e-6, side); const bool seat = m.halt >= 0 && r.halt[static_cast<std::size_t>(m.halt)]->sits; bool ok; ++looked; const V3 g = seat ? V3(m.at.x, m.at.y, m.at.z) : ground_at(p, m.at, ok = false); if (seat) ok = true;
                // at the edge of a step the way is a slope; the feet of whoever is near stand on the ground itself (part alike)
                const auto note = [&](int& c, const char* what) { if (c++ == 0) { char b[160]; std::snprintf(b, sizeof b, " %s at %.1f s (%.2f, %.2f, %.2f)", what, t, m.at.x, m.at.y, m.at.z); places += b; } };
                bool level = ok && std::abs(g.z - m.at.z) < (side ? .30 : .12); for (int k = 0; k < 8 && !level; ++k) { bool on = false; const V3 e = ground_at(p, m.at + V3(.3 * std::cos(k * kPi / 4), .3 * std::sin(k * kPi / 4), 0), on); level = on && std::abs(e.z - m.at.z) < .12; } if (!level) note(bad_ground, "ground"); if (!seat && solid(p, g)) note(bad_wall, "wall"); if (any && !seat && std::abs(g.z - z) > .30) note(bad_step, "step"); z = g.z;
                if (on_road(p, m.at)) { road += any ? flat(m.at, was) : 0; if (road > best) best = road; if (m.v < .5 && m.halt >= 0) note(bad_road, "stands on the road"); } else road = 0;
                const double x = p.v->rail.nearest(m.at); if (length(p.v->rail.at(x) - m.at) < 2.6) note(bad_rail, "rails");
                if (any) { const V3 d = (m.at - was) / dt; const double acc = length(V3(d.x - speed.x, d.y - speed.y, 0)) / dt, along = std::abs(std::hypot(d.x, d.y) - std::hypot(speed.x, speed.y)) / dt; metres += flat(m.at, was); if (t > .15) { if (!m.sits) { most_a = std::max(most_a, along); if (along > 2.5) note(bad_jerk, "jerk"); } most_v = std::max(most_v, std::hypot(d.x, d.y) - r.tour->pace); } (void)acc; speed = d; }
                was = m.at; any = true;
            }
            CHECK(bad_ground + bad_wall + bad_step + bad_road + bad_jerk + bad_rail == 0, "%s %d: ground %d wall %d step %d road %d jerk %d rails %d%s", n, side, bad_ground, bad_wall, bad_step, bad_road, bad_jerk, bad_rail, places.c_str()); CHECK(best < 14, "%s %d walks %.1f m on the road", n, side, best);
            // a bench is a bench: the seat is under him, and nobody sits in the air
            for (const village::Halt* h : r.halt) if (h->sits) { V3 q(h->hip_x, h->hip_y, r.way[0].at(0).z); for (std::size_t i = 0; i < r.halt.size(); ++i) if (r.halt[i] == h) q = V3(h->hip_x, h->hip_y, r.way[i].at(0).z) + (side ? Round::beside(*h, side) : V3()); V3 g; CHECK(p.ground(q, .3, g), "%s: no floor under the bench", n); const Touch c = p.v->world.down(g + V3(0, 0, .8), .8); CHECK(c.ok && std::abs(c.at.z - g.z - .47) < .05, "%s %d: seat %.2f m high", n, side, c.at.z - g.z); }
            if (r.tour->rain) for (std::size_t i = 0; i < r.halt.size(); ++i) { const V3 q = r.way[i].at(0); CHECK(p.v->world.ray(q + V3(0, 0, 1.9), {0, 0, 1}, 14).ok, "%s: no roof at stop %zu", n, i); }
        }
        std::printf("rounds: %zu, %ld places looked at, %.0f m walked, speed %.2f m/s above the pace at most, changes %.2f m/s2\n", village::rounds().size(), looked, metres, most_v, most_a);
    }
    // every line that sends somebody on a round names one that exists, on the right side of a pair
    if (part("table")) for (const Station& q : stations()) { const auto w = village::job(q.where); if (w[0] != "walk") continue; const Round* found = nullptr; for (const Round& r : village::rounds()) if (w.size() > 1 && w[1] == r.tour->name) found = &r; CHECK(found, "%s has no round %s", q.who, q.where); if (found) CHECK((found->tour->pair != 0) == (w.size() > 2), "%s: %s", q.who, q.where); }
    if (part("table")) for (const std::string c : {"c2", "c3", "c4", "c5", "letters"}) for (const bool rain : {false, true}) {
        const auto all = who_walks(c, rain); double least = 1e9; std::string pair; std::vector<std::pair<std::string, V3>> talk; for (const Station& q : stations()) { const auto w = village::job(q.where); if (w[0] != "at" || !Company::fits(q.chapters, c)) continue; if (const Spot* b = v->places.find(w[1])) if (b->in.empty()) talk.emplace_back(q.who, b->at); }
        for (double t = 0; t < T; t += .25) for (std::size_t i = 0; i < all.size(); ++i) {
            const Moment m = all[i].r->at(t, all[i].side); for (std::size_t k = i + 1; k < all.size(); ++k) { const Moment n = all[k].r->at(t, all[k].side); if (all[i].r == all[k].r) { const double d = flat(m.at, n.at); if (d < .38) least = std::min(least, d); continue; } const int x = m.halt >= 0 ? all[i].r->halt[static_cast<std::size_t>(m.halt)]->meet : 0, y = n.halt >= 0 ? all[k].r->halt[static_cast<std::size_t>(n.halt)]->meet : 0; if (x && x == y) continue; const double d = flat(m.at, n.at); if (d < least) { least = d; pair = std::string(all[i].s->who) + " and " + all[k].s->who + " at " + std::to_string(static_cast<int>(t)); } }
            for (const auto& q : talk) if (q.first != all[i].s->who) { const double d = flat(m.at, q.second); CHECK(d > 1.2, "%s: %s comes %.2f m near to %s", c.c_str(), all[i].s->who, d, q.first.c_str()); }
        }
        CHECK(least > .5, "%s: %.2f m between %s", c.c_str(), least, pair.c_str());
        // nobody twice: not with another name, not at the wheel, not as one of the players
        std::map<std::string, std::set<std::string>> names; for (const Station& q : stations()) if (Company::fits(q.chapters, c)) names[q.model].insert(q.who); for (const char* d : {"man_1", "bus_driver", "jonas"}) names[d].insert("driver"); for (const Walks& w : all) CHECK(names[w.s->model].size() == 1, "%s: %s is there twice", c.c_str(), w.s->model);
        std::printf("table %s %s: %zu walk, nobody nearer than %.2f m (%s)\n", c.c_str(), rain ? "rain" : "dry", all.size(), least, pair.c_str()); if (rain) CHECK(all.size() <= 2, "%zu in the rain", all.size());
    }
    // from here on the people alone: the clock runs, nothing else moves
    const auto fresh = [&](double hour, const char* sky) { p.weather.set(sky, true); p.weather.hour = hour; p.weather.by_itself = false; p.black = 0; p.find_boxes(); }; Person& me = p.people[0]; const V3 home = me.s.at; const auto view = [&](const V3& at, double yaw) { View w; w.at = at + V3(0, 0, 1.65); w.yaw = yaw; w.pitch = 0; return w; };
    if (part("alike")) {
        fresh(12, "fair"); Company one, two; const V3 quay(-120, 2757.5, 1.3); double worst = 0, spent = 0, spent_0 = 0, turn = 0, jerk = 0, under = 0; int n = 0, out = 0, near_ = 0; std::string who; std::map<std::string, std::pair<V3, double>> last; std::map<std::string, double> yaw; const double dt = 1 / 60., t0 = p.clock; me.s.at = V3(-168.5, 2741.5, 1.45); long casts = 0; std::string where, round_, deep;
        for (int k = 0; k < 60 * 200; ++k) {
            p.clock = t0 + k * dt; const auto c0 = std::chrono::steady_clock::now(); one.move(p, view(me.s.at, .5), dt); const auto c1 = std::chrono::steady_clock::now(); if (k > 60) { spent += std::chrono::duration<double>(c1 - c0).count(); ++casts; } if (k >= 60 * 70) two.move(p, view(quay, -1.2), dt);
            out = near_ = 0; for (const Extra& e : one.people) if (e.here && e.rove.active) {
                ++out; if (length(e.s.at - me.s.at) < 45) ++near_; auto& q = last[e.who]; if (k % 6) continue; if (k > 6) { const double w = length(V3(e.s.at.x - q.first.x, e.s.at.y - q.first.y, 0)) / (6 * dt); if (q.second > 0 && !e.sits && e.rove.late < 1e-6) { const double j = std::abs(w - std::abs(q.second)) / (6 * dt); if (j > jerk) { jerk = j; char b_[120]; std::snprintf(b_, sizeof b_, "%s %.2f s v %.2f %.2f m %.2f halt %d off %.2f", e.who.c_str(), k * dt, q.second, w, e.rove.now.m, e.rove.now.halt, length(e.rove.off)); where = b_; } } q.second = w + 1e-9; { const double y = std::abs(turn_between(yaw[e.who], e.s.yaw)) / (6 * dt) * (e.sits ? 0 : 1); if (y > turn) { turn = y; round_ = e.who + (e.rove.now.halt < 0 ? " walks" : " stands") + (e.rove.looks ? ", looks" : "") + " " + e.doing; } } } else q.second = 0; q.first = e.s.at; yaw[e.who] = e.s.yaw;
                bool ok; const V3 g = ground_at(p, e.s.at, ok); if (!e.sits && length(e.s.at - me.s.at) < 68 && !(e.rove.now.halt >= 0 && e.rove.round->halt[static_cast<std::size_t>(e.rove.now.halt)]->sits)) { const double u = ok ? std::abs(g.z - e.s.at.z) : 9; if (u > under) { under = u; deep = e.who + " (" + std::to_string(e.s.at.x) + ", " + std::to_string(e.s.at.y) + ")"; } }
            }
            if (k > 60 * 71 && k % 30 == 0) for (const Extra& e : one.people) for (const Extra& f : two.people) if (e.who == f.who && e.here && f.here && e.rove.active && f.rove.active && e.rove.late < .01 && length(e.rove.off) < .01) { ++n; const double d = flat(e.s.at, f.s.at); if (d > worst) { worst = d; who = e.who; } }
        }
        double close_by = 0, quay_ = 0; const auto all = who_walks("letters", false); for (double t = 0; t < T; t += 1) for (const Walks& w : all) { const V3 q = w.r->at(t, w.side).at; close_by += length(q - me.s.at) < 45; quay_ += q.y > 2741 && q.x < -95; } near_ = static_cast<int>(std::lround(close_by / T)); std::printf("on the average %.1f of them within 45 m of the place where the free valley begins and %.1f on the quay, besides those who always stand there\n", close_by / T, quay_ / T);
        fresh(3, "fair"); Company empty; for (int k = 0; k < 600; ++k) { p.clock += dt; const auto c0 = std::chrono::steady_clock::now(); empty.move(p, view(me.s.at, .5), dt); if (k > 60) spent_0 += std::chrono::duration<double>(std::chrono::steady_clock::now() - c0).count() / 539; }
        std::printf("alike: %d out at noon; %d comparisons, %.3f m apart at most (%s); turn %.0f degrees/s (%s), change of speed %.1f m/s2 (%s), %.3f m off the ground (%s); %.3f ms for one picture, %.3f ms of it for the village\n", out, n, worst, who.c_str(), turn * 180 / kPi, round_.c_str(), jerk, where.c_str(), under, deep.c_str(), spent / static_cast<double>(casts) * 1000, (spent / static_cast<double>(casts) - spent_0) * 1000);
        CHECK(out >= 8 && out <= 24, "%d", out); CHECK(near_ >= 3, "%d", near_); CHECK(n > 500 && worst < .3, "%.3f", worst); CHECK(turn < 200 * kPi / 180, "%.0f", turn * 180 / kPi); CHECK(jerk < 2.5, "%.1f %s", jerk, where.c_str()); CHECK(under < .12, "%.3f", under); CHECK((spent / static_cast<double>(casts) - spent_0) * 1000 < .25, "too slow for a machine that is busy with other things as well");
    }
    if (part("way")) {
        int tried = 0, round_ = 0, looked = 0; double closest = 9, latest = 0; for (const Round& r : village::rounds()) {
            if (r.tour->rain || tried >= 14) continue; std::size_t i = 0; for (std::size_t k = 0; k < r.way.size(); ++k) if (r.way[k].end() > r.way[i].end()) i = k; if (r.way[i].end() < 20) continue; const double hour = 12; fresh(hour, "fair"); double t = r.tour->starts; for (std::size_t k = 0; k < i; ++k) t += r.halt[k]->stay + r.way[k].takes; t += r.halt[i]->stay + r.way[i].takes * .5 + 20 * r.tour->lasts;
            const std::string name = std::string("walk ") + r.tour->name; std::string who; for (const Station& q : stations()) if (village::job(q.where)[0] == "walk" && village::job(q.where)[1] == r.tour->name && Company::fits(q.chapters, "letters")) { who = q.who; break; } if (who.empty()) continue; ++tried; const int side = r.tour->pair ? -1 : 0; const V3 stand = r.at(t, side).at; V3 g; me.s.at = p.ground(stand, .6, g) ? g : stand; if (on_road(p, me.s.at)) { --tried; continue; }
            Company c; double least = 9, late = 0; bool past = false, looks = false; const double dt = 1 / 60.; for (double x = -7; x < 45; x += dt) { p.clock = t + x; c.move(p, view(me.s.at, r.at(t, side).yaw + kPi), dt); for (const Extra& e : c.people) if (e.who == who && e.here && e.rove.active) { const double d = flat(e.s.at, me.s.at); if (e.rove.now.halt < 0) least = std::min(least, d); looks = looks || e.rove.looks; late = e.rove.late; past = d > 4 && x > 5; } }
            CHECK(least > .5, "%s walks through the player: %.2f m", who.c_str(), least); CHECK(past, "%s does not come past", who.c_str()); closest = std::min(closest, least); latest = std::max(latest, late); round_ += past; looked += looks;
        }
        me.s.at = home; std::printf("way: %d of %d go round a player who stands in their way, %.2f m beside him at the least, %.1f s late at most after 45 s, %d look at him\n", round_, tried, closest, latest, looked); CHECK(tried > 7, "%d", tried);
    }
    if (part("car")) {
        int tried = 0, waited = 0; double closest = 9; for (const Round& r : village::rounds()) for (std::size_t i = 0; i < r.way.size(); ++i) {
            if (r.tour->rain || !r.halt[i]->crosses || tried >= 14) continue; std::string who; for (const Station& q : stations()) if (village::job(q.where)[0] == "walk" && village::job(q.where)[1] == r.tour->name && Company::fits(q.chapters, "letters")) { who = q.who; break; } if (who.empty()) continue; const double* c_ = village::crossings() + 2 * r.halt[i]->cross; if (c_[0] < 3) continue; fresh(12, "fair"); double t = r.tour->starts; for (std::size_t k = 0; k < i; ++k) t += r.halt[k]->stay + r.way[k].takes; t += r.halt[i]->stay + (c_[0] - 1) / r.tour->pace + 20 * r.tour->lasts; ++tried;
            // the red car comes along the lake so that it would be there in the same moment
            const int red = p.traffic.index(ride_number("red_car")); if (red < 0) { CHECK(false, "no red car"); break; } const Cruise kept = p.traffic.car[static_cast<std::size_t>(red)]; const V3 mid = r.way[i].at((c_[0] + c_[1]) / 2); const double x0 = p.routes.road[0].nearest(mid); Company c; double least = 9; bool waits = false, over = false; me.s.at = mid + V3(12, -12, 0); const double dt = 1 / 60.;
            for (double x = -3; x < 40; x += dt) {
                p.clock = t + x; Cruise& q = p.traffic.car[static_cast<std::size_t>(red)]; q.route = 0; q.way = -1; q.speed = x > 12 ? 0 : 9; q.x = clamp(x0 + 9 * (3.2 - std::min(x, 12.)), 0, 1e9); p.find_boxes(); for (MovingBox& b : p.boxes) if (b.id == q.ride && x > 12) b.speed = V3(); c.move(p, view(mid + V3(12, -12, 2), -.8), dt); c.make_way(p, dt);
                for (const Extra& e : c.people) if (e.who == who && e.here) { waits = waits || e.rove.waits; over = over || (e.rove.now.from == static_cast<int>(i) && e.rove.now.m > c_[1]) || (e.rove.now.from != static_cast<int>(i) && x > 10); for (const MovingBox& b : p.boxes) if (b.id == q.ride) { const V3 k = to_ride(b.at, e.s.at + V3(0, 0, .9)); const double d = std::hypot(std::max(std::abs(k.x) - b.half.x, 0.), std::max(std::abs(k.y) - b.half.y, 0.)); if (length(b.speed) > .5) least = std::min(least, d); } }
            }
            CHECK(least > .25, "%s is run over: %.2f m", who.c_str(), least); CHECK(over, "%s does not come over the road", who.c_str()); closest = std::min(closest, least); waited += waits; p.traffic.car[static_cast<std::size_t>(red)] = kept;
        }
        me.s.at = home; std::printf("car: %d of %d wait at the road until the car is past, %.2f m from it at the least\n", waited, tried, closest); CHECK(tried > 4, "%d", tried);
    }
    if (part("rain")) {
        fresh(12, "fair"); me.s.at = V3(-168.5, 2741.5, 1.45); Company c; const double dt = 1 / 30.; int dry = 0, wet = 0, night = 0; int bad = 0; std::map<std::string, bool> was; const auto run = [&](double sec, double yaw) { int n = 0; for (double x = 0; x < sec; x += dt) { p.clock += dt; const View w = view(me.s.at, yaw + .4 * x); c.move(p, w, dt); n = 0; for (const Extra& e : c.people) { const bool h = e.here && e.rove.active; n += h; if (x > 1 && h != was[e.who] && c.seen(p, h ? e.s.at : e.rove.at)) ++bad; was[e.who] = h; } } return n; };
        dry = run(20, 0); fresh(12, "storm"); wet = run(260, 0); fresh(2, "fair"); night = run(200, 0); std::printf("rain: %d out when it is dry, %d in the storm, %d at night, %d came or went while somebody looked\n", dry, wet, night, bad); CHECK(dry >= 8 && wet <= 3 && night <= 1 && bad == 0, "%d %d %d %d", dry, wet, night, bad); me.s.at = home;
    }
    return done("village");
}
