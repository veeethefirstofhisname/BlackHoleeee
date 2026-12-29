// Who is who. Eight people can play: the grandson, Mira, Tomas, Aylin and four guests. Body, voice and items belong to the part, not to the number of the player; number 0 is only the host.
//   meeting     "New story together" (Settings::friends) begins in the train at dawn: everybody sits in the first coach, looks around, chooses a part, and the story waits until the host says that everybody is here (Plot::meeting)
//   later       whoever joins later gets the first part that is free, and may choose another free one. Whoever was here before gets his old part back, by his name (Session::save: "cast PART NAME")
//   sure        a part that nobody has chosen himself yet can be taken by somebody who chooses it; the other one then gets the next free part. Alone nothing of all this is seen
//   fetch       the others are ready to leave (gl_together.h) and somebody is far away: he holds the key and is brought to them
// Used by gl_play.h, which this file does not know: P is gl::Play
#pragma once
#include <algorithm>
#include <array>
#include <map>
#include <string>

#include "gl_rides.h"
#include "gl_show.h"

namespace gl {
namespace cast {

constexpr int kParts = 8; constexpr double kHold = .8, kThinks = 45, kRolls = 3.2;                        // seconds: so long the key is held; so long somebody who joins later may choose, then he keeps what he has; metres per second of the train while the friends meet
struct Part { const char *role, *name, *line, *model; };                                    // role: the name in the story, "" for the grandson and the guests
inline const std::array<Part, kParts>& parts() {
    static const std::array<Part, kParts> o{{{"", "The grandson", "Came up on the night train. The driver of 1974 was his grandfather.", "people/jonas"}, {"mira", "Mira", "Films everything and asks what nobody else asks.", "people/mira"},
        {"tomas", "Tomas", "Knows every engine on this line, and talks to them.", "people/tomas"}, {"aylin", "Aylin", "Takes people up the mountains, and mostly down again.", "people/aylin"},
        {"", "Lena", "Has walked every hut path in the valley.", "people/guest_1"}, {"", "Marc", "Only wanted to change trains.", "people/guest_2"}, {"", "Sofia", "Paints the lake, and never finishes.", "people/guest_3"}, {"", "Paul", "Carries everything, also for the others.", "people/guest_4"}}};
    return o;
}
inline const Part& part(int k) { return parts()[static_cast<std::size_t>(std::max(0, std::min(k, kParts - 1)))]; }
/// the ending of the recordings that this part speaks with (Plot::record)
inline const char* voice(int k) { static const char* const n[] = {"", ".mira", ".tomas", ".aylin", ".mira", ".tomas", ".aylin", ".tomas"}; return n[std::max(0, std::min(k, 7))]; }

/// what the hands of this player do here. mark: the part that is marked in the list; eaten: the key belongs to this list until it is let go
struct Table { int mark = 0; double open_for = 0, held = 0; bool open = false, was = false, eaten = false, looked = false; int picked = 0; };

template <class P> auto& person(P& p, int i) { return p.people[static_cast<std::size_t>(i)]; }
inline int count(int n) { return n; }
/// who has this part now, -1: nobody
template <class P> int holder(const P& p, int k, int but = -1) { for (std::size_t i = 0; i < p.people.size(); ++i) if (p.people[i].here && p.people[i].part == k && static_cast<int>(i) != but) return static_cast<int>(i); return -1; }
template <class P> void give(P& p, int i, int k) { auto& q = person(p, i); q.part = k; q.role = part(k).role; ++p.news; }
template <class P> int first_free(const P& p, int but) { for (int k = 0; k < kParts; ++k) if (holder(p, k, but) < 0) return k; return kParts - 1; }
/// host: somebody chooses a part. false: somebody else has chosen it already
template <class P> bool claim(P& p, int i, int k) {
    if (k < 0 || k >= kParts || !person(p, i).here) return false; const int other = holder(p, k, i); if (other >= 0 && person(p, other).sure) return false; const int mine = person(p, i).part; give(p, i, k); person(p, i).sure = true; for (auto n = p.names.begin(); n != p.names.end();) { if (n->first != k && n->second == person(p, i).name && holder(p, n->first, i) < 0) n = p.names.erase(n); else ++n; } p.names[k] = person(p, i).name;          // one has one part only: the one chosen last
   
    if (other >= 0) give(p, other, mine >= 0 && holder(p, mine, other) < 0 ? mine : first_free(p, other)); return true;
}
/// host: somebody comes into the game. An old friend is who he was
template <class P> void arrive(P& p, int i) {
    auto& q = person(p, i); q.sure = false; q.part = -1; for (const auto& n : p.names) if (n.second == q.name && (holder(p, n.first, i) < 0 || !person(p, holder(p, n.first, i)).sure)) { claim(p, i, n.first); return; } give(p, i, holder(p, i, i) < 0 ? i : first_free(p, i)); if (!p.friends) q.sure = true;          // without friends (tests, the open valley alone) nobody is asked
}
/// may the story begin? Somebody has to be the grandson
template <class P> bool complete(const P& p) { return holder(p, 0) >= 0; }
/// host: everybody is here, the story begins
template <class P> void start(P& p) {
    if (!p.plot.meeting || !complete(p)) return; for (std::size_t i = 0; i < p.people.size(); ++i) if (p.people[i].here) claim(p, static_cast<int>(i), p.people[i].part); const std::string c = p.plot.chapter(); p.plot.begin(c); p.black = 1; p.hold = std::max(p.hold, .6); p.rail.cap = 1e9; p.story(true); ++p.news;
}
/// host: the train of the first chapter rolls through the dawn as long as the friends meet. Before it reaches the signal it is dark for a moment, and it is where it was
template <class P> void roll(P& p) {
    if (!p.host || !p.plot.meeting || p.plot.chapter() != "c1" || p.rail.ride.empty()) return; const double signal = p.metre("bridge_signal", -30); p.rail.story = true; p.rail.halt = false; p.rail.goal = p.along(signal) - 1.5; p.rail.cap = kRolls; if (p.rail.metre() < signal - 160) return;
    p.rail.place(-1160, false); if (const auto* const c = p.plot.told().chapter("c1")) p.weather.hour = c->clock; ++p.rail.turns; p.black = 1; p.hold = std::max(p.hold, .8); ++p.news;
}
/// host: somebody lets himself be brought to those who are ready to leave
template <class P> void fetch(P& p, int i) {
    if (!p.host || !p.plot.can_be_fetched(i)) return; const int r = ride_number(p.plot.leaves_with()); if (r < 0) return; auto& q = person(p, i); auto t = q.s; t.ride = t.seat = -1; t.speed = 0; t.act = std::decay_t<decltype(t.act)>::Stand; const auto& all = P::sheet(r).seats;
    for (std::size_t k = 0; k < all.size() && t.seat < 0; ++k) if (!all[k].drives && !p.taken(r, static_cast<int>(k))) { t.ride = r; t.seat = static_cast<int>(k); t.at = all[k].at; t.yaw = all[k].yaw; } if (t.seat < 0 && !p.beside(r, 0, t.at)) return;
    if (i == p.me) { p.go(t); return; } if (!p.move) return; p.free_seat(i); q.ride = t.ride; q.seat = t.seat; p.move(i, t);
}
template <class P, class W> void ask(P& p, W what, int number) { if (!p.send) return; std::decay_t<decltype(p.asks())> a; a.what = what; a.number = number; p.send(a); }
template <class P> void choose(P& p, int k) { if (p.host) claim(p, p.me, k); else ask(p, P::Wishes::Role, k); }

/// the keys of this player, before anything else reads them: arrows and use in the list, use held for "everybody is here" and "go to the others"
template <class P> void keys(P& p, double dt) {
    Table& t = p.table; const bool use = p.now.use, press = use && !t.was; const int pick = p.now.pick != t.picked ? p.now.pick : 0; t.was = use; t.picked = p.now.pick; const auto& me = p.own(); const bool meets = p.plot.meeting, quiet = p.goes || p.plot.talks(p.me) || p.credits() >= 0;
    if (!p.friends || !me.here || me.part < 0) { t.open = false; return; } if (!t.looked) { t.looked = true; t.open = !me.sure; t.mark = me.part; t.open_for = 0; }
    if (me.sure && t.open && t.open_for > 0 && !meets) t.open = false; if (meets && !t.open && pick) { t.open = true; t.mark = me.part; t.open_for = 0; }
    if (t.open && !quiet) {
        t.open_for += dt; if (pick) for (int k = 0; k < kParts; ++k) { t.mark = (t.mark + pick + kParts) % kParts; const int h = holder(p, t.mark, p.me); if (h < 0 || !person(p, h).sure) break; }
        const int h = holder(p, t.mark, p.me); if (h >= 0 && person(p, h).sure) t.mark = me.part;                      // somebody else was quicker
        if (press) { choose(p, t.mark); t.open = false; t.eaten = true; t.held = -9; } else if (!meets && t.open_for > kThinks) { choose(p, me.part); t.open = false; }
    } else if (!quiet && ((meets && p.host && me.sure && (p.use_.what == P::Does::None || p.use_.what == P::Does::Rise)) || (!meets && p.plot.can_be_fetched(p.me) && p.use_.what == P::Does::None))) {
        t.eaten = t.eaten || press; if (press) t.held = 0; if (use && t.eaten && t.held >= 0) { t.held += dt; if (t.held >= kHold) { t.held = -9; if (meets) start(p); else if (p.host) fetch(p, p.me); else ask(p, P::Wishes::Fetch, 0); } }
    }
    if (!use) { t.eaten = false; t.held = 0; } if (t.eaten) p.now.use = p.now.next = false;
}

/// what stands on the screen: the list of the parts, and who has which
template <class P> void words(const P& p, Words& w) {
    w.cast.clear(); w.cast_mark = -1; w.code.clear(); const Table& t = p.table; if (!p.friends || !p.own().here || p.own().part < 0 || p.credits() >= 0) return; const bool meets = p.plot.meeting; const std::string use = "E  ";
    if (meets || (t.open && !p.plot.talks(p.me))) for (int k = 0; k < kParts; ++k) { const int h = holder(p, k); Words::Card c; c.name = part(k).name; c.line = part(k).line; if (h >= 0) { c.who = h == p.me ? "You" : p.people[static_cast<std::size_t>(h)].name; c.chosen = p.people[static_cast<std::size_t>(h)].sure; } w.cast.push_back(c); }
    if (t.open && !w.cast.empty()) { w.cast_mark = t.mark; w.hint = use + "Be " + (t.mark == 0 ? "the grandson" : part(t.mark).name); return; }
    if (meets && p.host) { if (!complete(p)) w.hint = "Somebody has to be the grandson."; else if (p.use_.what == P::Does::None || p.use_.what == P::Does::Rise) w.hint = "E  Everybody is here (hold)" + std::string(p.own().s.seat >= 0 ? "      Q  Stand up" : ""); }
    else if (meets && p.own().sure) w.hint += std::string(w.hint.empty() ? "" : "      ") + "The story begins when the host says so";
    else if (!meets && w.hint.empty() && p.plot.can_be_fetched(p.me)) w.hint = "E  Go to the others (hold)";
}

}  // namespace cast
}  // namespace gl
