// Several players in one story: nobody drags the others along (used by gl_plot.h).
//   lines       a line is over when everybody who takes part has pressed the key, or when the voice is over
//   answers     whoever began the conversation answers; the others see the answers and may choose after kOthers seconds. A conversation with the mark `all`: everybody chooses, the majority counts, and if it is even, whoever carries the watch
//   leaving     a chapter that ends when somebody gets into a car or a boat waits until everybody is there, but not longer than kLeave seconds. It is waited only once: the time runs on when somebody gets out for a moment (kBack); whoever comes back later finds what is left of it, but at least kBack seconds, the next time half of that, then a third: so it ends whatever people do
#pragma once
#include <map>
#include <string>
#include <vector>

namespace gl {
namespace together {

constexpr double kOthers = 15, kVote = 40, kLast = 10, kLeave = 60, kNear = 30, kAsk = 7, kBack = 20;      // seconds, kNear metres. kLast: so long the others still have after the first choice; kAsk: so long somebody can still get out after "Have we seen everything here?"

/// the step that waits, the vehicle, the seconds that are left; least: so long it waits even if everybody is there; out: so long nobody has been sitting in the vehicle; again: how often somebody has come back after more than kBack
struct Leave { std::string step, ride; double left = 0, least = 0, out = 0; int again = 0; };

/// "Anna, Ben and you"
inline std::string list(const std::vector<std::string>& n) { std::string o; for (std::size_t i = 0; i < n.size(); ++i) o += (i == 0 ? "" : i + 1 < n.size() ? ", " : " and ") + n[i]; return o; }

/// which answer most people have chosen. If it is even: what the owner of the watch has chosen, else what the first player has chosen who is for one of the best
inline std::string majority(const std::map<int, std::string>& votes, int watch) {
    std::map<std::string, int> n; int most = 0; for (const auto& v : votes) most = std::max(most, ++n[v.second]);
    const auto w = votes.find(watch); if (w != votes.end() && n[w->second] == most) return w->second; for (const auto& v : votes) if (n[v.second] == most) return v.second; return std::string();
}

inline std::string still(const std::string& chapter) { return chapter == "c2" ? " still in the village." : chapter == "c4" ? " still at the boathouse." : " not here yet."; }

}  // namespace together
}  // namespace gl
