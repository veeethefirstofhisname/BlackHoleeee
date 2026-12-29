// Which game this is: a short sign made of everything that the rules read (data, story, places), and the day on which it was made.
// Only computers with the same sign can play together: with last week's folder a guest would hang in a step that the host does not know.
//   the sign   is reckoned from the files themselves while the valley is read, so it is right even if somebody mixes two folders
//   the date   stands in version.txt, which the step "data" of gl_setup.py writes ("date 2026-12-28", "rules 1a2b3c4d": the sign of the program text in core/)
#pragma once
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <sstream>
#include <string>
#include <vector>

namespace gl {

struct Edition {
    std::uint64_t sum = 1469598103934665603ULL; std::string date, rules; int files = 0;       // date: "2026-12-28" or nothing

    /// one more file. The order of the files does not matter. A text counts the same with the line ends of Windows and without
    void add(const std::string& name, const std::vector<std::uint8_t>& d) {
        std::uint64_t h = 1469598103934665603ULL; const auto one = [&h](std::uint64_t x) { h = (h ^ x) * 1099511628211ULL; h ^= h >> 29; }; for (const char c : name) one(static_cast<unsigned char>(c)); const auto ends = [&name](const char* e) { const std::size_t n = std::strlen(e); return name.size() > n && name.compare(name.size() - n, n, e) == 0; };
        if (ends(".txt") || ends(".talk")) { for (const std::uint8_t c : d) if (c != '\r') one(c); } else { std::size_t i = 0; for (; i + 8 <= d.size(); i += 8) { std::uint64_t x = 0; std::memcpy(&x, d.data() + i, 8); one(x); } for (; i < d.size(); ++i) one(d[i]); one(d.size()); }
        sum += h; ++files;
    }
    /// version.txt
    void read(const std::string& t) {
        std::istringstream f(t); std::string l; while (std::getline(f, l)) { std::istringstream w(l); std::string k, v; w >> k >> v; if (k == "date") date = day(v) ? v : std::string(); else if (k == "rules" && v.size() <= 16) rules = v; }
    }
    /// "3f9a1c07"
    std::string sign() const { std::uint64_t h = sum; for (const char c : rules) h = (h ^ static_cast<unsigned char>(c)) * 1099511628211ULL; h ^= h >> 32; char b[12]; std::snprintf(b, sizeof b, "%08x", static_cast<unsigned>(h & 0xffffffffULL)); return b; }

    static bool day(const std::string& s) { if (s.size() != 10 || s[4] != '-' || s[7] != '-') return false; for (std::size_t i = 0; i < 10; ++i) if (i != 4 && i != 7 && (s[i] < '0' || s[i] > '9')) return false; const int m = (s[5] - '0') * 10 + s[6] - '0', d = (s[8] - '0') * 10 + s[9] - '0'; return m >= 1 && m <= 12 && d >= 1 && d <= 31; }
    static bool good_sign(const std::string& s) { if (s.size() != 8) return false; for (const char c : s) if ((c < '0' || c > '9') && (c < 'a' || c > 'f')) return false; return true; }
    /// "28 December", with the year if wanted. Nothing for something that is no date
    static std::string say(const std::string& s, bool year) { static const char* const name[] = {"January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"}; if (!day(s)) return ""; const int m = (s[5] - '0') * 10 + s[6] - '0', d = (s[8] - '0') * 10 + s[9] - '0'; return std::to_string(d) + " " + name[m - 1] + (year ? " " + s.substr(0, 4) : ""); }
    /// what somebody reads whose game is another one than that of his friend, and who of the two has to do something. mine, his: dates; him: his name
    static std::string differ(const std::string& mine, const std::string& his, const std::string& him) {
        const std::string who = him.empty() ? "your friend" : him; if (!day(mine) || !day(his)) return "Your game and the one of " + who + " are not the same. Copy the whole folder of the game from one computer to the other.";
        if (mine == his) return "Your game and the one of " + who + " are not the same, although both are from " + say(mine, false) + ". Copy the whole folder of the game from one computer to the other.";
        const bool year = mine.compare(0, 4, his, 0, 4) != 0; const std::string both = "Your game is from " + say(mine, year) + ", the one of " + who + " from " + say(his, year) + ". "; return both + (mine < his ? "Ask " + who + " for the new folder of the game." : "Give " + who + " the folder of your game.");
    }
};

}  // namespace gl
