// The last pull: the engine fetches the mail carriage of 1974 out of the mountain. She has no brakes, the rails are wet and slimy, the slope is 6.5 %, and behind the gate there is no wire.
// The numbers of this part of the story, and who calls out what. The physics are in gl_train.h (slime, battery, spin), the rules of the siding in gl_rail.h (Railway::mountain).
#pragma once
#include <map>
#include <string>

#include "gl_math.h"

namespace gl {
namespace pull {

constexpr double kGentle = 4.4 / 3.6;                                                    // up to this speed the hook holds (the needle still says 4), above it the engine bounces off
constexpr double kBounce = .30;                                                          // share of the speed that comes back
constexpr double kWire = 281;                                                            // metre of the siding up to which the collector is up. Deeper in the mountain the engine lives on its battery
constexpr double kRollsBack = 15;                                                        // metres that she may roll back before somebody pulls the emergency brake
/// how slimy the rails are at a metre of the siding, 0 to 1: nobody has cleaned them behind the gate for fifty years, towards the mouth it gets better
inline double slime(double m) { return m > kWire ? 1 : m > 240 ? .75 : m > 4 ? lerp(.30, .75, (m - 4) / 236) : 0; }

/// what the host sees of it in this moment. gap: metres between the engine and the carriage, or below 0 when she is coupled
struct Seen { bool driven = false, coupled = false, firm = false, slips = false, sand = false, battery = false; double speed = 0, gap = -1, back = 0, metre = 0; int knocks = 0, catches = 0, crashes = 0; };       // speed: + uphill, m/s; back: metres rolled back; metre: of the collector
/// decides who calls out what. Each call at most every 12 seconds, and none in the middle of another one that matters more
struct Calls {
    std::map<std::string, double> last; double said = -99, stands = 0, slides = 0, rolls = 0, runs = 0; int knocks = 0, catches = 0, crashes = 0, turn = 0; bool begun = false, urgent = false; std::string next;
    bool may(const std::string& k, double now, double each = 12) const { const auto i = last.find(k); return i == last.end() || now - i->second > each; }
    /// name of the conversation in village.talk that has to begin, or nothing. After it has begun: done(). now: the clock
    std::string look(const Seen& s, double now, double dt) {
        next.clear(); urgent = false; const auto want = [&](const char* kind, bool two, double each, bool now_) { if (!next.empty() || !may(kind, now, each)) return; next = std::string("call_") + kind + (two ? (turn % 2 ? "_2" : "_1") : ""); kind_ = kind; urgent = now_; };
        const bool still = std::abs(s.speed) < .05; stands = still ? stands + dt : 0; slides = s.slips ? slides + dt : 0; rolls = s.speed < -.35 && s.back > .7 ? rolls + dt : 0; runs = s.speed > 8 / 3.6 && !s.slips ? runs + dt : 0; if (!s.driven && !s.coupled) return next;
        if (s.crashes != crashes) { if (!may("again", now, 45)) { crashes = s.crashes; catches = s.catches; } else if (stands > 1.5) { want("again", false, 0, true); if (!next.empty()) return next; } } else if (s.knocks != knocks) want("hard", true, 0, true); else if (s.catches != catches) { if (still) want("held", true, 0, true); }
        if (!s.coupled) { if (s.speed < -.1) { if (s.gap < 2.3 && s.gap > 1) want("hook_2", false, 12, true); else if (s.gap < 5.5 && s.gap > 4) want("hook_5", false, 12, false); } return next; }
        if (!s.driven) return next; if (slides > .35) { if (s.sand) want("lever", false, 12, true); else want("sand", true, 12, true); } if (rolls > .3) want("roll", true, 12, true); if (s.battery && s.speed > .3 && s.metre < pull::kWire + 6) want("wire", false, 12, true);
        if (s.firm && stands > 1.2 && !begun) want("start", false, 12, false); if (runs > 1.2) want("good", true, 40, false); return next;
    }
    /// it has begun
    void done(const Seen& s, double now) { last[kind_] = said = now; ++turn; if (kind_ == "again") { crashes = s.crashes; catches = s.catches; knocks = s.knocks; } else if (kind_ == "hard") knocks = s.knocks; else if (kind_ == "held") catches = s.catches; else if (kind_ == "start") begun = true; }

private:
    std::string kind_;
};

}  // namespace pull
}  // namespace gl
