// The story on the computer of the host: sees where everybody is and what they do, finds out what follows, runs the conversations and tells the game what it has to do.
// Nothing in here knows an engine. And nothing waits for something that cannot happen: a place that is not built yet, a vehicle that is missing or a player who leaves does not stop the story.
//
//   start                   gl::Plot plot(valley.story, valley.places, valley.letters); plot.begin("c1") or plot.begin() for the open valley with the 24 letters, or plot.from(saved)
//   host, once per step     plot.look(facts); for (const Cue& c : plot.take()) ...; plot.words(number, words) for every player. After a start and after loading nothing counts before the first take(): its cues put the world in order
//   host, keys              const auto u = plot.usable(number); if (!u.empty()) plot.use(number, u[0].place); plot.next(number); plot.answer(number, 0);
//   guests                  plot.host = false; plot.from(text) with the plot.text() of the host (sent whenever plot.version() has changed); plot.look(facts); plot.words(own number, words)
//
// What the events of story.txt mean here
//   use X           somebody near X presses the key (inside a vehicle an extra has to be looked at, so that the key stays free for seats and doors)
//   reach X         somebody is there, on foot or in a vehicle that has slowed down
//   see X           X is near enough, in the field of view and not hidden        look X     somebody near X looks straight at it for a moment, or presses the key
//   match X         somebody stands at X and looks in its direction              enter X    somebody gets into the vehicle X or sits in it already
//   escape X        the vehicle X is far behind or out of sight for a while      wait X     the time of "wait seconds X" is over
//   train at X      the train is at X; places.txt says whether it has to stand   train coupled X    X hangs at the train
//   start, say X, done X    a chapter begins, a conversation is over, a step is done: gl_story.h does that
//
// Small talk: whoever says hello to somebody of the village gets an answer out of village.talk ("hello:gina" is its name for use). It is an `Aside`: no step waits for it and nothing of the story knows it. The story always comes first:
// where something of it can be done there is no hello, and an aside ends at once when the story speaks to this player or needs this person. One player talks to one person; others may do the same beside them. How an answer is chosen: candidates(), greet()
//
// Who takes part in a conversation: whoever pressed the key; whoever arrived, saw or got in, with everybody in the same vehicle; everybody, if the story itself started it (start, wait, train). They can skip lines and answer.
// Who hears it: they, and everybody within 12 m of them or of the place, or in the same vehicle (but a letter covers only the screen of whoever reads it). If nobody answers for 25 seconds, those who hear it may; after 60 seconds everybody takes part.
#pragma once
#include <cstdio>
#include <deque>
#include <list>
#include <memory>

#include "gl_places.h"
#include "gl_show.h"
#include "gl_together.h"

namespace gl {

enum class Doing : std::uint8_t { Foot, Passenger, Driver };

/// what the story has to know about this moment. The game fills it once per step
struct Facts {
    struct Person {
        int number = 0; std::string name, role;                                          // 0 is the host, who plays the grandson; role: "mira", "tomas", "aylin" or nothing
        V3 at; std::string in;                                                           // the feet: a point of the valley, or with the name of a vehicle a point in it (x right, y ahead, z up)
        V3 eye, look{0, 1, 0}; Doing doing = Doing::Foot; int part = -1;                                // eye and look always in the valley. part: which one of the eight he is (gl_cast.h), 0 the grandson; -1: as his number says
    };
    struct Ride { Pose at; double speed = 0; };
    struct Rail { bool ok = false; double front = 0, back = 0, speed = 0; std::vector<std::string> cars; };      // metres of the railway at its two ends; cars: names of its vehicles
    struct Folk { std::string who, in; V3 at; bool here = false, free = false; };        // somebody whom the computer plays: his head, in the valley or in the vehicle `in`. free: he has nothing more important to do than to answer
    std::vector<Folk> folk; double hour = 12, cloud = 0, rain = 0, storm = 0;            // for small talk: who is there, and what day it is
    double clock = 0; std::vector<Person> people;                                        // clock: seconds, only grows
    std::map<std::string, Ride> rides;                                                   // loco, coach_1 .., blue_car, silver_car, green_car, motor_boat, mail_1974 ..: those that exist now
    Rail train; std::function<bool(const V3&, const V3&)> free;                          // free: nothing of the valley stands between two points (vehicles do not count, they have windows)
};

}  // namespace gl
#include "gl_ramble.h"
namespace gl {

/// what a present of a letter is called in a message; the short name is for the game itself
inline std::string present_name(const std::string& a) {
    static const std::map<std::string, std::string> as{{"drawing_in_the_cab", "the drawing of the three wagons"}, {"signal_box_key", "the key of the signal box"}, {"green_jeep", "the green car"}, {"ridge_path_map", "a map of the ridge path"}, {"warm_bread", "a loaf of warm bread"}, {"siding_tour", "a visit to the secret siding"}, {"boat_vreni", "the blue boat VRENI"},
        {"dance_on_the_pier", "a dance on the pier"}, {"chess_on_the_pier", "a game of chess on the pier"}, {"football", "a football"}, {"climbing_rope", "a climbing rope"}, {"station_clock", "the station clock, four minutes fast"}, {"post_bus", "the post bus"}, {"onion_soup", "a plate of onion soup"}, {"yellow_umbrella", "the yellow umbrella"},
        {"honey", "a jar of honey"}, {"band_plays_614", "the march Six One Four"}, {"silver_coupe", "the silver car"}, {"fishing_rod", "a fishing rod"}, {"mira_last_photo", "the last photograph by Mira"}};
    const auto i = as.find(a); if (i != as.end()) return i->second; std::string t = a; std::replace(t.begin(), t.end(), '_', ' '); return t;
}

class Plot {
public:
    struct Usable { std::string place, hint; double far = 0; };                          // hint: "Turn the wheel"
    bool meeting = false;                                                                // the friends meet before the story begins (gl_cast.h): nothing happens, and nothing is told
    bool host = true;                                                                    // false: a guest. Shows what the host has sent, nothing happens by itself

    /// story and places have to live longer than the plot; letters: the text of letters.txt
    Plot(const Story& s, const PlaceBook& p, const std::string& letters = "") : story(&s), tale(&s), book(&p) { if (letters.empty()) return; const auto m = std::make_shared<Story>(); read_letters(letters, *m); mail = m; }

    // ------------------------------------------------------------------ the course
    /// starts a chapter; empty: the open valley, with the letters if they were read. Who starts in the middle has done everything before that the story needs, and the gates that were opened are open
    void begin(const std::string& chapter = "") {
        const StoryState old = state; Plot p = empty(chapter.empty()); *this = std::move(p); const std::string id = chapter.empty() ? "letters" : chapter; if (!story->chapter(id)) return;
        std::vector<Cue> c, was; state = before(id, was); if (chapter.empty()) for (const auto& f : old.flags) if (f.first == "ending" || lives_on(f.first)) state.flags[f.first] = f.second; for (const Cue& q : was) remember(q);          // whom one knows and how it ended is not forgotten in the open valley
        story->begin(state, id, c); add({}, true, "", c); for (const auto& s : standing) out.push_back(s.second); early = host;
    }
    /// once per step
    void look(const Facts& f) {
        const double dt = seen ? clamp(f.clock - facts.clock, 0, 1) : 0; facts = f; seen = true; title_left = std::max(0., title_left - dt); for (std::size_t i = news.size(); i-- > 0;) if ((news[i].left -= dt) <= 0) news.erase(news.begin() + static_cast<std::ptrdiff_t>(i));
        for (const auto& q : facts.people) { double& n = calm[q.number]; n = busy(q.number) ? 2.5 : aside(q.number) ? 1 : std::max(0., n - dt); }          // whoever still presses the key for the last line does not say hello by mistake
        if (!host) for (Chat& k : chats) if (!k.c.now()) k.asked += dt;                    // so that a guest knows when he may answer, too
        if (!host || facts.people.empty() || early) return;
        { const bool q = facts.people.size() > 3; if (q != (state.flag("many") != 0)) { if (q) state.flags["many"] = 1; else state.flags.erase("many"); ++version_; } }          // for the lines: more people than one car takes
        who_left(); if (meeting) { mind_asides(dt); return; } for (auto i = chats.begin(); i != chats.end();) { Chat& k = *i++; tick(k, dt); }
        for (std::size_t i = timers.size(); i-- > 0;) if ((timers[i].second -= dt) <= 0) { gone.insert(timers[i].first); timers.erase(timers.begin() + static_cast<std::ptrdiff_t>(i)); ++version_; }
        settle(dt); hands_together(dt); watch(dt); mend(dt); mind_asides(dt); on_ride(dt);
        const int b = state.flag("traces"); if (b > bands && state.chapter != "letters") tell("Paper band " + std::to_string(b) + " of 7."); bands = b;
    }
    /// what somebody can do with the key now, nearest first
    std::vector<Usable> usable(int person) const { const Facts::Person* p = somebody(person); return p ? list(*p, 0) : std::vector<Usable>(); }
    /// somebody of the village to whom this player can say hello now, for use(): he stands in front of him and looks at him, and nothing of the story can be done here. Nobody: place is empty
    Usable hello(int person, double slack = 0, const std::string& only = "") const {
        Usable o; const Facts::Person* const p = somebody(person); if (!p || facts.folk.empty() || !may_chat(*p)) return o; const double n_ = std::max(std::hypot(p->look.x, p->look.y), 1e-6); double best = 1e9;
        for (const Facts::Folk& f : facts.folk) {
            V3 w; if ((!only.empty() && f.who != only) || !f.here || !f.free || !world(f, w)) continue; const V3 d = w - p->eye; const double n = std::hypot(d.x, d.y), c = n < .25 ? 1 : (d.x * p->look.x + d.y * p->look.y) / (n * n_), k = n * (1.6 - c); if (n > 2.2 + slack || std::abs(d.z) > 1.1 || c < std::cos(30 * kPi / 180 + slack / 4) || k > best) continue;
            if ((n > .7 && facts.free && !facts.free(p->eye, w)) || taken(f.who) || !answers_now(f.who)) continue; best = k; o.place = "hello:" + f.who; o.hint = knows(f.who) ? "Talk to " + tale->folk.at(f.who).name : "Say hello"; o.far = n;
        }
        return o;
    }
    bool waits(int person) const { const Facts::Person* const p = somebody(person); return p && (story_near(*p) || !list(*p, 0).empty()); }          // something of the story can be done here: then nobody makes small talk
    bool can_answer(const std::string& who) const { return answers_now(who); }          // has something to say on this day, apart from the short words that he always has
    void use(int person, const std::string& place) {
        const Facts::Person* p = somebody(person); if (!host || !p) return; if (place.compare(0, 6, "hello:") == 0) { greet(*p, place.substr(6)); return; } bool can = false; for (const double slack : {0., .6}) for (const Usable& u : list(*p, slack)) can = can || u.place == place; if (!can) return;       // .6: the hand is quicker than the news about where somebody stands. Without it: what is on the screen always counts, also when something else is nearly in reach
        for (const Step* q : story->open(state)) {
            if (held(*q)) continue; const bool out_of_reach = stuck(*q); bool hit = false; for (const std::string& e : q->on) { const auto w = gl::words(e); hit = hit || (w.size() > 1 && w.back() == place && (by_key(w[0]) || out_of_reach)); } if (!hit) continue;
            out.push_back({"used", {place, std::to_string(person)}, "used " + place + " " + std::to_string(person)}); if (q->two > 0 && !out_of_reach) pair(*q, *p, place); else fire(*q, {person}, false, place); return;
        }
    }
    /// somebody of those who go along calls out something to this person (a conversation of village.talk). Nobody waits for it and no key belongs to it; the story goes first. urgent: it breaks off other small talk
    bool call(int person, const std::string& id, bool urgent = false) {
        const auto t = tale->talks.find(id); if (!host || !somebody(person) || t == tale->talks.end() || busy(person) || pending() || stage.empty() || over_) return false; const std::string who = first_voice(t->second); for (const Chat& k : chats) if (hears(k, person) || speaks_in(*k.c.talk, who)) return false;
        for (const Aside& k : asides) if ((k.who == person || people_in(k).count(who)) && (!urgent || k.c.talk->id == id)) return false; asides.remove_if([&](const Aside& k) { return k.who == person || people_in(k).count(who) > 0; });
        Aside k; k.id = ++count; k.who = person; k.person = who; k.call = true; k.from = somebody(person)->at; k.in = somebody(person)->in; StoryState s = mind(who); std::vector<Cue> o; k.c.start(*tale, id, s, who, o); ++version_; if (k.c.over) return false; k.left = k.c.now() ? seconds(*k.c.now(), person) : 0; asides.push_back(k); return true;
    }
    /// does not need to hear more of the line that is spoken now. It is over when everybody who takes part has said so, or when the voice is over
    void next(int person) { if (!host) return; for (Chat& k : chats) if (part(k, person) && k.c.now()) { if (seconds(*k.c.now()) - k.left > .35 && k.ready.insert(person).second) { ++version_; if (all_ready(k)) { go_on(k); settle(0); } } return; } for (Aside& k : asides) if (k.who == person && !k.call && k.c.now() && seconds(*k.c.now(), person) - k.left > .35) go_on(k); tidy(); skip_ride(person); }              // .35: two players who press at the same time skip one line, not two
    /// index: 0 is the first of Words::answers
    void answer(int person, int index) { if (!host) return; for (Chat& k : chats) if (may_answer(k, person) && !k.c.now()) { const auto a = k.c.answers(state); if (index >= 0 && index < static_cast<int>(a.size())) { if (votes(k)) { k.votes[person] = a[static_cast<std::size_t>(index)]->id; if (k.voted < 0) k.voted = k.asked; ++version_; if (count_votes(k)) settle(0); return; } go_on(k, a[static_cast<std::size_t>(index)]); settle(0); } return; } for (Aside& k : asides) if (k.who == person && !k.c.now()) { const auto a = k.c.answers(state); if (index >= 0 && index < static_cast<int>(a.size())) go_on(k, a[static_cast<std::size_t>(index)]); } tidy(); }
    /// what the game has to do now, in this order
    std::vector<Cue> take() { std::vector<Cue> o; o.swap(out); early = false; return o; }
    /// the others are ready to leave and this one is still far away: he can let himself be fetched
    bool can_be_fetched(int person) const { const auto l = late(); return leave.out <= 0 && !busy(person) && std::count(l.begin(), l.end(), person) > 0; }
    const std::string& leaves_with() const { return leave.ride; }
    /// for testers: does what the story waits for, without anybody going there
    void skip() {
        if (!host || state.chapter == "letters") return;
        if (!chats.empty()) { const int id = chats.front().id; for (int i = 0; i < 500 && !chats.empty() && chats.front().id == id; ++i) { Chat& k = chats.front(); const auto a = k.c.answers(state); go_on(k, k.c.now() || a.empty() ? nullptr : a[0]); } settle(0); return; }
        for (Run& r : runs) { r.pause = 0; r.stop.clear(); } settle(0); if (!chats.empty()) return; if (!timers.empty()) { for (const auto& t : timers) gone.insert(t.first); timers.clear(); watch(0); return; }
        const Step* aside = nullptr; for (const Step* q : story->open(state)) { if (held(*q) || q->on.empty()) continue; if (!q->extra) { fire(*q, {}, true, gl::words(q->on[0]).back()); return; } if (!aside) aside = q; } if (aside) fire(*aside, {}, true, gl::words(aside->on[0]).back());
    }

    // ------------------------------------------------------------------ asking
    const StoryState& now() const { return state; }
    const Story& told() const { return *story; }                                         // the story, or the letters in the open valley
    const std::string& chapter() const { return stage; }                                 // that the players are in; the state may be one ahead while the last conversation is still going on
    const std::string& saved() const { return place_; }                                  // the last safe place
    const std::string& ending() const { return ending_; }                                // a, b, c or nothing
    bool over() const { return over_; }                                                  // the last conversation has been heard
    unsigned version() const { return version_; }                                        // grows when the guests have to know something new
    /// a conversation that is going on, as the people in it are seen: who says what to whom. waits: everything is said, the players choose an answer
    /// aside: small talk. There the player is called "you" if he is the first one, else by his part in the story or player_N
    struct Voice { bool aside = false; int chat = 0; std::string who, said, line, record, to, place; bool all = false, waits = false; std::vector<int> people; std::set<std::string> others; };                 // others: everybody who has a line in it
    std::vector<Voice> voices() const {
        std::vector<Voice> o; for (const Chat& k : chats) {
            Voice v; v.chat = k.id; v.place = k.place; v.all = k.all; v.people = k.who; const auto& l = k.c.talk->parts.at(k.c.part).lines; const std::size_t i = std::min(k.c.line, l.size()); if (const Line_* const q = k.c.now()) { v.who = q->who; v.said = named(q->text); v.line = q->id; v.record = record(*q); } else v.waits = true;
            for (std::size_t j = i; j-- > 0 && v.to.empty();) if (l[j].who != v.who) v.to = l[j].who; for (std::size_t j = i + 1; j < l.size() && v.to.empty(); ++j) if (l[j].who != v.who) v.to = l[j].who; if (v.to.empty() && v.who != "you") v.to = "you"; for (const auto& q : k.c.talk->parts) for (const Line_& w : q.second.lines) v.others.insert(w.who); o.push_back(v);
        }
        for (const Aside& k : asides) {
            Voice v; v.aside = true; v.chat = k.id; v.people = {k.who}; const std::string me = called_in_talk(k.who); if (const Line_* const q = k.c.now()) { v.who = q->who == "you" ? me : q->who; v.said = named(q->text); v.line = q->id; v.record = record(*q, k.who); v.to = q->who == "you" ? k.person : me; } else { v.waits = true; v.to = k.person; }
            v.others = people_in(k); v.others.insert(me); o.push_back(v);
        }
        if (const Line_* const q = ramble.now()) { Voice v; v.chat = ramble.id; v.who = q->who; v.said = named(q->text); v.line = q->id; v.record = record(*q); for (const auto& p : facts.people) if (p.in == ramble.in) v.people.push_back(p.number); for (const auto& t : ramble.c.talk->parts) for (const Line_& w : t.second.lines) { v.others.insert(w.who); if (w.who != v.who && v.to.empty()) v.to = w.who; } o.push_back(v); }
        return o;
    }
    /// steps that need two, where one person waits for the second: step and place
    std::vector<std::pair<std::string, std::string>> alone() const { std::vector<std::pair<std::string, std::string>> o; for (const auto& i : pairs) o.emplace_back(i.first, i.second.place); return o; }
    bool telling(const std::string& talk) const { return std::any_of(chats.begin(), chats.end(), [&](const Chat& k) { return k.c.talk && k.c.talk->id == talk; }); }
    bool asks(int person) const { for (const Chat& k : chats) if (!k.c.now() && may_answer(k, person)) return true; for (const Aside& k : asides) if (k.who == person && !k.c.now()) return true; return false; }          // he is choosing an answer
    bool talks(int person) const { return busy(person); }                                // takes part in a conversation of the story
    bool aside(int person) const { for (const Aside& k : asides) if (k.who == person && !k.call) return true; return riding(person) != nullptr; }                       // small talk, also that on a ride
    int mood(const std::string& line) const { const auto i = told().moods.find(line); return i != told().moods.end() ? i->second : tale->mood(line); }
    /// a present that somebody has already given away (the letters of the open valley): what stood beside the door is gone then, but not before the talk is over
    bool presented(const std::string& gift) const { for (const auto& t : told().talks) if (state.done.count(t.first) && !telling(t.first)) for (const auto& p : t.second.parts) for (const auto& b : p.second.before) for (const std::string& c : b) if (c == "gift " + gift) return true; return false; }
    bool used(const std::string& place) const { for (const Chapter& c : story->chapters) for (const Step& q : c.steps) if (state.done.count(q.id)) for (const std::string& e : q.on) { const auto w = gl::words(e); if (w.size() > 1 && w.back() == place && by_key(w[0])) return true; } return false; }      // taken, opened, turned, looked at: how the thing looks from now on
    bool may_enter(const std::string& vehicle) const { const Spot* s = book->find(vehicle); return !s || state.chapter.empty() || state.chapter == "letters" || over_ || Story::all(state, s->need); }                                       // in the open valley nothing is locked
    /// where the story goes on: names of places, for a sign on the map
    std::vector<std::string> goals() const { std::vector<std::string> o; if (pending()) return o; for (const Step* q : story->open(state)) if (!q->extra && !held(*q)) for (const std::string& e : q->on) { const auto w = gl::words(e); if (w.size() > 1 && book->find(w.back())) o.push_back(w.back()); } return o; }

    /// everything about the story that is written on the screen of one player; the other fields stay as they are
    void words(int person, Words& w) const {
        w.title.clear(); w.under_title.clear(); w.title_left = 0; w.goal.clear(); w.extras.clear(); w.who.clear(); w.said.clear(); w.line.clear(); w.answers.clear(); w.together.clear(); w.sees.clear(); w.chosen = 0; w.hint.clear(); w.news.clear(); w.page_title.clear(); w.page.clear();
        if (title_left > 0 && !meeting) for (std::size_t i = 0; i < story->chapters.size(); ++i) if (story->chapters[i].id == stage) { w.title = story->chapters[i].title; w.under_title = stage == "letters" ? "" : "Chapter " + std::to_string(i + 1); w.title_left = title_left; }
        for (const News& n : news) if ((n.to < 0 || n.to == person) && n.but != person) w.news.push_back(n.text);
        const Chat* k = heard(person); const Facts::Person* p = somebody(person);
        if (k) {
            const Line_* l = k->c.now(); if (!l) { const auto& s = k->c.talk->parts.at(k->c.part).lines; if (!s.empty()) l = &s.back(); }                                  // while somebody thinks about the answer the last line stays
            if (l && l->who == "letter") { if (!part(*k, person)) return; std::size_t e = l->text.find('\n'); if (e != std::string::npos) e = l->text.find('\n', e + 1); w.page_title = l->text.substr(0, e); w.page = e == std::string::npos ? "" : l->text.substr(e + 1); w.line = l->id; } else if (l) { w.who = speaker(l->who, person); w.said = named(l->text); w.line = l->id; }
            if (may_answer(*k, person)) for (const Answer* a : k->c.answers(state)) w.answers.push_back(named(a->text));
            who_waits(*k, person, w);
        } else if (state.chapter == "letters") { if (p) letters_near(*p, w); }
        else if (!pending() && !meeting) for (const Step* q : story->open(state)) { if (held(*q) || (q->extra && stuck(*q))) continue; if (!q->extra && w.goal.empty()) w.goal = named(q->goal); else w.extras.push_back(named(q->goal)); if (!q->extra && leave.step == q->id && leave.out <= 0 && facts.people.size() > 1) w.goal = ready_to_leave(); }                       // no extras that nobody can reach
        if (const Aside* const q = k ? nullptr : overheard(person)) { const Line_* l = q->c.now(); if (!l) { const auto& s = q->c.talk->parts.at(q->c.part).lines; if (!s.empty()) l = &s.back(); } if (l) { w.who = l->who == "you" ? (q->who == person ? "You" : named_player(q->who)) : called(l->who); w.said = named(l->text); w.line = l->id; } if (q->who == person) for (const Answer* a : q->c.answers(state)) w.answers.push_back(named(a->text)); }
        if (const Line_* const l = !k && w.said.empty() ? riding(person) : nullptr) { w.who = speaker(l->who, person); w.said = named(l->text); w.line = l->id; }
        if (!p || busy(person)) return;
        for (const auto& a : pairs) if (a.second.who == person) { w.hint = "Hold it. Somebody has to help."; return; }
        w.hint = guide(*p); if (w.hint.empty()) { const auto u = list(*p, 0); if (!u.empty()) w.hint = "E  " + u[0].hint; }
    }

    // ------------------------------------------------------------------ saving and sending
    std::string text() const {
        std::ostringstream o; const auto num = [](double v) { char b[40]; std::snprintf(b, sizeof b, "%.17g", v); return std::string(b); }; const auto some = [](const std::string& s) { return s.empty() ? std::string("-") : s; }; const auto list_ = [](const std::vector<int>& v) { std::string s; for (const int i : v) s += (s.empty() ? "" : ",") + std::to_string(i); return s.empty() ? std::string("-") : s; };
        o << (story == tale ? "plot 1\n" : "plot 1 letters\n"); { std::istringstream f(state.text()); std::string l; while (std::getline(f, l)) o << "s " << l << "\n"; } o << "stage " << some(stage) << "\nplace " << some(place_) << "\nending " << some(ending_) << "\nover " << over_ << "\ntitle " << num(title_left) << "\nbands " << bands << "\ncount " << count << "\n"; if (meeting) o << "meeting 1\n"; if (host) { for (const auto& p : parts_) o << "cast " << p.first << ' ' << p.second << "\n"; for (const auto& l : lent) o << "lent " << l.first << ' ' << l.second << "\n"; }
        for (const Run& r : runs) { o << "run " << r.all << ' ' << r.chat << ' ' << num(r.wait) << ' ' << num(r.still) << ' ' << num(r.pause) << ' ' << some(r.stop) << ' ' << some(r.place) << ' ' << list_(r.who) << "\n"; for (const std::string& s : r.steps) o << "step " << s << "\n"; for (const Cue& c : r.rest) o << "cue " << c.raw << "\n"; }
        for (const Chat& k : chats) o << "chat " << k.id << ' ' << k.all << ' ' << num(k.left) << ' ' << num(k.asked) << ' ' << k.c.talk->id << ' ' << k.c.part << ' ' << place_in(k.c) << ' ' << some(k.place) << ' ' << list_(k.who) << "\n" << together_text(k);
        if (!leave.step.empty()) o << "leave " << leave.step << ' ' << leave.ride << ' ' << num(std::max(0., leave.left)) << ' ' << num(std::max(0., leave.least)) << ' ' << num(leave.out) << ' ' << leave.again << "\n";
        for (const Aside& k : asides) o << "aside " << k.id << ' ' << k.who << ' ' << k.person << ' ' << num(k.left) << ' ' << num(k.asked) << ' ' << k.c.talk->id << ' ' << k.c.part << ' ' << place_in(k.c) << ' ' << some(k.then) << (k.call ? " 1" : " 0") << "\n";
        if (ramble.now()) o << "along " << ramble.id << ' ' << ramble.name << ' ' << ramble.in << ' ' << num(ramble.left) << ' ' << ramble.c.talk->id << ' ' << ramble.c.part << ' ' << place_in(ramble.c) << "\n";
        for (const auto& t : timers) o << "timer " << num(t.second) << ' ' << t.first << "\n"; for (const std::string& g : gone) o << "gone " << g << "\n"; for (const auto& p : pairs) o << "pair " << p.first << ' ' << p.second.who << ' ' << some(p.second.place) << ' ' << num(p.second.left) << ' ' << p.second.helped << "\n";
        for (const auto& m : missed) o << "missed " << m.first << ' ' << m.second << "\n"; for (const auto& s : since) if (s.second != 0) o << "since " << num(s.second) << ' ' << s.first << "\n"; for (const News& n : news) o << "news " << num(n.left) << ' ' << n.to << ' ' << n.but << ' ' << n.text << "\n"; for (const auto& s : standing) o << "stand " << s.second.raw << "\n";
        if (host) for (const Cue& c : out) if (c.what != "chapter" && !stands_for(c)) { o << "out " << c.args.size() << ' ' << c.what; for (const std::string& a : c.args) o << ' ' << some(a); o << ' ' << c.raw << "\n"; } return o.str();                                                      // what the game has not asked for yet
    }
    /// false: this is no plot of this story, nothing has changed. On the host the next take() then brings the chapter and everything that lasts (train, weather, water, open gates ...), so that the game can put the world in order
    bool from(const std::string& t) {
        std::istringstream f(t); std::string l, st; int n = 0; if (!std::getline(f, l)) return false; const std::string head = trim(l); if (head != "plot 1" && (head != "plot 1 letters" || !mail)) return false; Plot p = empty(head != "plot 1"); p.facts = facts; p.seen = seen; std::vector<Cue> late;
        while (std::getline(f, l)) {
            if (++n > 5000) return false; const std::size_t e = l.find(' '); const std::string k = l.substr(0, e), r = e == std::string::npos ? "" : trim(l.substr(e + 1)); const auto w = gl::words(r);
            const auto at = [&](std::size_t i) { return i < w.size() && w[i] != "-" ? w[i] : std::string(); }; const auto num = [&](std::size_t i) { const double v = std::atof(at(i).c_str()); return std::isfinite(v) ? v : 0.; }; const auto whole = [&](std::size_t i) { return std::atoi(at(i).c_str()); }; const auto rest = [&](std::size_t i) { std::size_t b = 0; for (; i > 0 && b != std::string::npos; --i) { b = r.find(' ', b); if (b != std::string::npos) ++b; } return b == std::string::npos ? std::string() : r.substr(b); }; const auto people = [&](std::size_t i) { std::vector<int> v; if (!at(i).empty()) for (const std::string& q : split(at(i), ',')) v.push_back(std::atoi(q.c_str())); return v; };
            if (k == "s") st += r + "\n"; else if (k == "stage") p.stage = at(0); else if (k == "place") p.place_ = at(0); else if (k == "ending") p.ending_ = at(0); else if (k == "over") p.over_ = whole(0) != 0; else if (k == "title") p.title_left = num(0); else if (k == "bands") p.bands = whole(0); else if (k == "count") p.count = whole(0); else if (k == "meeting") p.meeting = true; else if (k == "cast") p.parts_[whole(0)] = whole(1); else if (k == "lent") p.lent[at(0)] = whole(1);
            else if (k == "run") { p.runs.emplace_back(); Run& q = p.runs.back(); q.all = whole(0) != 0; q.chat = whole(1); q.wait = num(2); q.still = num(3); q.pause = num(4); q.stop = at(5); q.place = at(6); q.who = people(7); }
            else if (k == "step" && !p.runs.empty()) p.runs.back().steps.insert(at(0)); else if (k == "cue" && !p.runs.empty() && !w.empty()) p.runs.back().rest.push_back({w[0], {w.begin() + 1, w.end()}, r});
            else if (k == "chat") { Chat q; q.id = whole(0); q.all = whole(1) != 0; q.left = num(2); q.asked = num(3); const auto i = p.story->talks.find(at(4)); if (i == p.story->talks.end()) return false; const auto j = i->second.parts.find(at(5)); if (j == i->second.parts.end()) return false; q.c.story = p.story; q.c.talk = &i->second; q.c.part = at(5); { const std::size_t all = j->second.lines.size(), at_ = static_cast<std::size_t>(std::max(whole(6), 0)); q.c.line = std::min(at_, all); if (at_ > all && at_ - all <= j->second.answers.size() && !j->second.answers[at_ - all - 1].line.text.empty()) q.c.said = &j->second.answers[at_ - all - 1]; } q.c.over = false; q.place = at(7); q.who = people(8); p.chats.push_back(q); }
            else if (k == "ready" && !p.chats.empty()) { for (const int i : people(0)) p.chats.back().ready.insert(i); } else if (k == "vote" && !p.chats.empty()) { p.chats.back().votes[whole(0)] = at(1); p.chats.back().voted = clamp(num(2), 0, 100); } else if (k == "leave") { p.leave.step = at(0); p.leave.ride = at(1); p.leave.left = clamp(num(2), 0, together::kLeave); p.leave.least = clamp(num(3), 0, 20); p.leave.out = clamp(num(4), 0, 2 * together::kBack); p.leave.again = std::max(0, std::min(whole(5), 1000)); }
            else if (k == "aside") { if (host) continue; Aside q; q.id = whole(0); q.who = whole(1); q.person = at(2); q.left = num(3); q.asked = num(4); q.then = at(8); q.call = whole(9) != 0; if (go_to(q.c, p.tale, at(5), at(6), whole(7))) p.asides.push_back(q); }          // a saved game does not go on in the middle of small talk
            else if (k == "along") { p.ramble.id = whole(0); p.ramble.name = at(1); p.ramble.in = at(2); p.ramble.left = clamp(num(3), 0, 60); if (!go_to(p.ramble.c, p.tale, at(4), at(5), whole(6)) || !p.ramble.c.now()) p.ramble.stop(); }
            else if (k == "timer") p.timers.emplace_back(at(1), num(0)); else if (k == "gone") p.gone.insert(at(0)); else if (k == "pair") p.pairs[at(0)] = {whole(1), at(2), num(3), whole(4) != 0}; else if (k == "missed") p.missed[at(0)] = whole(1); else if (k == "since") p.since[rest(1)] = num(0); else if (k == "news") p.news.push_back({rest(3), num(0), whole(1), whole(2)}); else if (k == "stand" && !w.empty()) p.remember({w[0], {w.begin() + 1, w.end()}, r});
            else if (k == "out" && host && w.size() > 1) { Cue c; c.what = w[1]; const std::size_t m = static_cast<std::size_t>(clamp(whole(0), 0, 9)); for (std::size_t i = 2; i < 2 + m; ++i) c.args.push_back(at(i)); c.raw = rest(2 + m); late.push_back(c); }
        }
        p.state = StoryState::from(st); for (Run& r : p.runs) { r.wait = clamp(r.wait, 0, 240); r.still = clamp(r.still, 0, 30); r.pause = clamp(r.pause, 0, 5); } for (Chat& c : p.chats) { c.left = clamp(c.left, 0, 60); c.asked = clamp(c.asked, 0, 100); } for (auto& q : p.timers) q.second = clamp(q.second, 0, 300); for (auto& q : p.pairs) q.second.left = clamp(q.second.left, 0, 60); for (News& q : p.news) q.left = clamp(q.left, 0, 10); p.title_left = clamp(p.title_left, 0, 10); p.count = static_cast<int>(clamp(p.count, 0, 1e8));
        if (p.state.chapter.empty() != p.stage.empty() && head == "plot 1") return false; if ((!p.state.chapter.empty() && !p.story->chapter(p.state.chapter)) || (!p.stage.empty() && !p.story->chapter(p.stage))) return false;
        if (host && p.stage != p.state.chapter && !p.pending()) if (const Chapter* c = p.story->chapter(p.state.chapter)) { p.stage = c->id; p.place_ = real(c->at); }          // two halves of different files: the steps count
        for (Run& r : p.runs) { bool there = false; for (const Chat& c : p.chats) there = there || c.id == r.chat; if (!there) r.chat = 0; }
        if (host) { if (const Chapter* c = p.story->chapter(p.stage)) p.out.push_back(page(*c, p.place_)); for (const auto& s : p.standing) p.out.push_back(s.second); p.out.insert(p.out.end(), late.begin(), late.end()); } p.early = host; *this = std::move(p); return true;
    }

private:
    /// what follows an event, worked off in its order. steps: those that were done by it; what needs them opens when all of this is over
    struct Run { std::deque<Cue> rest; std::vector<int> who; bool all = false; std::string place; std::set<std::string> steps; int chat = 0; double wait = 0, still = 0, pause = 0; std::string stop; };
    struct Chat { std::set<int> ready; std::map<int, std::string> votes; double voted = -1; int id = 0; Conversation c; std::vector<int> who; bool all = false; std::string place; double left = 0, asked = 0; };                                     // left: seconds of the line; asked: how long everybody has been waiting for an answer. ready: who does not need to hear more of this line; votes: who has chosen which answer, the first one after `voted` seconds (a conversation with the mark `all`)
    struct Aside { int id = 0, who = 0; std::string person, then, in; Conversation c; double left = 0, asked = 0; V3 from; bool leaves = false, call = false; };                           // person: of the village; then: his answer, as long as the player says hello; from, in: where the player stood
    struct Pair { int who = 0; std::string place; double left = 0; bool helped = false; };                                                                                       // the first of two people; helped: a friend whom the computer plays is the second
    struct News { std::string text; double left = 0; int to = -1, but = -1; };
    const Story *story, *tale; std::shared_ptr<const Story> mail; const PlaceBook* book; StoryState state; Facts facts; bool seen = false, early = false, over_ = false; std::string stage, place_, ending_; std::map<int, int> parts_; std::map<std::string, int> lent; double title_left = 0; int bands = 0, count = 0; unsigned version_ = 0;      // early: begun or loaded, but the game has not fetched the cues that put the world in order. Until then nothing counts, the train may still stand anywhere
    std::list<Run> runs; std::list<Chat> chats; std::vector<std::pair<std::string, double>> timers; std::set<std::string> gone; std::map<std::string, Pair> pairs; std::map<std::string, int> missed; std::map<std::string, double> since; std::vector<News> news; std::map<std::string, Cue> standing; std::vector<Cue> out; std::list<Aside> asides; std::map<int, double> calm; Ramble ramble;
    together::Leave leave;                                                                 // everybody is waited for before a chapter ends
    static constexpr double kWide = 39 * kPi / 180, kStraight = 14 * kPi / 180, kBreath = .45;

    // ------------------------------------------------------------------ small questions
    Plot empty(bool letters) const { Plot p(*tale, *book); p.mail = mail; if (letters && mail) p.story = mail.get(); p.host = host; p.version_ = version_ + 1; return p; }
    const Facts::Person* somebody(int n) const { for (const auto& p : facts.people) if (p.number == n) return &p; return nullptr; }
    static bool on_rails(const Spot& s) { return s.line == "rail" || s.line == "siding"; }                     // the siding has the metres of the main line
    static bool by_key(const std::string& k) { return k == "use" || k == "look" || k == "match"; }
    /// how long a line stands: as long as somebody speaks and a breath more. What nobody has recorded stands as long as one needs to read it
    double seconds(const Line_& l) const { const Spoken* const v = tale->voice(record(l)); return v ? v->takes + (l.who == "letter" ? 2.5 : kBreath) : 2 + .06 * static_cast<double>(l.text.size()); }
    /// which recording belongs to a line; nothing: there is none
    std::string record(const Line_& l) const { if (l.text.find("{name}") != std::string::npos && named("{name}") == "Jonas" && tale->voice(l.id + ".jonas")) return l.id + ".jonas"; return tale->voice(l.id) ? l.id : std::string(); }          // the recordings of the letters stand there too
    /// whoever says hello says it with his own voice. Strangers who play along have none in the recordings and borrow one
    std::string record(const Line_& l, int player) const { const Facts::Person* const p = is_hero(player) || l.who != "you" ? nullptr : somebody(player); if (!p) return record(l); const std::string r = l.id + "." + (!p->role.empty() ? p->role : (p->part < 0 ? player : p->part) == 4 ? "mira" : (p->part < 0 ? player : p->part) == 6 ? "aylin" : "tomas"); return tale->voice(r) ? r : record(l); }
    double seconds(const Line_& l, int player) const { const Spoken* const v = tale->voice(record(l, player)); return v ? v->takes + kBreath : seconds(l); }
    static std::size_t place_in(const Conversation& c) { const Part& p = c.talk->parts.at(c.part); if (c.said) for (std::size_t i = 0; i < p.answers.size(); ++i) if (&p.answers[i] == c.said) return p.lines.size() + 1 + i; return c.line; }
    static std::string name(const std::vector<int>& who, bool all) { return all || who.empty() ? "all" : std::to_string(who[0]); }
    std::string real(const std::string& place) const { const Spot* s = book->find(place); return s && s->planned ? s->instead : place; }
    static Cue page(const Chapter& c, const std::string& place) { char b[32]; std::snprintf(b, sizeof b, "%.4g", c.clock); return {"chapter", {c.id, b, c.weather, place}, "chapter " + c.id}; }
    static bool part(const Chat& k, int p) { return k.all || std::find(k.who.begin(), k.who.end(), p) != k.who.end(); }
    bool busy(int p) const { for (const Chat& k : chats) if (part(k, p)) return true; return false; }
    bool pending() const { for (const Run& r : runs) for (const Cue& c : r.rest) if (c.what == "chapter") return true; return false; }                                         // the chapter is over, only its last words are missing
    bool held(const Step& q) const { for (const Run& r : runs) for (const std::string& n : q.need) if (r.steps.count(n)) return true; return false; }
    bool world(const Facts::Person& p, V3& w) const { if (p.in.empty()) { w = p.at; return true; } const auto i = facts.rides.find(p.in); if (i == facts.rides.end()) return false; w = from_ride(i->second.at, p.at); return true; }
    bool world(const Facts::Folk& f, V3& w) const { if (f.in.empty()) { w = f.at; return true; } const auto i = facts.rides.find(f.in); if (i == facts.rides.end()) return false; w = from_ride(i->second.at, f.at); return true; }
    bool world(const Spot& s, V3& w) const { if (s.planned) return false; if (s.kind == SpotKind::Vehicle) { const auto i = facts.rides.find(s.name); if (i != facts.rides.end()) { w = i->second.at.at; return true; } } if (s.in.empty()) { w = s.at; return true; } const auto i = facts.rides.find(s.in); if (i == facts.rides.end()) return false; w = from_ride(i->second.at, s.at); return true; }
    /// from the feet of a person to a place; in the same vehicle nobody has to know where it is
    bool way(const Facts::Person& p, const Spot& s, V3& d) const { if (!s.in.empty() && s.in == p.in && !s.planned) { d = s.at - p.at; return true; } V3 a, b; if (!world(p, a) || !world(s, b)) return false; d = b - a; return true; }
    /// metres between a place and the body of a person; who sits in a vehicle is there (a letter for the driver of the post bus)
    double far(const Facts::Person& p, const Spot& s) const { V3 d; if (s.kind == SpotKind::Vehicle && s.name == p.in) return 0; if (!way(p, s, d)) return 1e9; d.z -= clamp(d.z, 0, 1.9); return length(d); }
    bool reached(const Facts::Person& p, const Spot& s) const {
        V3 d; if (!way(p, s, d) || std::hypot(d.x, d.y) > s.reach || std::abs(d.z) > std::max(3., s.reach / 2)) return false; const auto i = facts.rides.find(p.in);
        return p.in.empty() || p.in == s.in || s.reach > 50 || i == facts.rides.end() || std::abs(i->second.speed) < 4;                                       // who only drives past a house has not arrived there
    }
    bool sees(const Facts::Person& p, const Spot& s, double cone, double most) const { V3 w; if (!world(s, w)) return false; const V3 d = w - p.eye; const double n = length(d); if (n > most || (n > .7 && dot(d / n, unit(p.look)) < std::cos(cone))) return false; return n < 1 || !facts.free || facts.free(p.eye, w - d * (.6 / n)); }
    /// looks roughly at it; for a person only the direction counts, not the height. Inside a vehicle an extra asks for this: the old book in the cab must not take the key away from the driver's seat
    bool aims(const Facts::Person& p, const Spot& s, double slack) const { V3 w, l = p.look; if (!world(s, w)) return false; V3 d = w - p.eye; if (s.kind == SpotKind::Person) d.z = l.z = 0; const double n = length(d); return n < .3 || dot(d / n, unit(l)) > std::cos(28 * kPi / 180 + slack / 4); }
    static double turn_by(double a) { return std::remainder(a, 2 * kPi); }
    /// how far somebody has to turn to look in the direction of a place, + to the right
    static double turn(const Facts::Person& p, const Spot& s) { return turn_by(s.yaw - yaw_of(p.look)); }
    double apart(const Facts::Person& a, const Facts::Person& b) const { V3 u, v; if (!a.in.empty() && a.in == b.in) return length(a.at - b.at); return world(a, u) && world(b, v) ? length(u - v) : 1e9; }
    /// an extra is open that can no longer be done after this step. Then it does not happen by itself to somebody who just stays in the car: they have to get out and in again
    bool loses(const Step& q) const { for (const Step* o : story->open(state)) if (o->extra && std::count(o->need.begin(), o->need.end(), "!" + q.id)) return true; return false; }
    /// everybody sits in this vehicle
    bool together(const std::string& ride) const { for (const auto& p : facts.people) if (p.in != ride) return false; return true; }
    /// somebody and everybody in the same vehicle
    std::vector<int> mates(int n) const { std::vector<int> o{n}; if (const Facts::Person* p = somebody(n)) if (!p->in.empty()) for (const auto& q : facts.people) if (q.number != n && q.in == p->in) o.push_back(q.number); return o; }
    bool hears(const Chat& k, int n) const { if (part(k, n)) return true; const Facts::Person* p = somebody(n); if (!p) return false; for (const int i : k.who) if (const Facts::Person* q = somebody(i)) if ((!q->in.empty() && q->in == p->in) || apart(*p, *q) < 12) return true; const Spot* s = book->find(k.place); return s && far(*p, *s) < 12; }
    bool may_answer(const Chat& k, int n) const { if (votes(k)) return part(k, n); if (takers(k) > 1 && k.asked < together::kOthers && n != leader(k)) return false; return part(k, n) || (k.asked > 25 && hears(k, n)); }
    const Chat* heard(int n) const { const Chat* o = nullptr; for (const Chat& k : chats) { if (part(k, n)) return &k; if (!o && hears(k, n)) o = &k; } return o; }
    /// nothing in the world can cause this step now: its place is only planned, or its vehicle or the train does not exist
    bool stuck(const Step& q) const {
        if (q.on.empty()) return false;
        for (const std::string& e : q.on) {
            const auto w = gl::words(e); if (w.size() < 2) return false; const std::string& k = w[0]; const Spot* s = book->find(w.back());
            if (k == "train") { if (facts.train.ok && (w[1] != "coupled" || (s && (facts.rides.count(s->in) || std::count(facts.train.cars.begin(), facts.train.cars.end(), s->in))))) return false; }
            else if (k == "enter") { if (facts.rides.count(w.back())) return false; }
            else if (by_key(k) || k == "reach" || k == "see") { if (s && !s->planned && (s->in.empty() || facts.rides.count(s->in))) return false; }
            else return false;
        }
        return true;
    }
    /// what somebody can use here. Where nothing can be done because something is not built yet, the key goes on from anywhere: first through the extras, so that nothing of the story is lost
    std::vector<Usable> list(const Facts::Person& p, double slack) const {
        std::vector<Usable> o; if (busy(p.number) || pending() || meeting) return o; const Step *way_out = nullptr, *aside = nullptr; bool waits = false;
        for (const Step* q : story->open(state)) {
            if (held(*q)) continue; if (stuck(*q)) { const Step*& a = q->extra ? aside : way_out; if (!a) a = q; continue; } if (!q->extra && q->on.empty()) waits = true;
            for (const std::string& e : q->on) { const auto w = gl::words(e); if (w.size() < 2 || !by_key(w[0])) continue; const Spot* s = book->find(w.back()); if (!s || (p.doing != Doing::Foot && s->in != p.in && s->name != p.in)) continue; const double d = far(p, *s); if (d > s->reach + slack || (w[0] == "match" && std::abs(turn(p, *s)) > kStraight + slack / 5) || (q->extra && !p.in.empty() && s->name != p.in && !aims(p, *s, slack))) continue; bool twice = false; for (const Usable& u : o) twice = twice || u.place == s->name; if (!twice) o.push_back({s->name, s->hint.empty() || state.chapter == "letters" ? q->goal : s->hint, d}); }
        }
        std::stable_sort(o.begin(), o.end(), [](const Usable& a, const Usable& b) { return a.far < b.far; }); if (aside && (way_out || waits)) way_out = aside; if (o.empty() && way_out) o.push_back({gl::words(way_out->on[0]).back(), "Go on. This place is still being built.", 0}); return o;
    }

    // ------------------------------------------------------------------ words
    std::string named(std::string s) const { const Facts::Person* p = hero(); const std::string n = p && !p->name.empty() && p->name != "Player" ? p->name : "Jonas"; for (std::size_t i; (i = s.find("{name}")) != std::string::npos;) s.replace(i, 6, n); return s; }
    std::string speaker(const std::string& id, int viewer) const {
        if (id == "you") return is_hero(viewer) ? "You" : named("{name}"); const auto own = story->names.find(id); std::string s = own != story->names.end() ? own->second : id; if (!s.empty() && s[0] >= 'a' && s[0] <= 'z') s[0] = static_cast<char>(s[0] - 32);
        for (const auto& p : facts.people) if (p.role == id && !id.empty()) return s + " (" + (p.number == viewer ? "you" : p.name) + ")"; return s;
    }
    void tell(std::string t, int to = -1, int but = -1) { for (char& c : t) if (static_cast<unsigned char>(c) < 32) c = ' '; news.push_back({t, 6, to, but}); if (news.size() > 6) news.erase(news.begin()); ++version_; }      // a name from the network must not bring lines into text()
    /// leads somebody to the exact place of the photograph, and out of the car if somebody has to be helped into it
    std::string guide(const Facts::Person& p, double from = 25) const {
        if (busy(p.number) || pending()) return "";
        for (const Step* q : story->open(state)) if (!held(*q)) for (const std::string& e : q->on) {
            const auto w = gl::words(e); if (w.size() > 1 && w[0] == "enter" && p.in == w[1] && loses(*q)) return "Get out first."; const Spot* s = w.size() > 1 && w[0] == "match" ? book->find(w[1]) : nullptr; V3 d; if (!s || !way(p, *s, d) || std::hypot(d.x, d.y) > from || std::abs(d.z) > 3) continue;
            if (std::hypot(d.x, d.y) > s->reach) { const double a = turn_by(yaw_of(d) - yaw_of(p.look)); if (std::hypot(d.x, d.y) > 8) return std::abs(a) < kPi / 2 ? "Further along the platform" : "The other way along the platform"; return std::abs(a) < kPi / 4 ? "A little forward" : std::abs(a) > kPi * .75 ? "A little back" : a > 0 ? "A little to the right" : "A little to the left"; }
            const double a = turn(p, *s); return std::abs(a) <= kStraight ? "" : a > 0 ? "Turn a little to the right" : "Turn a little to the left";
        }
        return "";
    }
    void letters_near(const Facts::Person& p, Words& w) const {
        std::vector<std::pair<double, const Step*>> o; for (const Step* q : story->open(state)) { const Spot* s = book->find(gl::words(q->on[0]).back()); V3 d; o.emplace_back(s && way(p, *s, d) ? std::hypot(d.x, d.y) : 1e9, q); } std::sort(o.begin(), o.end()); if (o.empty()) return;
        w.goal = std::to_string(o.size()) + (o.size() == 1 ? " old letter is" : " old letters are") + " still in the mail bag."; for (std::size_t i = 0; i < o.size() && i < 3; ++i) { const Spot* const s = book->find(gl::words(o[i].second->on[0]).back()); const int by = o[i].first > 300 ? 100 : 10; w.extras.push_back(o[i].second->goal + (s && !s->text.empty() ? ": " + s->text : std::string()) + (o[i].first < 1e8 ? ", " + std::to_string(static_cast<int>(o[i].first / by + .5) * by) + " m" : std::string())); }
    }

    // ------------------------------------------------------------------ what follows an event
    /// everything that a player who starts here would have done: the main steps, and the first answer everywhere. was: what has changed in the valley for ever
    StoryState before(const std::string& id, std::vector<Cue>& was) const {
        StoryState s; if (id == "letters" || story->chapters.empty() || story->chapters[0].id == id) return s; std::vector<Cue> c; story->begin(s, story->chapters[0].id, c); std::deque<Cue> q(c.begin(), c.end());
        for (int guard = 0; guard < 5000; ++guard) {
            c.clear(); if (q.empty()) { const Step* go = nullptr; for (const Step* a : story->open(s)) if (!a->on.empty() && (!go || (go->extra && !a->extra))) go = a; if (!go) break; story->finish(s, *go, "0", 0, c); q.insert(q.end(), c.begin(), c.end()); continue; }
            const Cue k = q.front(); q.pop_front(); if (k.what == "chapter" && k.args[0] == id) break; if (lasts(k.what)) was.push_back(k); if (k.what != "say" || k.args.empty()) continue;
            Conversation v; if (v.start(*story, k.args[0], s, "0", c)) for (int i = 0; i < 500 && !v.over; ++i) { if (v.now()) { v.next(s, "0", c); continue; } const auto a = v.answers(s); if (a.empty()) break; v.choose(*a[0], s, "0", c); } q.insert(q.end(), c.begin(), c.end());
        }
        if (const Chapter* h = story->chapter(id)) for (const Step& a : h->steps) s.done.erase(a.id); return s;
    }
    void fire(const Step& q, const std::vector<int>& who, bool all, const std::string& place) { std::vector<Cue> c; story->finish(state, q, name(who, all), facts.clock, c); pairs.erase(q.id); add(who, all, place, c); }
    void add(const std::vector<int>& who, bool all, const std::string& place, const std::vector<Cue>& c) { runs.emplace_back(); Run& r = runs.back(); r.who = who; r.all = all || who.empty(); r.place = place; for (const Cue& q : c) later(r, q); ++version_; settle(0); }
    static void later(Run& r, const Cue& c) { if (c.what == "done") r.steps.insert(c.args[0]); else if (c.what != "wait_second") r.rest.push_back(c); }
    void settle(double dt) { for (auto i = runs.begin(); i != runs.end();) { if (work(*i, dt)) { i = runs.erase(i); ++version_; } else ++i; } }
    /// true: nothing is left
    bool work(Run& r, double dt) {
        if (r.chat) return false; r.pause = std::max(0., r.pause - dt); if (r.pause > 0) return false;
        if (!r.stop.empty()) { r.wait += dt; r.still = std::abs(facts.train.speed) < .1 ? r.still + dt : 0; if (!stands(r) && r.wait < 240) return false; r.stop.clear(); }
        while (!r.rest.empty()) {
            const Cue c = r.rest.front(); const std::string a = c.args.empty() ? "" : c.args[0];
            if (c.what == "say") { if (occupied(r)) return false; r.rest.pop_front(); start(r, a); if (r.chat) return false; continue; }
            if (c.what == "chapter") {                                                   // the last words of everybody first; then a moment for the game to put people and things to their places
                if (runs.size() > 1 || !chats.empty()) return false; r.rest.pop_front(); const Chapter* h = story->chapter(a); if (!h) continue; stage = a; place_ = real(h->at); title_left = 6; since.clear(); gone.clear(); timers.clear(); missed.clear(); pairs.clear(); leave = {}; for (auto i = standing.begin(); i != standing.end();) { if (lasts(i->second.what)) ++i; else i = standing.erase(i); }
                out.push_back(page(*h, place_)); ++version_; r.pause = 2; return false;
            }
            r.rest.pop_front(); if (c.what == "wait") { if (c.args.size() > 1) timers.emplace_back(c.args[1], std::atof(a.c_str())); continue; }
            give(r, c); if (c.what == "train" && a == "stop") { r.stop = c.args.size() > 1 ? c.args[1] : "here"; r.wait = r.still = 0; return false; }
        }
        return true;
    }
    /// has the train done what "train stop" asked for? Without a train there is nothing to wait for, and a train that has been standing somewhere else for a while will not come any more
    bool stands(const Run& r) const { if (!facts.train.ok) return true; if (r.still <= 0) return false; if (r.stop == "here" || r.still > 20) return true; const Spot* s = book->find(r.stop); return !s || !on_rails(*s) || (std::max(facts.train.front, facts.train.back) > s->metre - 60 && std::min(facts.train.front, facts.train.back) < s->metre + 60); }
    bool occupied(const Run& r) const { for (const Chat& k : chats) { if (r.all || k.all) return true; for (const int i : r.who) if (part(k, i)) return true; } return false; }
    static bool lasts(const std::string& k) { return k == "open" || k == "light" || k == "concrete" || k == "other_light"; }
    /// what a saved game has to set up again: the last word about the train, the weather, the water ..., and every gate that was opened
    void remember(const Cue& c) { for (const char* k : {"train", "weather", "boat", "water", "silver_car", "beat", "band", "phone", "concrete", "other_light"}) if (c.what == k) standing[k] = c; if (c.what == "open" || c.what == "light") standing[c.raw] = c; }
    /// is this cue the last word about something that lasts? Then a loaded game hears it anyway
    bool stands_for(const Cue& c) const { for (const auto& s : standing) if (s.second.raw == c.raw) return true; return false; }
    /// a cue for the game; the plot itself writes the short messages about it
    void give(const Run& r, const Cue& c0) {
        Cue c = c0; const std::string a = c.args.empty() ? "" : c.args[0]; const Spot* s = book->find(a);
        if (c.what == "give") { const std::string n = name(r.who, r.all); c.args = {a, n}; std::string t = s ? s->text : a; if (!t.empty() && t.back() == '.') t.pop_back(); if (n == "all") tell("You have " + t + "."); else { const int i = std::atoi(n.c_str()); const Facts::Person* p = somebody(i); tell("You have " + t + ".", i); if (facts.people.size() > 1 && p) tell(p->name + " has " + t + ".", -1, i); } }
        else if (c.what == "save") { place_ = real(a); c.args = {place_}; tell("Saved."); } else if (c.what == "ending") ending_ = a; else if (c.what == "credits") over_ = true; else if (c.what == "gift") tell("You got a present: " + present_name(a) + ".");
        remember(c); out.push_back(c); ++version_;
    }

    // ------------------------------------------------------------------ conversations
    void start(Run& r, const std::string& id) { std::vector<Cue> o; Chat k; k.id = ++count; k.who = r.who; k.all = r.all; k.place = r.place; const bool ok = k.c.start(*story, id, state, name(r.who, r.all), o); if (ok && k.c.talk->all) k.all = true; sort(r, o); if (!ok || k.c.over) return; k.left = k.c.now() ? seconds(*k.c.now()) : 0; chats.push_back(k); r.chat = k.id; ++version_; }
    /// what a line causes happens with the line; what the end of the conversation causes waits for its turn, and if a step is done by it, that concerns everybody
    void sort(Run& r, const std::vector<Cue>& o) { bool with = true; for (const Cue& c : o) { if (c.what == "done") r.all = true; if (c.what == "done" || c.what == "chapter") with = false; if (with && c.what != "say" && c.what != "wait") give(r, c); else later(r, c); } }
    void go_on(Chat& k, const Answer* a = nullptr) {
        const int id = k.id; Run* r = nullptr; for (Run& q : runs) if (q.chat == id) r = &q; std::vector<Cue> o; const std::string n = name(k.who, k.all);
        if (a) k.c.choose(*a, state, n, o); else if (k.c.now()) k.c.next(state, n, o); else { k.c.over = true; story->follow(state, "say " + k.c.talk->id, n, facts.clock, o); }
        ++version_; k.asked = 0; k.ready.clear(); k.votes.clear(); k.voted = -1; k.left = k.c.now() ? seconds(*k.c.now()) : 0; if (r) sort(*r, o); if (!k.c.over) return; if (r) r->chat = 0; chats.remove_if([&](const Chat& q) { return q.id == id; });
    }
    void tick(Chat& k, double dt) {
        if (k.c.now()) { k.left -= dt; if (k.left <= 0 || (!k.ready.empty() && all_ready(k))) go_on(k); return; } if (k.c.answers(state).empty()) { go_on(k); return; }                                       // no answer is left: the conversation is over
        const double was = k.asked; k.asked += dt; if ((was <= 25 && k.asked > 25) || (was <= together::kOthers && k.asked > together::kOthers)) ++version_; if (!k.votes.empty() && count_votes(k)) return; if (k.asked > 60 && !k.all) { k.all = true; ++version_; }
    }
    /// who has left the game is waited for no longer, and somebody else carries what they carried, until whoever has the same part is back
    void who_left() {
        const auto tidy = [&](std::vector<int>& w, bool& all) { w.erase(std::remove_if(w.begin(), w.end(), [&](int i) { return !somebody(i); }), w.end()); if (w.empty()) all = true; }; for (Chat& k : chats) { for (auto i = k.ready.begin(); i != k.ready.end();) { if (somebody(*i)) ++i; else i = k.ready.erase(i); } for (auto i = k.votes.begin(); i != k.votes.end();) { if (somebody(i->first)) ++i; else i = k.votes.erase(i); } } for (Run& r : runs) tidy(r.who, r.all); for (Chat& k : chats) tidy(k.who, k.all);
        for (auto i = pairs.begin(); i != pairs.end();) { if (somebody(i->second.who)) ++i; else i = pairs.erase(i); } int first = facts.people[0].number; for (const auto& p : facts.people) first = std::min(first, p.number); for (const auto& i : state.items) if (i.second != "all" && !lent.count(i.first)) { const int n = std::atoi(i.second.c_str()); const auto q = parts_.find(n); if (q != parts_.end()) for (const auto& p : facts.people) if (p.number == n && p.part >= 0 && p.part != q->second) lent[i.first] = q->second; }          // the number belongs to somebody else now: the thing belongs to the part
        for (auto& i : state.items) if (i.second != "all" && !somebody(std::atoi(i.second.c_str()))) { if (const auto q = parts_.find(std::atoi(i.second.c_str())); q != parts_.end() && !lent.count(i.first)) lent[i.first] = q->second; i.second = std::to_string(first); ++version_; }
        for (auto i = lent.begin(); i != lent.end();) { const Facts::Person* p = nullptr; for (const auto& q : facts.people) if (q.part >= 0 && q.part == i->second) p = &q; const auto t = state.items.find(i->first); if (t != state.items.end() && !p) { ++i; continue; } if (p && t != state.items.end() && t->second != "all") { t->second = std::to_string(p->number); ++version_; } i = lent.erase(i); }
        for (const auto& p : facts.people) if (p.part >= 0) parts_[p.number] = p.part;
    }

    // ------------------------------------------------------------------ talks on a ride (gl_ramble.h)
    void on_ride(double dt) { if (ramble.step(*story, state, facts, *book, since, dt, count, [&](int n) { return pending() || over_ || heard(n) != nullptr || overheard(n) != nullptr; }, [&](const Line_& l) { return seconds(l); })) ++version_; }
    /// what this player hears of it: he sits in the same vehicle
    const Line_* riding(int n) const { const Facts::Person* const p = somebody(n); return p && !p->in.empty() && p->in == ramble.in ? ramble.now() : nullptr; }
    void skip_ride(int n) { const Line_* const l = riding(n); if (!l || seconds(*l) - ramble.left < .35) return; ramble.next(state); ramble.left = ramble.now() ? seconds(*ramble.now()) : 0; ++version_; }

    // ------------------------------------------------------------------ small talk
    static bool lives_on(const std::string& flag) { return flag.compare(0, 4, "met_") == 0 || flag.compare(0, 5, "said_") == 0 || flag.compare(0, 5, "turn_") == 0 || flag.compare(0, 5, "last_") == 0; }
    std::string called_in_talk(int n) const { if (is_hero(n)) return "you"; const Facts::Person* const p = somebody(n); return p && !p->role.empty() ? p->role : "player_" + std::to_string(n); }
    std::string named_player(int n) const { if (is_hero(n)) return named("{name}"); const Facts::Person* const p = somebody(n); return p ? p->name : std::string(); }
    /// under whose name the conversations of somebody stand: his own, or that of the one who is with him
    std::string root(const std::string& who) const { const std::string b = "hello_" + who + "_"; const auto i = tale->talks.lower_bound(b); if (i != tale->talks.end() && i->first.compare(0, b.size(), b) == 0) return who; const auto f = tale->folk.find(who); return f == tale->folk.end() ? std::string() : f->second.with; }
    /// the story, and what one can see of the day: this is what the conditions of village.talk ask. Its chapter is empty, so that nothing of the story happens by it
    StoryState mind(const std::string& who) const {
        StoryState s = state; s.chapter.clear(); const auto is = [&](const std::string& k, bool yes) { if (yes) s.flags[k] = 1; else s.flags.erase(k); }; const double h = facts.hour; const bool wet = facts.rain > .12 || facts.storm > .3; is(stage == "letters" ? "valley" : stage, true); is("morning", h >= 4 && h < 11); is("noon", h >= 11 && h < 14); is("afternoon", h >= 14 && h < 17.5); is("evening", h >= 17.5 || h < 4);
        is("rain", wet); is("storm", facts.storm > .3); is("fair", !wet && facts.cloud < .6); is("friend", who == "mira" || who == "tomas" || who == "aylin" || who == "beat"); is("known", state.flag("said_" + root(who)) != 0); return s;
    }
    bool knows(const std::string& who) const { const auto f = tale->folk.find(who); if (f == tale->folk.end() || f->second.name.empty()) return false; if (state.flag("met_" + who)) return true; const StoryState s = mind(who); for (const std::string& c : f->second.known) if (Story::true_(s, c)) return true; return false; }
    std::string called(const std::string& who) const { const auto f = tale->folk.find(who); return f == tale->folk.end() ? speaker(who, -1) : knows(who) ? f->second.name : f->second.before; }
    /// what somebody can answer now: number (10: "again") and conversation. Whoever has a line in it has to be there too
    std::vector<std::pair<int, const Talk*>> candidates(const std::string& who) const {
        std::vector<std::pair<int, const Talk*>> o; const std::string b = "hello_" + root(who) + "_"; const StoryState s = mind(who); const Facts::Folk *me = nullptr; for (const auto& f : facts.folk) if (f.who == who) me = &f;
        for (auto i = tale->talks.lower_bound(b); i != tale->talks.end() && i->first.compare(0, b.size(), b) == 0; ++i) {
            const Talk& t = i->second; if (!Story::all(s, t.parts.at(t.first).need)) continue; bool all = true;
            if (me && me->here) for (const auto& q : t.parts) for (const Line_& l : q.second.lines) { if (l.who == "you" || l.who == who) continue; bool there = false; for (const auto& f : facts.folk) there = there || (f.who == l.who && f.here && f.in == me->in && length(f.at - me->at) < 4); all = all && there; }
            if (all) o.emplace_back(i->first == b + "again" ? 10 : std::atoi(i->first.c_str() + b.size()), &t);
        }
        return o;
    }
    bool answers_now(const std::string& who) const { for (const auto& c : candidates(who)) if (c.first < 10) return true; return false; }
    static bool speaks_in(const Talk& t, const std::string& who) { for (const auto& q : t.parts) for (const Line_& l : q.second.lines) if (l.who == who) return true; return false; }
    std::set<std::string> people_in(const Aside& k) const { std::set<std::string> o{k.person}; const auto f = tale->folk.find(k.person); if (f != tale->folk.end() && !f->second.with.empty()) { const auto t = tale->talks.find(k.then); if (speaks_in(*k.c.talk, f->second.with) || (t != tale->talks.end() && speaks_in(t->second, f->second.with))) o.insert(f->second.with); } return o; }
    /// takes part in a conversation already, of the story or of somebody else
    bool taken(const std::string& who) const { for (const Chat& k : chats) if (speaks_in(*k.c.talk, who)) return true; for (const Aside& k : asides) if (people_in(k).count(who)) return true; return ramble.speaks(who); }
    /// something of the story is so near that the player rather wants that
    bool story_near(const Facts::Person& p) const { for (const Step* q : story->open(state)) if (!held(*q)) for (const std::string& e : q->on) { const auto w = gl::words(e); const Spot* const s = w.size() > 1 && by_key(w[0]) ? book->find(w.back()) : nullptr; if (s && far(p, *s) < s->reach + .3) return true; } return false; }
    bool may_chat(const Facts::Person& p) const {
        const auto c = calm.find(p.number); if (p.doing != Doing::Foot || busy(p.number) || aside(p.number) || pending() || stage.empty() || over_ || (c != calm.end() && c->second > 0)) return false; for (const auto& q : pairs) if (q.second.who == p.number) return false;
        for (const Chat& k : chats) if (hears(k, p.number)) return false; return list(p, 0).empty() && !story_near(p) && guide(p, 8).empty();
    }
    /// the player says hello, then he gets an answer: the first one that he has not heard; after that a short one, and then the old ones once more. Never the same twice in a row
    void greet(const Facts::Person& p, const std::string& who) {
        const Facts::Folk* f = nullptr; for (const auto& q : facts.folk) if (q.who == who) f = &q; if (!f || !may_chat(p) || taken(who)) return; V3 w; if (!f->here || !world(*f, w) || length(w - p.eye) > (p.number == 0 ? 3.2 : 15)) return;          // a guest sees him at his own computer, perhaps some steps away from where the host has him
        const std::string r = root(who); const int said = state.flag("said_" + r), turn_ = state.flag("turn_" + r); const Talk* t = nullptr; const auto all = candidates(who); const auto pick = [&](const std::function<bool(int)>& ok) { for (const auto& c : all) if (!t && ok(c.first)) t = c.second; };
        pick([&](int n) { return n < 10 && !(said >> n & 1); }); if (state.flag("last_" + r) != 10) pick([](int n) { return n == 10; }); pick([&](int n) { return n < 10 && n > turn_; }); pick([](int n) { return n < 10; }); if (!t) return;
        const StoryState s0 = mind(who); std::vector<const Talk*> g; for (const bool other : {true, false}) if (g.empty()) for (auto i = tale->talks.lower_bound("hello_you_"); i != tale->talks.end() && i->first.compare(0, 10, "hello_you_") == 0; ++i) if (Story::all(s0, i->second.parts.at("start").need) && !(other && std::atoi(i->first.c_str() + 10) == state.flag("last_you"))) g.push_back(&i->second);
        Aside k; k.id = ++count; k.who = p.number; k.person = who; k.then = t->id; k.from = p.at; k.in = p.in; StoryState s = s0; std::vector<Cue> o; if (!g.empty()) { const Talk* const h = g[(static_cast<std::uint32_t>(k.id) * 2654435761u >> 9) % g.size()]; state.flags["last_you"] = std::atoi(h->id.c_str() + 10); k.c.start(*tale, h->id, s, who, o); } if (g.empty() || k.c.over) answer_of(k, s);
        ++version_; if (k.c.over) return; k.left = k.c.now() ? seconds(*k.c.now(), k.who) : 0; asides.push_back(k);
    }
    /// the answer begins: from now on it has been heard
    void answer_of(Aside& k, StoryState& s) {
        const std::string t = k.then, r = root(k.person); k.then.clear(); const int n = t.compare(t.size() - 5, 5, "again") == 0 ? 10 : std::atoi(t.c_str() + t.rfind('_') + 1); state.flags["last_" + r] = n; if (n < 10) { state.flags["said_" + r] |= 1 << n; state.flags["turn_" + r] = n; } std::vector<Cue> o; k.c.start(*tale, t, s, k.person, o); keep(s);
    }
    void keep(const StoryState& s) { for (const auto& f : s.flags) if (f.first.compare(0, 4, "met_") == 0) state.flags[f.first] = f.second; }
    void go_on(Aside& k, const Answer* a = nullptr) {
        StoryState s = mind(k.person); std::vector<Cue> o; if (a) k.c.choose(*a, s, k.person, o); else if (k.c.now()) k.c.next(s, k.person, o); keep(s); if (k.leaves) k.c.over = true; else if (k.c.over && !k.then.empty()) answer_of(k, s); ++version_; k.asked = 0; k.left = k.c.now() ? seconds(*k.c.now(), k.who) : 0;
    }
    void tidy() { asides.remove_if([](const Aside& k) { return k.c.over; }); }
    static std::string first_voice(const Talk& t) { for (const Line_& l : t.parts.at(t.first).lines) if (l.who != "you") return l.who; return std::string(); }
    /// whoever goes away is let go after the sentence; for the story one stops in the middle of it
    void mind_asides(double dt) {
        for (Aside& k : asides) {
            const Facts::Person* const p = somebody(k.who); bool stop = !p || (!k.call && (p->doing != Doing::Foot || p->in != k.in)) || busy(k.who) || pending(); if (!stop) for (const Chat& c : chats) { stop = stop || hears(c, k.who); for (const std::string& n : people_in(k)) stop = stop || speaks_in(*c.c.talk, n); }
            if (!stop && !k.call) { double n = length(p->at - k.from); V3 w; for (const auto& f : facts.folk) if (f.who == k.person && f.here && world(f, w)) n = std::min(n, length(w - p->eye)); if (n > 9) stop = true; else if (n > 4.5) k.leaves = true; }
            if (stop || (!k.c.now() && (k.leaves || (k.asked += dt) > 20))) { k.c.over = true; ++version_; continue; } if (k.c.now() && (k.left -= dt) <= 0) go_on(k);
        }
        tidy();
    }
    const Aside* overheard(int n) const { const Aside* o = nullptr; const Facts::Person* const p = somebody(n); for (const Aside& k : asides) { if (k.who == n) return &k; const Facts::Person* const q = somebody(k.who); if (!o && p && q && apart(*p, *q) < (k.call ? 60 : 7)) o = &k; } return o; }
    /// a conversation as it stands in the text of the host. false: there is no such place
    static bool go_to(Conversation& c, const Story* s, const std::string& id, const std::string& part_, int line) {
        const auto i = s->talks.find(id); if (i == s->talks.end()) return false; const auto j = i->second.parts.find(part_); if (j == i->second.parts.end()) return false; c.story = s; c.talk = &i->second; c.part = part_; const std::size_t all = j->second.lines.size(), at = static_cast<std::size_t>(std::max(line, 0)); c.line = std::min(at, all); if (at > all && at - all <= j->second.answers.size() && !j->second.answers[at - all - 1].line.text.empty()) c.said = &j->second.answers[at - all - 1]; c.over = false; return true;
    }

    // ------------------------------------------------------------------ several players (gl_together.h): nobody drags the others along
    static bool hero(const Facts::Person& p) { return p.part < 0 ? p.number == 0 : p.part == 0; }
    /// whoever plays the grandson
    const Facts::Person* hero() const { for (const auto& p : facts.people) if (hero(p)) return &p; return nullptr; }
    bool is_hero(int n) const { const Facts::Person* const p = somebody(n); return p ? hero(*p) : n == 0 && !hero(); }
    int takers(const Chat& k) const { int n = 0; for (const auto& p : facts.people) n += part(k, p.number); return n; }
    bool all_ready(const Chat& k) const { for (const auto& p : facts.people) if (part(k, p.number) && !k.ready.count(p.number)) return false; return true; }
    /// whoever has begun the conversation; if the story itself has, the grandson
    int leader(const Chat& k) const { for (const int i : k.who) if (somebody(i)) return i; if (const Facts::Person* const p = hero()) return p->number; return facts.people.empty() ? 0 : facts.people[0].number; }
    /// everybody chooses, and the majority counts
    bool votes(const Chat& k) const { return k.c.talk->all && takers(k) > 1; }
    /// true: it is decided and the conversation has gone on
    bool count_votes(Chat& k) {
        if (k.votes.empty()) return false; const int all = takers(k); if (static_cast<int>(k.votes.size()) < all && k.asked < std::max(together::kVote, k.voted + together::kLast)) return false; const auto w = state.items.find("watch"); const std::string best = together::majority(k.votes, w == state.items.end() || w->second == "all" ? -1 : std::atoi(w->second.c_str()));
        for (const Answer* const a : k.c.answers(state)) if (a->id == best) { go_on(k, a); return true; } k.votes.clear(); k.voted = -1; return false;
    }
    std::string called_by(int n, int viewer) const { const Facts::Person* const p = somebody(n); return n == viewer ? "you" : p ? p->name : std::string(); }
    /// the small line below a conversation
    void who_waits(const Chat& k, int viewer, Words& w) const {
        if (takers(k) < 2) return; if (k.c.now()) { std::vector<std::string> n; for (const int i : k.ready) if (i != viewer) n.push_back(called_by(i, viewer)); if (k.ready.count(viewer)) n.push_back("you"); if (!n.empty()) w.together = "Ready: " + together::list(n); return; } const auto all = k.c.answers(state); if (all.empty()) return;
        if (votes(k)) { std::vector<std::string> n; for (const auto& v : k.votes) if (v.first != viewer) n.push_back(called_by(v.first, viewer)); const auto mine = k.votes.find(viewer); if (mine != k.votes.end()) { n.push_back("you"); for (std::size_t i = 0; i < all.size(); ++i) if (all[i]->id == mine->second) w.chosen = static_cast<int>(i); } w.together = "Everybody chooses." + (n.empty() ? std::string() : " Chosen: " + together::list(n) + "."); return; }
        const int l = leader(k); if (may_answer(k, viewer)) { if (l != viewer) w.together = "You may answer, too."; return; } w.together = called_by(l, viewer) + " answers."; for (const Answer* const a : all) w.sees.push_back(named(a->text));
    }
    static std::string together_text(const Chat& k) { std::string o; if (!k.ready.empty()) { o = "ready "; for (const int i : k.ready) o += (o.size() > 6 ? "," : "") + std::to_string(i); o += "\n"; } for (const auto& v : k.votes) o += "vote " + std::to_string(v.first) + " " + v.second + " " + std::to_string(k.voted) + "\n"; return o; }
    bool sits_in(const std::string& ride) const { for (const auto& p : facts.people) if (p.in == ride) return true; return false; }
    /// this step ends the chapter as soon as somebody gets into a vehicle
    static bool goes_on(const Step& q, const std::string& e) { if (e.compare(0, 6, "enter ") != 0) return false; for (const std::string& a : q.act) if (a.compare(0, 8, "chapter ") == 0) return true; return false; }
    /// a paper band of this chapter can still be found
    bool band_open() const { for (const Step* q : story->open(state)) if (q->extra && !held(*q) && !stuck(*q)) for (const std::string& a : q->act) if (a.compare(0, 4, "say ") == 0) { const auto t = story->talks.find(trim(a.substr(4))); if (t != story->talks.end()) for (const auto& p : t->second.parts) for (const auto& b : p.second.before) for (const std::string& c : b) if (c.compare(0, 10, "add traces") == 0) return true; } return false; }
    /// true: everybody is there, or has been waited for. Alone there is nothing to wait for, but once somebody may ask whether everything has been seen
    bool all_leave(const Step& q, const std::string& ride, const std::vector<int>& who, double dt) {
        if (leave.step != q.id) {
            leave = {}; leave.step = q.id; leave.ride = ride; leave.left = facts.people.size() > 1 ? together::kLeave : 0; ++version_; const std::string f = "asked_" + state.chapter;
            if (!state.flag(f) && band_open() && !who.empty() && call(who[0], "call_seen_" + state.chapter, true)) { state.flags[f] = 1; leave.least = together::kAsk; }
        } else { const double was = std::ceil(leave.left / 10); leave.left -= dt; leave.least -= dt; if (std::ceil(leave.left / 10) != was) ++version_; }          // the seconds on the screen change in steps of ten, for the guests too
        if (leave.least > 0 || (leave.left > 0 && !late().empty())) return false; leave = {}; return true;
    }
    /// who is neither in the vehicle that leaves nor near it
    std::vector<int> late() const { std::vector<int> o; const auto r = facts.rides.find(leave.ride); if (leave.step.empty() || r == facts.rides.end()) return o; for (const auto& p : facts.people) { V3 w; if (p.in != leave.ride && (!world(p, w) || length(w - r->second.at.at) > together::kNear)) o.push_back(p.number); } return o; }
    std::string ready_to_leave() const { std::vector<std::string> n; for (const int i : late()) n.push_back(called_by(i, -1)); return n.empty() ? "Ready to leave." : "Ready to leave. " + together::list(n) + (n.size() > 1 ? " are" : " is") + together::still(state.chapter) + (leave.left > 0 ? " We leave in " + std::to_string(static_cast<int>(std::ceil(leave.left / 10)) * 10) + " seconds." : ""); }

    // ------------------------------------------------------------------ steps that need two
    void pair(const Step& q, const Facts::Person& p, const std::string& place) {
        const auto i = pairs.find(q.id); if (i != pairs.end()) { if (i->second.who != p.number && (q.on.size() < 2 || i->second.place != place)) { const std::vector<int> who{i->second.who, p.number}; fire(q, who, false, place); } return; }          // two levers: everybody one
        bool company = false; for (const auto& o : facts.people) company = company || (o.number != p.number && apart(o, p) < 25); const bool again = missed[q.id] > 0; pairs[q.id] = {p.number, place, !company ? std::min(q.two, 2.) : again ? std::min(q.two, 5.) : q.two, !company || again}; ++version_;          // the second time nobody waits long
    }
    void hands_together(double dt) {
        for (auto i = pairs.begin(); i != pairs.end();) {
            if ((i->second.left -= dt) > 0) { ++i; continue; } const std::string id = i->first; const Pair was = i->second; i = pairs.erase(i); ++version_; const Step* q = nullptr; for (const Step* o : story->open(state)) if (o->id == id) q = o; if (!q) continue;
            if (was.helped) { fire(*q, {was.who}, false, was.place); return; } ++missed[id]; tell("That takes two at the same time. Try it again.");
        }
    }

    // ------------------------------------------------------------------ looking for what happens by itself
    void watch(double dt) {
        if (!leave.step.empty()) {          // whoever was ready to leave has got out again: the time runs on for a while. Whoever comes back later gives the others a moment again, every time a shorter one
            const bool in = sits_in(leave.ride); if (in != (leave.out <= 0)) ++version_; if (in) { if (leave.out > together::kBack) leave.left = std::max(leave.left, together::kBack / ++leave.again); leave.out = 0; }
            else { if (leave.out <= together::kBack) leave.left -= dt; leave.out = std::min(leave.out + dt, 2 * together::kBack); leave.least = 0; }
            if (state.done.count(leave.step)) { leave = {}; ++version_; }
        }
        const std::string at = state.chapter; for (const Step* q : story->open(state)) {
            if (state.chapter != at || pending()) return; if (state.done.count(q->id) || !Story::all(state, q->need) || held(*q)) continue; since["open " + q->id] += dt;
            for (const std::string& e : q->on) { std::vector<int> who; bool all = false; if (!happens(*q, e, dt, who, all)) continue; if (goes_on(*q, e) && !all_leave(*q, gl::words(e).back(), who, dt)) break; fire(*q, who, all, gl::words(e).back()); break; }
        }
    }
    /// nobody may wait for something that cannot come any more, for example because a line of the saved file was lost: then the story goes on by itself
    void mend(double dt) {
        const std::string id = state.chapter; double& t = since["mend"]; if (id.empty() || id == "letters" || over_ || !runs.empty() || !chats.empty() || !timers.empty() || !pairs.empty()) { t = 0; return; }
        const Step* q = nullptr; bool aside = false; for (const Step* o : story->open(state)) { if (o->extra) aside = true; else if (!q) q = o; } const std::string k = q && !q->on.empty() ? gl::words(q->on[0])[0] : "";
        if (q && k != "start" && k != "wait" && !(q->on.empty() && !aside)) { t = 0; return; } if ((t += dt) < 5) return; t = 0; if (q) { fire(*q, {}, true, ""); return; }
        std::vector<Cue> c; for (std::size_t i = 0; i < story->chapters.size(); ++i) if (story->chapters[i].id == id) { if (i + 1 < story->chapters.size()) story->begin(state, story->chapters[i + 1].id, c); else c.push_back({"credits", {}, "credits"}); } if (!c.empty()) add({}, true, "", c);
    }
    bool happens(const Step& q, const std::string& e, double dt, std::vector<int>& who, bool& all) {
        const auto w = gl::words(e); if (w.size() < 2) return false; const std::string &k = w[0], &x = w.back(); const Spot* s = book->find(x); const double open = since["open " + q.id];
        if (k == "wait") { all = true; return gone.count(x) > 0; } if (!s) return false; if (k == "train") { all = true; return train(q, w[1], *s, dt); } if (k == "escape") return escape(q, *s, open, dt, who, all);
        if (k != "reach" && k != "enter" && k != "see" && k != "look" && k != "match") return false;
        if (k == "reach" && !delivered(q, *s, dt)) return false;
        for (const Facts::Person& p : facts.people) {
            if (busy(p.number)) continue; bool ok = false; const auto lasts_for = [&](bool yes, double t) { const std::string id = k + " " + q.id + " " + std::to_string(p.number); if (!yes) { since.erase(id); return false; } return (since[id] += dt) >= t; };
            if (k == "reach") ok = reached(p, *s); else if (k == "enter") { double& out_ = since["out " + q.id + " " + std::to_string(p.number)]; if (p.in != x) out_ = 1; ok = p.in == x && (out_ > 0 || (loses(q) ? open > 40 && together(x) : open > 1.5)); } else if (k == "see") ok = lasts_for(sees(p, *s, kWide, s->reach), .25); else if (k == "look") ok = lasts_for(far(p, *s) <= s->reach && sees(p, *s, kStraight, 10), .8); else ok = lasts_for(p.doing == Doing::Foot && reached(p, *s) && std::abs(turn(p, *s)) <= kStraight, 1);
            if (ok) { who = mates(p.number); return true; }
        }
        if (k == "see" && on_rails(*s) && s->in.empty() && facts.train.ok) { const int d = side(q.id, s->metre); all = true; return d < 0 ? std::max(facts.train.front, facts.train.back) > s->metre + 15 : std::min(facts.train.front, facts.train.back) < s->metre - 15; }        // the train is past it already: then a friend has seen it
        return false;
    }
    /// on which side of a metre the train was when the step began: -1 before, +1 behind
    int side(const std::string& id, double metre) { double& d = since["side " + id]; if (d == 0) d = (facts.train.front + facts.train.back) / 2 < metre ? -1 : 1; return d < 0 ? -1 : 1; }
    bool train(const Step& q, const std::string& how, const Spot& s, double dt) {
        if (!facts.train.ok) return false; if (how == "coupled") { const std::string& car = s.in.empty() ? s.name : s.in; return std::count(facts.train.cars.begin(), facts.train.cars.end(), car) > 0; }
        const double lo = std::min(facts.train.front, facts.train.back), hi = std::max(facts.train.front, facts.train.back); const bool there = hi > s.metre - s.reach && lo < s.metre + s.reach, past = side(q.id, s.metre) < 0 ? lo > s.metre : hi < s.metre; if (!s.stop) return there || past;
        const auto lasts_for = [&](const char* n, bool yes, double t) { const std::string id = n + q.id; if (!yes) { since.erase(id); return false; } return (since[id] += dt) >= t; }; const bool still = std::abs(facts.train.speed) < .15;
        const bool a = lasts_for("stop ", there && still, 1), b = lasts_for("beyond ", past && still && std::min(std::abs(lo - s.metre), std::abs(hi - s.metre)) < 200, 15); return a || b;                         // who has gone a little too far and stands there does not have to come back
    }
    /// the vehicle into which somebody had to be helped before this step: whoever is chased or brought somewhere sits in it. "": there is none
    std::string carrier(const Step& q, int deep = 0) const {
        const Chapter* const c = story->chapter(state.chapter); if (!c || deep > 8) return ""; for (const std::string& n : q.need) for (const Step& s : c->steps) { if (s.id != n) continue; for (const std::string& e : s.on) { const auto w = gl::words(e); if (w.size() > 1 && w[0] == "enter") return w[1]; } const std::string o = carrier(s, deep + 1); if (!o.empty()) return o; } return "";
    }
    /// after an escape it does not count that one of the others has stayed at the goal: the vehicle with whom one brings has to be there. Alone, or when it has stood still or empty for a minute, whoever arrives is enough
    bool delivered(const Step& q, const Spot& s, double dt) {
        const Chapter* const c = story->chapter(state.chapter); bool after = false; if (c && facts.people.size() > 1) for (const Step& o : c->steps) if (std::count(q.need.begin(), q.need.end(), o.id)) for (const std::string& e : o.on) after = after || e.compare(0, 7, "escape ") == 0; if (!after) return true;
        const std::string x = carrier(q); const auto i = facts.rides.find(x); V3 w; if (i == facts.rides.end() || !world(s, w) || length(i->second.at.at - w) < s.reach + 45) return true; double& t = since["left " + q.id]; bool in = false; if (std::abs(i->second.speed) > .5) for (const auto& p : facts.people) in = in || p.in == x; t = in ? 0 : t + dt; return t > 60;
    }
    bool escape(const Step& q, const Spot& s, double open, double dt, std::vector<int>& who, bool& all) {
        const auto i = facts.rides.find(s.name); if (i == facts.rides.end()) { all = true; return open > 45; } double n = 1e9; const Facts::Person* p = nullptr; const std::string with = carrier(q); const auto car = facts.rides.find(with); bool inside = false; for (const auto& o : facts.people) inside = inside || (car != facts.rides.end() && o.in == with); for (const auto& o : facts.people) { V3 a; if ((!inside || o.in == with) && world(o, a) && length(a - i->second.at.at) < n) { n = length(a - i->second.at.at); p = &o; } } if (!p) { all = true; return open > 45; }
        V3 from = p->eye; if (!inside && car != facts.rides.end()) { from = car->second.at.at + V3(0, 0, 1.2); n = length(car->second.at.at - i->second.at.at); }          // nobody is in it any more: it still has to be away from them
        const bool away = n > 150 || (n > 70 && facts.free && !facts.free(from, i->second.at.at + V3(0, 0, 1.2))); double& t = since["away " + q.id]; t = away ? t + dt : 0; who = mates(p->number); return !busy(p->number) && ((open > 20 && t > 4) || open > 180);
    }
};

}  // namespace gl
