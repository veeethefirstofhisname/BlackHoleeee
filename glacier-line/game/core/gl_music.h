// The score: when which piece of music is heard. Purely local, changes nothing in the game and sends nothing to anybody: every computer
// looks at what has happened and lets its own music come and go. Two pieces at most sound together, everything fades, and most of the
// time there is silence. The recordings are made by tool/music.py. The menu plays Score::menu() by itself.
//   score.move(play, dt, somebody_speaks);   once for every picture, after Play::step
//   score.fill(show.sounds);                 adds what is to be heard now
#pragma once
#include "gl_play.h"
#include "gl_show.h"
#include "gl_village.h"

namespace gl {

struct Score {
    static const char* menu() { return "music_title"; }
    static constexpr std::uint64_t kKey = std::uint64_t{70} << 40;
    static constexpr double kLoud = .72, kDuck = .45, kBar = 1.5, kMost = .045 * 60;       // kBar: seconds of a bar of music_road and music_chase. kMost: the fastest change of a volume in a second
    /// seconds of the recordings, and whether they go on for ever (tool/music.py table compares this with the files)
    struct Piece { double length; bool loop; };
    static const std::map<std::string, Piece>& pieces() {
        static const std::map<std::string, Piece> all{{"music_title", {109.091, true}}, {"music_morning", {101.588, false}}, {"music_tunnel", {61.701, false}}, {"music_village", {95.631, false}}, {"music_road", {90, true}}, {"music_chase", {75, true}}, {"music_storm", {100, true}}, {"music_secret", {104.192, false}}, {"music_climb", {81.564, false}}, {"music_carriage", {110.305, false}}, {"music_water", {80, true}},
            {"music_bridge", {115.301, false}}, {"music_choice", {70, true}}, {"music_credits", {63.413, false}}, {"music_valley_1", {76.376, false}}, {"music_valley_2", {84.841, false}}, {"music_valley_3", {86.552, false}}, {"music_found", {5.36, false}}, {"music_band", {100, true}}};
        return all;
    }
    /// one piece that sounds now. level: how far it is faded in; as: its share of a pair that runs in the same bars (road and chase)
    struct Tune { std::string name; std::uint64_t key = 0; double age = 0, level = 0, goal = 1, up = 2, down = 4, volume = 0; bool dark = false; };

    std::vector<Tune> tunes; double band = 0; V3 band_at; bool band_plays = false; double band_age = 0;                                   // band: volume of the brass band, a sound in the world; plays: they are at it; age: seconds of the march that are over (gl_band.h)

    void move(const Play& p, double dt, bool speaking) {
        clock += dt; look(p, dt); quiet = speaking ? 0 : quiet + dt; hush = towards(hush, speaking ? 1 : 0, dt / (speaking ? .7 : 4.5));
        lit = towards(lit, p.black > .6 ? 0 : 1, dt / (p.black > .6 ? .36 : 1.6)); events(p); choose(p, dt); the_band(p, dt);
        for (Tune& t : tunes) {
            t.age += dt; const Piece& q0 = pieces().at(t.name); if (!q0.loop && t.age > q0.length - 1) { t.goal = 0; t.down = std::min(t.down, .7); } if (std::abs(t.goal - t.level) > 1e-9) t.level = towards(t.level, t.goal, dt / (t.goal > t.level ? t.up : t.down));
            const double e = .5 - .5 * std::cos(kPi * clamp(t.level, 0, 1)), want = kLoud * e * (1 - (1 - kDuck) * hush) * (t.dark ? 1 : lit); t.volume = towards(t.volume, want, kMost * dt);
        }
        tunes.erase(std::remove_if(tunes.begin(), tunes.end(), [&](const Tune& t) { const Piece& q = pieces().at(t.name); return (!q.loop && t.age > q.length) || (t.goal <= 0 && t.level <= 1e-6 && t.volume <= 1e-4 && !pair(t)); }), tunes.end());
        sounded = tunes.empty() ? sounded + dt : 0;
    }

    void fill(std::vector<Heard>& out) const {
        for (const Tune& t : tunes) { const Piece& q = pieces().at(t.name); Heard h; h.key = t.key; h.sound = t.name; h.volume = t.volume; h.loop = q.loop; h.stops = !q.loop; h.head = true; h.at = eye; h.near = 1; h.far = 5; h.from = t.age; out.push_back(h); }
        if (band > 1e-4) { Heard h; h.key = kKey + 1; h.sound = "music_band"; h.at = band_at; h.volume = band; h.near = 9; h.far = 420; h.loop = true; h.from = std::fmod(band_age, pieces().at("music_band").length); out.push_back(h); }
    }

    /// is this piece going on (and not on its way out)
    bool plays(const std::string& n) const { return std::any_of(tunes.begin(), tunes.end(), [&](const Tune& t) { return t.name == n && t.goal > 0; }); }

private:
    struct Wish { std::string piece; double left = 0; bool calm = false; };                // calm: waits until nobody speaks
    double clock = 0, quiet = 99, hush = 0, lit = 0, sounded = 0, wait = 200, again = 0, drives = 0, rests = 0, band_level = 0; std::uint64_t count = 1; unsigned version = ~0u; std::set<std::string> done; std::map<std::string, double> last; std::vector<Wish> wishes; std::string chapter, was_valley; int found = -1; bool first = true, ended = false; V3 eye; std::uint32_t dice = 20741;
    double roll() { dice = dice * 1664525u + 1013904223u; return (dice >> 8) / 16777216.; }
    static bool pair(const Tune& t) { return t.name == "music_road" || t.name == "music_chase"; }
    Tune* find(const std::string& n) { for (Tune& t : tunes) if (t.name == n) return &t; return nullptr; }
    bool has(const char* step) const { return done.count(step) > 0; }
    double since(const std::string& n) const { const auto i = last.find(n); return i == last.end() ? 1e9 : clock - i->second; }

    /// what has happened since the last look: finished steps, new clues, a new chapter
    void look(const Play& p, double dt) {
        eye = p.world(p.own().s, V3(0, 0, 1.6)); fresh.clear(); chapter_new = false; again -= dt; if (p.plot.version() == version && again > 0 && p.plot.chapter() == chapter) return;
        version = p.plot.version(); again = .5; const StoryState& s = p.plot.now(); std::vector<std::string> now; for (const std::string& d : s.done) if (!done.count(d)) now.push_back(d); const bool jumped = first || now.size() > 3 || p.plot.chapter() != chapter; done = s.done;
        const int f = s.flag("traces") + s.flag("clue") + static_cast<int>(std::count_if(s.done.begin(), s.done.end(), [](const std::string& d) { return d.compare(0, 7, "letter_") == 0; })); if (p.plot.chapter() != chapter) { chapter_new = true; chapter = p.plot.chapter(); wishes.clear(); }
        if (!jumped) fresh = now; if (found >= 0 && f > found && !first && now.size() < 4) wish("music_found", 6, false); found = f; first = false;              // who loads a saved game does not hear everything again
    }
    std::vector<std::string> fresh; bool chapter_new = false;
    bool just(const char* step) const { return std::find(fresh.begin(), fresh.end(), step) != fresh.end(); }
    void wish(const std::string& n, double most, bool calm, double pause = 100) { if (since(n) < pause || find(n)) return; for (const Wish& w : wishes) if (w.piece == n) return; wishes.push_back({n, most, calm}); }

    /// the occasions of the pieces that are heard once
    void events(const Play& p) {
        if (just("c1_watch")) wish("music_morning", 90, true); if (just("c1_order")) wish("music_morning", 90, true, 120); if (just("c1_wall") || just("c2_stand") || just("c4_sheet")) wish("music_tunnel", 12, false);
        if (just("c2_arrive")) wish("music_village", 90, true); if (just("c2_klara")) wish("music_village", 60, true, 240); if (just("c4_inside") || just("c5_behind") || (chapter_new && chapter == "c6" && !has("c6_follow"))) wish("music_secret", 60, true, 150);
        if (just("c5_walk")) wish("music_climb", 60, true); if (just("c6_follow")) wish("music_carriage", 20, false); if (just("c6_letters")) wish("music_carriage", 40, false, 160);
        if (chapter == "c7" && has("c7_couple") && !has("c7_out") && std::abs(p.rail.t.speed) > .7) wish("music_bridge", 30, false, 600);                // the lost carriage moves: the theme begins in the dark and comes out into the sun with the train
        const double c = p.credits(); if (c >= 0 && c < 30 && !ended) { wishes.clear(); for (Tune& t : tunes) t.goal = 0; if (c > 1.2 && p.black > .9) { ended = true; start("music_credits", .6, true); } } if (c < 0) ended = false;
    }

    /// a piece begins. The one that goes makes room
    Tune* start(const std::string& n, double up, bool dark = false) {
        for (Tune& t : tunes) t.goal = 0; Tune t; t.name = n; t.key = kKey + 16 + ++count; t.up = up; t.dark = dark; last[n] = clock; tunes.push_back(t); wait = 240 + 240 * roll(); return &tunes.back();
    }
    int leaving() const { int n = 0; for (const Tune& t : tunes) n += t.goal <= 0 ? 1 : 0; return n; }

    void loop(const char* n, bool on, double up, double down) {
        Tune* t = find(n); if (t) { t->down = down; if (on && t->goal <= 0 && t->level > 0) { t->goal = 1; for (Tune& o : tunes) if (&o != t) o.goal = 0; } else if (!on) t->goal = 0; last[n] = clock; } else if (on && tunes.size() < 2) start(n, up);
    }

    void choose(const Play& p, double dt) {
        const Stand& me = p.own().s; const double c = p.credits(); if (c >= 0) { if (tunes.size() > 1) for (Tune& t : tunes) if (t.name != "music_credits") t.down = std::min(t.down, 1.2); return; }
        const bool hunted = chapter == "c3" && p.silver == Play::Silver::Hunts && has("c3_pickup") && !has("c3_escape"), blue = me.ride >= 0 && Play::sheet(me.ride).name == "blue_car", moves = blue && std::abs(p.speed(me.ride)) > 4; const auto in = [&](const char* s) { return chapter == s; };
        // road and chase run together from the same bar on, only their volumes change, and only at the beginning of a bar
        if (in("c3")) {
            drives = moves ? drives + dt : std::max(0., drives - dt * .5); Tune* r = find("music_road"); Tune* h = find("music_chase");
            if (!r && !h && tunes.empty() && (hunted || (drives > 14 && !has("c3_drive") && since("music_road") > 300 && quiet > 2))) { start("music_road", 3); tunes.push_back(tunes.back()); tunes.back().name = "music_chase"; ++tunes.back().key; ++count; r = &tunes[0]; h = &tunes[1]; (hunted ? r : h)->goal = 0; r->down = h->down = 3; h->up = 2.2; rests = 0; }
            else if (!r && !h && hunted) for (Tune& t : tunes) { t.goal = 0; t.down = std::min(t.down, 2.); }
            if (r && h) {
                const double bar = std::fmod(r->age, kBar); rests = hunted ? 0 : rests + dt; const bool on = rests < (has("c3_escape") ? 34 : 90) && (blue || hunted) && !has("c3_back");
                if (bar < dt || !on) { r->goal = on && !hunted ? 1 : 0; h->goal = hunted ? 1 : 0; r->up = h->up = hunted ? 2.2 : 3; r->down = h->down = on ? 3 : 6; } last["music_road"] = clock;
                if (!on && r->level <= 1e-6 && h->level <= 1e-6 && r->volume <= 1e-4 && h->volume <= 1e-4) tunes.clear();
            }
        } else for (std::size_t i = tunes.size(); i-- > 0;) if (pair(tunes[i])) { tunes[i].goal = 0; tunes[i].down = 3; if (tunes[i].volume <= 1e-4 && tunes[i].level <= 1e-6) tunes.erase(tunes.begin() + static_cast<std::ptrdiff_t>(i)); }
        // the loops that belong to a state of the story
        const bool boat = me.ride >= 0 && Play::sheet(me.ride).kind == RideKind::Boat; const Tune* const s = find("music_storm"); const bool storm = in("c4") && boat && has("c4_aboard") && !has("c4_land") && (!has("c4_middle") || has("c4_restart")) && (s ? s->age < 190 : since("music_storm") > 80 || !last.count("music_storm")); loop("music_storm", storm, 5, 5);
        const Tune* const w = find("music_water"); const bool water = in("c6") && p.happened("water rise") && has("c6_wall") && !has("c6_levers") && (w ? w->age < 236 : since("music_water") > 45 || !last.count("music_water")) && !find("music_carriage"); if (in("c6") && p.happened("water rise") && has("c6_wall")) if (Tune* t = find("music_carriage")) { t->goal = 0; t->down = 3; } loop("music_water", water, 4, 5);
        loop("music_choice", in("c7") && has("c7_kobel") && !p.plot.over(), 6, 5);
        // near the brass band nothing else is played
        if (band > .02 && length(band_at - eye) < 130) for (Tune& t : tunes) { t.goal = 0; t.down = 6; }
        if (chapter_new) for (Tune& t : tunes) if (t.name != "music_credits" && !pair(t)) { t.goal = 0; t.down = 4; }
        // wishes: one after the other
        for (std::size_t i = 0; i < wishes.size(); ++i) {
            Wish& q = wishes[i]; q.left -= dt; if (q.left <= 0) { wishes.erase(wishes.begin() + static_cast<std::ptrdiff_t>(i)); --i; continue; } if ((q.calm && quiet < 1.4) || lit < .9) continue;
            if (q.piece == "music_found") { if (tunes.empty()) { start(q.piece, .3); wishes.erase(wishes.begin() + static_cast<std::ptrdiff_t>(i)); } break; }                                                    // two small notes never push another piece away
            if (q.calm && find("music_found")) break;                                          // first the two notes ring out
            if (tunes.size() > 1) { for (Tune& t : tunes) if (!pair(t)) { t.goal = 0; t.down = std::min(t.down, 3.); } break; } const std::string n = q.piece; wishes.erase(wishes.begin() + static_cast<std::ptrdiff_t>(i)); if (Tune* t = find("music_found")) t->down = 1; start(n, n == "music_carriage" || n == "music_bridge" ? 1.5 : 2); break;
        }
        // the open valley and long ways on foot: something far away, seldom
        const bool open_ = (in("letters") || ((in("c2") || in("c5")) && me.ride < 0)) && p.deep < .3 && p.weather.rain < .5 && band < .02; if (tunes.empty() && wishes.empty() && open_) wait -= dt;
        if (wait <= 0 && quiet > 6 && lit > .99) { std::string n; do n = "music_valley_" + std::to_string(1 + static_cast<int>(roll() * 2.999)); while (n == was_valley); was_valley = n; start(n, 4); }
    }

    /// the brass band of the village: at the end of the bridge until it stops to listen, and on the pier when it has its notes back
    void the_band(const Play& p, double dt) {
        const bool bridge = chapter == "c7" && has("c7_couple") && !p.happened("band stops"), pier = chapter == "letters" && p.plot.used("band_room") && !p.plot.telling("letter_l21") && village::rehearses(p); double near = length((p.v->places.find("bridge_end") ? p.v->places.find("bridge_end")->at : eye) - eye); for (const Person& h : p.people) if (h.here && bridge && p.v->places.find("bridge_end")) near = std::min(near, length(p.v->places.find("bridge_end")->at - p.world(h.s))); const Spot* const q = bridge || pier ? p.v->places.find(bridge ? "bridge_end" : "band_room") : nullptr;
        const Spot* const s = q && (pier || band_level > 0 || near < 120 || (last.count("music_bridge") && !plays("music_bridge") && !find("music_bridge"))) ? q : nullptr;          // on the bridge they begin when they see the train come: until then the theme has the bridge for itself
        if (s && band_level <= 0) { band_at = s->at + V3(0, 0, 1.4); band_age = 0; } band_plays = s != nullptr; band_level = towards(band_level, s ? 1 : 0, dt / (s ? 2. : 1.1)); band = towards(band, band_level * lit, kMost * dt); band_age += dt;
    }
};

}  // namespace gl
