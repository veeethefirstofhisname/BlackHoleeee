// Saved games as the menu sees them: what a text of Session::save() is about, without starting it. And the copy that a friend keeps of the game of his host.
//   Saved s = read_saved(text, &valley.story);   s.ok, s.title "The lake road", s.facts(24) "3 of 7 paper bands, 11:20"
#pragma once
#include <chrono>
#include <cmath>
#include <random>
#include <set>

#include "gl_edition.h"
#include "gl_story.h"
#include "gl_trail.h"
#include "gl_wire.h"

namespace gl {

struct Saved {
    bool ok = false, valley = false;                                                         // valley: the open valley, not the story
    std::string chapter, title; int number = 0, bands = 0, letters = 0, day = 0; double hour = 0;      // chapter "c3", number 3; bands: found paper bands; letters: delivered ones
    std::string game, sign, date, with;                                                      // game: the same in all files of one game; sign, date: of the edition that wrote it (gl_edition.h); with: name of the host, if this is the copy of a friend

    std::string clock() const { const int m = static_cast<int>(clamp(hour * 60, 0, 24 * 60 - 1)); char b[16]; std::snprintf(b, sizeof b, "%d:%02d", m / 60, m % 60); return b; }
    /// all: how many letters there are
    std::string facts(int all) const { return (valley ? std::to_string(letters) + " of " + std::to_string(std::max(all, letters)) + " letters, " : std::to_string(bands) + " of 7 paper bands, ") + clock(); }
};

/// looks into the text of a saved game. Everything is checked: a broken file, or one of a story that does not know this chapter, is not ok
inline Saved read_saved(const std::string& t, const Story* story = nullptr) {
    Saved o; const std::size_t e = t.find("\nplot\n"); if (t.compare(0, 10, "glacier 1\n") != 0 || e == std::string::npos || t.size() > 4000000 || t.find('\0') != std::string::npos) return o;
    const auto simple = [](const std::string& s) { for (const char c : s) if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c == '-' || c == '_')) return false; return !s.empty() && s.size() <= 40; };
    { std::istringstream f(t.substr(0, e)); std::string l; bool clock = false; while (std::getline(f, l)) { std::istringstream w(l); std::string k; w >> k; if (k == "hour") { w >> o.hour >> o.day; clock = !w.fail(); } else if (k == "game") { std::string s; w >> s; if (simple(s)) o.game = s; } else if (k == "made") { std::string a, b; w >> a >> b; if (Edition::good_sign(a)) o.sign = a; if (Edition::day(b)) o.date = b; } else if (k == "with" && l.size() > 5) o.with = tidy_name(l.substr(5)); } if (!clock || !std::isfinite(o.hour) || o.hour < 0 || o.hour >= 24.001) return o; }
    std::istringstream f(t.substr(e + 6)); std::string l, stage, state; int n = 0, flag = 0; bool over = false; std::set<std::string> done; if (!std::getline(f, l)) return o; const std::string head = trim(l); if (head != "plot 1" && head != "plot 1 letters") return o; o.valley = head != "plot 1";
    while (std::getline(f, l)) { if (++n > 5000) return o; const auto w = words(l); if (w.size() < 2) continue; if (w[0] == "stage") stage = w[1] == "-" ? "" : w[1]; else if (w[0] == "over") over = w[1] == "1"; else if (w[0] == "bands") o.bands = std::atoi(w[1].c_str()); else if (w[0] == "s" && w.size() > 2) { if (w[1] == "chapter") state = w[2]; else if (w[1] == "done") done.insert(w[2]); else if (w[1] == "flag" && w.size() > 3 && w[2] == "traces") flag = std::atoi(w[3].c_str()); } }
    if (stage.empty()) stage = state; if (o.valley || stage.empty()) { if (!stage.empty() && stage != "letters") return o; o.valley = true; o.letters = static_cast<int>(done.size()); }
    else if (over) { o.valley = true; o.hour = 8.6; ++o.day; }                               // saved while the last words were on the screen: it goes on in the open valley, the next morning
    o.bands = static_cast<int>(clamp(std::max(o.bands, flag), 0, 7)); if (o.valley) { o.chapter = ""; o.title = "Open valley"; o.ok = true; return o; }
    o.chapter = stage; if (story) { for (std::size_t i = 0; i < story->chapters.size(); ++i) if (story->chapters[i].id == stage) { o.number = static_cast<int>(i) + 1; o.title = story->chapters[i].title; } } else if (stage.size() == 2 && stage[0] == 'c' && stage[1] >= '1' && stage[1] <= '9') { o.number = stage[1] - '0'; o.title = "Chapter " + stage.substr(1); }
    o.ok = o.number > 0; return o;
}

/// a sign that no other game has
inline std::string new_game() { std::random_device d; const std::uint64_t a = (static_cast<std::uint64_t>(d()) << 32) ^ d() ^ static_cast<std::uint64_t>(std::chrono::system_clock::now().time_since_epoch().count()); char b[20]; std::snprintf(b, sizeof b, "%08x%08x", static_cast<unsigned>(a >> 32), static_cast<unsigned>(a & 0xffffffffULL)); return b; }

/// the game of the host, as a friend keeps it: the same text with one line that says whose it is
inline std::string friends_copy(const std::string& t, const std::string& host) { const std::size_t a = t.find('\n'); if (a == std::string::npos) return t; const std::string n = tidy_name(host); return t.substr(0, a + 1) + "with " + (n.empty() ? "a friend" : n) + "\n" + t.substr(a + 1); }
/// the name of its file: always the same one for one game of one host
inline std::string friends_file(const Saved& s) { return "friend_" + (s.game.empty() ? std::string("game") : s.game); }

/// says when the open valley has to be saved by itself: when a letter has been delivered and its talk is over, and every five minutes at a calm moment. The host asks it in every step
struct Keeper {
    static constexpr double kEvery = 300, kLongest = 600, kCalm = 20 / 3.6;                   // seconds; after the longest time a fast ride does not matter any more; m/s
    std::size_t given = 0; bool known = false; double since = 0;
    template <class P> bool look(const P& p, double dt) {
        const StoryState& s = p.plot.now(); if (!p.host || s.chapter != "letters" || p.credits() >= 0) { known = false; since = 0; return false; }
        since += dt; if (!known) { known = true; given = s.done.size(); } bool talk = false; for (const std::string& d : s.done) talk = talk || p.plot.telling(d); if (talk) return false;
        if (s.done.size() > given) { given = s.done.size(); since = 0; return true; } if (since < kEvery || p.black > .01 || p.goes) return false;
        for (const auto& q : p.people) if (q.here && (q.s.act == Act::Fall || q.s.act == Act::Swim || (since < kLongest && (q.s.ride >= 0 ? p.speed(q.s.ride) : std::abs(q.s.speed)) > kCalm))) return false; since = 0; return true;
    }
};

}  // namespace gl
