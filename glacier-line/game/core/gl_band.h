// The brass band of the village: eight people, seven from the village and Ueli with his tuba, who really play the march that is heard. Which note is due stands in gl_march.h (made from the notes of the recording), the place in the
// piece comes from the score (gl_music.h). Everything else follows from that: the slide of the trombone, sticks and mallet, the hands, when somebody lifts the instrument to the lips, breathes or lets it sink.
// An instrument rides on the lips, a drum on the chest (Follow in gl_show.h), and the hands go to it (Grip). Places are in the frame of the person: x right, y ahead, z up, for somebody of 1.72 m.
//   band.move(play, company, plays, age, dt);  once per step: does the music go on, and how many seconds of it are over
//   band.show(...)                             what one of the eight has in his hands; false: he has nothing to do with the band now
#pragma once
#include "gl_hands.h"
#include "gl_march.h"

namespace gl { namespace band {

struct Player { const char* who; march::Part part; };
inline const std::array<Player, 8>& players() { static const std::array<Player, 8> f{{{"band_1", march::Trumpet}, {"band_2", march::Trumpet2}, {"band_3", march::Clarinet}, {"band_4", march::Trombone}, {"band_5", march::Horn}, {"band_6", march::Snare}, {"band_7", march::BassDrum}, {"ueli", march::Tuba}}}; return f; }
inline int part_of(const std::string& who) { for (const Player& q : players()) if (who == q.who) return q.part; return -1; }
inline bool drum(int part) { return part == march::Snare || part == march::BassDrum; }

// ------------------------------------------------------------------------------------------------ what is played at a moment of the piece
struct Stretch { double from, to; };
inline const march::Note* begin(int part) { return march::notes() + march::kFirst[static_cast<std::size_t>(part)]; }
inline int count(int part) { return march::kFirst[static_cast<std::size_t>(part) + 1] - march::kFirst[static_cast<std::size_t>(part)]; }
/// what is blown on one breath: notes with less than a quarter of a second between them
inline const std::vector<Stretch>& phrases(int part) {
    static const std::array<std::vector<Stretch>, march::kParts> all = [] { std::array<std::vector<Stretch>, march::kParts> o; for (int p = 0; p < march::kParts; ++p) { auto& v = o[static_cast<std::size_t>(p)]; const march::Note* n = begin(p); for (int i = 0; i < count(p); ++i) { if (v.empty() || n[i].from() - v.back().to > .24 || (p != march::Tuba && n[i].from() - v.back().from > 7)) v.push_back({n[i].from(), n[i].to()}); else v.back().to = n[i].to(); } } return o; }();
    return all[static_cast<std::size_t>(part)];
}
/// the last note that has begun and the next one (t: seconds in the piece); the piece goes round
struct Around { march::Note now, next; double from, to, then; };
inline Around around(int part, double t) {
    const march::Note* n = begin(part); const int k = count(part); int lo = 0, hi = k; while (lo < hi) { const int m = (lo + hi) / 2; if (n[m].from() <= t) lo = m + 1; else hi = m; } const int i = lo - 1; Around o; const bool before = i < 0, last = i == k - 1; o.now = before ? n[k - 1] : n[i]; o.next = last ? n[0] : n[i + 1];
    o.from = o.now.from() - (before ? march::kLength : 0); o.to = o.now.to() - (before ? march::kLength : 0); o.then = o.next.from() + (last ? march::kLength : 0); return o;
}
/// seconds since the end of the phrase before (below 0: it still sounds) and until the next one begins, and its own length and age
struct Breath { double over = 99, until = 99, age = 0, left = 0; bool sounds = false; };
inline Breath breath(int part, double t) { Breath o; for (const Stretch& s : phrases(part)) for (const double k : {-march::kLength, 0., march::kLength}) { const double a = s.from + k, b = s.to + k; if (a <= t && t < b) { o.sounds = true; o.age = t - a; o.left = b - t; } if (b <= t) o.over = std::min(o.over, t - b); if (a > t) o.until = std::min(o.until, a - t); } return o; }
/// is the instrument at the lips? In a long rest it sinks
inline bool at_the_lips(int part, double t) { const Breath b = breath(part, t); return b.sounds || b.until < 2.0 || (b.over < 1.0) || b.over + b.until < 6; }
/// metres that the slide of the trombone is out
inline double slide(double t) {
    const Around a = around(march::Trombone, t); const double p = march::kSlide[a.now.hand], q = march::kSlide[a.next.hand], end = a.then - .012; if (end - a.to > .9) return t < a.to + .5 ? p * (1 - soft(a.to + .08, a.to + .5, t)) : q * soft(end - .38, end, t); const double go = std::max(a.from + .3 * (a.to - a.from), end - .05 - .48 * std::abs(q - p)); return lerp(p, q, soft(std::min(go, end - .05), end, t));
}
/// how high a stick is, as an angle: 0 on the drum. side 0 left, 1 right: the hands take turns. swing: how high, short: how long the last way down takes
inline double lifted(int part, int side, double t, double swing, double quick) {
    const march::Note* n = begin(part); const int k = count(part); double was = -99, next = 199; const int step = part == march::Snare ? 2 : 1; for (int i = part == march::Snare ? (side ? 0 : 1) : 0; i < k; i += step) for (const double w : {-march::kLength, 0., march::kLength}) { const double a = n[i].from() + w; if (a <= t) was = std::max(was, a); else next = std::min(next, a); }
    const double up = 1 - std::exp(-(t - was) / (.30 * quick)), down = std::pow(clamp((next - t) / quick, 0, 1), .75), calm = lerp(1, .45, soft(.5, 1.4, next - was) * soft(quick * 1.6, quick * 2.6, next - t)); return swing * std::min(1., (next - was) / (2.2 * quick)) * std::min(up, down) * calm;
}

// ------------------------------------------------------------------------------------------------ where instrument and hands are
/// a hold on the instrument, in its model. along: from the little finger to the forefinger, twice as long as a direction: so gl_body.h knows for certain which way round the hand is
struct Hand { V3 at, along; double tight; };
struct Tool { const char* model; V3 rest, rest_ahead, rest_up; double down, aside; std::array<Hand, 2> hand; bool notes; V3 clip; };       // rest: how it is held while nothing is played; down: radians that it points below the horizon while played, aside: to the right; clip: where the sheet of music stands
inline const Tool& tool(int part) {
    static const std::array<Tool, march::kParts> f{{
        {"story/band_trumpet", {.150, .148, 1.330}, {-.55, .62, -.56}, {-.30, .52, .80}, .10, .02, {{{{-.024, .250, -.034}, {0, .10, 1}, .52}, {{.022, .247, .066}, {.3, -1, -.3}, .24}}}, true, {-.044, .300, .0208}},
        {"story/band_trumpet_2", {.152, .150, 1.325}, {-.48, .68, -.56}, {-.25, .50, .83}, .15, -.03, {{{{-.024, .250, -.034}, {0, .10, 1}, .52}, {{.022, .247, .066}, {.3, -1, -.3}, .24}}}, true, {-.044, .300, .0208}},
        {"story/band_clarinet", {.045, .155, 1.462}, {0, .36, -.93}, {0, .93, .36}, 1.0, .02, {{{{-.022, .254, .046}, {0, -1, .12}, .36}, {{.022, .438, .046}, {0, -1, .12}, .36}}}, true, {0, .3525, .0274}},
        {"story/band_trombone", {-.02, .31, 1.33}, {.10, .34, -.94}, {.05, .94, .34}, .20, .19, {{{{-.030, .098, -.036}, {.63, 0, .78}, .60}, {{-.022, .152, -.034}, {.63, 0, .78}, .45}}}, true, {-.205, .055, .076}},
        {"story/band_horn", {.02, .285, 1.40}, {0, .97, -.24}, {0, .24, .97}, -.03, -.15, {{{{-.082, .152, -.066}, {0, -1, .35}, .35}, {{.146, .132, -.330}, {.20, .10, 1}, .22}}}, true, {-.006, .334, -.166}},
        {"story/band_snare", {}, {}, {}, 0, 0, {{{{}, {}, .80}, {{}, {}, .80}}}, true, {-.060, .172, .018}}, {"story/band_bassdrum", {}, {}, {}, 0, 0, {{{{-.192, -.070, .085}, {0, .15, 1}, -.25}, {{}, {}, .85}}}, true, {.050, .020, .304}},
        {"story/band_tuba", {-.06, .305, 1.43}, {-.05, 1, 0}, {-.10, 0, 1}, .02, 0, {{{{-.302, .080, -.350}, {0, -.1, 1}, -.10}, {{.074, .234, -.250}, {0, 0, 1}, .25}}}, false, {}}}};
    return f[static_cast<std::size_t>(part)];
}
/// the middle between the lips, seen from the bone of the head, of somebody of 1.72 m; Follow brings it to the lips of everybody else
inline V3 lips() { return {0, .1135, -.0235}; }
constexpr double kLipsAhead = .0035;                                                    // the mouthpiece lies on them
// the drums hang before the body (the same numbers in tool/st_band.py: their belts are made for them)
inline V3 drum_at(int part) { return part == march::Snare ? V3(-.030, .372, .930) : V3(0, .480, 1.020); }
inline V3 drum_up(int part) { return part == march::Snare ? V3(.05, -.12, .99) : V3(0, 0, 1); }
/// a stick: its grip and its direction in the model of the drum. lift: angle above the drum
inline Pose stick(int part, int side, double lift) {
    const double k = side ? 1 : -1; Pose o; if (part == march::Snare) { const V3 tip(k * .014, .050 + .012 * k, .0055), hand(k * .232, -.122, .082), up(0, 0, 1); const V3 d = unit(tip - hand), h = tip - d * .300 + up * (.10 * lift); o.at = h; o.forward = unit(d * std::cos(lift) + up * std::sin(lift)); o.up = unit(up - o.forward * dot(up, o.forward)); }
    else { const V3 tip(.137 + .0345, .015, -.005), d = unit(V3(-.62, .74, -.22)), out(1, 0, 0); const double a = lift; o.forward = unit(d * std::cos(a) + unit(out - d * dot(out, d)) * std::sin(a)); o.at = tip - d * .250 + out * (.055 * a) + V3(0, -.03, .02) * a; o.up = unit(V3(0, 0, 1) - o.forward * o.forward.z); }
    o.left = cross(o.up, o.forward); return o;
}
inline Pose frame(const V3& at, const V3& forward, const V3& up) { Pose o; o.at = at; o.up = unit(up); o.forward = unit(forward - o.up * dot(forward, o.up)); o.left = cross(o.up, o.forward); return o; }
inline Pose within(const Pose& a, const Pose& b) { const auto w = [&](const V3& q) { return a.left * -q.x + a.forward * q.y + a.up * q.z; }; Pose o; o.at = a.at + w(b.at); o.forward = w(b.forward); o.up = w(b.up); o.left = w(b.left); return o; }

// ------------------------------------------------------------------------------------------------ the band
/// who plays, and when: at the end of the great bridge, and on the quay beside the landing stage (gl_company.h says who is there)
inline bool at_bridge(const Play& p) { return p.plot.chapter() == "c7"; }
inline bool has_notes(const Play& p) { return at_bridge(p) || (p.plot.used("band_room") && !p.plot.telling("letter_l21")); }
/// the middle of the players, 1.3 m above the ground: from there one hears them
inline V3 middle(const Play& p, const V3& otherwise) { V3 o; int n = 0; for (const Player& q : players()) if (const Spot* s = p.v->places.find(std::string(q.who) + (at_bridge(p) ? "_bridge" : ""))) { o += s->at; ++n; } return n ? o / n + V3(0, 0, 1.3) : otherwise; }

struct Band {
    static constexpr std::uint64_t kKey = 64000; static constexpr double kFar = 900, kSmall = 90;           // from farther away than this nothing is drawn; sticks and notes end earlier
    struct Held { double up = 0, plays = 0, took = 0; bool any = false; };                 // up: 1 at the lips; plays: 1 while he takes part; took: how far the tuba has been taken up from the ground
    std::map<std::string, Held> by; bool on = false; double age = 0;

    /// on: the music goes on; seconds: how much of it is over
    void move(const Play& p, const Company& co, bool plays_, double seconds, double dt) {
        on = plays_; age = std::fmod(std::max(seconds, 0.), march::kLength);
        for (const Player& q : players()) {
            const Extra* e = nullptr; for (const Extra& x : co.people) if (x.who == q.who) e = &x; Held& h = by[q.who]; if (!e || !e->here || !e->job || !busy(*e)) { h = Held{}; continue; } const bool first = !h.any; h.any = true;
            const bool talks = hands::Holding::talks_with(co, q.who), stands_ = e->v < .15 && !e->sits, his = on && !talks && stands_ && (e->who != "ueli" || has_notes(p)); const bool up = his && (drum(q.part) || at_the_lips(q.part, age));
            h.plays = towards(h.plays, his ? 1 : 0, dt / .7); h.up = first ? (up ? 1 : 0) : towards(h.up, up ? 1 : 0, dt / (up ? 1.15 : 1.5)); const double t = has_notes(p) && (at_bridge(p) || village::rehearses(p)) && !hands::Holding::letter_for(co, q.who) ? 1 : 0; h.took = first ? t : towards(h.took, t, dt / 2.6);
        }
    }
    /// is he one of the band where he is now?
    static bool busy(const Extra& e) { const char* w = e.job->where; if (std::strncmp(w, "at ", 3) != 0 || e.s.ride >= 0 || part_of(e.who) < 0) return false; return true; }

    /// letter: his hands are busy with a letter. number: his place in the list of the company. The things come after him in o
    bool show(const Play& p, const Extra& e, std::uint64_t number, Drawn& d, bool letter, const Show& s, std::vector<Drawn>& o) const {
        const int part = part_of(e.who); if (part < 0 || !e.job || !busy(e)) return false; const auto i = by.find(e.who); if (i == by.end() || !i->second.any) return false; const double far = length(Company::feet_of(p, e) - s.view.at);
        dress(part, i->second, age, p.clock, static_cast<std::uint32_t>(number), d, letter, far, kKey + number * 8, o); return true;
    }

    /// the same for a person anywhere: everything that he holds at the second t of the piece
    static void dress(int part, const Held& h, double t, double clock, std::uint32_t seed, Drawn& d, bool letter, double far, std::uint64_t key, std::vector<Drawn>& o) {
        const Pose me = d.at; const Tool& T = tool(part); const std::size_t begin_ = o.size(); const auto put = [&](std::uint64_t n, const char* model, const Pose& at, const Follow& f, double most) { if (far > most) return; Drawn q; q.key = key + n; q.model = model; q.on = d.on; q.at = at; q.with = f; q.whose = f.bone ? d.key : 0; o.push_back(q); };
        const Around long_ = around(part, t); const double statue = part == march::Tuba && long_.to - long_.from > 8 ? soft(0, 1.2, t - long_.from) * (1 - soft(-1.0, 0, t - long_.to)) : 0, calm = 1 - statue; const bool tunnel = statue > 0;          // the long note of the tuba is the tunnel: he stands like a statue
        const auto follow = [&](int bone, const V3& from, double share) { Follow f; f.bone = share > 1e-4 ? bone : 0; f.from = from_ride(me, from); f.share = share; return f; }; const auto grip = [&](int side, const Pose& c, const Hand& g, const Follow& f) { if (letter) return; Grip q; q.on = true; q.at = from_ride(c, g.at); const V3 w = unit(g.along) * (2 + statue); q.along = c.left * -w.x + c.forward * w.y + c.up * w.z; q.tight = g.tight; q.with = f; d.life.hold[static_cast<std::size_t>(side)] = q; };
        const double u = soft(0, 1, h.up), own = square_random(seed, 77), sway = body::wander(seed, 5, clock * .16), nod = body::wander(seed, 6, clock * .21); if (!letter) d.life.doing = "stand_2"; if (h.up > .35) {                                                                 // eyes on the notes, sometimes on each other or on the train
            const double w = std::floor(clock / 6.5 + own); const double r = square_random(seed, static_cast<std::uint32_t>(static_cast<std::int64_t>(w)) + 9u); d.life.looks = true; const V3 at = tunnel || r < .62 ? V3(-.04 + .05 * own, 2.2, 1.30) : r < .82 ? V3(r < .72 ? -.75 : .75, 3.0, 1.45) : V3(.3, 9, 1.5); d.life.look = from_ride(me, at + V3(.10 * sway, 0, .06 * nod) * calm);
        }
        if (drum(part)) {
            const Follow f = follow(2, hands::chest_nominal(), 1); const Pose c = within(me, frame(drum_at(part), {0, 1, 0}, drum_up(part))); put(0, T.model, c, f, kFar); const double plays = soft(0, 1, h.plays);
            for (int side = 0; side < 2; ++side) {
                if (part == march::BassDrum && side == 0) { grip(0, c, T.hand[0], f); continue; } const bool snare = part == march::Snare; const double lift = lerp(snare ? .015 : .75, lifted(part, side, t, snare ? .42 + .08 * own : 1.0, snare ? .15 : .30), plays); const Pose q = stick(part, side, lift), w = within(c, q); put(1 + static_cast<std::uint64_t>(side), snare ? "story/band_stick" : "story/band_mallet", w, f, kSmall * 4);
                Hand g = T.hand[static_cast<std::size_t>(side)]; g.at = V3(); const V3 ahead = snare ? V3(0, .9, -.2) : V3(.25, .95, 0); V3 inward(side ? -1 : 1, 0, 0); inward = unit(inward - ahead * (dot(inward, ahead) / dot(ahead, ahead))); const V3 k = lerp(inward, q.forward, .38); const Pose z = within(c, frame(q.at, {0, 1, 0}, {0, 0, 1})); g.along = k; grip(side, z, g, f);
            }
            if (T.notes) put(4, "story/band_notes", within(c, frame(T.clip, {0, .80, -.10}, {0, .32, .95})), f, kSmall); return;
        }
        // blown: the instrument turns about the lips
        const Breath b = breath(part, t); const double rise = b.sounds ? std::min(b.age / .22, 1.) * (.45 + .55 * std::exp(-b.age / 1.3)) * soft(-.02, .7, b.left) - .35 * (1 - soft(0, .7, b.left)) : -.35 * (1 - soft(.34, .06, b.until)) , angle = ((.055 + .035 * own) * rise * (part == march::Tuba ? .35 : 1) + .022 * nod) * calm, yaw = T.aside + .035 * sway * calm;
        const double pitch = -T.down + angle; const V3 H0 = hands::head_nominal(0), mouth_ = H0 + lips() + V3(0, kLipsAhead, 0); const V3 ahead(std::sin(yaw) * std::cos(pitch), std::cos(yaw) * std::cos(pitch), std::sin(pitch)); const V3 lean(part == march::Tuba ? -.05 : part == march::Trombone ? -.06 : .02 * sway, -ahead.z * ahead.y, ahead.y * ahead.y + .02);
        const V3 rest = T.rest + V3(.012 * sway, 0, .010 * nod); const V3 way = lerp(T.rest_ahead, ahead, u), up = lerp(T.rest_up, lean, u); V3 at = lerp(rest, mouth_, u); at.y += (part < 2 ? .028 : .06) * std::sin(kPi * u); Pose c = within(me, frame(at, way, up)); Follow f = follow(3, H0 + lips(), soft(.45, 1, h.up)); bool hold = true;
        if (part == march::Tuba && h.took < 1) {                                          // it stands on its bell beside him, and he takes it up
            const double w = soft(0, 1, h.took), turn = kPi * (1 - soft(.15, .95, h.took)); const V3 g = hands::arc(V3(-.840, .020, .299), V3(-.45, .46, 1.00), rest, w); c = within(me, frame(g, {0, 1, 0}, {-std::sin(turn), 0, std::cos(turn)})); f = Follow(); hold = h.took > .30;
        }
        put(0, part == march::Trumpet2 ? "story/band_trumpet_2" : T.model, c, f, kFar); if (hold) grip(0, c, T.hand[0], f);
        if (part == march::Trombone) { const double out = slide(t) * soft(.2, 1, h.up) * soft(0, 1, h.plays); Pose q = c; q.at += c.forward * out; put(1, "story/band_trombone_slide", q, f, kFar); grip(1, q, T.hand[1], f); }
        else if (hold) { Hand g = T.hand[1]; if (part == march::Trumpet || part == march::Trumpet2 || part == march::Tuba || part == march::Clarinet) { const Around a = around(part, t); if (t < a.to && h.plays > .5) g.tight += .035 * (a.now.hand % 4); } grip(1, c, g, f); }
        if (T.notes) { const V3 clip = from_ride(c, T.clip), eye = from_ride(me, H0 + V3(0, .09, .05)); V3 to = clip + me.up * .09 - eye; to = unit(to); put(4, "story/band_notes", frame(clip, to, me.up - to * dot(me.up, to)), f, kSmall); }
        (void)begin_;
    }
};

}}  // namespace gl::band
