// watches the people whom the computer plays (gl_company.h) while the test player plays: in the air, in a wall, in each other, too far away, a jump that can be seen, somebody who speaks and is not there
#pragma once
#include "bot.h"
struct Watch {
    struct Was { V3 at; int ride = -2; bool here = false, sits = false, seen = false; double far = 0, air = 0, wall = 0, both = 0; V3 stands_at; };
    std::map<std::string, Was> was; std::map<std::string, std::pair<int, std::string>> found; std::set<std::string> faces, spoke, voices; bool dark = true; std::array<long, 7> moods{}; double left = 0, seconds = 0; long looks = 0, frames = 0; double worst = 0;
    void note(const std::string& what, double t, const Play& p, const std::string& who, const V3& w, const std::string& more = "") { char b[200]; std::snprintf(b, sizeof b, "%s %.0f s: %s at (%.2f,%.2f,%.2f) %s", p.plot.chapter().c_str(), t, who.c_str(), w.x, w.y, w.z, more.c_str()); auto& f = found[what]; if (f.first++ < 6) f.second += std::string("\n        ") + b; }
    void look(const Session& s, double t, double dt) {
        ++frames; dark = dark || s.stage.company.dark; if ((left -= dt) > 0) return; const double step = .1; left = step; ++looks; const Play& p = s.play; const Company& c = s.stage.company; const V3 host = p.world(p.people[0].s); seconds += step;
        for (const Extra& e : c.people) {
            Was& q = was[e.who]; if (!e.here || !e.job) { if (q.here && q.seen && !dark) note("disappears in view", t, p, e.who, q.at); q = Was(); continue; } const V3 w = Company::feet_of(p, e); const bool with = std::strcmp(e.job->where, "with") == 0, seen = c.seen(p, w);
            if (!Bot::fine(w) || !std::isfinite(e.s.yaw)) { note("not a number", t, p, e.who, w); continue; } const bool moved_in = q.here && (q.ride != e.s.ride || q.sits != e.sits);
            if (q.here && !dark && !moved_in) { const V3 a = Company::into(p, e.s.ride, w), b = Company::into(p, e.s.ride, q.at); const double d = e.s.ride < 0 ? length(a - b) : length(e.s.at - q.stands_at); worst = std::max(worst, seen ? d : 0); if (d > .95 && (seen || q.seen)) { char x[60]; std::snprintf(x, sizeof x, "jumps %.1f m", d); note("jumps in view", t, p, e.who, w, x); } (void)b; }
            if (!q.here && seen && !dark && length(w - c.eye.at) < 60) note("appears in view", t, p, e.who, w);
            if (e.s.ride < 0 && e.s.act != Act::Swim && !e.sits) {
                V3 g; const bool ok = p.ground(w + V3(0, 0, .35), 1.4, g); q.air = !ok || std::abs(g.z - w.z) > .33 ? q.air + step : 0; if (q.air > .55) { note("in the air", t, p, e.who, w, ok ? "ground " + std::to_string(g.z) : "no ground"); q.air = -1e9; }
                bool wall = !p.v->world.free(w + V3(0, 0, .55), w + V3(0, 0, e.s.act == Act::Crouch ? 1.05 : 1.62)); for (int i = 0; i < 6 && !wall; ++i) wall = !p.v->world.free(w + V3(0, 0, 1.0), w + V3(.13 * std::cos(i * kPi / 3), .13 * std::sin(i * kPi / 3), 1.0)); q.wall = wall ? q.wall + step : 0; if (q.wall > .25) { note(e.v < .1 ? "stands in a wall" : "walks through a wall", t, p, e.who, w); q.wall = -4; }
            }
            if (e.s.ride < 0 && e.sits) { V3 g; if (!p.ground(w, .3, g) || std::abs(g.z - w.z) > .06) note("sits above or below the floor", t, p, e.who, w); const Touch h = p.v->world.down(w + V3(0, 0, .8), .8); if (!h.ok || std::abs(h.at.z - w.z - e.high) > .09) note("sits beside the chair", t, p, e.who, w, h.ok ? "seat " + std::to_string(h.at.z - w.z) : "nothing there"); }
            if (with) { const double d = length(w - host); q.far = d > 30 ? q.far + step : 0; if (q.far > 12) { note("far away", t, p, e.who, w, std::to_string(static_cast<int>(d)) + " m, ride " + std::to_string(e.s.ride)); q.far = -30; } }
            double near = 1e9; std::string whom; for (const Extra& o : c.people) if (&o != &e && o.here && o.job) { const double d = length(Company::feet_of(p, o) - w); if (d < near) { near = d; whom = o.who; } } for (int i = 0; i < kPlayers; ++i) if (p.people[static_cast<std::size_t>(i)].here) { const double d = length(p.world(p.people[static_cast<std::size_t>(i)].s) - w); if (d < near) { near = d; whom = "player " + std::to_string(i); } }
            q.both = near < .34 && e.v < .1 ? q.both + step : 0; if (q.both > 2) { note("stands in somebody", t, p, e.who, w, whom + " ride " + std::to_string(e.s.ride)); q.both = -20; }
            q.at = w; q.ride = e.s.ride; q.here = true; q.sits = e.sits; q.seen = seen; q.stands_at = e.s.at;
        }
        listen(s, t); dark = false; for (const Plot::Voice& v : c.voices) if (!v.who.empty() && v.who != "letter" && v.who != "radio" && v.line.find("_radio") == std::string::npos && v.line.find("_phone") == std::string::npos) {                 // voices out of the radio and the telephone have no face
            spoke.insert(v.who); ++moods[static_cast<std::size_t>(clamp(c.mood_of(v.who), 0, 6))]; V3 w; const std::string key = p.plot.chapter() + " " + v.who + " (" + v.line.substr(0, v.line.find('.')) + ")"; if (!c.head(p, v.who, w)) { if (faces.insert(key).second) note("speaks and is not there", t, p, key, host); } else if (length(w - host) > 14 && faces.insert(key).second) note("speaks far away", t, p, key, w, std::to_string(static_cast<int>(length(w - host))) + " m"); }
    }
    /// the recorded voices: who takes part in a conversation hears every word, from the right place and in time with the lips
    void listen(const Session& s, double t) {
        const Play& p = s.play; const Company& c = s.stage.company; bool any = false; for (const Plot::Voice& v : c.voices) any = any || (!v.waits && !v.record.empty()); if (!any) return; Show h; h.view = s.stage.view(p); s.stage.speech(p, h); Show all; bool filled = false;
        for (const Plot::Voice& v : c.voices) {
            const Spoken* const q = v.waits ? nullptr : p.v->story.voice(v.record); if (!q) continue; const double at = c.said_for(v.chat); std::string n = "voice_" + v.record; std::replace(n.begin(), n.end(), '.', '_'); const Heard* x = nullptr; for (const Heard& k : h.sounds) if (k.sound == n) x = &k; const bool part = v.all || std::find(v.people.begin(), v.people.end(), p.me) != v.people.end();
            if (at > q->takes) { if (x) note("a voice that is over", t, p, v.record, h.view.at); continue; } if (!x) { if (part) note("a line without its voice", t, p, v.record, h.view.at); continue; } if (!voices.insert(v.record).second) continue;
            if (std::abs(x->from - at) > .06 || x->loop || !x->stops) note("a voice out of time", t, p, v.record, h.view.at, std::to_string(x->from)); if (part && !x->head && length(x->at - h.view.at) > 16.5) note("a voice from far away", t, p, v.record, x->at);
            if (!filled) { filled = true; s.stage.fill(p, all); } bool lips = v.who == "radio" || v.record.find("_radio") != std::string::npos || v.record.find("_phone") != std::string::npos; V3 w; if (!c.head(p, v.who, w)) lips = true; for (const Drawn& d : all.things) if (d.life.says == v.said && d.life.sounds == q->sounds && std::abs(d.life.say_takes - q->takes) < 1e-9 && std::abs(d.life.said_for - at) < .06) lips = true; if (!lips) note("a voice without lips", t, p, v.record, h.view.at);
        }
    }
    int report() const { int n = 0; std::printf("VOICES %zu recorded lines heard\n", voices.size()); std::printf("PEOPLE watched for %.0f s, longest step in view %.2f m, %zu voices, faces calm %ld glad %ld sad %ld worried %ld angry %ld surprised %ld tired %ld\n", seconds, worst, spoke.size(), moods[0], moods[1], moods[2], moods[3], moods[4], moods[5], moods[6]); for (const auto& f : found) { std::printf("  -- %s: %d times%s\n", f.first.c_str(), f.second.first, f.second.second.c_str()); n += f.second.first; } if (found.empty()) std::printf("  nothing wrong with the people\n"); return n; }
};
