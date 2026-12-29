// The story: chapters with steps, and the conversations. Everything comes from plain text files (game/story), nothing is written into the code.
// Only the host decides. Every player sends what they did ("use watch_table"), the host works out what follows, and sends the same state to everybody.
//
// story.txt
//   chapter c1 "Train 614" clock 6:40 weather dawn at coach_seat
//   step c1_watch
//     goal   Look at the watch on your table.
//     need   c1_start !c1_late trust_mira>=2 has:rope        all of them must be true (steps that are done, flags, things somebody carries)
//     on     use watch_table | say c1_mira                   one of these events finishes the step
//     until  clue>=2                                         or: it is finished as soon as all of this is true
//     two    20                                              two different people have to do it within 20 seconds (alone, a friend played by the computer helps)
//     do     give watch; say c1_watch; set found 1; save coach_seat
//   optional steps start with "extra" instead of "step"
//   ride c1_potlid                                           what people say to each other while somebody drives: core/gl_ramble.h
//
// talk files
//   == c1_watch                                              name of the conversation
//   mira: Is that yours?                                     who speaks, what is said
//   * It was my grandfather's. -> his                        answers to choose from; [conditions] in front of the text are possible
//   * [trust_mira>=2] I do not know. -> unknown
//   = his                                                    a place to jump to
//   do set told_mira 1                                       the same effects as in the story
//   all                                                      several players: everybody chooses the answer, the majority counts
//   -> end
#pragma once
#include <cctype>
#include <cstring>
#include <set>
#include <sstream>

#include "gl_math.h"

namespace gl {

inline std::string trim(const std::string& s) { std::size_t a = 0, b = s.size(); while (a < b && std::isspace(static_cast<unsigned char>(s[a]))) ++a; while (b > a && std::isspace(static_cast<unsigned char>(s[b - 1]))) --b; return s.substr(a, b - a); }
inline std::vector<std::string> split(const std::string& s, char c) { std::vector<std::string> o; std::string q; for (char k : s) { if (k == c) { o.push_back(trim(q)); q.clear(); } else q += k; } o.push_back(trim(q)); return o; }
inline std::vector<std::string> words(const std::string& s) { std::vector<std::string> o; std::istringstream f(s); std::string w; while (f >> w) o.push_back(w); return o; }

/// what everybody shares
struct StoryState {
    std::string chapter, saved_at; std::map<std::string, int> flags; std::set<std::string> done; std::map<std::string, std::string> items;      // items: thing -> person who carries it ("all": everybody can use it)
    int flag(const std::string& k) const { const auto i = flags.find(k); return i == flags.end() ? 0 : i->second; }
    /// as text, for the network and for saving
    std::string text() const { std::ostringstream o; o << "chapter " << chapter << "\nsaved " << saved_at << "\n"; for (const auto& d : done) o << "done " << d << "\n"; for (const auto& f : flags) o << "flag " << f.first << " " << f.second << "\n"; for (const auto& i : items) o << "item " << i.first << " " << i.second << "\n"; return o.str(); }
    static StoryState from(const std::string& t) { StoryState s; std::istringstream f(t); std::string l; while (std::getline(f, l)) { const auto w = words(l); if (w.size() < 2) continue; if (w[0] == "chapter") s.chapter = w[1]; else if (w[0] == "saved") s.saved_at = w[1]; else if (w[0] == "done") s.done.insert(w[1]); else if (w[0] == "flag" && w.size() > 2) s.flags[w[1]] = std::atoi(w[2].c_str()); else if (w[0] == "item" && w.size() > 2) s.items[w[1]] = w[2]; } return s; }
    bool operator==(const StoryState& b) const { return chapter == b.chapter && saved_at == b.saved_at && flags == b.flags && done == b.done && items == b.items; }
};

struct Step { std::string id, goal; bool extra = false; std::vector<std::string> need, until, on, act; double two = 0; };
struct Chapter { std::string id, title, weather, at; double clock = 0; std::vector<Step> steps, rides; };
struct Line_ { std::string who, text, id; };                                                                    // id: number for subtitles and voices
struct Answer { std::vector<std::string> need; std::string text, to, id; Line_ line; };                              // line: the answer once more, as the line that the player then says. Without a text it is something one does, such as (Hang up.)
struct Spoken { double takes = 0; std::string sounds; };                                                         // a recorded voice: its seconds and what the mouth does (Speech::play in gl_body.h)
struct Part { std::vector<Line_> lines; std::vector<std::vector<std::string>> before; std::vector<Answer> answers; std::string next; std::vector<std::string> need; std::string otherwise; };
struct Talk { bool all = false; std::string id, first; std::map<std::string, Part> parts; std::vector<std::string> order; };
/// somebody who answers when a player says hello (story/village.talk). before: what he is called as long as nobody knows his name; known: one of these conditions is enough to know it; with: these two are together and have the same conversations
struct Neighbour { std::string before, name, with; std::vector<std::string> known; };

/// something the game has to show: "weather storm", "train go platform", "say c1_watch" ...
struct Cue { std::string what; std::vector<std::string> args; std::string raw; };

struct Story {
    std::map<std::string, Neighbour> folk;
    std::map<std::string, std::string> names;                                           // how a speaker is called on the screen, where it is not his own word
    std::vector<Chapter> chapters; std::map<std::string, Talk> talks; std::vector<std::string> errors; std::map<std::string, int> moods; std::map<std::string, Spoken> voices;          // voices: by the number of the line; moods: number of a line and the face it is said with, 0 calm (as in gl_show.h)

    // ------------------------------------------------------------------ reading
    static bool shares(const std::string& w, const char* k) { return w == k; }
    void read_story(const std::string& text) {
        std::istringstream f(text); std::string raw; int n = 0; bool on_ride = false;
        while (std::getline(f, raw)) {
            ++n; const std::string l = trim(raw); if (l.empty() || l[0] == '#') continue; const std::size_t b = l.find(' '); const std::string k = l.substr(0, b), r = b == std::string::npos ? "" : trim(l.substr(b));
            if (k == "chapter") { Chapter c; const std::size_t q = r.find('"'), e = r.find('"', q + 1); if (q == std::string::npos || e == std::string::npos) { errors.push_back("line " + std::to_string(n) + ": chapter without a title"); continue; } c.id = trim(r.substr(0, q)); c.title = r.substr(q + 1, e - q - 1); const auto w = words(r.substr(e + 1)); for (std::size_t i = 0; i + 1 < w.size(); i += 2) { if (w[i] == "clock") { const auto h = split(w[i + 1], ':'); c.clock = std::atof(h[0].c_str()) + (h.size() > 1 ? std::atof(h[1].c_str()) / 60 : 0); } else if (w[i] == "weather") c.weather = w[i + 1]; else if (w[i] == "at") c.at = w[i + 1]; else errors.push_back("line " + std::to_string(n) + ": what is " + w[i]); } chapters.push_back(c); }
            else if (chapters.empty()) errors.push_back("line " + std::to_string(n) + ": before the first chapter");
            else if (k == "ride") { on_ride = true; Step s; s.id = r; s.extra = true; chapters.back().rides.push_back(s); }
            else if (k == "step" || k == "extra") { on_ride = false; Step s; s.id = r; s.extra = k == "extra"; chapters.back().steps.push_back(s); }
            else if (chapters.back().steps.empty() && !on_ride) errors.push_back("line " + std::to_string(n) + ": before the first step");
            else { Step& s = on_ride ? chapters.back().rides.back() : chapters.back().steps.back(); if (k == "goal") s.goal = r; else if (k == "need") { for (auto& w : words(r)) s.need.push_back(w); } else if (k == "until") { for (auto& w : words(r)) s.until.push_back(w); } else if (k == "on") { for (auto& w : split(r, '|')) s.on.push_back(w); } else if (k == "do") { for (auto& w : split(r, ';')) if (!w.empty()) s.act.push_back(w); } else if (k == "two") s.two = std::atof(r.c_str()); else errors.push_back("line " + std::to_string(n) + ": what is " + k); }
        }
    }
    /// NAME [with OTHER] "what one calls him before" ["his name" conditions]
    bool read_person(const std::string& l) {
        std::vector<std::size_t> q; for (std::size_t i = 0; i < l.size(); ++i) if (l[i] == '"') q.push_back(i); if (q.size() != 2 && q.size() != 4) return false; const auto w = words(l.substr(0, q[0])); if (w.empty() || (w.size() != 1 && (w.size() != 3 || w[1] != "with"))) return false;
        Neighbour n; if (w.size() == 3) n.with = w[2]; n.before = l.substr(q[0] + 1, q[1] - q[0] - 1); if (q.size() == 4) { n.name = l.substr(q[2] + 1, q[3] - q[2] - 1); n.known = words(l.substr(q[3] + 1)); } folk[w[0]] = n; return true;
    }
    /// small talk (village.talk) has its faces and voices in the same files; who has not read it does not miss it there
    static bool chatter(const std::string& id) { return id.compare(0, 6, "hello_") == 0 || id.compare(0, 5, "call_") == 0; }
    bool with_village() const { const auto i = talks.lower_bound("hello_"); return i != talks.end() && chatter(i->first); }
    /// the number of the line without the name behind it: .jonas (with his name in it), .mira .tomas .aylin (said by this friend)
    static std::string plain(const std::string& id) { const std::size_t e = id.rfind('.'); if (e == std::string::npos || id.find('.') == e) return id; for (const char* k : {".jonas", ".mira", ".tomas", ".aylin"}) if (id.compare(e, std::string::npos, k) == 0) return id.substr(0, e); return id; }
    void read_talk(const std::string& text) {
        std::istringstream f(text); std::string raw; Talk* t = nullptr; Part* p = nullptr; int n = 0, count = 0; const auto wrong = [&](const std::string& m) { errors.push_back((t ? t->id : std::string("talk")) + " line " + std::to_string(n) + ": " + m); };
        while (std::getline(f, raw)) {
            ++n; const std::string l = trim(raw); if (l.empty() || l[0] == '#') continue;
            if (l.compare(0, 3, "== ") == 0) { const std::string id = trim(l.substr(3)); if (talks.count(id)) errors.push_back("twice: " + id); t = &talks[id]; t->id = id; t->first = "start"; t->order.push_back("start"); p = &t->parts["start"]; count = 0; continue; }
            if (!t) { if (l.compare(0, 7, "person ") != 0 || !read_person(l.substr(7))) wrong("text before the first conversation"); continue; }
            if (l == "all") { t->all = true; continue; }                                    // when several play, everybody chooses the answers of this conversation
            if (l.compare(0, 2, "= ") == 0) { const std::string id = trim(l.substr(2)); if (t->parts.count(id)) wrong("twice: " + id); t->order.push_back(id); p = &t->parts[id]; continue; }
            if (l.compare(0, 3, "-> ") == 0) { p->next = trim(l.substr(3)); continue; }
            if (l.compare(0, 3, "if ") == 0) { const std::size_t e = l.find(" else "); if (e == std::string::npos) { wrong("if needs else"); continue; } p->need = words(l.substr(3, e - 3)); p->otherwise = trim(l.substr(e + 6)); continue; }          // this part only if ..., else jump
            if (l.compare(0, 3, "do ") == 0) { if (p->before.size() <= p->lines.size()) p->before.resize(p->lines.size() + 1); for (auto& w : split(l.substr(3), ';')) if (!w.empty()) p->before[p->lines.size()].push_back(w); continue; }
            if (l[0] == '*') { Answer a; std::string r = trim(l.substr(1)); if (!r.empty() && r[0] == '[') { const std::size_t e = r.find(']'); a.need = words(r.substr(1, e - 1)); r = trim(r.substr(e + 1)); } const std::size_t e = r.rfind("->"); if (e == std::string::npos) { wrong("answer without ->"); continue; } a.text = trim(r.substr(0, e)); a.to = trim(r.substr(e + 2)); a.id = t->id + "." + number(++count); if (!a.text.empty() && a.text[0] != '(') a.line = {"you", a.text, a.id}; p->answers.push_back(a); continue; }
            const std::size_t c = l.find(": "); if (c == std::string::npos || c > 24) { wrong("who says: " + l); continue; } p->lines.push_back({l.substr(0, c), trim(l.substr(c + 2)), t->id + "." + number(++count)});
        }
    }
    static int mood_named(const std::string& n) { static const char* const names_[] = {"calm", "glad", "sad", "worried", "angry", "surprised", "tired"}; for (int k = 0; k < 7; ++k) if (n == names_[k]) return k; return -1; }
    /// moods.txt: the face with which a line is said
    void read_moods(const std::string& text) {
        std::set<std::string> ids; for (const auto& t : talks) for (const auto& q : t.second.parts) for (const Line_& l : q.second.lines) ids.insert(l.id);
        std::istringstream f(text); std::string raw; while (std::getline(f, raw)) {
            const std::string l = trim(raw); if (l.empty() || l[0] == '#') continue; const auto w = words(l); if (w.size() % 2 == 0) { errors.push_back("moods.txt: " + l); continue; }
            for (std::size_t i = 1; i + 1 < w.size(); i += 2) { const std::string id = w[0] + "." + w[i]; if (chatter(id) && !with_village()) continue; const int m = mood_named(w[i + 1]); if (m < 0 || !ids.count(id)) errors.push_back("moods.txt: " + id + " " + w[i + 1]); else moods[id] = m; }
        }
    }
    /// voices.txt: number of the line, seconds, what the mouth does. A line with the name of the player in it stands there twice: without the name, and as ".jonas" with the one that he has if nobody has changed it
    /// more: another story whose lines may stand there too (the letters)
    void read_voices(const std::string& text, const Story* more = nullptr) {
        std::set<std::string> ids; for (const Story* const from : {static_cast<const Story*>(this), more}) if (from) for (const auto& t : from->talks) for (const auto& q : t.second.parts) { for (const Line_& l : q.second.lines) ids.insert(l.id); for (const Answer& a : q.second.answers) ids.insert(a.id); }
        std::istringstream f(text); std::string raw; while (std::getline(f, raw)) { const std::string l = trim(raw); if (l.empty() || l[0] == '#' || (chatter(l) && !with_village())) continue; const auto w = words(l); const double s = w.size() == 3 ? std::atof(w[1].c_str()) : 0; if (!(s > .1 && s < 90) || !ids.count(plain(w[0]))) { errors.push_back("voices.txt: " + l.substr(0, 60)); continue; } voices[w[0]] = {s, w[2]}; }
    }
    /// null: nobody has recorded this line
    const Spoken* voice(const std::string& line) const { const auto i = voices.find(line); return i == voices.end() ? nullptr : &i->second; }
    int mood(const std::string& line) const { const auto i = moods.find(line); return i == moods.end() ? 0 : i->second; }
    static std::string number(int i) { std::string s = std::to_string(i); while (s.size() < 3) s = "0" + s; return s; }

    // ------------------------------------------------------------------ asking
    const Chapter* chapter(const std::string& id) const { for (const auto& c : chapters) if (c.id == id) return &c; return nullptr; }
    static bool true_(const StoryState& s, const std::string& c0) {
        std::string c = c0; bool no = false; if (!c.empty() && c[0] == '!') { no = true; c = c.substr(1); } bool r;
        if (c.compare(0, 4, "has:") == 0) r = s.items.count(c.substr(4)) > 0;
        else { std::size_t i = c.find_first_of("<>="); if (i == std::string::npos) r = s.done.count(c) > 0 || s.flag(c) != 0; else { const std::string k = c.substr(0, i); std::size_t j = i; while (j < c.size() && std::strchr("<>=", c[j])) ++j; const std::string o = c.substr(i, j - i); const int v = s.flag(k), w = std::atoi(c.substr(j).c_str()); r = o == ">=" ? v >= w : o == "<=" ? v <= w : o == ">" ? v > w : o == "<" ? v < w : v == w; } }
        return r != no;
    }
    static bool all(const StoryState& s, const std::vector<std::string>& c) { for (const auto& q : c) if (!true_(s, q)) return false; return true; }
    /// what the players can do now
    std::vector<const Step*> open(const StoryState& s) const { std::vector<const Step*> o; if (const Chapter* c = chapter(s.chapter)) for (const auto& q : c->steps) if (!s.done.count(q.id) && all(s, q.need)) o.push_back(&q); return o; }

    // ------------------------------------------------------------------ what follows
    /// carries out effects; everything the game itself has to show comes back as cues
    void act(StoryState& s, const std::vector<std::string>& a, const std::string& who, std::vector<Cue>& out) const {
        for (const auto& e : a) {
            const auto w = words(e); if (w.empty()) continue; const std::string& k = w[0];
            if (k == "set" && w.size() > 1) s.flags[w[1]] = w.size() > 2 ? std::atoi(w[2].c_str()) : 1;
            else if (k == "add" && w.size() > 1) s.flags[w[1]] += w.size() > 2 ? std::atoi(w[2].c_str()) : 1;
            else if (k == "give" && w.size() > 1) { s.items[w[1]] = w.size() > 2 ? w[2] : who; out.push_back({k, {w.begin() + 1, w.end()}, e}); }
            else if (k == "take" && w.size() > 1) { s.items.erase(w[1]); out.push_back({k, {w.begin() + 1, w.end()}, e}); }
            else if (k == "save") { s.saved_at = w.size() > 1 ? w[1] : s.saved_at; out.push_back({k, {w.begin() + 1, w.end()}, e}); }
            else if (k == "chapter" && w.size() > 1) { begin(s, w[1], out); }
            else out.push_back({k, {w.begin() + 1, w.end()}, e});
        }
    }
    void begin(StoryState& s, const std::string& id, std::vector<Cue>& out) const { s.chapter = id; if (const Chapter* c = chapter(id)) { s.saved_at = c->at; out.push_back({"chapter", {id}, "chapter " + id}); follow(s, "start", "all", 0, out); } }
    /// somebody did something. Steps that are finished by it carry out their effects; that may finish more steps.
    void follow(StoryState& s, const std::string& event, const std::string& who, double now, std::vector<Cue>& out) const {
        const std::string at = s.chapter; const Chapter* c = chapter(at); if (!c) return;
        std::vector<const Step*> hit; for (const auto& q : c->steps) if (!s.done.count(q.id) && all(s, q.need)) for (const auto& o : q.on) if (o == event) { hit.push_back(&q); break; }
        for (const Step* q : hit) {
            if (s.done.count(q->id) || s.chapter != at) continue;
            if (q->two > 0) { auto& w = waiting[q->id]; if (w.first.empty() || w.first == who || now - w.second > q->two) { w = {who, now}; out.push_back({"wait_second", {q->id}, "wait_second " + q->id}); continue; } waiting.erase(q->id); }
            finish(s, *q, who, now, out);
        }
        for (const auto& q : c->steps) if (s.chapter == at && !q.until.empty() && !s.done.count(q.id) && all(s, q.need) && all(s, q.until)) finish(s, q, who, now, out);
    }
    void finish(StoryState& s, const Step& q, const std::string& who, double now, std::vector<Cue>& out) const { const std::string at = s.chapter; s.done.insert(q.id); out.push_back({"done", {q.id}, "done " + q.id}); act(s, q.act, who, out); if (s.chapter == at) follow(s, "done " + q.id, who, now, out); }
    mutable std::map<std::string, std::pair<std::string, double>> waiting;      // steps that need two: who was first, and when
};

/// makes the 24 letters of letters.txt a story of its own with one chapter, "letters", which is open in the free valley: every letter is an extra step, its text and what the person says are a conversation
inline void read_letters(const std::string& text, Story& st) {
    struct Letter { std::string id, place, to, by, now, gift, page, who, mood; std::vector<std::string> says; }; std::vector<Letter> all; std::istringstream f(text); std::string raw; int n = 0;
    while (std::getline(f, raw)) {
        ++n; const std::string l = trim(raw); if (l.empty() || l[0] == '#') continue; const std::size_t b = l.find_first_of(" \t"); const std::string k = l.substr(0, b), r = b == std::string::npos ? "" : trim(l.substr(b)); const auto wrong = [&] { st.errors.push_back("letters line " + std::to_string(n) + ": " + l.substr(0, 40)); };
        if (k == "letter") { const auto w = words(r); if (w.size() < 2) { wrong(); continue; } Letter q; q.id = "letter_" + w[0]; q.place = w[1]; all.push_back(q); continue; } if (all.empty()) { wrong(); continue; }
        Letter& q = all.back(); if (k == "to") q.to = r; else if (k == "from") q.by = r; else if (k == "now") q.now = r; else if (k == "who") q.who = r; else if (k == "mood") q.mood = r; else if (k == "gift") q.gift = r; else if (k == "text") q.page += (q.page.empty() ? "" : "\n\n") + r; else if (k == "says") q.says.push_back(r); else if (k != "voice") wrong();
    }
    Chapter c; c.id = "letters"; c.title = "The open valley";
    for (const Letter& q : all) {
        const bool nobody = q.now.compare(0, 6, "Nobody") == 0; const std::string who = q.now.substr(0, q.now.find_first_of(",.:")); std::string low = who; for (const char* a : {"The ", "An ", "A ", "What "}) if (low.compare(0, std::strlen(a), a) == 0) low[0] = static_cast<char>(low[0] + 32); if (!nobody && !q.who.empty()) st.names[q.who] = who;
        Step s; s.id = q.id; s.extra = true; s.goal = nobody ? "Read the letter to " + q.to.substr(0, q.to.find(',')) : "Give the letter to " + low; s.on.push_back("use " + q.place); s.act.push_back("say " + q.id); c.steps.push_back(s);
        Talk& t = st.talks[q.id]; t = Talk(); t.id = q.id; t.first = "start"; t.order.push_back("start"); Part& p = t.parts["start"]; p.lines.push_back({"letter", "To: " + q.to + "\nFrom: " + q.by + "\n" + q.page, q.id + ".001"}); for (const std::string& x : q.says) { p.lines.push_back({nobody ? "" : q.who.empty() ? who : q.who, x, q.id + "." + Story::number(static_cast<int>(p.lines.size()) + 1)}); if (!q.mood.empty()) { const int m = Story::mood_named(q.mood); if (m < 0) st.errors.push_back(q.id + ": mood " + q.mood); else st.moods[p.lines.back().id] = m; } }
        if (!q.gift.empty() && q.gift != "none") { p.before.resize(p.lines.size() + 1); p.before.back().push_back("gift " + q.gift); }
    }
    if (!c.steps.empty()) st.chapters.push_back(c);
}

/// one conversation while it is going on
struct Conversation {
    const Story* story = nullptr; const Talk* talk = nullptr; std::string part; std::size_t line = 0; const Answer* said = nullptr; bool over = true;          // said: the answer that was chosen and is being spoken now
    bool start(const Story& st, const std::string& id, StoryState& s, const std::string& who, std::vector<Cue>& out) { const auto i = st.talks.find(id); if (i == st.talks.end()) return false; story = &st; talk = &i->second; over = false; said = nullptr; jump(talk->first, s, who, out); return true; }
    const Line_* now() const { if (over) return nullptr; if (said) return &said->line; const Part& p = talk->parts.at(part); return line < p.lines.size() ? &p.lines[line] : nullptr; }
    /// answers that can be chosen after the last line
    std::vector<const Answer*> answers(const StoryState& s) const { std::vector<const Answer*> o; if (over || now()) return o; for (const auto& a : talk->parts.at(part).answers) if (Story::all(s, a.need)) o.push_back(&a); return o; }
    void next(StoryState& s, const std::string& who, std::vector<Cue>& out) { if (over || !now()) return; if (said) { const Answer* const a = said; said = nullptr; jump(a->to, s, who, out); return; } ++line; effects(s, who, out); if (!now() && answers(s).empty()) jump(talk->parts.at(part).next.empty() ? "end" : talk->parts.at(part).next, s, who, out); }
    /// the player says what was chosen; after that the conversation goes on where the answer leads
    void choose(const Answer& a, StoryState& s, const std::string& who, std::vector<Cue>& out) { if (over) return; if (a.line.text.empty()) jump(a.to, s, who, out); else said = &a; }
private:
    void effects(StoryState& s, const std::string& who, std::vector<Cue>& out) { const Part& p = talk->parts.at(part); if (line < p.before.size()) story->act(s, p.before[line], who, out); }
    void jump(const std::string& to, StoryState& s, const std::string& who, std::vector<Cue>& out) {
        std::string t = to; for (int guard = 0; guard < 64; ++guard) {
            const auto i = talk->parts.find(t); if (t == "end" || i == talk->parts.end()) { over = true; const std::string id = talk->id; story->follow(s, "say " + id, who, 0, out); return; }
            if (!Story::all(s, i->second.need)) { t = i->second.otherwise; continue; }
            part = t; line = 0; effects(s, who, out); if (now() || !answers(s).empty()) return; t = i->second.next.empty() ? "end" : i->second.next;
        }
        over = true;
    }
};

}  // namespace gl
