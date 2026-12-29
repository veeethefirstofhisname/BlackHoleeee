// Writes down one moment of the game: every thing the rules want to have drawn, every person bone by bone (moved as the engine moves them, see FGlPerson::Show), the lamps, the hour and the eye.
// tool/moment_cy.py puts that moment into a picture with the game's own models, so one sees what Unreal is given: do people sit on their seats, are the hands at the wheel, does a door stand open.
//   moment OUT.json [chapter=c1] [near=PLACE[:metres]] [at=x,y,z:yaw] [ride=VEHICLE:seat] [drive=VEHICLE:road,from,to,km/h] [face=who or PLACE or x,y,z] [turn=degrees,degrees] [use] [lines=2] [lamp] [ahead] [bail] [side=1] [hour=8.5] [sec=5]
// Words are carried out in the order in which they stand.
#include "actor.h"
#include "gl_body.h"
#include "gl_json.h"
#include "gl_parts.h"
#include <map>
#include <memory>

/// the people, moved picture by picture as the engine does it
struct Cast {
    body::Moves moves; Json sheet; std::map<std::uint64_t, std::unique_ptr<body::Person>> living; std::map<std::string, body::Rig> rigs;
    bool read() { std::vector<std::uint8_t> b; std::string t, e; if (!load_file("moves.bin", b) || !moves.read(b)) return false; return load_text("people.json", t) && Json::parse(t, sheet, e); }
    static std::string who(const Drawn& d) { return d.model.compare(0, 7, "people/") == 0 ? d.model.substr(7) : std::string(); }
    const body::Rig& rig(const std::string& n) { const auto i = rigs.find(n); if (i != rigs.end()) return i->second; return rigs[n] = sheet.has(n) ? body::Rig::from(sheet[n]) : body::Rig::make(1.75); }
    static void ask(const Drawn& d, const Valley& v, const body::Person& q, body::Ask& a) {
        const Life& l = d.life; const double k = d.size > 0 ? d.size : 1; a.at = d.at.at / k; a.yaw = std::atan2(d.at.forward.x, d.at.forward.y); const V3 ahead(std::sin(a.yaw), std::cos(a.yaw), 0), right(ahead.y, -ahead.x, 0); const bool level = d.at.up.z > .99999;
        const auto way = [&](const V3& w) { return level ? w : ahead * dot(w, d.at.forward) - right * dot(w, d.at.left) + V3(0, 0, dot(w, d.at.up)); }; const auto point = [&](const V3& w) { return a.at + way(w - d.at.at) / k; };
        a.act = body::act_named(d.act); a.doing = l.doing.c_str(); a.looks = l.looks; a.look = point(l.look); a.says = l.says.c_str(); a.said_for = l.said_for; a.say_takes = l.say_takes; a.sounds = l.sounds.c_str(); a.listens = l.listens; a.mood = static_cast<body::Mood>(std::max(0, std::min(l.mood, 6)));
        for (std::size_t s = 0; s < 2; ++s) a.hold[s] = hands::hold(l.hold[s], d, q.pose);                                     // a place at the ear or under the arm rides on the head or the chest
        if (l.wheel) body::hold_wheel(a, point(l.hub), way(l.axis), l.rim / k, l.turned);
        a.seat = l.seat / k; a.feet_from = l.feet_from / k; a.feet_to = l.feet_to / k; a.feet_side = l.feet_side / k; a.push = l.push; a.free = l.free; a.beat = l.beat;
        if (l.uneven && d.on == 0) { V3 slope; for (std::size_t s = 0; s < 2; ++s) { V3 p = q.probe[s] * k; if (std::abs(p.x - d.at.at.x) + std::abs(p.y - d.at.at.y) > 1.5) p = d.at.at; const Touch t = v.world.down(V3(p.x, p.y, d.at.at.z + .6), 1.2); const bool firm = t.ok && t.n.z > .6; a.floor[s] = (firm ? d.at.at.z + .6 - t.t : d.at.at.z) / k; slope = slope + (firm ? t.n : V3(0, 0, 1)); } a.floor_up = unit(slope); a.uneven = true; }
    }
    void move(const Show& s, const Valley& v, double dt) { for (const Drawn& d : s.things) { const std::string n = who(d); if (n.empty()) continue; std::unique_ptr<body::Person>& q = living[d.key]; if (!q) q = std::make_unique<body::Person>(rig(n), static_cast<std::uint32_t>(d.key)); body::Ask a; ask(d, v, *q, a); q->step(moves, a, dt); } }
};

/// a thing in somebody's hands that rides on his head or his chest
inline void ride_on(Show& s, const Cast& c) { std::map<std::uint64_t, const Drawn*> who; for (const Drawn& d : s.things) who[d.key] = &d; for (Drawn& d : s.things) if (d.whose) { const auto p = who.find(d.whose); const auto q = c.living.find(d.whose); if (p != who.end() && q != c.living.end()) d.at = hands::place(d, *p->second, q->second->pose); } }
/// where a thing stands in the valley, whatever carries it
inline Pose in_valley(const Show& s, const Drawn& d, int deep = 0) { if (d.on == 0 || deep > 4) return d.at; for (const Drawn& c : s.things) if (c.key == d.on) return parts::in(in_valley(s, c, deep + 1), d.at); return d.at; }

int main(int argc, char** argv) {
    if (argc < 2) { std::printf("moment OUT.json [words]\n"); return 1; }
    std::vector<std::string> err; const auto v = read_valley(load_file, err); if (!v) return 1; for (const auto& e : err) std::printf("error %s\n", e.c_str());
    Cast cast; if (!cast.read()) { std::printf("no moves.bin or people.json\n"); return 1; }
    std::string chapter; for (int i = 2; i < argc; ++i) if (std::string(argv[i]).compare(0, 8, "chapter=") == 0) chapter = argv[i] + 8;
    std::string saved; for (int i = 2; i < argc; ++i) if (std::string(argv[i]).compare(0, 6, "saved=") == 0) if (std::FILE* f = std::fopen(argv[i] + 6, "rb")) { char b[4096]; for (std::size_t n; (n = std::fread(b, 1, sizeof b, f)) > 0;) saved.append(b, n); std::fclose(f); }          // saved=FILE: goes on where that saved game stands (tale.cpp writes some with SAVES=FOLDER)
    Session s(v, {"Jonas", true, chapter, saved}); Actor a(s); bool alive = false; double due = 0; Show now; const auto see = [&](double dt) { if (!alive) return; due += dt; if (due < 1 / 30. - 1e-6) return; s.show(now); cast.move(now, *v, due); due = 0; };
    a.other = see; a.wait(1.5);
    const auto numbers = [](const std::string& t) { std::vector<double> o; std::size_t i = 0; while (i < t.size()) { std::size_t e = t.find_first_of(",:", i); if (e == std::string::npos) e = t.size(); o.push_back(std::atof(t.substr(i, e - i).c_str())); i = e + 1; } return o; };
    const auto somewhere = [&](const std::string& n, V3& o) { if (s.stage.company.head(s.play, n, o)) return true; if (const Spot* q = v->places.find(n)) { o = a.at(*q); if (q->kind == SpotKind::Person) o.z += 1.5; return true; } const auto x = numbers(n); if (x.size() < 3) { std::printf("nobody and no place: %s\n", n.c_str()); return false; } o = V3(x[0], x[1], x[2]); return true; };
    std::string face; const auto turn = [&] { V3 w; if (!face.empty() && somewhere(face, w)) a.turn_to(w); };
    for (int i = 2; i < argc; ++i) {
        const std::string w = argv[i], k = w.substr(0, w.find('=')), x = w.find('=') == std::string::npos ? std::string() : w.substr(w.find('=') + 1); const std::size_t c = x.find(':'); const std::string x0 = x.substr(0, c), x1 = c == std::string::npos ? std::string() : x.substr(c + 1);
        if (k == "near") { if (!a.to(x0, x1.empty() ? -1 : std::atof(x1.c_str()))) std::printf("!! not reached: %s\n", x0.c_str()); }
        else if (k == "at") { const auto q = numbers(x0); if (q.size() < 3) continue; Stand t; t.at = V3(q[0], q[1], q[2]); t.yaw = std::atof(x1.c_str()) * kPi / 180; V3 g; if (s.play.ground(t.at + V3(0, 0, 1.), 3, g)) t.at = g; s.play.go(t); a.h.yaw = s.play.base + t.yaw; a.h.pitch = 0; a.wait(1.6); }
        else if (k == "ride") { const int r = ride_number(x0), n = std::atoi(x1.c_str()); if (r < 0) { std::printf("!! no vehicle %s\n", x0.c_str()); continue; } Stand t; t.ride = r; t.seat = n; t.at = Play::sheet(r).seats[static_cast<std::size_t>(n)].at; s.play.go(t); s.play.black = 1; a.wait(2.5); }
        else if (k == "drive") {          // at the wheel, on the right side of road 0 (along the lake) or 1 (farm, canyon, village, lake), from one metre of it to another
            const int r = ride_number(x0); const auto q = numbers(x1); if (r < 0 || q.size() < 4 || q[0] < 0 || q[0] > 1) { std::printf("!! drive=VEHICLE:road,from,to,km/h\n"); continue; }
            const int road = static_cast<int>(q[0]), way = q[2] > q[1] ? 1 : -1; const Line& L = s.play.routes.road[static_cast<std::size_t>(road)]; const auto lane = [&](double m) { const Pose o = L.pose(m); return o.at - o.left * Routes::side(road, m, way); };
            const V3 p0 = lane(q[1]), p1 = lane(q[1] + 4 * way); s.play.put(r, p0, yaw_of(p1 - p0)); Stand t; t.ride = r; t.seat = 0; t.at = Play::sheet(r).seats[0].at; s.play.go(t); s.play.black = 1; a.wait(2.5);
            alive = true; face.clear(); a.h.yaw = s.play.base; a.h.pitch = -.05; if (q.size() > 4 && q[4] != 0) { double m = q[1]; for (int j = 0; j < 900 && (q[2] - m) * way > 0; ++j) { a.drive(lane, m, q[2] + 90 * way, q[3], .2); Pose o; if (s.play.pose(r, o)) m = L.nearest(o.at, m, 20); } std::printf("passes metre %.0f with %.0f km/h\n", m, s.play.speed(r) * 3.6); }          // a fifth number: the picture is taken while the car passes, not when it stands there
            else if (!a.drive(lane, q[1], q[2], q[3], 180)) std::printf("!! did not get to metre %.0f\n", q[2]);
        }
        else if (k == "face") { face = x; turn(); a.tick(); turn(); }
        else if (k == "turn") { const auto q = numbers(x); a.h.yaw = s.play.base + q[0] * kPi / 180; a.h.pitch = q.size() > 1 ? q[1] * kPi / 180 : 0; face.clear(); }
        else if (k == "use") { for (int j = 0; j < 20; ++j) { turn(); a.tick(); } a.h.use = true; a.tick(); }
        else if (k == "lines") { for (int j = 0; j < std::atoi(x.c_str()); ++j) { a.wait(.5); a.h.next = true; a.tick(); } }
        else if (k == "lamp") { a.h.lamps = true; a.tick(); }
        else if (k == "ahead") a.h.ahead = true;                        // from now on: gas, bailing, the rudder (+1 right)
        else if (k == "bail") a.h.hand_brake = true;
        else if (k == "side") a.h.side = std::atof(x.c_str());
        else if (k == "hour") { s.play.weather.hour = std::atof(x.c_str()); }
        else if (k == "run") { a.wait(std::atof(x.c_str())); }
        else if (k == "sec") { alive = true; const double e = a.t + std::atof(x.c_str()); while (a.t < e) { turn(); a.tick(); } }
    }
    if (!alive) { alive = true; const double e = a.t + 5; while (a.t < e) { turn(); a.tick(); } }
    s.show(now); cast.move(now, *v, 1 / 60.); ride_on(now, cast);
    FILE* f = std::fopen(argv[1], "w"); if (!f) return 1; const auto frame = [&](const Pose& p, double k) { const V3 r = p.left * -k, q = p.forward * k, u = p.up * k; std::fprintf(f, "[%.7g,%.7g,%.7g,%.8g,%.7g,%.7g,%.7g,%.8g,%.7g,%.7g,%.7g,%.8g]", r.x, q.x, u.x, p.at.x, r.y, q.y, u.y, p.at.y, r.z, q.z, u.z, p.at.z); };
    const View& e = now.view; std::fprintf(f, "{\"eye\":[%.6f,%.6f,%.6f],\"yaw\":%.5f,\"pitch\":%.5f,\"roll\":%.5f,\"fov\":%.3f,\"inside\":%d,\n", e.at.x, e.at.y, e.at.z, e.yaw * 180 / kPi, e.pitch * 180 / kPi, e.roll * 180 / kPi, e.fov, e.inside);
    const Air& w = now.air; std::fprintf(f, "\"clock\":%.4f,\"day\":%d,\"cloud\":%.3f,\"rain\":%.3f,\"fog\":%.3f,\"wind\":%.3f,\"wet\":%.3f,\"storm\":%.3f,\"goal\":\"%s\",\"time\":%.4f,\n\"things\":[", w.clock, w.day, w.cloud, w.rain, w.fog, w.wind, w.wet, w.storm, now.words.goal.c_str(), now.time);
    bool first = true; int people = 0; for (const Drawn& d : now.things) if (Cast::who(d).empty()) { std::fprintf(f, "%s\n{\"model\":\"%s\",\"lamps\":%u,\"own\":%d,\"m\":", first ? "" : ",", d.model.c_str(), d.lamps, d.own); frame(in_valley(now, d), d.size > 0 ? d.size : 1); std::fprintf(f, "}"); first = false; }
    std::fprintf(f, "],\n\"people\":["); first = true;
    for (const Drawn& d : now.things) { const std::string n = Cast::who(d); if (n.empty()) continue; const body::Person& q = *cast.living[d.key]; std::fprintf(f, "%s\n{\"who\":\"%s\",\"act\":\"%s\",\"doing\":\"%s\",\"known\":%d,\"own\":%d,\"m\":", first ? "" : ",", n.c_str(), d.act.c_str(), d.life.doing.c_str(), cast.sheet.has(n), d.own); frame(in_valley(now, d), d.size > 0 ? d.size : 1); std::fprintf(f, ",\"bones\":["); for (int b = 0; b < body::kBones; ++b) { const V3 p = q.pose.at[static_cast<std::size_t>(b)]; const Quat& t = q.pose.turn[static_cast<std::size_t>(b)]; const V3 X = t.turn({1, 0, 0}), Y = t.turn({0, 1, 0}), Z = t.turn({0, 0, 1}); std::fprintf(f, "%s[%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g]", b ? "," : "", p.x, p.y, p.z, X.x, Y.x, Z.x, X.y, Y.y, Z.y, X.z, Y.z, Z.z); } std::fprintf(f, "]}"); first = false; ++people; }
    std::fprintf(f, "],\n\"names\":["); for (int b = 0; b < body::kBones; ++b) std::fprintf(f, "%s\"%s\"", b ? "," : "", body::bone_name(b).c_str());
    std::fprintf(f, "],\n\"lights\":["); first = true; for (const Shining& l : now.lights) { std::fprintf(f, "%s\n[%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.4f,%.4f,%.4f,%.2f,%.2f,%.4f,%.4f,%.4f]", first ? "" : ",", l.at.x, l.at.y, l.at.z, l.to.x, l.to.y, l.to.z, l.r, l.g, l.b, l.lumen, l.reach, l.inner, l.outer, l.size); first = false; }
    std::fprintf(f, "]}\n"); std::fclose(f);
    std::printf("%s: %zu things, %d people, %zu lamps, eye %.2f %.2f %.2f yaw %.1f pitch %.1f fov %.0f, %.2f o'clock, goal: %s\n", argv[1], now.things.size() - static_cast<std::size_t>(people), people, now.lights.size(), e.at.x, e.at.y, e.at.z, e.yaw * 180 / kPi, e.pitch * 180 / kPi, e.fov, w.clock, now.words.goal.c_str());
    for (const Drawn& d : now.things) if (!Cast::who(d).empty()) { const Pose p = in_valley(now, d); const double far = length(p.at - e.at); if (far < 60) std::printf("   %-12s %-6s %-14s %.1f m away%s%s\n", Cast::who(d).c_str(), d.act.c_str(), d.life.doing.c_str(), far, d.own ? ", oneself" : "", cast.sheet.has(Cast::who(d)) ? "" : ", no figure yet"); }
    return 0;
}
