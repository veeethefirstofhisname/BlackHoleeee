// The keys: one table of everything that the hands can do, with its name on the keyboard and on the gamepad, and the lessons that tell a key in the moment when it is needed for the first time.
// The rules write an action in curly brackets, "{sand}". Only the screen knows which device is in the hand and turns it into the name of the key (plain, pieces).
// What somebody has learned belongs to his computer (GameUserSettings.ini), not to the saved game, and never goes over the net.
//   a new key      one line in actions(), and Hands gets its field. core/test/test_teach.cpp says what is missing
//   a new lesson   one line in lessons(), its situation in Teach::holds(), its key in Teach::does()
#pragma once
#include "gl_play.h"

namespace gl {
namespace teach {

/// id: the word in the brackets. part: where it counts and stands on the page "Keys": 0 on foot, 1 train, 2 car, 3 boat, 4 everywhere. field: what it fills in gl::Hands. keys, pad: names on the keyboard and on the gamepad, several keys with | between them. says: the words on the page, nothing: it does not stand there
struct Action { const char *id; int part; const char *field, *keys, *pad, *says; };
inline const std::vector<Action>& actions() {
    static const std::vector<Action> a{
        {"walk", 0, "ahead side", "W|A|S|D", "Left stick", "Walk, swim"}, {"look", 0, "yaw pitch", "Mouse", "Right stick", "Look around"}, {"run", 0, "run", "Shift", "Left stick pressed", "Run, held"}, {"jump", 0, "jump", "Space", "RB", "Jump"}, {"crouch", 0, "crouch", "C", "LB", "Crouch, held"},
        {"use", 0, "use", "E", "A", "Use, talk, get in"}, {"back", 0, "back", "Q", "B", "Get out, stand up"}, {"lamp", 0, "lamps", "F", "X", "Hand lamp"}, {"sign", 0, "sign", "T", "D-pad right", "Point, held: other signs"}, {"photo", 0, "photo", "N", "D-pad left", "Camera for photographs"}, {"watch", 0, "watch", "Z", "D-pad up", "Look at the watch"},
        {"gas", 1, "ahead gas lever", "W", "RT", "More power"}, {"brake", 1, "ahead brake lever", "S", "LT", "Less power, then the electric brake"}, {"lever", 1, "lever", "+|-", "RB|LB", "The same with fine steps"}, {"air_lever", 1, "air", ",|.", "Left stick", "Air brake off and on"}, {"air_off", 1, "air", ",", "Left stick up", ""}, {"air", 1, "air", ".", "Left stick down", ""},
        {"stop", 1, "hand_brake", "Space", "D-pad down", "Full air brake, held"}, {"sand", 1, "sand", "X", "D-pad left", "Sand on the rails, held"}, {"change", 1, "change", "R", "D-pad right", "Other direction, when it stands"}, {"emergency", 1, "emergency", "B", "LB|RB", "Emergency brake, held"}, {"train_horn", 1, "horn", "H", "D-pad up", "Horn"},
        {"go", 2, "ahead gas", "W", "RT", "Gas"}, {"slow", 2, "ahead brake", "S", "LT", "Brake, then backward"}, {"steer", 2, "side steer", "A|D", "Left stick", "Steer"}, {"hand_brake", 2, "hand_brake", "Space", "RB", "Hand brake, held"}, {"lights", 2, "lamps", "F", "X", "Lamps"}, {"horn", 2, "horn", "H", "D-pad up", "Horn"},
        {"boat_go", 3, "ahead gas", "W", "RT", "Gas"}, {"boat_slow", 3, "ahead brake", "S", "LT", "Backward"}, {"boat_steer", 3, "side steer", "A|D", "Left stick", "Steer"}, {"bail", 3, "hand_brake", "Space", "RB", "Bail water out, held"},
        {"camera", 4, "camera", "V", "Y", "See the vehicle from outside"}, {"behind", 4, "behind", "Middle mouse button", "Right stick pressed", "Look back in a seat, held"}, {"map", 4, "map", "M", "View", "Map"}, {"journal", 4, "journal", "J", "View, held", "Journal"}, {"next", 4, "next", "Enter", "A", "Go on in a conversation"}, {"answer", 4, "answer", "1 to 9", "D-pad", "Choose an answer"}, {"pause", 4, "", "Esc", "Menu", "Pause"}, {"part", 4, "pick", "Up|Down", "D-pad", ""}};
    return a;
}
inline const Action* action(const std::string& id) { for (const Action& a : actions()) if (id == a.id) return &a; return nullptr; }
/// the names of the keys of an action, one after the other. An unknown word is its own name
inline std::vector<std::string> caps(const std::string& id, bool pad) {
    const Action* const a = action(id); std::vector<std::string> o; if (!a) { o.push_back(id); return o; } std::istringstream f(pad ? a->pad : a->keys); std::string w; while (std::getline(f, w, '|')) o.push_back(w); return o;
}
/// a text for reading: "less power, or {sand} for sand" becomes "less power, or X for sand". Signs that nobody sees in a sentence are written out
inline std::string plain(const std::string& text, bool pad) {
    std::string o; for (std::size_t i = 0; i < text.size();) { const std::size_t e = text[i] == '{' ? text.find('}', i) : std::string::npos; if (e == std::string::npos) { o += text[i++]; continue; }
        std::string all; for (const std::string& c : caps(text.substr(i + 1, e - i - 1), pad)) all += (all.empty() ? "" : " ") + (c == "," ? std::string("Comma") : c == "." ? std::string("Full stop") : c); o += all; i = e + 1; } return o;
}
/// a line of keys: "E  Get in      Q  Get out" or "{gas} more power      {brake} electric brake". Six blanks between two of them; keys first, then the words. Without a key it is only a sentence
struct Piece { std::vector<std::string> keys; std::string words; };
inline std::vector<Piece> pieces(const std::string& line, bool pad) {
    static const std::string gap = "      "; std::vector<Piece> o; const auto tidy = [](const std::string& s) { const std::size_t a = s.find_first_not_of(' '), b = s.find_last_not_of(' '); return a == std::string::npos ? std::string() : s.substr(a, b - a + 1); };
    for (std::size_t i = 0; i <= line.size();) {
        std::size_t e = line.find(gap, i); if (e == std::string::npos) e = line.size(); std::string one = tidy(line.substr(i, e - i)); i = e + gap.size(); if (one.empty()) continue; Piece p;
        while (!one.empty() && one[0] == '{') { const std::size_t q = one.find('}'); if (q == std::string::npos) break; for (const std::string& c : caps(one.substr(1, q - 1), pad)) if (std::find(p.keys.begin(), p.keys.end(), c) == p.keys.end()) p.keys.push_back(c); one = tidy(one.substr(q + 1)); }
        const std::size_t two = one.find("  "); if (p.keys.empty() && two != std::string::npos && two > 0 && two < 4) { const std::string k = one.substr(0, two); p.keys = k == "E" ? caps("use", pad) : k == "Q" ? caps("back", pad) : std::vector<std::string>{k}; one = tidy(one.substr(two)); } p.words = plain(one, pad); o.push_back(p);
    } return o;
}

/// the moments in which something is told, the most urgent first. All lessons of one moment stand together in one line
enum class When : std::uint8_t { Slips, WrongWay, AirHolds, Water, Engine, Car, Boat, Backward, Dark, Blocked, First, Foot, Outside, None };
struct Lesson { const char* action; When when; const char* says; };
inline const std::vector<Lesson>& lessons() {
    static const std::vector<Lesson> l{{"sand", When::Slips, "sand on the rails"}, {"change", When::WrongWay, "drive the other way"}, {"air_off", When::AirHolds, "let the air brake go"}, {"bail", When::Water, "hold it to bail the water out"},
        {"gas", When::Engine, "more power"}, {"brake", When::Engine, "electric brake"}, {"air_lever", When::Engine, "air brake off, on"}, {"stop", When::Engine, "full air brake"},
        {"go", When::Car, "gas"}, {"slow", When::Car, "brake"}, {"steer", When::Car, "steer"}, {"hand_brake", When::Car, "hand brake"}, {"boat_go", When::Boat, "gas"}, {"boat_slow", When::Boat, "backward"}, {"boat_steer", When::Boat, "steer"},
        {"behind", When::Backward, "look back"}, {"lamp", When::Dark, "hand lamp"}, {"jump", When::Blocked, "jump"}, {"look", When::First, "look around"}, {"walk", When::Foot, "walk"}, {"run", When::Foot, "run"}, {"camera", When::Outside, "see it from outside"}};
    return l;
}

}  // namespace teach

/// what this player has learned, and what he is told now
struct Teach {
    static constexpr int kEnough = 2;                                                                   // so often somebody has to do it, then he knows it
    static constexpr double kPatience = 45;                                                             // seconds: whoever does not want to know it now is left alone until the next time
    std::map<std::string, int> known; unsigned news = 0;                                                // known: how often every action was done, up to kEnough; news: grows when there is something to write down
    std::string line;                                                                                   // "{gas} more power      {brake} electric brake", or nothing

    /// what was learned as text, and back. A text that makes no sense teaches nothing
    std::string text() const { std::string o; for (const auto& k : known) o += (o.empty() ? "" : " ") + k.first + ":" + std::to_string(k.second); return o; }
    void read(const std::string& t) { known.clear(); moment = {}; std::istringstream f(t); std::string w; while (f >> w) { const std::size_t c = w.find(':'); if (c == std::string::npos) continue; const std::string id = w.substr(0, c); for (const teach::Lesson& l : teach::lessons()) if (id == l.action) known[id] = static_cast<int>(clamp(std::atoi(w.c_str() + c + 1), 0, kEnough)); } }
    bool knows(const std::string& id) const { const auto i = known.find(id); return i != known.end() && i->second >= kEnough; }

    /// once for every picture, after the step of the rules
    void move(const Play& p, double dt) {
        using teach::When; if (dt <= 0) return; const Hands& h = p.now; turned += std::abs(h.yaw - yaw) + std::abs(h.pitch - pitch); yaw = h.yaw; pitch = h.pitch; const bool quiet = p.plot.talks(p.me) || p.plot.aside(p.me) || p.goes || p.black > .5 || p.credits() >= 0;
        const auto& all = teach::lessons(); hand.resize(all.size());
        for (std::size_t i = 0; i < all.size(); ++i) {
            Hand& g = hand[i]; const bool d = !quiet && place(p, all[i].when) && does(p, all[i].action); g.held = d ? g.held + dt : 0; g.wait = std::max(0., g.wait - dt); if (!d) { g.on = false; continue; } if ((g.on && g.held < 2.5) || g.wait > 0) continue; if (std::string(all[i].action) == "look") turned = 0; g.on = true; g.held = 0; g.wait = .3; int& n = known[all[i].action]; if (n < kEnough) { ++n; ++news; }
        }
        for (std::size_t k = 0; k < kMoments; ++k) { Moment& m = moment[k]; const bool on = !quiet && holds(p, static_cast<When>(k)); m.lasts = on ? m.lasts + dt : 0; m.gone = on ? 0 : m.gone + dt; if (m.gone > (quiet ? 1e9 : .8)) m.shown = 0; }
        std::string want; if (!quiet) for (std::size_t k = 0; k < kMoments && want.empty(); ++k) {
            const Moment& m = moment[k]; if (m.shown > kPatience || (m.shown <= 0 ? m.lasts < delay(static_cast<When>(k)) : m.gone > .8)) continue; for (const teach::Lesson& l : all) if (l.when == static_cast<When>(k) && !knows(l.action)) want += (want.empty() ? "{" : "      {") + std::string(l.action) + "} " + l.says; if (want.empty()) continue; double& w = moment[k].shown; if (w <= kPatience && w + dt > kPatience && k >= static_cast<std::size_t>(When::Engine)) for (const teach::Lesson& l : all) if (l.when == static_cast<When>(k)) { int& n = known[l.action]; if (n < kEnough) { ++n; ++news; } } w += dt; }      // seen twice for so long and not wanted: that is enough, too
        line = want;
    }

    /// is somebody where this lesson makes sense at all? There every use of the key counts, also when nothing is told
    static bool place(const Play& p, teach::When w) {
        using teach::When; const Stand& s = p.own().s; const bool seat = s.ride >= 0 && s.seat >= 0; const RideKind k = s.ride >= 0 ? Play::sheet(s.ride).kind : RideKind::Coach; const bool drives = seat && Play::sheet(s.ride).seats[static_cast<std::size_t>(s.seat)].drives;
        switch (w) {
            case When::Slips: case When::WrongWay: case When::AirHolds: case When::Engine: return drives && k == RideKind::Engine;
            case When::Water: case When::Boat: return drives && k == RideKind::Boat;
            case When::Car: return drives && k == RideKind::Car;
            case When::Backward: return drives && k != RideKind::Engine;
            case When::Dark: case When::Foot: return !seat;
            case When::Blocked: return s.ride < 0;
            case When::First: return true;
            case When::Outside: return seat;
            default: return false;
        }
    }
    /// is this the moment?
    static bool holds(const Play& p, teach::When w) {
        using teach::When; if (!place(p, w)) return false; const Stand& s = p.own().s; const Train& t = p.rail.t; const TrainHands& mine = p.own().train;
        switch (w) {
            case When::Slips: return t.slipping && std::abs(t.speed) < 6;
            case When::WrongWay: return std::abs(t.speed) < .3 && !p.rail.halt && wrong_way(p);
            case When::AirHolds: return mine.air > .1 && mine.lever > .1 && !p.now.hand_brake && !p.rail.halt;
            case When::Water: { const Machine& m = p.mach(s.ride); return m.d.boat && m.d.boat->water > 45; }
            case When::Engine: return p.rail.lent && !p.rail.halt;
            case When::Backward: { const Machine& m = p.mach(s.ride); return m.d.s && m.d.speed() < -.4; }
            case When::Dark: return !s.lamp && s.ride < 0 && s.act != Act::Swim && (p.deep > .6 || Weather::daylight(p.weather.hour) < .25);
            case When::Blocked: return p.walk.ground && !p.walk.crouched && p.now.ahead > .5 && s.speed < .3 && low_wall(p);
            case When::First: return true;
            case When::Foot: return s.ride < 0;
            case When::Outside: return p.speed(s.ride) > 3 && p.camera == 0;
            default: return true;
        }
    }
    /// seconds until something is told: nobody hears of a key that he has just found by himself
    static double delay(teach::When w) { using teach::When; switch (w) { case When::Slips: return .35; case When::WrongWay: return 1.5; case When::AirHolds: return 1.2; case When::Blocked: return .5; case When::First: return 2.5; case When::Foot: return 1.2; case When::Dark: return 2; case When::Outside: return 14; default: return .7; } }
    /// is the key of this action down now?
    bool does(const Play& p, const std::string& a) const {
        const Hands& h = p.now; const double k = h.ahead + h.gas - h.brake + h.lever;
        if (a == "gas" || a == "go" || a == "boat_go") return k > .3; if (a == "brake" || a == "slow" || a == "boat_slow") return k < -.3; if (a == "steer" || a == "boat_steer") return std::abs(h.side) > .3 || std::abs(h.steer) > .3; if (a == "stop" || a == "hand_brake" || a == "bail") return h.hand_brake;
        if (a == "air_lever") return std::abs(h.air) > .3; if (a == "air_off") return h.air < -.3; if (a == "sand") return h.sand; if (a == "change") return h.change; if (a == "behind") return h.behind; if (a == "lamp") return h.lamps; if (a == "jump") return h.jump; if (a == "run") return h.run && std::abs(h.ahead) + std::abs(h.side) > .3; if (a == "walk") return std::abs(h.ahead) + std::abs(h.side) > .3; if (a == "camera") return h.camera; if (a == "look") return turned > 1.1; return false;
    }
    /// something in the way that a jump gets over, and free air above it
    static bool low_wall(const Play& p) { const V3 f = yaw_forward(p.own().s.yaw), a = p.walk.at; return p.v->world.ray(a + V3(0, 0, .5), f, .8).ok && !p.v->world.ray(a + V3(0, 0, .85), f, 1.1).ok && !p.v->world.ray(a + V3(0, 0, 1.6), f, 1.1).ok; }
    /// does the lever for the direction point away from where the story wants the train?
    static bool wrong_way(const Play& p) {
        const int d = p.own().train.reverser; const double x = p.rail.t.x; if (d > 0 && p.rail.limit(x) < .2) return true; const Chapter* const c = p.plot.told().chapter(p.plot.now().chapter); if (!c || p.plot.over()) return false;
        for (const Step* q : p.plot.told().open(p.plot.now())) { if (q->extra) continue; for (const std::string& e : q->on) { const auto w = gl::words(e); if (w.size() < 3 || w[0] != "train" || (w[1] != "at" && w[1] != "coupled")) continue; double m = p.metre(w[2], 1e9); if (w[1] == "coupled") m = p.metre("mail_1974", 1e9); if (m > 1e8) continue; const double g = p.along(m), away = g > x ? g - x : p.rail.t.x - p.rail.t.length() - g; return away > 6 && (g > x) != (d > 0); } } return false;
    }

private:
    static constexpr std::size_t kMoments = static_cast<std::size_t>(teach::When::None);
    struct Moment { double lasts = 0, gone = 1e9, shown = 0; }; std::array<Moment, kMoments> moment{};      // lasts: seconds since it holds; gone: since it does not; shown: how long its lesson has been on the screen
    struct Hand { bool on = false; double held = 0, wait = 0; }; std::vector<Hand> hand; double yaw = 0, pitch = 0, turned = 0;
};

}  // namespace gl
