#include <random>
#include "../gl_story.h"
#include "check.h"
using namespace gl;
static std::string file(const std::string& n) { const auto d = read_file(data_dir() + "../story/" + n); return {d.begin(), d.end()}; }
/// one whole game: a player who does everything that is possible, in random order, with random answers
struct Player {
    const Story& st; std::mt19937 g; StoryState s; std::string ending; std::vector<std::string> log; std::set<std::string>* parts; std::set<std::string>* steps; bool curious, quiet = false; int moves = 0; std::vector<Cue> last;
    Player(const Story& q, unsigned seed, bool c, std::set<std::string>* p, std::set<std::string>* t) : st(q), g(seed), parts(p), steps(t), curious(c) {}
    std::vector<std::string> talks;
    void cues(std::vector<Cue>& c) { for (auto& q : c) { if (q.what == "say") talks.push_back(q.args.at(0)); else if (q.what == "ending") ending = q.args.at(0); else if (q.what == "wait") waits.push_back(q.args.at(1)); last.push_back(q); } c.clear(); }
    std::vector<std::string> waits;
    void speak(const std::function<const Answer*(const std::vector<const Answer*>&)>& pick) {
        while (!talks.empty()) {
            const std::string id = talks.front(); talks.erase(talks.begin()); Conversation c; std::vector<Cue> o; if (!c.start(st, id, s, "you", o)) { CHECK(false, "no conversation %s", id.c_str()); continue; } cues(o); int n = 0;
            while (!c.over && ++n < 400) { if (parts) parts->insert(id + "/" + c.part); if (c.now()) c.next(s, "you", o); else { const auto a = c.answers(s); if (a.empty()) break; c.choose(*pick(a), s, "you", o); } cues(o); }
            CHECK(c.over, "%s does not end", id.c_str());
        }
    }
    bool play(const std::function<const Answer*(const std::vector<const Answer*>&)>& pick, const std::string& first = "c1") {
        std::vector<Cue> o; st.begin(s, first, o); cues(o); speak(pick); double t = 0;
        for (moves = 0; moves < 400; ++moves) {
            if (!waits.empty()) { const std::string w = waits.front(); waits.erase(waits.begin()); st.follow(s, "wait " + w, "all", t, o); cues(o); speak(pick); continue; }
            auto a = st.open(s); std::vector<const Step*> can; for (const Step* q : a) if (!q->on.empty() && !q->on[0].empty()) can.push_back(q); std::vector<const Step*> extra; for (const Step* q : can) if (q->extra) extra.push_back(q);
            if (curious && !extra.empty()) can = extra; else if (quiet) { std::vector<const Step*> k; for (const Step* q : can) if (!q->extra || !need_extra(a)) k.push_back(q); if (!k.empty()) can = k; }
            if (can.empty()) return s.chapter == "c7" && s.done.count("c7_watch");
            const Step* q = can[g() % can.size()]; if (steps) steps->insert(q->id); const std::string ev = q->on[g() % q->on.size()]; st.follow(s, ev, "you", t, o); if (q->two > 0) { CHECK(!s.done.count(q->id), "%s went with one person", q->id.c_str()); st.follow(s, q->on[g() % q->on.size()], "mira", t + 1, o); CHECK(s.done.count(q->id) || s.chapter != first, "%s with two", q->id.c_str()); } t += 5; cues(o); speak(pick);
        }
        return false;
    }
    static bool need_extra(const std::vector<const Step*>& a) { for (const Step* q : a) if (!q->extra && !q->on.empty()) return false; return true; }
};
int main() {
    Story st; st.read_story(file("story.txt")); for (int i = 1; i <= 7; ++i) st.read_talk(file("c" + std::to_string(i) + ".talk")); st.read_moods(file("moods.txt")); CHECK(st.moods.size() > 200, "%zu lines have a face", st.moods.size()); for (const auto& e : st.errors) CHECK(false, "%s", e.c_str());
    int steps = 0, lines = 0, words_ = 0, answers = 0; std::set<std::string> who, ids; for (const auto& c : st.chapters) for (const auto& q : c.steps) { ++steps; CHECK(ids.insert(q.id).second, "twice %s", q.id.c_str()); CHECK(!q.goal.empty() && (!q.on.empty() || !q.until.empty()), "%s without goal or event", q.id.c_str()); }
    for (const auto& t : st.talks) { for (const auto& p : t.second.parts) { for (const auto& l : p.second.lines) { ++lines; who.insert(l.who); words_ += int(words(l.text).size()); } for (const auto& a : p.second.answers) { ++answers; CHECK(a.to == "end" || t.second.parts.count(a.to), "%s: answer leads nowhere: %s", t.first.c_str(), a.to.c_str()); } CHECK(p.second.next.empty() || p.second.next == "end" || t.second.parts.count(p.second.next), "%s: -> %s", t.first.c_str(), p.second.next.c_str()); CHECK(p.second.otherwise.empty() || p.second.otherwise == "end" || t.second.parts.count(p.second.otherwise), "%s: else %s", t.first.c_str(), p.second.otherwise.c_str()); } }
    std::printf("  %zu chapters, %d steps, %zu conversations, %d lines, %d answers, %d words, %zu speakers\n", st.chapters.size(), steps, st.talks.size(), lines, answers, words_, who.size());
    // every thing the story names is described in places.txt
    std::map<std::string, std::string> place; { std::istringstream f(file("places.txt")); std::string l; while (std::getline(f, l)) { const auto w = words(l); if (w.size() < 2 || w[0][0] == '#') continue; CHECK(!place.count(w[0]), "place twice: %s", w[0].c_str()); place[w[0]] = l; } }
    std::set<std::string> used; for (const auto& c : st.chapters) { if (!c.at.empty()) used.insert(c.at); for (const auto& q : c.steps) { for (const auto& o : q.on) { const auto w = words(o); if (w.empty()) { CHECK(false, "%s empty event", q.id.c_str()); continue; } if (w[0] == "start" || w[0] == "say" || w[0] == "wait" || w[0] == "done") continue; CHECK(w.size() > 1, "%s: %s", q.id.c_str(), o.c_str()); if (w.size() > 1) used.insert(w.back()); } for (const auto& o : q.act) { const auto w = words(o); if (w[0] == "save" && w.size() > 1) used.insert(w[1]); } } }
    for (const auto& u : used) CHECK(place.count(u), "no place for %s", u.c_str());
    // the 24 letters: every one has an address, a text, an answer and a place that exists
    { std::istringstream f(file("letters.txt")); std::string l, id; std::map<std::string, std::set<std::string>> has; while (std::getline(f, l)) { const auto w = words(l); if (w.empty() || w[0][0] == '#') continue; if (w[0] == "letter") { CHECK(w.size() == 4 && place.count(w[2]), "%s", l.c_str()); id = w[1]; CHECK(!has.count(id), "letter twice: %s", id.c_str()); has[id]; } else { CHECK(w.size() > 1, "%s: %s", id.c_str(), l.c_str()); has[id].insert(w[0]); } } CHECK(has.size() == 24, "%zu letters", has.size()); for (const auto& q : has) for (const char* k : {"to", "from", "now", "text", "says", "gift"}) CHECK(q.second.count(k), "letter %s has no %s", q.first.c_str(), k); }
    // thousands of games: nobody ever gets stuck, every ending comes, every sentence can be heard
    std::set<std::string> parts, seen; std::map<std::string, int> ends; int stuck = 0; double moves = 0; const int N = 6000;
    for (int i = 0; i < N; ++i) { Player p(st, unsigned(i), i % 3 == 0, &parts, &seen); p.quiet = i % 3 == 1; const bool ok = p.play([&](const std::vector<const Answer*>& a) { return a[p.g() % a.size()]; }); if (!ok) { if (++stuck < 4) { std::string o; for (const Step* q : st.open(p.s)) o += q->id + " "; std::printf("  stuck in %s, open: %s\n", p.s.chapter.c_str(), o.c_str()); } } ++ends[p.ending]; moves += p.moves; }
    CHECK(stuck == 0, "%d of %d games got stuck", stuck, N); for (const char* e : {"a", "b", "c"}) CHECK(ends[e] > 0, "ending %s never came", e); std::printf("  %d games played: endings a %d, b %d, c %d, about %.0f moves each\n", N, ends["a"], ends["b"], ends["c"], moves / N);
    int all = 0; for (const auto& t : st.talks) for (const auto& p : t.second.parts) { if (p.second.lines.empty() && p.second.answers.empty()) continue; ++all; CHECK(parts.count(t.first + "/" + p.first), "nobody ever heard %s/%s", t.first.c_str(), p.first.c_str()); } for (const auto& c : st.chapters) for (const auto& q : c.steps) if (!q.on.empty() && q.on[0] != "start" && q.on[0].compare(0, 5, "wait ") != 0) CHECK(seen.count(q.id), "nobody ever did %s", q.id.c_str());
    // the good ending needs all seven bands
    { Player p(st, 7, true, nullptr, nullptr); CHECK(p.play([&](const std::vector<const Answer*>& a) { return a.back(); }) && p.ending == "c" && p.s.flag("traces") == 7, "ending %s with %d bands", p.ending.c_str(), p.s.flag("traces")); }
    // the state survives the way through the network, and a game that was saved in any chapter goes on
    { Player p(st, 3, true, nullptr, nullptr); p.play([&](const std::vector<const Answer*>& a) { return a[0]; }); const StoryState q = StoryState::from(p.s.text()); CHECK(q == p.s, "state changed on the way"); std::printf("  whole state of the story as text: %zu bytes\n", p.s.text().size()); }
    for (const auto& c : st.chapters) { Player p(st, 11, false, nullptr, nullptr); for (const char* i : {"watch", "photo_1974", "map_sheet", "pay_list", "mail_bag"}) p.s.items[i] = "you"; CHECK(p.play([&](const std::vector<const Answer*>& a) { return a[0]; }, c.id), "a game that starts in %s does not end", c.id.c_str()); }
    return done("story");
}
