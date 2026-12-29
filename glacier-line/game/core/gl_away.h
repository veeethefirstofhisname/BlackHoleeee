// Somebody answers a message, the battery of the gamepad is empty, the computer slept: who plays alone finds the world as he left it.
//   alone           the world stops and says why. Going on is always a press of the player himself, never only because the window is in front again
//   with friends    the world goes on: his hands rest, the train, car or boat that he drives comes softly to a stop, and behind his name the others read "away"
#pragma once
#include <cmath>
#include <cstdint>

#include "gl_rides.h"
#include "gl_show.h"
#include "gl_trail.h"

namespace gl {

class Away {
public:
    enum class Why : std::uint8_t { None, Window, Pad, Slept };
    /// what the engine knows in this picture. front: our window has the keyboard; pad_used: the player's last press came from a gamepad; utc: any clock that also goes on while the computer sleeps, seconds; plays: a game is running and can be seen; asks: "Stop when I look at another window"
    struct Look { bool front = true, pad_used = false, pad_there = true; double utc = 0; bool plays = true, paused = false, alone = true, asks = true; };
    static constexpr double kBehind = .5, kSlept = 5, kMenu = 1.5;                             // seconds

    /// once for every picture, dt: real seconds. Not None: a lone player's game has to stop now, for this reason
    Why look(const Look& l, double dt) {
        const bool slept = known && l.utc - last > kSlept + dt; last = l.utc; known = true; if (!l.plays) { behind = menu = 0; lost = false; held = l.pad_used && l.pad_there; return Why::None; }
        behind = l.front ? 0 : behind + dt; menu = l.paused ? menu + dt : 0; if (l.pad_there) { held = l.pad_used; lost = false; } else if (!l.pad_used) held = lost = false; const bool went = held && !l.pad_there; if (went) { held = false; lost = true; }
        if (l.paused || !l.alone) return Why::None; return slept ? Why::Slept : went ? Why::Pad : behind >= kBehind && l.asks ? Why::Window : Why::None;
    }
    /// for the friends: nobody is at the keys. In the menu, too
    bool gone() const { return behind >= kBehind || lost || menu >= kMenu; }

    static const char* say(Why w) { switch (w) { case Why::Window: return "Stopped, because you looked at another window."; case Why::Pad: return "Stopped, because the gamepad is gone."; case Why::Slept: return "Stopped, because the computer was asleep."; default: return ""; } }

private:
    double last = 0, behind = 0, menu = 0; bool known = false, held = false, lost = false;
};

namespace away {
/// the hands of a driver who is not there: they bring what he drives softly to a stop and hold it. p: gl::Play
template <class P> void stop(P& p, Hands& h) {
    const auto& s = p.own().s; if (s.act != Act::Drive || s.ride < 0) return; const auto& sheet = P::sheet(s.ride); h.ahead = h.side = h.steer = h.gas = h.brake = h.lever = h.air = 0; h.sand = h.horn = h.emergency = h.change = h.hand_brake = false;
    if (sheet.kind == RideKind::Engine || sheet.kind == RideKind::Coach) { const double v = std::abs(p.rail.t.speed), l = p.own().train.lever; if (v > .4) h.lever = l > -.45 && !(l == 0 && p.notch != 0) ? -1 : 0; if (v < 2 && p.own().train.air < .5) h.air = 1; return; }
    if (!p.mach(s.ride).there) return; const auto& b = p.mach(s.ride).b; const double v = dot(b.speed, b.turn.turn(V3(1, 0, 0))); if (sheet.kind == RideKind::Car) { if (std::abs(v) < 1) h.hand_brake = true; else (v > 0 ? h.brake : h.gas) = .25; } else if (v > 1.5) h.brake = .3;
}
}  // namespace away

}  // namespace gl
