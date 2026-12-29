// What people say to each other on a long ride, while somebody drives ("ride" in story.txt). gl_plot.h includes this file behind its Facts.
//
//   ride c1_potlid                      stands in its chapter like a step, but it has no goal, is never on the screen as something to do, and nothing waits for it
//     need   c1_wall                    the same conditions as for a step; when they are no longer true, he stops in the middle of the sentence
//     on     pass ride_potlid           the vehicle comes past this place of places.txt (reach: how far around it)
//            brake loco                 the train brakes hard | skid blue_car: it slides sideways or hits something | still loco 75: somebody sits at the wheel and nothing moves for so many seconds
//     do     say c1_potlid              a conversation without answers
//
// Everybody who has a line in it has to sit in the vehicle, and nobody may be speaking. Whatever the story says comes first. It takes no key away; E skips a line where E has nothing else to do.
// Whoever was talked over when the place came past waits for a better moment, but not longer than kWaits. Every one of them is heard once in a game: its name stands in `done`.
#pragma once
#include "gl_places.h"

namespace gl {

struct Ramble {
    static constexpr double kWaits = 25, kQuiet = 2.5, kAgain = 40;                      // seconds: how long somebody waits for his moment; silence before he begins; between two remarks about the driving
    static constexpr double kRolls = 1.2, kBrakes = .85, kSlides = 2.4, kHits = 12;       // metres per second; metres per second squared (a train); metres per second sideways; metres per second squared (a car)
    int id = 0; std::string name, in; Conversation c; double left = 0;                   // the one that is going on: its ride, the vehicle, the seconds that are left of the line
    struct Motion { V3 at, v; double along = 0, slow = 0, hard = 0, side = 0, still = 0; bool known = false; };
    std::map<std::string, Motion> how;                                                   // felt by whoever sits inside. Not saved: it is there again after a second
    std::string chapter;                                                                 // a car that has stood still since the chapter before begins to count again

    const Line_* now() const { return c.over ? nullptr : c.now(); }
    bool speaks(const std::string& who) const { if (now()) for (const auto& q : c.talk->parts) for (const Line_& l : q.second.lines) if (l.who == who) return true; return false; }
    void stop() { c.over = true; name.clear(); in.clear(); left = 0; }
    static StoryState calm(const StoryState& s) { StoryState o = s; o.chapter.clear(); return o; }          // nothing of the story may happen by such a talk
    void next(const StoryState& s) { StoryState q = calm(s); std::vector<Cue> o; c.next(q, "all", o); if (c.over || !c.now()) stop(); }

    /// everybody who has a line in it sits in this vehicle. Who tells us nothing about the people of the computer (tests) has them all there
    template <class F> static bool all_in(const F& f, const Talk& t, const std::string& ride) {
        for (const auto& q : t.parts) for (const Line_& l : q.second.lines) {
            bool there = f.folk.empty() && l.who != "you"; for (const auto& p : f.people) there = there || (p.in == ride && (l.who == "you" ? (p.part < 0 ? p.number == 0 : p.part == 0) : p.role == l.who)); for (const auto& o : f.folk) there = there || (o.who == l.who && o.here && o.in == ride); if (!there) return false;
        }
        return true;
    }
    template <class F> void feel(const F& f, double dt) {
        std::set<std::string> with; for (const auto& p : f.people) if (!p.in.empty() && f.rides.count(p.in)) with.insert(p.in); for (auto i = how.begin(); i != how.end();) { if (with.count(i->first)) ++i; else i = how.erase(i); } if (dt < 1e-4) return;
        for (const std::string& w : with) {
            const auto& r = f.rides.at(w); Motion& m = how[w]; const V3 v = (r.at.at - m.at) / dt; if (!m.known || length(v) > 90) { m = Motion(); m.at = r.at.at; m.known = true; continue; } const double k = 1 - std::exp(-dt / .12); m.at = r.at.at; m.v += (v - m.v) * k; const double a = std::abs(dot(m.v, r.at.forward)); m.slow += ((m.along - a) / dt - m.slow) * (1 - std::exp(-dt / .25)); m.along = a;
            m.hard = m.slow > kBrakes && a > 2 ? m.hard + dt : 0; m.side = std::abs(dot(m.v, r.at.left)) > kSlides ? m.side + dt : 0; bool driven = false; for (const auto& p : f.people) driven = driven || (p.in == w && p.doing == std::decay_t<decltype(p.doing)>::Driver); m.still = driven && length(m.v) < .15 ? m.still + dt : 0;
        }
    }
    /// is the vehicle at this place?
    template <class F> static bool passes(const F& f, const std::string& ride, const Spot& s) {
        const auto r = f.rides.find(ride); if (r == f.rides.end() || std::abs(r->second.speed) < kRolls) return false;
        if (s.line == "rail" && f.train.ok && std::count(f.train.cars.begin(), f.train.cars.end(), ride)) return std::max(f.train.front, f.train.back) > s.metre - s.reach && std::min(f.train.front, f.train.back) < s.metre + s.reach; const V3 d = r->second.at.at - s.at; return std::hypot(d.x, d.y) < s.reach;
    }
    template <class F> bool happens(const F& f, const PlaceBook& book, const std::vector<std::string>& w, const std::string& ride) const {
        if (w.size() < 2) return false; if (w[0] == "pass") { const Spot* const s = book.find(w[1]); return s && !s->planned && passes(f, ride, *s); } const auto m = how.find(ride); if (w[1] != ride || m == how.end()) return false;
        return w[0] == "brake" ? m->second.hard > .7 : w[0] == "skid" ? m->second.side > .45 || (m->second.slow > kHits && m->second.along < 14) : w[0] == "still" && w.size() > 2 && m->second.still > std::atof(w[2].c_str());
    }
    /// once per step on the computer of the host. engaged: somebody speaks to this player already, or the chapter is just ending; takes: the seconds of a line. true: something has changed
    template <class F, class Engaged, class Takes> bool step(const Story& st, StoryState& s, const F& f, const PlaceBook& book, std::map<std::string, double>& since, double dt, int& count, const Engaged& engaged, const Takes& takes) {
        feel(f, dt); if (chapter != s.chapter) { chapter = s.chapter; for (auto& q : how) q.second.still = 0; } const Chapter* const h = st.chapter(s.chapter); if (!h || h->rides.empty()) { const bool was = !c.over; stop(); return was; }
        const auto free = [&](const std::string& ride) { bool any = false; for (const auto& p : f.people) if (p.in == ride) { any = true; if (engaged(p.number)) return false; } return any; };
        if (!c.over) { const Step* r = nullptr; for (const Step& q : h->rides) if (q.id == name) r = &q; if (!r || !Story::all(s, r->need) || !free(in) || !all_in(f, *c.talk, in)) { stop(); since["ride quiet"] = 0; return true; } if ((left -= dt) > 0) return false; next(s); left = now() ? takes(*now()) : 0; since["ride quiet"] = 0; return true; }
        bool busy = false; for (const auto& p : f.people) busy = busy || (!p.in.empty() && engaged(p.number)); double &quiet = since["ride quiet"], &remark = since["ride remark"]; quiet = busy ? 0 : std::min(quiet + dt, 60.); remark = std::max(remark - dt, 0.);
        for (const Step* q : st.open(s)) for (const std::string& e : q->on) if (e.compare(0, 7, "escape ") == 0) { for (const Step& r : h->rides) since.erase("ride " + r.id); return false; }                    // nobody chats while somebody hunts them
        std::set<std::string> with; for (const auto& p : f.people) if (!p.in.empty() && f.rides.count(p.in)) with.insert(p.in);
        for (const Step& r : h->rides) {
            const std::string key = "ride " + r.id; if (s.done.count(r.id) || !Story::all(s, r.need) || r.act.empty() || r.on.empty()) { since.erase(key); continue; } const auto a = words(r.act[0]); const auto t = a.size() > 1 && a[0] == "say" ? st.talks.find(a[1]) : st.talks.end(); if (t == st.talks.end()) continue; const bool about = r.on[0].compare(0, 5, "pass ") != 0;
            if (const auto i = since.find(key); i != since.end() && i->second > 0 && (i->second -= dt) <= 0) since.erase(i);
            for (const std::string& ride : with) {
                bool hit = false; for (const std::string& e : r.on) hit = hit || happens(f, book, words(e), ride); if (hit && !about) since[key] = kWaits; const bool wants = about ? hit && remark <= 0 && quiet > .8 : since.count(key) > 0 && quiet > kQuiet && std::abs(f.rides.at(ride).speed) > kRolls; if (!wants || !free(ride) || !all_in(f, t->second, ride)) continue;
                StoryState o = calm(s); std::vector<Cue> cues; if (!c.start(st, t->first, o, "all", cues) || c.over || !c.now()) { stop(); continue; } id = ++count; name = r.id; in = ride; left = takes(*c.now()); s.done.insert(r.id); since.erase(key); if (about) remark = kAgain; return true;
            }
        }
        return false;
    }
};

}  // namespace gl
