// The village at the end of the great bridge (chapter 7): it murmurs while it waits, falls silent when the lost carriage stands there, and claps when the first words are said.
// Everything follows from the story and from the metre of the train, so every computer shows the same without a word over the net. gl_company.h lets the people look and move their hands, gl_stage.h plays the sounds.
#pragma once
#include "gl_play.h"

namespace gl {

struct Crowd {
    /// the numbers one may tune. Seconds count from the end of the conversation before
    static constexpr double kFirst = 1.1, kSecond = 3.0, kAll = 3.4, kEnds = 13.5, kDies = 4.5;                // the first claps alone, another one joins, all, it gets less, how long that takes
    static constexpr double kPause = 3, kQuiet = .42, kQuietEnds = 9;                                       // after what Nelly has said: nobody moves, then softly, not for long
    static constexpr double kTalk = .35;                                                                    // the most of the volume while somebody speaks
    static constexpr double kFar = 260;                                                                     // metres: how far the murmur is heard
    static constexpr double kLooks = 260;                                                                   // metres: from here on they look at the train

    /// who claps, from which second on, how many times a second; nothing for from: he does not clap. aghast: the hand goes to the mouth when the carriage stands there
    struct One { const char* who; double from, rate; bool aghast; };
    static const std::vector<One>& ones() {
        static const std::vector<One> f{{"crowd_5", kFirst, 1.65, false}, {"ruedi", 3.0, 2.3, false}, {"crowd_1", 3.6, 3.1, false}, {"crowd_6", 4.3, 2.8, false}, {"crowd_4", 4.9, 3.4, true}, {"crowd_9", 5.2, 3.8, false}, {"klara", 5.6, 2.9, true}, {"crowd_2", 6.4, 3.0, true}, {"sepp", 6.9, 2.5, false}, {"crowd_10", 7.5, 3.3, false}, {"crowd_7", 8.3, 2.7, true}, {"crowd_3", -1, 0, true}, {"crowd_8", -1, 0, false}, {"ueli", -1, 0, false}, {"martin", -1, 0, false}};
        return f;
    }
    static const One* one(const std::string& who) { for (const One& q : ones()) if (who == q.who) return &q; return nullptr; }

    bool on = false, light = false, rung = false, stands = false, told = false, known = false, claps = false, small = false; double murmur = 0, all = 0, since = 1e9, after = -1, still = 99, talk = 0; V3 at, carriage, nelly; bool rolls = false, nelly_speaks = false; int single = 0; bool telling = false, decided = false, deciding = false;          // light: the engine is out of the tunnel; stands: it is at the end of the bridge; since: seconds since then; after: seconds since the clapping could begin, less than 0: not now
    std::vector<Bang> now;                                                                                  // what is heard once, of this step; Stage takes it away
    std::vector<std::string> told_;                                                                         // for tests: everything in its order

    void once(const char* n, const V3& w, double loud, double pitch, double near_, double far_) { Bang b; b.sound = n; b.at = w; b.loud = loud; b.pitch = pitch; b.near = near_; b.far = far_; now.push_back(b); told_.push_back(n); if (told_.size() > 200) told_.erase(told_.begin()); }
    static V3 church() { return {-134.6, 2698.8, 27}; }
    V3 place(const Play& p, const char* who) const { const Spot* const s = p.v->places.find(one(who) && std::strncmp(who, "crowd_", 6) != 0 ? std::string(who) + "_bridge" : std::string(who)); return s ? s->at + V3(0, 0, 1.25) : at; }

    /// speaking: somebody says something that one should understand
    void move(const Play& p, bool speaking, bool nelly_, const V3& her_head, double dt) {
        now.clear(); talk = towards(talk, speaking ? 1 : 0, dt / (speaking ? .25 : .9)); nelly = her_head; nelly_speaks = nelly_; const auto& done = p.plot.now().done; const bool was_on = on; on = p.plot.chapter() == "c7" && done.count("c7_couple") > 0;
        if (!on) { *this = Crowd{}; return; } if (!was_on) { V3 sum; int n = 0; for (int i = 1; i <= 10; ++i) if (const Spot* const s = p.v->places.find("crowd_" + std::to_string(i))) { sum += s->at; ++n; } if (n) at = sum / n + V3(0, 0, 1.5); }
        const bool out = done.count("c7_out") > 0, quiet = done.count("c7_kobel") > 0 || p.plot.telling("c7_kobel"), tells = p.plot.telling("c7_bridge"), decides = p.plot.telling("c7_decide"), over = done.count("c7_watch") > 0 || p.plot.over(); const int mail = ride_number("mail_1974"), i = p.rail.index(mail);
        const Line& l = p.rail.line(); const bool front = !p.rail.ride.empty() && p.rail.metre() < -4 && !l.is(p.rail.t.x, Line::Tunnel), bright = i > 0 && front && !l.is(p.rail.t.middle(static_cast<std::size_t>(i)), Line::Tunnel); Pose c; if (p.pose(mail, c)) carriage = c.at + V3(0, 0, 1.9);
        if (!known) { known = true; light = front; rung = bright; stands = out; telling = tells; told = out && !tells; decided = done.count("c7_decide") > 0 && !decides; deciding = decides; if (out) { since = 1e6; after = -1; } murmur = front && !out ? 1 : 0; }          // who loads a saved game or comes later does not hear everything again
        light = light || front; still = std::abs(p.rail.t.speed) > .05 ? 0 : still + dt; rolls = bright && still < 4 && length(carriage - at) < kLooks;
        if (bright && !rung) { rung = true; once("church_bell", at + unit(church() - at) * 60 + V3(0, 0, 20), .55, 1, 60, 1200); }          // the church is far away, behind the lake: its bell comes over the water from there
        if (out && !stands) { stands = true; since = 0; once("crowd_hush", at, .9, 1, 9, 90); } since += dt;
        if (telling && !tells) { told = true; if (!quiet) { after = 0; small = false; single = 0; } } telling = tells; if (deciding && !decides && !decided) { decided = true; if (p.plot.ending() != "a") { after = 0; small = true; single = 0; } } deciding = decides;
        murmur = towards(murmur, light && !out ? 1 : 0, dt / (out ? .8 : 3)); if (over && small) after = after >= 0 && after < kQuietEnds ? kQuietEnds : after;
        if (after >= 0) { after += dt; if (!small && quiet) { if (after < kEnds) after = kEnds; after += 4 * dt; } }          // it dies before the big man says a word
        const double t = after; claps = t >= 0 && t < (small ? kQuietEnds + 3 : kEnds + kDies); const double goal = t < 0 ? 0 : small ? (t > kPause + .8 && t < kQuietEnds ? kQuiet : 0) : t > kAll && t < kEnds ? 1 : 0; all = towards(all, goal, dt / (goal > all ? 2.6 : small ? 3 : quiet ? .9 : kDies)); if (t > 40) after = -1;
        // single hands: before the others and after them
        static const std::array<double, 7> first{{kFirst, kFirst + .606, kFirst + 1.212, kFirst + 1.818, kFirst + 2.424, kFirst + 3.030, kFirst + 3.636}}; static const std::array<double, 4> soft_{{kPause, kPause + .66, kPause + 1.32, kPause + 1.98}}; const std::size_t n = small ? soft_.size() : first.size();
        while (t >= 0 && single < static_cast<int>(n) && t >= (small ? soft_[static_cast<std::size_t>(single)] : first[static_cast<std::size_t>(single)])) { once(single % 3 == 0 ? "clap_1" : single % 3 == 1 ? "clap_2" : "clap_3", place(p, small ? "ruedi" : "crowd_5"), (small ? .5 : .95) * less(), .97 + .02 * (single % 4), 3, 120); ++single; }
    }
    /// how much is left of the sounds of the crowd while somebody speaks
    double less() const { return lerp(1, kTalk, talk); }

    // ------------------------------------------------------------------ what the people do
    /// at which moment of the clapping this one starts and ends
    bool clapping(const One& q) const { if (after < 0 || q.from < 0 || talk > .5) return false; const double from = small ? kPause + (q.from - kFirst) * .55 + (std::strcmp(q.who, "ruedi") == 0 ? -2.3 : 1) : q.from, to = small ? kQuietEnds + .2 * q.rate : kEnds + 1.1 * std::fmod(q.from * 7.3, 3.1); return after >= from && after < to; }
    const char* does(const std::string& who) const {
        const One* const q = on ? one(who) : nullptr; if (!q) return ""; if (q->aghast && stands && since > .5 + std::fmod(q->rate * 3.7, 1.) && (after < 0 || after < .6) && since < 60) return "hand_to_mouth"; return clapping(*q) ? "clap" : "";
    }
    /// where in the movement he is, so that the hands meet when one hears it: the hands meet at 0
    double beat(const std::string& who) const { const One* const q = one(who); if (!q || !clapping(*q)) return -1; const double from = small && who == "ruedi" ? kPause : q->from, x = (after - from) * (small && who == "ruedi" ? 1 / .66 : q->rate); return x - std::floor(x); }
    /// everybody looks at the carriage as long as it rolls, and at Nelly when she speaks to them
    bool looks(const std::string& who, const V3& my_head, V3& w) const {
        if (!on || !(one(who) || who == "nelly")) return false; if (nelly_speaks && who != "nelly" && length(nelly - my_head) < 40) { w = nelly; return true; } if ((rolls || (stands && since < 25)) && light) { w = carriage; return true; } return false;
    }
};

}  // namespace gl
