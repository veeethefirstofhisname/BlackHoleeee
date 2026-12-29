// Everything that never changes while the game runs: the lines, the solid world, the water, the story and its places.
// Read once, then shared by all parts of the game (also by other threads: nothing in here is changed later).
#pragma once
#include <mutex>
#include <sstream>
#include <thread>
#include <unordered_map>

#include "gl_edition.h"
#include "gl_places.h"
#include "gl_things.h"
#include "gl_train.h"
#include "gl_waters.h"

namespace gl {

using Files = std::function<bool(const std::string& name, std::vector<std::uint8_t>& out)>;

/// the same line seen by a train that comes from the other side: metres grow the other way
inline Line turned_line(const Line& l) {
    Line o; o.step = l.step; o.x0 = -l.end(); o.p.assign(l.p.rbegin(), l.p.rend()); o.bend.assign(l.bend.rbegin(), l.bend.rend()); for (auto& b : o.bend) b = -b; o.flags.assign(l.flags.rbegin(), l.flags.rend()); return o;
}
/// several lines one behind the other as one road; {name, metre where it begins, metre where it ends}
struct RoadPiece { std::string name; double from = 0, to = 1e30; };

/// who sits where and what stands where when the game begins: data/stands.txt, made by tool/stands.py. Yaw in radians, 0 looks to +y, grows towards +x
struct Stands {
    struct Home { std::string name; V3 at; double yaw = 0; }; struct Fixed { std::string on, model; V3 at; double yaw = 0; };      // on: name of the vehicle; at: x right, y ahead, z up in it
    std::vector<Home> rides, boats, sails; std::vector<Fixed> fixed;
    bool read(const std::string& t) {
        std::istringstream f(t); std::string l; bool ok = !t.empty(); while (std::getline(f, l)) { l = trim(l); if (l.empty() || l[0] == '#') continue; std::istringstream w(l); std::string k; w >> k; Home h; Fixed x; if (k == "on") w >> x.on >> x.model >> x.at.x >> x.at.y >> x.at.z >> x.yaw; else if (k == "ride") w >> h.name >> h.at.x >> h.at.y >> h.at.z >> h.yaw; else w >> h.name >> h.at.x >> h.at.y >> h.yaw; if (!w) { ok = false; continue; } h.yaw *= kPi / 180; x.yaw *= kPi / 180; if (k == "on") fixed.push_back(x); else (k == "ride" ? rides : k == "sail" ? sails : boats).push_back(h); } return ok;
    }
};

struct Valley {
    struct Cover_ { float z = 0; Ground kind = Ground::Asphalt; }; std::unordered_map<std::uint64_t, Cover_> paved; Stands stands;       // paved: lanes and paths, square by square of one metre
    Line rail, up, side, side_up; std::map<std::string, Line> ways; Hull world, coach, loco, mail;                                        // up: the railway seen from the other end; side: the way into the hidden siding, with the same metres as the railway; mail: the carriage of 1974 from inside
    WaterMap water; Story story; PlaceBook places; Things things; std::string letters; Edition edition;                                                // things: gates, doors, water and lamps of the story

    const Line* line(const std::string& n) const { if (n == "rail") return &rail; if (n == "siding") return side.empty() ? nullptr : &side; const auto i = ways.find(n); return i == ways.end() ? nullptr : &i->second; }
    static std::uint64_t square(double x, double y) { return (static_cast<std::uint64_t>(static_cast<std::uint32_t>(static_cast<std::int32_t>(std::floor(x)))) << 32) | static_cast<std::uint32_t>(static_cast<std::int32_t>(std::floor(y))); }
    void pave(const std::string& n, double from, double to, double half, Ground kind) { const Line* l = line(n); if (!l) return; for (double s = std::max(from, l->begin()); s <= std::min(to, l->end()); s += .5) { const Pose p = l->pose(s); for (double u = -half; u <= half; u += .5) { const V3 q = p.at + p.left * u; paved[square(q.x, q.y)] = {static_cast<float>(q.z), kind}; } } }
    /// what one really stands on: lanes and paths are only painted on the ground
    Ground surface(const V3& at, Ground g) const { if (g == Ground::Asphalt || g == Ground::Stone || g == Ground::Wood || g == Ground::Metal) return g; const auto i = paved.find(square(at.x, at.y)); return i != paved.end() && std::abs(static_cast<double>(i->second.z) - at.z) < 1.3 ? i->second.kind : g; }
    /// the nearest place on a road where a car can stand; the direction along the road that is nearer to the wanted one
    Pose road(const V3& w, const V3& ahead) const {
        double best = 1e300; Pose o; for (const auto& i : ways) { if (i.first.compare(0, 5, "road_") != 0 && i.first != "lane_water") continue; const Line& l = i.second; for (std::size_t k = 4; k + 4 < l.p.size(); k += 2) { const V3 d = l.p[k] - w; const double e = d.x * d.x + d.y * d.y + 4 * d.z * d.z; if (e < best) { best = e; o = l.pose(l.x0 + static_cast<double>(k) * l.step); } } }
        if (dot(o.forward, ahead) < 0) { o.forward = -o.forward; o.left = -o.left; } return o;
    }
    Line join(const std::vector<RoadPiece>& pieces) const {
        struct Bit { const Line* l; double a, b, way, n; V3 in, out; }; std::vector<Bit> all;
        for (const RoadPiece& q : pieces) if (const Line* l = line(q.name)) { Bit k; k.l = l; k.a = clamp(q.from, l->begin(), l->end()); k.b = clamp(q.to, l->begin(), l->end()); k.n = std::abs(k.b - k.a); k.way = k.b > k.a ? 1 : -1; const auto flat = [](V3 d) { d.z = 0; return unit(d); }; k.in = flat(l->at(k.a + k.way * std::min(3., k.n)) - l->at(k.a)); k.out = flat(l->at(k.b) - l->at(k.b - k.way * std::min(3., k.n))); all.push_back(k); }
        // where two pieces meet at an angle the last metres are cut off and a bend takes their place: cars do not turn on the spot. Pieces that go straight on stay as they are
        const auto cut = [&](std::size_t k) { return k + 1 < all.size() && dot(all[k].out, all[k + 1].in) < .985 ? 11. : 0.; }; std::vector<V3> p; std::vector<char> soft_;
        for (std::size_t k = 0; k < all.size(); ++k) {
            const Bit& q = all[k]; const double from = k ? std::min(cut(k - 1), q.n / 3) : 0, to = q.n - std::min(cut(k), q.n / 3); const std::size_t first = p.size();
            if (k) { const V3 u = p.back(), w = q.l->at(q.a + q.way * from), c = (q.l->at(q.a) + all[k - 1].l->at(all[k - 1].b)) * .5; const double m = std::ceil(length(c - u) + length(w - c)); if (from > 0) for (double i = 1; i < m; ++i) { const double t = i / m; p.push_back(u * ((1 - t) * (1 - t)) + c * (2 * t * (1 - t)) + w * (t * t)); } else for (double i = 1; i < m; ++i) p.push_back(lerp(u, w, i / m)); }
            for (double s = from; s <= to; s += 1) p.push_back(q.l->at(q.a + q.way * s)); soft_.resize(p.size(), 0); if (k) for (std::size_t i = first > 7 ? first - 7 : 0; i < p.size() && i < first + 24; ++i) soft_[i] = 1;
        }
        // the ends of two pieces do not meet exactly: a soft curve over some metres
        std::vector<V3> q = p; for (int k = 0; k < 6; ++k) { for (std::size_t i = 1; i + 1 < p.size(); ++i) q[i] = soft_[i] ? p[i] * .5 + (p[i - 1] + p[i + 1]) * .25 : p[i]; p.swap(q); }
        Line o; o.step = 1; std::vector<double> s(p.size(), 0.); for (std::size_t i = 1; i < p.size(); ++i) s[i] = s[i - 1] + length(p[i] - p[i - 1]); std::size_t k = 0; for (double x = 0; !p.empty() && x < s.back(); x += 1) { while (k + 2 < s.size() && s[k + 1] < x) ++k; o.p.push_back(lerp(p[k], p[k + 1], clamp((x - s[k]) / std::max(s[k + 1] - s[k], 1e-9), 0, 1))); }
        o.flags.assign(o.p.size(), 0); o.bend.assign(o.p.size(), 0); for (std::size_t i = 3; i + 3 < o.p.size(); ++i) { const V3 a = o.p[i] - o.p[i - 3], b = o.p[i + 3] - o.p[i]; o.bend[i] = static_cast<float>(std::atan2(a.x * b.y - a.y * b.x, a.x * b.x + a.y * b.y) / 3); } return o;
    }
};

/// reads everything; takes some seconds, so it belongs on a thread of its own. progress gets 0 to 1. Nothing comes back if something important is missing
inline std::shared_ptr<const Valley> read_valley(const Files& files, std::vector<std::string>& errors, const std::function<void(double)>& progress = {}) {
    auto v = std::make_shared<Valley>(); std::vector<std::uint8_t> d; const auto tell = [&](double x) { if (progress) progress(x); };
    const auto get = [&](const std::string& n) { d.clear(); if (files && files(n, d) && !d.empty()) { v->edition.add(n, d); return true; } errors.push_back("missing: " + n); return false; }; const auto text = [&](const std::string& n) { return get(n) ? std::string(d.begin(), d.end()) : std::string(); };
    if (!get("rail.line") || !v->rail.read(d.data(), d.size())) { errors.push_back("rail.line cannot be read"); return nullptr; } v->up = turned_line(v->rail); if (!get("siding.line") || !v->side.read(d.data(), d.size())) errors.push_back("siding.line cannot be read"); v->side_up = turned_line(v->side);
    for (const char* n : {"road_gorge", "road_east", "road_west", "road_forest", "road_ridge", "road_hill", "road_station", "road_quay", "road_corner", "path_trail", "path_view", "path_yard", "path_fort", "path_shore", "path_bay", "path_gallery", "path_ledge", "lane_water", "lane_left", "lane_right", "lane_up", "lane_main"}) { Line l; if (get(std::string(n) + ".line") && l.read(d.data(), d.size())) v->ways[n] = l; else errors.push_back(std::string(n) + " cannot be read"); }
    for (const char* n : {"path_trail", "path_view", "path_yard", "path_fort", "path_shore", "path_bay"}) v->pave(n, 0, 1e9, .5, Ground::Gravel); for (const char* n : {"road_forest", "road_ridge"}) v->pave(n, 0, 1e9, 1.5, Ground::Gravel); v->pave("lane_main", 0, 84, .8, Ground::Gravel); v->pave("lane_main", 84, 1e9, 2, Ground::Asphalt); for (const char* n : {"lane_water", "lane_left", "lane_right", "lane_up"}) v->pave(n, 0, 1e9, 2, Ground::Asphalt);
    if (!v->stands.read(text("stands.txt"))) errors.push_back("stands.txt cannot be read");
    tell(.05); double p = .05; for (const char* n : {"hull_0.bin", "hull_1.bin", "hull_2.bin", "hull_3.bin", "hull_4.bin"}) { if (!get(n) || !v->world.read(d)) { errors.push_back(std::string(n) + " cannot be read"); return nullptr; } tell(p += .08); } v->world.arrange();
    if (!get("posts.bin") || !v->world.read_posts(d)) errors.push_back("posts.bin cannot be read");
    if (!get("hull_coach.bin") || !v->coach.read(d)) errors.push_back("hull_coach.bin cannot be read"); v->coach.arrange(); if (!get("hull_loco.bin") || !v->loco.read(d)) errors.push_back("hull_loco.bin cannot be read"); v->loco.arrange(); if (!get("hull_mail.bin") || !v->mail.read(d)) errors.push_back("hull_mail.bin cannot be read"); v->mail.arrange();
    if (!get("waters.bin") || !v->water.read(d)) errors.push_back("waters.bin cannot be read"); tell(.55);
    // the trees of boxes are made now, by several threads: later many readers use them at once
    { std::vector<const Block*> all; for (const Hull* h : {&v->world, &v->coach, &v->loco, &v->mail}) for (const Block& b : h->blocks) all.push_back(&b); std::size_t next = 0, done = 0; std::mutex lock; const auto work = [&](bool tells) { for (;;) { std::size_t i; { std::lock_guard<std::mutex> g(lock); if (next >= all.size()) return; i = next++; } all[i]->grow(); { std::lock_guard<std::mutex> g(lock); ++done; } if (tells && (i & 15) == 0) tell(.55 + .4 * static_cast<double>(done) / static_cast<double>(all.size())); } }; std::vector<std::thread> w; for (int k = 0; k < 3; ++k) w.emplace_back(work, false); work(true); for (auto& t : w) t.join(); }
    v->story.read_story(text("story.txt")); for (int c = 1; c <= 7; ++c) v->story.read_talk(text("c" + std::to_string(c) + ".talk")); v->story.read_talk(text("village.talk")); v->story.read_moods(text("moods.txt")); v->letters = text("letters.txt"); { Story mail; read_letters(v->letters, mail); v->story.read_voices(text("voices.txt"), &mail); } for (const auto& e : v->story.errors) errors.push_back("story: " + e);
    if (!v->places.read(text("places.txt"), [&](const std::string& n) { return v->line(n); }, &v->world)) for (const auto& e : v->places.errors) errors.push_back(e); if (!v->things.read(text("things.txt"))) for (const auto& e : v->things.errors) errors.push_back(e); d.clear(); if (files && files("version.txt", d)) v->edition.read(std::string(d.begin(), d.end())); tell(1); return v;
}

}  // namespace gl
