// Signs to the others: point, wave, come here, wait, thumb up. A short press of the key points to what one looks at; held it opens a small row, chosen with the numbers or with left and right.
//   on the net  one byte in Stand (gl_trail.h): which sign, and how long it has lasted. It goes with the packet that goes anyway
//   everybody   arm and look (gl_stage.h, gl_body.h), and a short call in the voice of the part. Every computer hears it by itself when the sign begins (hello_sign_... in village.talk)
//   the others  people of the village within kSees metres look, one of them waves back; the friends whom the computer plays look where somebody points
// Used by gl_play.h, which this file does not know: P is gl::Play
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <string>

#include "gl_cast.h"
#include "gl_trail.h"

namespace gl {
namespace signs {

enum Sign { None, Point, Wave, Come, Wait, Good }; constexpr int kSigns = 5, kCalls = 3; constexpr double kHeld = .28, kSees = 12, kHears = 60;      // kHeld: seconds until the row opens
struct Kind { const char *name, *talk, *clip; double seconds; };
inline const Kind& kind(int k) { static const std::array<Kind, kSigns> o{{{"Point", "point", "point_r", 2.7}, {"Wave", "wave", "wave", 2.4}, {"Come here", "come", "come_here", 2.8}, {"Wait", "wait", "wait_there", 2.4}, {"Thumb up", "good", "thumb_up", 2.2}}}; return o[static_cast<std::size_t>(std::max(0, std::min(k - 1, kSigns - 1)))]; }

/// this player: held, open and mark belong to the row; goal: what everybody points at; at: when the last sign of everybody began, by the clock of the game
struct Signs { double held = 0; bool was = false, fresh = false, open = false; int mark = -1; double side = 0; std::array<V3, 8> goal{}; std::array<int, 8> now{}; std::array<double, 8> lasts{}, at{{-99, -99, -99, -99, -99, -99, -99, -99}}; };

template <class P> bool may(const P& p) { return can_sign(p.own().s) && !p.goes && !p.plot.asks(p.me) && p.credits() < 0 && p.black < .5; }
template <class P> void begin(P& p, int k) { Stand& s = p.own().s; if (k < 1 || k > kSigns || (s.sign && s.sign_for < .6)) return; s.sign = static_cast<std::uint8_t>(k); s.sign_for = 0; }
/// the keys of this player, before he walks
template <class P> void keys(P& p, double dt) {
    Signs& g = p.signs; Stand& s = p.own().s; if (s.sign && ((s.sign_for += dt) > kind(s.sign).seconds || !can_sign(s))) { s.sign = 0; s.sign_for = 0; } const bool down = p.now.sign, first = down && !g.was, let = !down && g.was; g.was = down; const double side = p.now.side;
    if (!may(p)) { g.held = 0; g.fresh = g.open = false; g.side = side; return; } if (first) { g.fresh = true; g.held = 0; } if (down && g.fresh) g.held += dt; if (g.fresh && !g.open && g.held > kHeld) { g.open = true; g.mark = -1; }
    if (g.open) {
        const auto to = [](double q) { return q > .5 ? 1 : q < -.5 ? -1 : 0; }; if (const int d = to(side); d && d != to(g.side)) g.mark = g.mark < 0 ? (d > 0 ? 0 : kSigns - 1) : (g.mark + d + kSigns) % kSigns; p.now.side = 0;
        if (p.now.answer > 0 && p.now.answer <= kSigns) { begin(p, p.now.answer); g.open = g.fresh = false; } else if (let) { begin(p, g.mark + 1); g.open = g.fresh = false; }
    } else if (let && g.fresh) { begin(p, Point); g.fresh = false; } g.side = side;
}
/// the recording of a call: one of three, the same on every computer
template <class P> std::string record(const P& p, int i, double from) { const auto& q = p.people[static_cast<std::size_t>(i)]; const int n = 1 + static_cast<int>(static_cast<long long>(std::floor(from / 3.1)) + i) % kCalls; return std::string("hello_sign_") + kind(q.s.sign).talk + "_" + std::to_string(std::max(1, n)) + ".001" + cast::voice(q.part < 0 ? i : q.part); }
/// signs of everybody, once per step: what they point at, and what is called
template <class P> void step(P& p) {
    Signs& g = p.signs; for (int i = 0; i < 8; ++i) {
        const auto k = static_cast<std::size_t>(i); const auto& q = p.people[k]; const Stand& s = q.s; if (!q.here || !s.sign) { g.now[k] = 0; g.lasts[k] = 0; continue; } const V3 e = i == p.me ? p.eye() : p.world(s, P::above(s));
        const bool fresh = g.now[k] != s.sign || s.sign_for < g.lasts[k] - .3; g.now[k] = s.sign; g.lasts[k] = s.sign_for; if (s.sign == Point) { const V3 d = p.look(s); const Touch t = p.v->world.ray(e + d * .4, d, 400); g.goal[k] = e + d * (t.ok ? t.t + .4 : 60); } if (!fresh || s.sign_for > 1.2) continue; g.at[k] = p.clock - s.sign_for;
        std::string n = record(p, i, g.at[k]); if (!p.v->story.voice(n)) continue; std::replace(n.begin(), n.end(), '.', '_'); if (length(e - p.eye()) < kHears) p.bang("voice_" + n, e, i == p.me ? .8 : 1, 1, 3, kHears, i == p.me);
    }
}
/// the words of a recording
template <class P> std::string called(const P& p, const std::string& r) { const auto t = p.v->story.talks.find(r.substr(0, r.find('.'))); if (t == p.v->story.talks.end()) return ""; const auto& l = t->second.parts.at(t->second.first).lines; return l.empty() ? "" : l[0].text; }
/// what the body of somebody does with it
template <class P> void show(const P& p, int i, Life& l, V3& look) {
    const auto k = static_cast<std::size_t>(i); const auto& q = p.people[k]; if (!q.s.sign) return; l.doing = kind(q.s.sign).clip; if (q.s.sign == Point) look = p.signs.goal[k];
    const std::string r = record(p, i, p.signs.at[k]); if (const auto* const v = p.v->story.voice(r)) if (l.says.empty() && q.s.sign_for < v->takes) { l.says = called(p, r); l.said_for = q.s.sign_for; l.say_takes = v->takes; l.sounds = v->sounds; }
}
/// for the people round about: somebody near makes a sign, or did so a moment ago. w: where one looks then; point: at what he points, for friends. by: his number
template <class P> bool near_by(const P& p, const V3& from, bool point, V3& w, int* by = nullptr) {
    double best = kSees; bool ok = false; for (int i = 0; i < 8; ++i) { const auto k = static_cast<std::size_t>(i); const auto& q = p.people[k]; const double t = p.clock - p.signs.at[k]; if (!q.here || t < .35 || t > 3.4) continue; const V3 e = i == p.me ? p.eye() : p.world(q.s, P::above(q.s)); const double d = length(e - from); if (d < .2 || d > best) continue; best = d; ok = true; w = point && p.signs.now[k] == Point ? p.signs.goal[k] : e; if (by) *by = i; } return ok;
}
/// what stands on the screen: the row, and what somebody near calls out
template <class P> void words(const P& p, Words& w) {
    w.signs.clear(); w.sign_mark = -1; if (p.signs.open) { for (int k = 1; k <= kSigns; ++k) w.signs.push_back(kind(k).name); w.sign_mark = p.signs.mark; } if (!w.said.empty() || !w.answers.empty() || !w.page.empty()) return;
    for (int i = 0; i < 8; ++i) { const auto k = static_cast<std::size_t>(i); const auto& q = p.people[k]; if (i == p.me || !q.here || !q.s.sign || q.s.sign_for > 2 || length(p.world(q.s) - p.eye()) > kHears) continue; w.who = q.name; w.said = called(p, record(p, i, p.signs.at[k])); return; }
}

}  // namespace signs
}  // namespace gl
