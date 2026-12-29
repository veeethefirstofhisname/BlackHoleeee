// The people whom the computer plays: Mira, Tomas and Aylin, who go with the first player when no friend has their part, and everybody else of the story.
// Every computer moves them by itself from what it knows of the first player. So nothing of this goes through the network, and nothing of it changes the game.
// They do not push and are not pushed: they walk where the player has walked, so they never get stuck, and stand where there is room.
#pragma once
#include "gl_crowd.h"
#include "gl_play.h"
#include "gl_village.h"

namespace gl {

/// where somebody of the story is: in which chapters, from when on and until when (conditions as in story.txt, "" always). The first line that fits counts.
/// where: "with" goes along with the first player | "at PLACE" | "in VEHICLE" sits in it | "beside VEHICLE" stands where he got out of it | "walk:ROUND" goes his round through the village (gl_village.h; -1 or 1 behind it: two side by side) | "engine" drives the train, stands in its cab or walks ahead of it.
/// act: stand or sit, and what he does with his hands meanwhile (a movement of gl_body.h)
struct Station { const char *who, *model, *chapters, *from, *until, *where, *act; };
inline const std::vector<Station>& stations() {
    static const std::vector<Station> f{
        {"mira", "mira", "c1", "", "c1_ask", "at mira", "sit"}, {"mira", "mira", "c1 c2 c3 c4 c5 c6 c7", "", "", "with", "stand"},
        {"tomas", "tomas", "c1", "c1_ask", "", "with", "stand"}, {"tomas", "tomas", "c2 c4 c5 c6 c7", "", "", "with", "stand"},
        {"aylin", "aylin", "c2", "c2_photo", "c2_stand", "at aylin", "stand"}, {"aylin", "aylin", "c2", "c2_stand", "", "with", "stand"}, {"aylin", "aylin", "c3 c4 c5 c6 c7", "", "", "with", "stand"},
        {"beat", "driver", "c7", "", "c7_beat", "at beat_gate", "stand"}, {"beat", "driver", "c7", "c7_beat", "", "with", "stand"}, {"beat", "driver", "c2", "", "c2_arrive", "with", "stand"}, {"beat", "driver", "c1 c2 c3 c4 c5 c6 letters", "", "", "engine", "drive"},
        {"luca", "luca", "c1 letters", "", "", "at boy", "sit sit_window"}, {"conductor", "conductor", "c1 letters", "", "", "at conductor", "stand"}, {"conductor", "conductor", "c2", "", "c2_photo", "at conductor_platform", "stand"},
        {"martin", "grauholz", "c2", "", "c2_photo", "at martin", "stand"}, {"martin", "grauholz", "c7", "c7_couple", "", "at martin_bridge", "stand"},
        {"klara", "klara", "c2 c3 c4 letters", "", "", "at klara", "stand"}, {"klara", "klara", "c7", "c7_couple", "", "at klara_bridge", "stand"},
        {"nelly", "nelly", "c2 c3 c4 letters", "", "", "at nelly", "sit"}, {"nelly", "nelly", "c7", "", "", "at nelly_bridge", "stand"},
        {"ruedi", "ruedi", "c2", "", "", "at ruedi", "stand"}, {"ruedi", "ruedi", "c3", "", "c3_drive", "at ruedi", "stand"}, {"ruedi", "ruedi", "c3", "c3_drive", "c3_pickup", "with", "stand"}, {"ruedi", "ruedi", "c3", "c3_pickup", "c3_back", "in blue_car", "sit"}, {"ruedi", "ruedi", "c3", "c3_back", "", "beside blue_car", "stand"}, {"ruedi", "ruedi", "c4", "", "", "at ruedi_cafe", "sit"}, {"ruedi", "ruedi", "c7", "c7_couple", "", "at ruedi_bridge", "stand"},
        {"sepp", "sepp", "c5", "", "has:jeep_key", "at sepp", "stand"}, {"sepp", "sepp", "c5", "", "c5_up", "in green_car", "sit"}, {"sepp", "sepp", "c5 c6", "c5_up", "", "beside green_car", "stand"}, {"sepp", "sepp", "c7", "c7_couple", "", "at sepp_bridge", "stand"},
        {"kobel", "kobel", "c7", "c7_couple", "", "at kobel", "stand arms_crossed"}, {"old_man", "old_man", "letters", "", "", "at coach_seat_far", "sit"},
        // the open valley: whoever gets one of the twenty four letters
        {"ruedi", "ruedi", "letters", "", "", "at ruedi", "stand"}, {"sepp", "sepp", "letters", "", "", "at sepp_farm", "stand"}, {"tomas", "tomas", "letters", "", "", "at tomas_platform", "stand"}, {"aylin", "aylin", "letters", "", "", "at aylin_letters", "stand"},
        {"mira", "mira", "letters", "", "", "at mira_letters", "stand"}, {"martin", "grauholz", "letters", "", "", "at martin_hotel", "stand"}, {"hess", "hess", "letters", "", "", "at hess", "sit"}, {"gina", "gina", "letters", "", "", "at gina", "stand"},
        {"frei", "frei", "letters", "", "", "at frei", "stand"}, {"amsler", "amsler", "letters", "", "", "at amsler", "stand"}, {"vreni", "vreni", "letters", "", "", "at vreni", "stand"}, {"vogt", "vogt", "letters", "", "", "at vogt", "stand"},
        {"bieri", "bieri", "letters", "", "", "at bieri", "stand"}, {"lauber", "lauber", "letters", "", "", "at lauber", "stand"}, {"aldo", "aldo", "letters", "", "", "at aldo", "stand"}, {"demir", "demir", "letters", "", "", "at demir", "stand"},
        {"marta", "marta", "letters", "", "", "at marta", "stand"}, {"rosa", "rosa", "letters", "", "", "at rosa", "stand"}, {"ueli", "ueli", "letters", "", "", "at ueli", "stand"}, {"ueli", "ueli", "c7", "c7_couple", "", "at ueli_bridge", "stand"},
        {"band_1", "band_1", "letters", "", "", "at band_1", "stand"}, {"band_1", "band_1", "c7", "c7_couple", "", "at band_1_bridge", "stand"}, {"band_2", "band_2", "letters", "", "", "at band_2", "stand"}, {"band_2", "band_2", "c7", "c7_couple", "", "at band_2_bridge", "stand"}, {"band_3", "band_3", "letters", "", "", "at band_3", "stand"}, {"band_3", "band_3", "c7", "c7_couple", "", "at band_3_bridge", "stand"}, {"band_4", "band_4", "letters", "", "", "at band_4", "stand"}, {"band_4", "band_4", "c7", "c7_couple", "", "at band_4_bridge", "stand"}, {"band_5", "band_5", "letters", "", "", "at band_5", "stand"}, {"band_5", "band_5", "c7", "c7_couple", "", "at band_5_bridge", "stand"}, {"band_6", "band_6", "letters", "", "", "at band_6", "stand"}, {"band_6", "band_6", "c7", "c7_couple", "", "at band_6_bridge", "stand"}, {"band_7", "band_7", "letters", "", "", "at band_7", "stand"}, {"band_7", "band_7", "c7", "c7_couple", "", "at band_7_bridge", "stand"}, {"egli", "egli", "letters", "", "", "in lake_boat", "sit"},
        {"rosmarie", "rosmarie", "letters", "", "", "at rosmarie", "stand"},
        // guests on the platform in the morning, and half the village at the bridge in the evening
        {"crowd_1", "guest_1", "c2", "", "c2_photo", "at waiting_1", "stand"}, {"crowd_2", "guest_2", "c2", "", "c2_photo", "at waiting_2", "stand"}, {"crowd_3", "woman_1", "c2", "", "c2_photo", "at waiting_3", "stand"},
        {"cafe_1", "guest_3", "c2 c3 c4 letters", "", "", "at cafe_guest_1", "sit"}, {"cafe_2", "guest_4", "c2 c3 c4 letters", "", "", "at cafe_guest_2", "sit"},
        {"crowd_1", "guest_1", "c7", "c7_couple", "", "at crowd_1", "stand"}, {"crowd_2", "guest_2", "c7", "c7_couple", "", "at crowd_2", "stand"}, {"crowd_3", "woman_1", "c7", "c7_couple", "", "at crowd_3", "stand"}, {"crowd_4", "man_1", "c7", "c7_couple", "", "at crowd_4", "stand"}, {"crowd_5", "old_man", "c7", "c7_couple", "", "at crowd_5", "stand"},
        {"crowd_6", "guest_3", "c7", "c7_couple", "", "at crowd_6", "stand"}, {"crowd_7", "guest_4", "c7", "c7_couple", "", "at crowd_7", "stand"}, {"crowd_8", "conductor", "c7", "c7_couple", "", "at crowd_8", "stand"}, {"crowd_9", "luca", "c7", "c7_couple", "", "at crowd_9", "stand"}, {"crowd_10", "bus_driver", "c7", "c7_couple", "", "at crowd_10", "stand"},
        // the village lives: those who get a letter later are seen here before, and people on holiday
        {"gina", "gina", "c2 c3 c5", "", "", "walk:baker", "stand"}, {"vreni", "vreni", "c2 c3", "", "", "walk:garden", "stand"}, {"vogt", "vogt", "c3 c5", "", "", "walk:bench_vogt", "stand"},
        {"lauber", "lauber", "c3 c5", "", "", "walk:bench_lauber", "stand"}, {"aldo", "aldo", "c2 c5", "", "", "walk:ball", "stand"}, {"ueli", "ueli", "c2 c3", "", "", "walk:band", "stand"},
        {"rosmarie", "rosmarie", "c3 c5", "", "", "walk:church", "stand"}, {"demir", "demir", "c2 c5", "", "", "walk:bus", "stand"}, {"amsler", "amsler", "c2 c3", "", "", "walk:yard", "stand"},
        {"egli", "egli", "c2", "", "", "walk:nets", "stand"}, {"marta", "marta", "c3", "", "", "walk:visit", "stand"}, {"bieri", "bieri", "c5", "", "", "walk:old_boat", "stand"},
        {"rosa", "rosa", "c3", "", "", "walk:honey", "stand"}, {"frei", "frei", "c5", "", "", "walk:guard", "stand"}, {"hess", "hess", "c5", "", "", "walk:heart", "stand"},
        {"villager_1", "villager_1", "c3 c5 letters", "", "", "walk:holiday:-1", "stand"}, {"villager_2", "villager_2", "c3 c5 letters", "", "", "walk:holiday:1", "stand"}, {"villager_3", "villager_3", "c2 letters", "", "", "walk:hiker", "stand"},
        {"villager_4", "villager_4", "c2 c3 c4 letters", "", "", "walk:mother", "stand"}, {"villager_5", "villager_5", "c3 letters", "", "", "walk:girl", "stand"}, {"villager_6", "villager_6", "c2 letters", "", "", "walk:jogger", "stand"},
        {"villager_7", "villager_7", "c2 c4 letters", "", "", "walk:workman", "stand"}, {"villager_8", "villager_8", "c3 c5 letters", "", "", "walk:sun_hat", "stand"}, {"crowd_1", "guest_1", "c5 letters", "", "", "walk:friends:-1", "stand"},
        {"crowd_2", "guest_2", "c5 letters", "", "", "walk:friends:1", "stand"}};
    return f;
}
/// steps that need two: a friend goes to the other place and helps, when no other player is there
struct Second { const char *step, *who, *here, *there, *doing; double aside; };
inline const std::vector<Second>& seconds() { static const std::vector<Second> f{{"c5_door", "tomas", "door_wheel", "door_wheel", "turn_wheel", .75}, {"c6_levers", "tomas", "gate_lever_a", "gate_lever_b", "pull_lever", .45}, {"c6_levers", "tomas", "gate_lever_b", "gate_lever_a", "pull_lever", .45}}; return f; }

/// a place in a vehicle for somebody who comes along. seat: its number in the sheet, -1: a place that players do not have. high: of the seat above the feet
struct Berth { V3 at; double yaw = 0; bool stands = false; V3 door; int seat = -1; double high = .46; };
inline double seat_height(const RideSheet& c, int seat) { return seat >= 0 && static_cast<std::size_t>(seat) < c.seats.size() ? c.seats[static_cast<std::size_t>(seat)].high : .46; }
inline std::vector<Berth> berths(int r, const V3& near_to) {
    const RideSheet& c = Play::sheet(r); std::vector<Berth> o; if (c.seats.size() < 2) return o;
    const auto seat = [&](std::size_t k) { const Seat& s = c.seats[k]; o.push_back({s.at, s.yaw, s.stands, s.door, static_cast<int>(k), seat_height(c, static_cast<int>(k))}); };
    const auto more = [&](const V3& at, double yaw, bool stands, std::size_t like, double high = -1) { o.push_back({at, yaw, stands, c.seats[like].door, -1, high < 0 ? seat_height(c, static_cast<int>(like)) : high}); };
    if (c.kind == RideKind::Engine) { if (near_to.y >= 0) { seat(1); seat(2); more({.92, 4.20, 1.36}, -.35, true, 1); more({.05, 3.35, 1.36}, 0, true, 1); more({-.05, 2.60, 1.36}, 0, true, 1); } else { seat(3); seat(4); more({0, -3.95, 1.36}, kPi, true, 3); more({.05, -3.20, 1.36}, kPi, true, 3); more({-.05, -2.50, 1.36}, kPi, true, 3); } return o; }
    if (c.kind == RideKind::Boat) { seat(1); seat(3); seat(2); return o; }
    if (c.kind == RideKind::Car && c.name != "post_bus") { for (std::size_t k = 1; k < c.seats.size(); ++k) seat(k); return o; }
    std::vector<std::pair<double, std::size_t>> n; for (std::size_t k = c.kind == RideKind::Car ? 1 : 0; k < c.seats.size(); ++k) n.emplace_back(std::abs(c.seats[k].at.y - near_to.y) + .4 * std::abs(c.seats[k].at.x - near_to.x), k); std::sort(n.begin(), n.end()); for (std::size_t i = 0; i < n.size() && i < 12; ++i) seat(n[i].second); return o;
}

/// one of these people
struct Extra {
    std::string who; const Station* job = nullptr; bool here = false, sits = false, drives = false; Stand s; double high = .46;                               // s: as for a player; sits and high instead of s.seat, which stays -1
    double legs = 0, v = 0, phase = 0, wait = 0, lost = 0, dodge = 0, aside = 0; const char* doing = "";                                                                              // legs: metres walked; wait, lost: seconds; dodge: seconds for which he stays beside the way of a car, on the side `aside` of it
    bool on_path = false; double m = 0, side = 0, room = 0, look = 0; int round = -1, berth = -1, berth_in = -1; bool slot = false, turns = false, low = false, lamp = false; int stage = 0; double home = 0; std::string job_of; V3 to; village::Rover rove;             // on the path of the first player: metre and how far beside it; slot: a place near the player
};

struct Company {
    struct Crumb { int ride = -1; V3 at; double m = 0; bool air = false; };
    std::deque<Crumb> path; std::vector<Extra> people; std::vector<Plot::Voice> voices; std::map<int, std::pair<std::string, double>> since; std::map<std::string, std::pair<int, double>> faces; std::map<int, std::pair<V3, V3>> flow;            // since: when a line of a conversation began; flow: speed of a vehicle and how it changes, for the push
    Crowd crowd;                                                                                                        // the village at the end of the bridge
    double rest = 0, now = 0, out_at = -1; int round = 0, followers = 0; bool settled = false, dark = true, known = false; Stand was; Crumb rest_at; std::string talk, chapter; View eye; const Second* post = nullptr;

    // ------------------------------------------------------------------ where things are
    static V3 valley(const Play& p, int ride, const V3& at) { Pose q; return ride >= 0 && p.pose(ride, q) ? from_ride(q, at) : at; }
    static V3 into(const Play& p, int ride, const V3& w) { Pose q; return ride >= 0 && p.pose(ride, q) ? to_ride(q, w) : w; }
    static double heading(const Play& p, int ride) { Pose q; return ride >= 0 && p.pose(ride, q) ? Play::heading(q) : 0; }
    static V3 feet_of(const Play& p, const Extra& e) { return valley(p, e.s.ride, e.s.at); }
    static double head_height(const Extra& e) { return e.sits ? e.high + (e.high < .12 ? .765 : .80) : e.s.act == Act::Crouch ? 1.05 : e.s.act == Act::Swim ? 1.5 : 1.62; }
    static void change_ride(const Play& p, Extra& e, int ride) { if (e.s.ride == ride) return; const V3 w = feet_of(p, e); const double y = e.s.yaw + heading(p, e.s.ride); e.s.ride = ride; e.s.at = into(p, ride, w); e.s.yaw = std::remainder(y - heading(p, ride), 2 * kPi); }
    /// does a closed gate or a door of the story stand between two places?
    static bool behind(const Play& p, const V3& a, const V3& b) {
        for (const MovingBox& k : p.boxes) { if (k.id != -2) continue; const V3 u = to_ride(k.at, a), d = to_ride(k.at, b) - u; double lo = 0, hi = 1; bool hit = true; for (const auto& q : {V3(u.x, d.x, k.half.x), V3(u.y, d.y, k.half.y), V3(u.z, d.z, k.half.z)}) { if (std::abs(q.y) < 1e-9) { hit = hit && std::abs(q.x) < q.z; continue; } const double s = (-q.z - q.x) / q.y, t = (q.z - q.x) / q.y; lo = std::max(lo, std::min(s, t)); hi = std::min(hi, std::max(s, t)); } if (hit && lo < hi) return true; }
        return false;
    }
    /// is this place in the picture of this computer?
    bool seen(const Play& p, const V3& w, double most = 150) const {
        if (dark) return false; const V3 d = w + V3(0, 0, 1) - eye.at; const double n = length(d); if (n < 1.2) return true; if (n > most) return false; const V3 f(std::sin(eye.yaw) * std::cos(eye.pitch), std::cos(eye.yaw) * std::cos(eye.pitch), std::sin(eye.pitch));
        if (dot(d, f) < n * .45 || behind(p, eye.at, w + V3(0, 0, 1.3))) return false; return p.v->world.free(eye.at, w + V3(0, 0, 1.55)) || p.v->world.free(eye.at, w + V3(0, 0, .8));
    }
    /// the head of somebody, in the valley. who: a name of the story, "you" is the first player
    bool head(const Play& p, const std::string& who, V3& w) const {
        for (int i = 0; i < kPlayers; ++i) { const Person& q = p.people[static_cast<std::size_t>(i)]; if (q.here && ((who == "you" && (q.part < 0 ? i : q.part) == 0) || (!q.role.empty() && q.role == who) || (who.size() == 8 && who.compare(0, 7, "player_") == 0 && who[7] - '0' == i))) { w = i == p.me ? p.eye() : p.world(q.s, Play::above(q.s)); return true; } }
        if (who == "bus_driver") { const int r = ride_number("post_bus"); Pose c; if (!p.pose(r, c)) return false; const Seat& k = Play::sheet(r).seats[0]; w = from_ride(c, k.at + V3(0, k.ahead, k.eye)); return true; }          // he belongs to the traffic, not to these people
        for (const Extra& e : people) if (e.here && e.who == who) { w = valley(p, e.s.ride, e.s.at + V3(0, 0, head_height(e))); return true; } return false;
    }

    // ------------------------------------------------------------------ who is needed where
    static bool fits(const char* list, const std::string& w) { std::istringstream f(list); std::string q; while (f >> q) if (q == w) return true; return false; }
    static bool holds(const StoryState& s, const char* c) { return Story::all(s, gl::words(c)); }
    /// what the story has reached, for the places of the people: a step whose conversation is still going on is not over yet, so whoever talks stays where he is
    StoryState reached; std::string telling; long version = -1;
    void reach(const Play& p) {
        std::string t; for (const Plot::Voice& v : voices) t += ' ' + v.line.substr(0, v.line.find('.')) + ' '; const long n = static_cast<long>(p.plot.version()); if (t == telling && n == version) return; telling = t; version = n; reached = p.plot.now(); if (t.empty()) return;
        for (const Chapter& c : p.v->story.chapters) for (const Step& q : c.steps) for (const std::string& k : q.act) if (k.compare(0, 4, "say ") == 0 && t.find(' ' + trim(k.substr(4)) + ' ') != std::string::npos) reached.done.erase(q.id);
    }
    /// who comes into the story with a conversation is there as soon as it begins
    const Station* job(const Play& p, const std::string& who) const { const Station* j = job(p, who, reached); return j || telling.empty() || std::none_of(voices.begin(), voices.end(), [&](const Plot::Voice& v) { return v.others.count(who) > 0; }) ? j : job(p, who, p.plot.now()); }
    static const Station* job(const Play& p, const std::string& who, const StoryState& s) {
        for (const Person& q : p.people) if (q.here && q.role == who) return nullptr; const auto played = [&](const char* m) { return std::strncmp(m, "guest_", 6) == 0 && cast::holder(p, m[6] - '1' + 4) >= 0; }; const std::string c = p.plot.chapter().empty() ? "letters" : p.plot.chapter();
        for (const Station& f : stations()) if (who == f.who && fits(f.chapters, c) && (std::strncmp(f.where, "at band_", 8) != 0 || c != "letters" || village::rehearses(p)) && (!*f.from || holds(s, f.from)) && !(*f.until && holds(s, f.until))) return played(f.model) ? nullptr : &f; return nullptr;
    }

    // ------------------------------------------------------------------ once per picture
    void move(const Play& p, const View& view, double dt) {
        if (people.empty()) for (const Station& f : stations()) { bool twice = false; for (const Extra& e : people) twice = twice || e.who == f.who; if (!twice) { Extra e; e.who = f.who; e.phase = 3.7 * static_cast<double>(people.size()); people.push_back(e); } }
        eye = view; now = p.clock; const Person& h = p.people[0]; if (!h.here) return; listen(p); reach(p); dark = p.black > .95 || !known;
        if (!known || (was.ride == h.s.ride ? length(h.s.at - was.at) > 2.5 + 30 * dt : length(p.world(h.s) - p.world(was)) > 6)) { path.clear(); settled = false; ++round; } known = true; was = h.s; trail(p, h.s, dt);
        int n = 0; for (Extra& e : people) { const Station* const before = e.job; e.job = job(p, e.who); if (!e.job && before && e.here && p.plot.chapter() == "letters" && std::strncmp(before->where, "at band_", 8) == 0 && seen(p, feet_of(p, e))) e.job = before; if (e.job && std::strcmp(e.job->where, "with") == 0) ++n; } if (n != followers) { followers = n; ++round; }
        { V3 her; const bool speaks = std::any_of(voices.begin(), voices.end(), [](const Plot::Voice& v) { return !v.waits && !v.aside; }), she = std::any_of(voices.begin(), voices.end(), [](const Plot::Voice& v) { return v.who == "nelly"; }) && head(p, "nelly", her); crowd.move(p, speaks, she, her, dt); }
        chapter = p.plot.chapter(); post = nullptr; for (const Second& q : seconds()) { if (!open(p, q.step)) continue; const Spot *a = p.v->places.find(q.here), *b = p.v->places.find(q.there); if (!a || !b || a->planned || b->planned) continue; const V3 w = p.world(h.s), x = valley(p, ride_number(a->in), a->at), y = valley(p, ride_number(b->in), b->at); if (length(w - x) < 7 && length(w - x) <= length(w - y) + .01) { post = &q; break; } }
        int k = 0; for (Extra& e : people) {
            e.doing = ""; e.lamp = false; if (e.job && e.job_of != e.job->where) { e.job_of = e.job->where; e.stage = 0; e.wait = 0; if (std::strncmp(e.job->where, "walk:", 5) != 0) e.rove = village::Rover(); } if (!e.job) { if (e.here && (!seen(p, feet_of(p, e)) || (e.wait += dt) > 20)) { e.here = false; e.wait = 0; } continue; }
            const std::vector<std::string> w = village::job(e.job->where); if (e.dodge > 0) { e.dodge -= dt; if (e.here && !e.sits && e.s.ride < 0) { k += w[0] == "with"; halt(p, e, dt); continue; } }
            if (w[0] == "with") follow(p, e, k++, dt); else if (w[0] == "engine") engine(p, e, dt); else if (w[0] == "in") ride_along(p, e, ride_number(w[1]), k, dt); else if (w[0] == "beside") get_out(p, e, ride_number(w[1]), dt); else if (w[0] == "walk") village::step(*this, p, e, w, dt); else stand_at(p, e, w[1], dt);
            const char* act = std::strchr(e.job->act, ' '); if (e.here && e.v < .1 && !*e.doing) e.doing = crowd.does(e.who); if (act && !*e.doing && e.here && e.v < .1) e.doing = act + 1; if (asked(e.who)) e.doing = "";
        }
        for (Extra& e : people) if (e.here && e.job && !e.sits && e.v < (e.rove.active && asked(e.who) ? .5 : .1) && !e.drives) face(p, e, dt);
        p.folk.clear(); for (const Extra& e : people) if (e.job) { Facts::Folk f; f.who = e.who; if (e.s.ride >= 0) f.in = Play::sheet(e.s.ride).name; f.at = e.s.at + V3(0, 0, head_height(e)); f.here = e.here; f.free = e.here && idle(e); p.folk.push_back(f); }
    }
    /// a player has said hello to him: he stands still, looks at him and has his hands free
    bool asked(const std::string& who) const { for (const Plot::Voice& v : voices) if (v.aside && v.others.count(who)) return true; return false; }
    /// has nothing to do that is more important than an answer: does not drive, sits in no car, runs from nothing, is not on the road, is not just sitting down, not in the rain on his way to the next roof, not at the telephone or with the lamp ahead of the train
    bool idle(const Extra& e) const {
        if (e.drives || e.dodge > 0 || e.lamp || e.s.act == Act::Swim || e.s.act == Act::Fall || (post && e.who == post->who) || (std::strcmp(e.job->where, "engine") == 0 && (e.stage == 1 || e.stage == 2))) return false; if (e.s.ride >= 0) { const RideKind k = Play::sheet(e.s.ride).kind; if (k != RideKind::Coach && k != RideKind::Engine) return false; }
        const village::Rover& r = e.rove; return std::strncmp(e.job->where, "walk:", 5) != 0 || (r.active && village::idle(r));
    }
    static bool open(const Play& p, const char* step) { for (const Step* s : p.v->story.open(p.plot.now())) if (s->id == step) return true; return false; }
    /// which conversations are going on, and when their present line began
    void listen(const Play& p) {
        voices = p.plot.voices(); std::map<int, std::pair<std::string, double>> n; std::string first; for (const Plot::Voice& v : voices) { const auto i = since.find(v.chat); n[v.chat] = i != since.end() && i->second.first == v.line + v.who ? i->second : std::make_pair(v.line + v.who, now); if (first.empty() && !v.aside && (v.all || std::find(v.people.begin(), v.people.end(), 0) != v.people.end())) first = std::to_string(v.chat); }
        since.swap(n); if (first != talk) { talk = first; ++round; }
        for (const Plot::Voice& v : voices) { for (const std::string& o : v.others) { const auto i = faces.find(o); if (i != faces.end()) i->second.second = now; } if (!v.who.empty()) faces[v.who] = {p.plot.mood(v.line), now}; }
    }
    const Plot::Voice* voice() const { for (const Plot::Voice& v : voices) if (std::to_string(v.chat) == talk) return &v; return nullptr; }

    // ------------------------------------------------------------------ the way of the first player
    void trail(const Play& p, const Stand& s, double dt) {
        if (s.seat >= 0) { rest = 0; settled = false; return; } rest = s.speed > .25 || s.act == Act::Fall ? 0 : rest + dt; Crumb c; c.ride = s.ride; c.at = s.at; c.air = s.act == Act::Fall;
        if (rest > (talk.empty() ? .7 : .2) && (!settled || c.ride != rest_at.ride || length(c.at - rest_at.at) > .9)) { settled = true; rest_at = c; ++round; } if (settled && (c.ride != rest_at.ride || length(c.at - rest_at.at) > 1.6)) settled = false;
        if (path.empty()) { path.push_back(c); return; } const Crumb& l = path.back(); const double d = l.ride == c.ride ? length(c.at - l.at) : length(valley(p, c.ride, c.at) - valley(p, l.ride, l.at)); if (d > 4.5) { path.clear(); path.push_back(c); return; }
        if (d > .3 || l.ride != c.ride) { c.m = l.m + std::max(d, .01); path.push_back(c); if (path.size() > 700) path.pop_front(); }
    }
    /// the place at this metre of the way; yaw: its direction, speed: 1 where the player was in the air
    Stand on(const Play& p, double m) const {
        Stand o; if (path.size() < 2) { if (!path.empty()) { o.ride = path.back().ride; o.at = path.back().at; } return o; }
        const auto i = std::upper_bound(path.begin(), path.end(), m, [](double x, const Crumb& c) { return x < c.m; }); std::size_t k = static_cast<std::size_t>(i - path.begin()); k = std::min(k > 0 ? k - 1 : 0, path.size() - 2); const Crumb &a = path[k], &b = path[k + 1]; const double u = clamp((m - a.m) / std::max(b.m - a.m, 1e-6), 0, 1);
        o.speed = a.air || b.air ? 1 : 0; if (a.ride == b.ride) { o.ride = a.ride; o.at = lerp(a.at, b.at, u); o.yaw = yaw_of(b.at - a.at); return o; }
        o.ride = u < .5 ? a.ride : b.ride; const V3 x = into(p, o.ride, valley(p, a.ride, a.at)), y = into(p, o.ride, valley(p, b.ride, b.at)); o.at = lerp(x, y, u); o.yaw = yaw_of(y - x); return o;
    }
    /// the metre of the way that is nearest to a place in the valley, not farther back than this
    double nearest(const Play& p, const V3& w, double back, double& far) const { double best = 1e18, m = path.empty() ? 0 : path.back().m; for (std::size_t i = path.size(); i-- > 0;) { if (path.back().m - path[i].m > back) break; const double d = length(valley(p, path[i].ride, path[i].at) - w); if (d < best - .01) { best = d; m = path[i].m; } } far = best; return m; }

    // ------------------------------------------------------------------ walking
    static void turn(Extra& e, double yaw, double most) { e.s.yaw = std::remainder(e.s.yaw + clamp(turn_between(e.s.yaw, yaw), -most, most), 2 * kPi); }
    void feet(const Play& p, Extra& e, double line, bool air, double dt) const {
        air = air && e.v > .3;
        double z = line; bool swims = false; if (e.s.ride >= 0) z = Play::sheet(e.s.ride).floor; else { V3 g; const bool ok = p.ground({e.s.at.x, e.s.at.y, line + .15}, .9, g); if (ok && !(air && g.z < line - .35 && std::abs(g.z - e.s.at.z) > .75)) z = g.z; else if (air) z = line - .15; const WaterLook w = p.water({e.s.at.x, e.s.at.y, z}); if (w.surface - z > 1.25 && w.surface - z < 60) { swims = true; z = w.surface - 1.42; } }
        const double d = z - e.s.at.z, most = (2.4 + e.v) * dt; e.s.at.z += std::abs(d) > 1.5 ? d : clamp(d, -most * 1.3, most); if ((e.look -= dt) < 0) { e.look = .25; e.low = e.s.ride < 0 && p.v->world.ray(e.s.at + V3(0, 0, .5), {0, 0, 1}, 1.3).ok; }
        e.s.speed = e.v; e.s.act = swims ? Act::Swim : e.low ? Act::Crouch : e.v > 2.4 ? Act::Run : e.v > .12 ? Act::Walk : Act::Stand;
    }
    /// nobody lets himself be run over: two quick steps out of the way of a car, or out from under one that rolls slowly
    void make_way(const Play& p, double dt) {
        for (Extra& e : people) {
            if (!e.here || e.sits || e.s.ride >= 0) continue;
            for (const MovingBox& b : p.boxes) {
                const double v_ = length(b.speed); if (b.id < 0 || v_ < .5 || length(b.at.at - e.s.at) > b.half.y + 4 + 1.2 * v_) continue; const V3 q = to_ride(b.at, e.s.at + V3(0, 0, .9)); if (std::abs(q.z) > b.half.z + .7) continue; const double dir = dot(b.speed, b.at.forward) < 0 ? -1 : 1, ahead = dir * q.y - b.half.y, room_ = b.half.x + .5 - std::abs(q.x);
                if (room_ < -.8 || ahead > .5 + 1.2 * v_ || dir * q.y < -b.half.y - .3) continue; if (e.dodge <= 0) e.aside = 0; e.dodge = .4; if (room_ <= 0) continue; const bool in = ahead < .3; const double most = in ? std::max(4.5, v_ * .8) : 4.5;
                const double way = e.aside != 0 ? e.aside : q.x < 0 ? -1 : 1, fast = std::max(4.5, v_ * 1.2);
                for (int k = 0; k < 5; ++k) {                    // to the nearer side, to the other one; in a narrow place slantwise ahead of it, or just away from it
                    const double aside = k == 4 ? 0 : k % 2 ? -way : way; V3 to = b.at.left * -aside + b.at.forward * (k < 2 ? 0 : k == 4 ? dir : dir * 1.4); to.z = 0; to = unit(to); const double go = std::min(k > 1 ? fast * dt : aside * q.x < 0 && std::abs(q.x) > .1 ? 2 * b.half.x : room_, (k > 1 ? fast : most) * dt); V3 g; if (!p.v->world.free(e.s.at + V3(0, 0, .8), e.s.at + V3(0, 0, .8) + to * (go + .3)) || !p.ground(e.s.at + to * go, .7, g)) continue; if (k < 4) e.aside = aside;                    // he keeps to the side that was free: else he would step to and fro on the spot
                    e.s.at = g; e.v = std::max(e.v, 1.2); e.s.speed = e.v; e.s.act = Act::Run; break;
                }
            }
        }
    }
    void halt(const Play& p, Extra& e, double dt) const { e.v = towards(e.v, 0, dt * 5); feet(p, e, e.s.at.z, false, dt); }
    /// straight to a place in the same vehicle or in the valley. true: there
    bool walk(const Play& p, Extra& e, const V3& t, double most, double dt) const {
        const V3 d(t.x - e.s.at.x, t.y - e.s.at.y, 0); const double n = length(d); if (n < .06) { halt(p, e, dt); return true; } const double want = std::min(most, n * 2.2 + .25); e.v = towards(e.v, want, dt * (want > e.v ? 3 : 6)); const double q = std::min(e.v * dt, n); e.s.at += d * (q / n); e.legs += q; turn(e, yaw_of(d), 7 * dt); const double line = e.s.at.z + (t.z - e.s.at.z) * q / n; feet(p, e, line, false, dt); return n - q < .06;
    }
    /// can one walk from one place in the valley to another one, straight on?
    static bool clear(const Play& p, const V3& a, const V3& b) {
        const V3 u(0, 0, 1); if (!p.v->world.free(a + u * .5, b + u * .5) || !p.v->world.free(a + u * 1.35, b + u * 1.35)) return false; const double n = std::hypot(b.x - a.x, b.y - a.y); const int k = static_cast<int>(n / .55); double z = a.z; for (int i = 1; i <= k; ++i) { V3 g; const V3 q = lerp(a, b, static_cast<double>(i) / (k + 1)); if (!p.ground({q.x, q.y, z + .1}, .75, g) || std::abs(g.z - z) > .48) return false; z = g.z; } return std::abs(b.z - z) < .5;
    }
    bool crowded(const Play& p, const Extra* self, const V3& w, double most) const {
        for (const Extra& o : people) if (&o != self && o.here && ((o.slot && !o.on_path && length(valley(p, o.s.ride, o.to) - w) < most) || (o.v < .2 && length(feet_of(p, o) - w) < most))) return true;
        for (int i = 0; i < kPlayers; ++i) { const Person& q = p.people[static_cast<std::size_t>(i)]; if (q.here && length(p.world(q.s) - w) < most) return true; } return false;
    }
    /// a place near the first player: while friends talk in front of him to both sides, otherwise beside and behind
    bool find_slot(const Play& p, const Extra& e, V3& out) const {
        const Stand& h = p.people[0].s; double best = 1e9; const V3 me = feet_of(p, e);
        if (h.ride >= 0) { const RideSheet& c = Play::sheet(h.ride); for (const double y : {1.0, -1.0, 1.75, -1.75, 2.5, -2.5, 3.3, -3.3}) { const V3 q(0, h.at.y + y, c.floor); if (std::abs(q.y) > c.end - .9) continue; const V3 w = valley(p, h.ride, q); if (crowded(p, &e, w, .68)) continue; const double k = length(w - me) + .4 * std::abs(y); if (k < best) { best = k; out = q; } } return best < 1e8; }
        const Plot::Voice* t = voice(); V3 other; bool stranger = false; if (t) for (const std::string& n : t->others) { const Station* j = job(p, n); V3 w; if (j && std::strcmp(j->where, "with") != 0 && head(p, n, w) && length(w - h.at) < 12) { stranger = true; other = w; } }
        for (const double r : {1.5, 2.0, 2.6}) for (int i = 0; i < 16; ++i) {
            const double a = std::remainder(i * kPi / 8 + kPi / 16, 2 * kPi), d = std::abs(a); double k = t && !stranger ? (d < .5 ? 3 : d < 1.4 ? 0 : d < 2.1 ? .8 : 2) : (d < .7 ? 4 : d < 1.2 ? .8 : d < 2.5 ? 0 : .6); const V3 w = h.at + yaw_forward(h.yaw + a) * r; V3 g; if (stranger && std::abs(turn_between(yaw_of(w - h.at), yaw_of(other - h.at))) < .5) k += 4; k += .5 * r; if (k > best) continue;
            if (!p.ground({w.x, w.y, h.at.z + .1}, .8, g) || std::abs(g.z - h.at.z) > .5 || p.water(g).surface - g.z > .3) continue; k += .55 * length(g - me); if (k > best || crowded(p, &e, g, .85) || !p.roomy(g) || !clear(p, h.at, g)) continue; best = k; out = g;
        }
        return best < 1e8;
    }

    // ------------------------------------------------------------------ appearing
    void put(const Play& p, Extra& e, int ride, const V3& at, double yaw, bool sit = false) const { e.here = true; e.sits = e.on_path = e.slot = e.low = false; e.drives = false; e.berth = e.berth_in = -1; e.v = e.lost = e.wait = e.side = 0; e.round = -1; e.s = Stand(); e.s.ride = ride; e.s.at = at; e.s.yaw = yaw; if (ride < 0) { V3 g; if (sit ? p.ground(at, .3, g) : p.ground(at + V3(0, 0, .15), 1, g)) e.s.at = g; } }          // sit: the floor under the chair, not the chair
    void appear(const Play& p, Extra& e, int k) {
        const Stand& h = p.people[0].s; V3 t; e.here = true; if (find_slot(p, e, t)) { put(p, e, h.ride, t, h.yaw); e.slot = true; e.to = e.s.at; e.round = round; return; }
        if (path.size() > 1) { const Stand q = on(p, path.back().m - 1.4 - 1.05 * k); put(p, e, q.ride, q.at, q.yaw); return; } V3 g; put(p, e, h.ride, h.ride < 0 && p.free_place(h.at, k + 1, g) ? g : h.at, h.yaw);
    }
    /// comes back into the picture from behind, where nobody looks
    bool from_behind(const Play& p, Extra& e, int k, double least) const {
        const Stand& h = p.people[0].s; if (h.ride >= 0) { const int up = p.next_coach(h.ride, true), i = p.rail.index(h.ride); const bool front = i == 1 ? up <= 0 || p.rail.ride[static_cast<std::size_t>(up)] == 0 : up >= 0 && up < i; const double y = front ? Play::sheet(h.ride).end - 1.1 : 1.1 - Play::sheet(h.ride).end; put(p, e, h.ride, {0, y, Play::sheet(h.ride).floor}, front ? kPi : 0); return true; }
        if (path.size() > 1) for (double m = path.back().m - least - k; m > path.front().m && m > path.back().m - 22; m -= 1.5) { const Stand q = on(p, m); if (q.ride == h.ride && q.speed < .5 && !seen(p, valley(p, q.ride, q.at))) { put(p, e, q.ride, q.at, q.yaw); return true; } }
        for (int i = 0; i < 24; ++i) { const double a = eye.yaw + kPi + (i % 2 ? 1 : -1) * (i / 6) * .45 + .1 * k, r = least + 1.6 * (i % 6); V3 g; const V3 w = h.at + yaw_forward(a) * r; if (p.ground({w.x, w.y, h.at.z + .4}, 2, g) && p.roomy(g) && !seen(p, g) && p.water(g).surface < g.z + .2 && clear(p, g, h.at)) { put(p, e, -1, g, a + kPi); return true; } } return false;
    }

    // ------------------------------------------------------------------ in vehicles
    bool berth_free(const Play& p, const Extra& e, int r, const Berth& b) const {
        if (keeps_free(p, e, r, b.at)) return false;
        for (const Person& q : p.people) if (q.here && q.s.ride == r && length(q.s.at - b.at) < .42) return false; if (b.seat >= 0 && Play::sheet(r).kind == RideKind::Coach && p.taken(r, b.seat)) return false; if (Play::sheet(r).kind == RideKind::Coach && r == 1 && length(b.at - V3(.52, 2.945, 1.02)) < .3 && e.who != "mira") return false;
        for (const Extra& o : people) if (&o != &e && o.here && ((o.s.ride == r && (o.sits || o.berth_in == r) && length(o.s.at - b.at) < .40) || (o.berth_in == r && length(o.to - b.at) < .40))) return false; return true;
    }
    /// the back seat of somebody of the story, whose place in front a player has taken: the friends of the computer leave it to him
    static bool keeps_free(const Play& p, const Extra& e, int r, const V3& at) { const mates::Kept* const k = mates::kept(p, r); if (!k || !e.job || std::strcmp(e.job->where, "with") != 0) return false; const auto& s = Play::sheet(r).seats; if (length(at - s[static_cast<std::size_t>(k->seat)].at) > .3) return false; for (const Person& q : p.people) if (q.here && q.s.ride == r && q.s.seat == 1) return true; return false; }
    /// gets into a vehicle: walks to its door first, if that is near
    void board(const Play& p, Extra& e, int r, double dt) {
        Pose c; if (r < 0 || !p.pose(r, c)) return; const Stand& h = p.people[0].s; std::vector<Berth> b = berths(r, h.ride == r ? h.at : V3()); if (b.empty()) return; const auto fits_ = [&](int i) { return i >= 0 && static_cast<std::size_t>(i) < b.size() && berth_free(p, e, r, b[static_cast<std::size_t>(i)]); };
        if (e.berth_in == r && (e.sits || e.s.ride == r) && e.wait < 0) { for (const Person& q : p.people) if (q.here && q.s.ride == r && length(q.s.at - e.s.at) < .42) { e.berth_in = -1; break; } if (keeps_free(p, e, r, e.s.at)) e.berth_in = -1; if (e.berth_in == r) return; }          // sits already, and nobody has taken the place
        const std::string in_ = "in " + Play::sheet(r).name; const bool mine = in_ == e.job->where, kept = !mine && std::any_of(people.begin(), people.end(), [&](const Extra& o) { return o.job && in_ == o.job->where; });
        int k = -1; for (int i = kept ? 1 : 0; i < static_cast<int>(b.size()) && k < 0; ++i) if (fits_(i)) k = i; if (k < 0) { if (e.s.ride < 0) halt(p, e, dt); else if (e.s.ride != r || e.sits) { V3 g; if (e.s.ride >= 0 && way_out(p, e, g)) put(p, e, -1, g, 0); } return; } const Berth& t = b[static_cast<std::size_t>(k)]; if (e.wait < 0) e.wait = 0; e.wait += dt; const V3 door = from_ride(c, t.door), me = feet_of(p, e); const double far = std::hypot(door.x - me.x, door.y - me.y);
        const bool in = e.s.ride == r || dark || p.speed(r) > .5 || e.wait > 7 || far < .8 || far > 16 || Play::sheet(r).kind == RideKind::Coach || (Play::sheet(r).kind == RideKind::Engine && e.s.ride >= 0) || !clear(p, me, V3(door.x, door.y, me.z)); if (!in) { change_ride(p, e, -1); walk(p, e, {door.x, door.y, me.z}, 1.6 + .4 * e.wait, dt); return; }
        const bool quiet = dark; put(p, e, r, t.at, t.yaw); e.sits = !t.stands; e.high = t.high; e.berth_in = r; e.to = t.at; e.wait = -1; e.s.act = e.sits ? Act::Sit : Act::Stand; (void)quiet;
    }
    /// rides along with the first player: goes with him to the vehicle and gets in when he does
    void ride_along(const Play& p, Extra& e, int r, int k, double dt) {
        const Stand& h = p.people[0].s; Pose c; if (r < 0 || !p.pose(r, c)) return; if (std::strcmp(e.job->chapters, "letters") == 0) { board(p, e, r, dt); return; }          // the fisherman of the open valley belongs into his boat and goes with nobody
        if (!e.here && !dark) if (const Spot* q = p.v->places.find(e.who)) if (q->in.empty() && length(q->at - p.world(h)) < 60) put(p, e, -1, q->at, q->yaw);
        bool in = false; for (const Person& q : p.people) in = in || (q.here && q.s.ride == r);          // with several cars the first player may sit in another one
        if (in || (e.here && e.s.ride < 0 && length(c.at - feet_of(p, e)) < 5)) board(p, e, r, dt); else if (!(e.here && e.s.ride == r)) follow(p, e, k, dt);
    }
    /// a place on the ground beside the vehicle in which one sits
    bool way_out(const Play& p, const Extra& e, V3& g) const { const int r = e.s.ride; const RideSheet& c = Play::sheet(r); int k = -1; double best = 1e9; for (std::size_t i = 0; i < c.seats.size(); ++i) { const double d = std::abs(c.seats[i].at.x - e.s.at.x) * 2 + std::abs(c.seats[i].at.y - e.s.at.y); if (d < best) { best = d; k = static_cast<int>(i); } } if (k < 0 || !p.beside(r, k, g)) return false; V3 q; for (int i = 0; i < 6 && crowded(p, &e, g, .6); ++i) if (p.free_place(g, i + 1, q) && !crowded(p, &e, q, .6)) { g = q; break; } return true; }
    /// has come along in a vehicle and stays where he gets out of it
    void get_out(const Play& p, Extra& e, int r, double dt) {
        if (r < 0) return; if (!e.here) { Pose c; if (!p.pose(r, c)) return; put(p, e, r, berths(r, {}).front().at, 0); e.sits = true; } if (e.s.ride < 0) { halt(p, e, dt); return; } const Stand& h = p.people[0].s; if (p.speed(r) > .3) { e.wait = 0; return; } if ((e.wait = std::max(e.wait, 0.) + dt) < 1.4 && !dark) return; V3 g; if (way_out(p, e, g)) { const double y = yaw_of(p.world(h) - g); put(p, e, -1, g, y); }
    }
    /// Beat Gerber drives the train. In the first chapter he goes to the telephone on the mast, stands beside whoever has the lever, and walks ahead of the engine with his lamp through the tunnel; at the lake he greets on the platform
    void engine(const Play& p, Extra& e, double dt) {
        const auto done = [&](const char* q) { return reached.done.count(q) > 0; }; const std::string& ch = p.plot.chapter(); const bool c1 = ch == "c1", talks = std::any_of(voices.begin(), voices.end(), [](const Plot::Voice& v) { return v.others.count("beat") > 0; }); Pose c; if (!p.pose(0, c)) { e.here = false; return; }
        const auto in_cab = [&] { put(p, e, 0, {.42, 4.55, 1.36}, 0); e.berth_in = 0; e.to = e.s.at; e.wait = -1; e.stage = 0; }; const auto door = [&](int k) { V3 g; return p.beside(0, k, g) ? g : from_ride(c, Play::sheet(0).seats[static_cast<std::size_t>(k)].door); };
        // at the telephone on the mast
        const Spot* m = p.v->places.find("mast_telephone"); if (c1 && p.on.count("beat mast_telephone") && !done("c1_order") && m) {
            const double from = p.rail.t.x - 2, to = p.rail.line().nearest(m->at) + .4, sd = p.rail.uphill ? -1.8 : 1.8; if (e.stage != 1) { put(p, e, -1, door(1), e.s.yaw); e.stage = 1; out_at = now; e.m = from; } const bool back = now - out_at > 14; const double d = (back ? from : to) - e.m, want = std::min(1.75, std::abs(d) * 2 + .1); e.v = towards(e.v, std::abs(d) < .05 ? 0 : want, dt * 3);
            const double q = std::min(e.v * dt, std::abs(d)) * (d < 0 ? -1 : 1); e.m += q; e.legs += std::abs(q); const Pose r = p.rail.line().pose(e.m); const V3 w = r.at - r.left * sd; V3 g; e.s.ride = -1; e.s.at = w - V3(0, 0, .3); if (p.ground(w, .7, g)) e.s.at.z = g.z; e.s.speed = e.v; e.s.act = e.v > .12 ? Act::Walk : Act::Stand;
            const double y = yaw_of(r.forward); if (e.v > .1) turn(e, d < 0 ? y + kPi : y, 5 * dt); else if (!back) { turn(e, y + (sd > 0 ? kPi / 2 : -kPi / 2), 3 * dt); e.doing = "phone"; } return;
        }
        // ahead of the engine: beside the track until he is well in front, then between the rails
        const double front = p.rail.t.x, dir = p.rail.uphill ? -1 : 1; if (c1 && done("c1_order") && ((!done("c1_wall") && (!talks || e.stage == 2)) || (e.stage == 2 && (talks || e.m - front > 1)))) {
            const bool home = done("c1_wall") && !talks, moves = std::abs(p.rail.t.speed) > .3; if (e.stage != 2) { const V3 g = door(1); put(p, e, -1, g, e.s.yaw); e.stage = 2; e.m = front - 1.9; e.side = 1.8; }
            const double gap = e.m - front; if ((home && (gap < 1.2 || moves)) || gap < -9) { in_cab(); return; } const double want = home ? -1.6 : clamp(std::abs(p.rail.t.speed) + (15 - gap) * .5, 0, moves ? 4.6 : 2.0); e.v = towards(e.v, std::abs(want) < .15 ? 0 : std::abs(want), dt * 2.5); const double q = e.v * dt * (want < 0 ? -1 : 1); e.m += q; e.legs += std::abs(q);
            e.side = towards(e.side, gap > 7.5 && !home ? .15 : 1.8, dt * .8); const Pose r = p.rail.line().pose(e.m); const V3 w = r.at - r.left * (e.side * dir); V3 g; e.s.ride = -1; e.s.at = w - V3(0, 0, .2); if (p.ground(w + V3(0, 0, .3), 1.6, g)) e.s.at.z = g.z; const double y = yaw_of(r.forward); if (e.v > .1) turn(e, want < 0 ? y + kPi : y, 4 * dt); e.s.speed = e.v; e.s.act = e.v > 2.4 ? Act::Run : e.v > .12 ? Act::Walk : Act::Stand; e.lamp = true; e.here = true; e.sits = e.drives = false; return;
        }
        // the first minutes on the platform by the lake
        if (ch == "c2" && !dark && e.here && e.s.ride < 0 && std::abs(p.rail.t.speed) < .1 && !(p.rail.leaves() >= 0 && p.rail.leaves() < 3) && p.rail.t.x > 4400 && e.stage != 4) {
            if (e.stage != 3) { e.stage = 3; e.lost = 0; e.home = e.s.yaw; e.on_path = e.slot = false; } if (talks || (e.lost += dt) < 6) { halt(p, e, dt); return; } const V3 t = door(0), a(e.s.at.x, t.y, 0); if (walk(p, e, std::abs(e.s.at.y - t.y) > .25 && std::abs(e.s.at.x - t.x) > 2 ? V3(e.s.at.x + (t.x > e.s.at.x ? 1.2 : -1.2), a.y, e.s.at.z) : V3(t.x, t.y, e.s.at.z), 1.55, dt) || std::hypot(t.x - e.s.at.x, t.y - e.s.at.y) < .5) e.stage = 4; return;
        }
        const bool taken = p.rail.driver >= 0 || (c1 && done("c1_order")); bool seat = !taken; for (const Person& q : p.people) if (q.here && q.s.ride == 0 && q.s.seat == 0) seat = false;
        if (seat) { const Seat& q = Play::sheet(0).seats[0]; if (!e.drives || e.s.ride != 0) { put(p, e, 0, q.at, q.yaw); e.sits = e.drives = true; e.high = seat_height(Play::sheet(0), 0); e.s.act = Act::Drive; } return; }
        if (e.drives || e.s.ride != 0 || !e.here) in_cab(); board(p, e, 0, dt);
    }

    // ------------------------------------------------------------------ at a place
    void stand_at(const Play& p, Extra& e, const std::string& place, double dt) {
        const Spot* q = p.v->places.find(place); if (!q || q->planned) { e.here = false; return; } const bool sit = std::strncmp(e.job->act, "sit", 3) == 0; e.home = q->yaw;
        if (!q->in.empty()) { const int r = ride_number(q->in); Pose c; if (r < 0 || !p.pose(r, c)) { e.here = false; return; } if (!e.here || e.s.ride != r || length(e.s.at - q->at) > .05) { put(p, e, r, q->at, q->yaw); e.sits = sit; e.high = seat_height(Play::sheet(r), 1); e.s.act = sit ? Act::Sit : Act::Stand; } return; }
        const V3 w = q->at; const double far = e.here ? length(feet_of(p, e) - w) : 1e9; if (far > .12 && (e.sits || e.s.ride >= 0 || far > 45 || !clear(p, e.s.at, w))) { if (!e.here || !seen(p, feet_of(p, e)) || e.wait > 8) { if (!seen(p, w) || e.wait > 8) { put(p, e, -1, w, q->yaw, sit); e.sits = sit; e.high = .46; e.s.act = sit ? Act::Sit : Act::Stand; return; } } e.wait += dt; return; }
        if (e.sits) return; if (far > .12) { walk(p, e, w, 1.35, dt); return; } halt(p, e, dt); if (sit) { put(p, e, -1, w, q->yaw, true); e.sits = true; e.high = .46; e.s.act = Act::Sit; }
    }

    // ------------------------------------------------------------------ going along
    void follow(const Play& p, Extra& e, int k, double dt) {
        const Stand& h = p.people[0].s; if (h.act == Act::Swim && e.s.ride < 0 && e.here && !e.sits) { halt(p, e, dt); if (length(feet_of(p, e) - p.world(h)) < 60) return; }
        if (!e.here) { if (dark || path.empty()) { if (h.seat >= 0) { put(p, e, h.ride, h.at, h.yaw); board(p, e, h.ride, dt); } else appear(p, e, k); return; } if (!from_behind(p, e, k, 7) && (e.wait += dt) < 6) return; if (!e.here) appear(p, e, k); }
        if (h.seat >= 0 && h.ride >= 0) { if (e.s.ride >= 0 && e.s.ride != h.ride && e.sits) { V3 g; if (way_out(p, e, g)) put(p, e, -1, g, 0); } board(p, e, h.ride, dt); return; }
        if (e.sits || (e.berth_in >= 0 && e.s.ride >= 0)) {
            const int r = e.s.ride; if (h.ride == r) { const double y = e.s.yaw, z = Play::sheet(r).floor; bool ok = false; for (const double u : {0., .75, -.75, 1.5, -1.5}) { const V3 q(0, e.s.at.y + u, z); if (std::abs(q.y) < Play::sheet(r).end - .8 && !crowded(p, &e, valley(p, r, q), .62)) { put(p, e, r, q, y); ok = true; break; } } if (!ok && (e.wait = std::max(e.wait, 0.) + dt) < 3) return; if (!ok) put(p, e, r, V3(0, e.s.at.y, z), y); } else { e.wait = std::max(e.wait, 0.) + dt; if (!dark && (e.wait < .5 + .7 * k || p.speed(r) > .4) && e.wait < 9) return; V3 g; if (length(feet_of(p, e) - p.world(h)) < 25 && way_out(p, e, g)) put(p, e, -1, g, yaw_of(p.world(h) - g)); else { appear(p, e, k); return; } }
        }
        e.berth_in = -1; const V3 me = feet_of(p, e), he = p.world(h); const double far = length(me - he); const bool gone = far > 45 || (e.s.ride >= 0 && h.ride < 0 && p.speed(e.s.ride) > .6) || (e.s.ride < 0 && h.ride >= 0 && p.speed(h.ride) > .6); e.lost = gone ? e.lost + dt : 0;
        if ((dark && far > 5) || e.lost > 9) { appear(p, e, k); return; } if (e.lost > .3 && !seen(p, me) && from_behind(p, e, k, 4)) return;
        // helps where two are needed
        if (post && e.who == post->who) if (const Spot* q = p.v->places.find(post->there)) { const V3 w = valley(p, ride_number(q->in), q->at); V3 t; bool ok = false; for (int i = 0; i < 12 && !ok; ++i) { const double a = yaw_of(he - w) + (i % 2 ? 1 : -1) * ((i + 1) / 2) * .5 + (post->here == std::string(post->there) ? 1.1 : 0); V3 g; const V3 x = w + yaw_forward(a) * post->aside; ok = p.ground({x.x, x.y, w.z - .6}, 1.5, g) && p.roomy(g); if (ok) t = g; } if (ok) { if (walk(p, e, t, 1.7, dt)) { turn(e, yaw_of(w - e.s.at), 4 * dt); if (!p.plot.alone().empty()) e.doing = post->doing; } e.on_path = e.slot = false; e.round = -1; return; } }
        if (settled) {
            if (e.round != round) { e.round = round; V3 t; const bool was_ok = e.slot && !e.on_path && e.s.ride == h.ride && length(valley(p, h.ride, e.to) - he) < 2.8 && length(valley(p, h.ride, e.to) - he) > 1; e.slot = was_ok && talk.empty() ? true : find_slot(p, e, t); if (e.slot && !(was_ok && talk.empty())) e.to = t; }
            if (e.slot && e.s.ride == h.ride && (h.ride >= 0 || clear(p, e.s.at, e.to))) { e.on_path = false; if (length(e.to - e.s.at) > .35 || e.v > .05) walk(p, e, e.to, far > 6 ? 3 : 1.35, dt); else halt(p, e, dt); return; }
        } else e.slot = false;
        if (!e.on_path && h.ride < 0 && e.s.ride < 0 && far < .8 && h.speed > .2) { const V3 d = yaw_forward(h.yaw), l(-d.y, d.x, 0); const V3 q = me + l * ((dot(me - he, l) >= 0 ? 1 : -1) * .45); if (p.roomy(q) && clear(p, me, q)) { walk(p, e, q, 1.5, dt); return; } }
        // on the way that the player has gone
        if (path.empty()) { halt(p, e, dt); return; } const double goal = path.back().m - 1.45 - 1.05 * k;
        if (!e.on_path) {
            double d = 0; const double m = nearest(p, me, 16, d); if (goal <= m + .05 && d < 3) { halt(p, e, dt); return; } if (d < .32) { e.on_path = true; e.m = m; e.side = 0; }
            else { const Stand q = on(p, std::max(m, std::min(goal, m + std::min(1.4, d)))); const V3 t = valley(p, q.ride, q.at); if (q.ride != e.s.ride && d < .9) change_ride(p, e, q.ride); walk(p, e, into(p, e.s.ride, t), d > 4 ? 3.6 : 1.7, dt); return; }
        }
        const double gap = goal - e.m, want = gap < .06 ? 0 : gap > 3 ? clamp(h.speed + .5 * (gap - 3) + .8, 1.6, 4.7) : clamp(gap * 1.2 + .1, 0, std::max(1.5, h.speed * 1.1 + .3)); e.v = towards(e.v, want, dt * (want > e.v ? 3.2 : 4.5)); if (gap < 0) e.v = towards(e.v, 0, dt * 6);
        const double q_ = std::min(e.v * dt, std::max(gap, 0.)); e.m += q_; e.legs += q_; const Stand q = on(p, e.m); if (q.ride != e.s.ride) change_ride(p, e, q.ride);
        if ((e.room -= dt) < 0) { e.room = .22; e.to = V3(); const double w = k == 0 ? -.55 : k == 1 ? .6 : -.15; if (q.ride < 0 && q.speed < .5) for (const double u : {1., .5}) { bool ok = true; for (int i = 0; i < 4 && ok; ++i) { const Stand n = on(p, std::min(e.m + .45 * i, path.back().m)); const V3 x = n.at + V3(std::cos(n.yaw), -std::sin(n.yaw), 0) * (w * u); V3 g; ok = n.ride < 0 && p.ground({x.x, x.y, n.at.z + .1}, .7, g) && std::abs(g.z - n.at.z) < .3 && p.roomy(g) && p.v->world.free(n.at + V3(0, 0, 1), g + V3(0, 0, 1)); } if (ok) { e.to.x = w * u; break; } } }
        { const double b = q.ride < 0 ? e.to.x : 0; e.side = towards(e.side, b, dt * (std::abs(b) < std::abs(e.side) ? 2.2 : .5)); } const V3 t = q.at + V3(std::cos(q.yaw), -std::sin(q.yaw), 0) * e.side; e.s.at.x = t.x; e.s.at.y = t.y; if (e.v > .1) turn(e, q.yaw, 6 * dt); feet(p, e, q.at.z, q.speed > .5, dt);
    }

    // ------------------------------------------------------------------ whom one looks at
    /// the point that somebody looks at. true: there is one. speaks: it is he who speaks now; hears: he takes part in a conversation
    bool focus(const Play& p, const std::string& who, const V3& my_head, V3& w, bool& speaks, bool& hears) const {
        speaks = hears = false; for (const Plot::Voice& v : voices) {
            const bool in = v.others.count(who) > 0; V3 s; const bool there = !v.who.empty() && head(p, v.who, s); if (!in && !(there && length(s - my_head) < (v.aside ? 4 : 9) && (!v.aside || who == "mira" || who == "tomas" || who == "aylin"))) continue;          // small talk concerns nobody else in the street, only the friends listen
            if (v.who == who) { speaks = true; if (!v.to.empty() && v.to != who && head(p, v.to, w) && length(w - my_head) < 40) return true; return who != "you" && head(p, "you", w); }
            hears = true; if (there && length(s - my_head) < 40) { w = s; return true; } if (v.waits && who != "you" && head(p, "you", w)) return true;
        }
        if (crowd.looks(who, my_head, w)) return true;
        for (const Extra& o : people) if (o.who == who && o.here && !o.rove.active && signs::near_by(p, my_head, o.job && std::strcmp(o.job->where, "with") == 0, w)) return true;          // somebody near makes a sign
        for (const Extra& o : people) if (o.who == who && o.here && o.rove.active && o.rove.looks) { w = o.rove.look; return true; }
        const Person& h = p.people[0]; if (!h.here || who == "you") return false; const V3 e = h.s.ride >= 0 || p.me != 0 ? p.world(h.s, Play::above(h.s)) : p.eye(), d = my_head - e, l = p.look(h.s); const double n = length(d); if (n < 5 && n > .2 && dot(d, l) > n * .94) { w = e; return true; } return false;
    }
    /// somebody waves: only one of the village waves back, the nearest one who walks or stands
    bool answers_wave(const Play& p, const std::string& who, const V3& w) const { int by = -1; V3 q; if (!signs::near_by(p, w + V3(.3, 0, 0), false, q, &by) || by < 0 || p.signs.now[static_cast<std::size_t>(by)] != signs::Wave) return false; const Extra* best = nullptr; double least = signs::kSees; for (const Extra& e : people) if (e.here && e.rove.active && !e.sits) { const double d = length(e.s.at + V3(0, 0, 1.5) - w); if (d < least) { least = d; best = &e; } } return best && best->who == who; }
    /// somebody who has no part in the story looks back now and then when a player looks at him from near by
    bool glance(const Play& p, const V3& my_head, std::uint64_t key, V3& w) const { if (std::fmod(now * .13 + static_cast<double>(key % 97) * .377, 1) > .55) return false; for (const Person& h : p.people) { if (!h.here) continue; const V3 e = p.world(h.s, Play::above(h.s)), d = my_head - e; const double n = length(d); if (n > .3 && n < 4.5 && dot(d, p.look(h.s)) > n * .965) { w = e; return true; } } return false; }
    void face(const Play& p, Extra& e, double dt) const {
        V3 w; bool speaks, hears; const V3 my = valley(p, e.s.ride, e.s.at + V3(0, 0, head_height(e))); if (*e.doing) return; if (!focus(p, e.who, my, w, speaks, hears)) { e.turns = false; if (std::strncmp(e.job->where, "at ", 3) == 0 || e.stage == 3 || (e.rove.active && e.rove.now.halt >= 0)) turn(e, e.home, 1.3 * dt); return; } const V3 d = into(p, e.s.ride, w) - e.s.at; if (std::hypot(d.x, d.y) < .3) return; const double y = yaw_of(d), a = std::abs(turn_between(e.s.yaw, y)); if (a > .7) e.turns = true; if (e.turns) { turn(e, y, 2.6 * dt); if (a < .15) e.turns = false; }
    }
    /// the face somebody makes: that of his last line, as long as the conversation goes on and a little longer
    int mood_of(const std::string& who) const { const auto i = faces.find(who); return i == faces.end() || now - i->second.second > 4 ? 0 : i->second.first; }
    double said_for(int chat) const { const auto i = since.find(chat); return i == since.end() ? 0 : std::max(0., now - i->second.second); }
};

}  // namespace gl
