// What the place around the ear does with the sounds: how closed it is, how large, how hard its walls are, and which sounds come from behind a wall.
// Twice a second 24 rays go out from the eye into the solid world. Every computer does this for itself, nothing goes over the net.
// echoes() is the only place with the numbers of the reverberation: GlTheatre.cpp takes them as they are.
#pragma once
#include "gl_company.h"
#include "gl_play.h"
#include "gl_show.h"

namespace gl { namespace rooms {

/// the settings of the reverberation, in the order of Room::Kind; the names are those of UReverbEffect. decay: seconds until 60 dB less; decay_hf: the high tones against that; reflect: loudness and seconds of the first echoes; late: of the tail; hf: how much of the high tones it has; wet: how much of it is mixed in
struct Echo { const char* name; double wet, gain, hf, reflect, reflect_delay, late, late_delay, decay, decay_hf, density, diffusion; };
inline const std::array<Echo, 6>& echoes() {
    static const std::array<Echo, 6> e{{
        {"open", 0, .20, .60, .02, .020, .02, .030, .40, .60, .30, .50},             // nothing: only so that it can fade out
        {"coach", .22, .30, .45, .55, .004, .45, .008, .38, .45, 1, .90},            // seats and curtains swallow nearly everything
        {"room", .38, .32, .70, .45, .007, .80, .011, .60, .70, 1, 1},              // boards, a cupboard, a carpet
        {"church", .60, .32, .75, .12, .024, 1.26, .034, 3.10, .72, 1, 1},          // plastered walls and a high vault, no carpet
        {"tunnel", .66, .32, .55, .40, .012, 1.41, .020, 3.80, .42, 1, .72},        // a long tube of stone: hollow, the high tones die first
        {"gallery", .58, .32, .62, .80, .005, 1.20, .010, 1.70, .50, .85, .62}}};   // a narrow passage in the rock with water on the floor
    return e;
}

struct Rooms {
    Room now;                                                                                              // what Show gets
    double closed = 0, roof = 0, size = 40, hard = 0, goal = 0, roof_goal = 0, size_goal = 40, hard_goal = 0, again = 0, kind_for = 0; bool known = false; Room::Kind next = Room::Open;           // roof: how much of what is above is a roof on which rain drums

    /// 24 directions: a little below the horizon up to the zenith
    static V3 ray(int i) { const double z = -.12 + 1.12 * (i + .5) / 24, a = i * 2.399963, r = std::sqrt(std::max(0., 1 - z * z)); return {std::cos(a) * r, std::sin(a) * r, z}; }
    static double hardness(Ground g) { static const double h[] = {.9, .1, .4, .8, 1, .5, .9, .1, .15, .3}; return h[std::min<std::size_t>(static_cast<std::size_t>(g), 9)]; }
    struct Seen { double closed = 0, roof = 0, size = 40, hard = 0; };
    /// what is around this point. Doors of the story that are shut count as walls
    static Seen look(const Play& p, const V3& e) { Sum s; for (int i = 0; i < 24; ++i) s.add(p, e, i); return s.seen(); }
    struct Sum {
        int up = 0, n_up = 0, side = 0, n_side = 0, roofs = 0; double sum = 0, h = 0;
        void add(const Play& p, const V3& e, int i) {
            const V3 d = ray(i); const Touch t = p.v->world.ray(e, d, 40); const bool door = !t.ok && Company::behind(p, e, e + d * 25), hit = t.ok || door; if (d.z > .5) { ++n_up; up += hit; roofs += hit && t.kind != Ground::Rock && t.kind != Ground::Grass; } else { ++n_side; side += hit; } sum += t.ok ? t.t : door ? 6 : 40; h += t.ok ? hardness(t.kind) : door ? .8 : 0;
        }
        Seen seen() const { Seen o; o.closed = soft(.55, .90, static_cast<double>(up) / n_up) * soft(.55, .85, static_cast<double>(side) / n_side); o.roof = static_cast<double>(roofs) / n_up; o.size = sum / 24; o.hard = up + side ? h / (up + side) : 0; return o; }
    };
    Sum count; int turn = 0;                                                               // the look around in progress: four rays for every picture, so that nobody feels it
    static bool tube(const Play& p, const V3& e) { for (const Line* const l : {&p.v->rail, &p.v->side}) { if (l->p.empty()) continue; const double m = l->nearest(e); if (l->is(m, Line::Tunnel) && length(l->at(m) + V3(0, 0, 2) - e) < 7) return true; } return false; }

    /// inside: 1 in a closed vehicle; coach: it is a carriage or the engine; at_once: the picture is black or has jumped
    void move(const Play& p, const V3& e, bool inside, bool coach, bool at_once, double dt) {
        const auto take = [&](const Seen& s) { goal = s.closed; roof_goal = s.roof; size_goal = s.size; hard_goal = s.hard; }; again -= dt;
        if (at_once || !known) { again = .4; turn = 0; count = Sum(); take(look(p, e)); } else if (turn > 0 || again < 0) { for (int i = 0; i < 4 && turn < 24; ++i) count.add(p, e, turn++); if (turn >= 24) { take(count.seen()); count = Sum(); turn = 0; again = .4; } }
        const bool jump = at_once || !known; known = true; closed = jump ? goal : towards(closed, goal, dt / .5); const double k = jump ? 1 : 1 - std::exp(-dt / .35); roof += (roof_goal - roof) * k; size += (size_goal - size) * k; hard += (hard_goal - hard) * k;
        const bool mountain = p.deep > .5 || (closed > .4 && tube(p, e)); Room::Kind w = Room::Open; if (inside) w = Room::Coach; else if (mountain) w = tube(p, e) ? Room::Tunnel : Room::Gallery; else if (closed > (now.kind == Room::Open ? .5 : .35)) w = size > (now.kind == Room::Church ? 4.9 : 5.5) ? Room::Church : Room::Chamber;
        if (w != next) { next = w; kind_for = 0; } else kind_for += dt; if (jump || kind_for > .35) now.kind = w;
        now.closed = closed; now.size = size; now.hard = hard; const double full = now.kind == Room::Open ? 0 : now.kind == Room::Coach ? (coach ? 1 : .6) : now.kind == Room::Tunnel || now.kind == Room::Gallery ? std::max(closed, p.deep) : closed * lerp(.55, 1, hard); now.wet = echoes()[static_cast<std::size_t>(now.kind)].wet * full;
    }
    /// how much of the rain is heard on the roof above instead of on the ground
    double rain_above(const Play& p) const { return p.deep > .5 ? 0 : closed * soft(.4, .8, roof); }
};

/// which sounds come from behind a wall or a hill: a few rays for every picture, so that nobody has to pay for all of them at once
struct Walls {
    struct One { double now = 0, goal = 0, at = -1, seen = -1; }; static constexpr int kMost = 12, kTurns = 6;                    // the twelve loudest, each once in six pictures
    std::map<std::uint64_t, One> all; double clock = -1; int turn = 0; std::vector<std::pair<double, std::size_t>> order;

    static bool counts(const Heard& h, const V3& e) { return !h.head && h.far < 1000 && length(h.at - e) > 1.5 && length(h.at - e) < h.far; }
    /// free sight to the sound itself or to a point above it: enough for the ear
    static bool hidden(const Play& p, const V3& e, const V3& at) {
        for (const double up : {.15, 1.3}) { const V3 to = at + V3(0, 0, up), d = to - e; const double n = length(d); if (n < .7 || (p.v->world.free(e, e + d * ((n - .4) / n)) && !Company::behind(p, e, e + d * ((n - .25) / n)))) return false; } return true;
    }
    void fill(const Play& p, const V3& e, bool shut, std::vector<Heard>& s) {
        const double dt = clock < 0 ? 0 : clamp(p.clock - clock, 0, .5); const bool step = std::abs(p.clock - clock) > 1e-9; clock = p.clock; if (step) turn = (turn + 1) % kTurns; if (shut) return;                        // in a closed vehicle its walls count, not those outside
        order.clear(); for (std::size_t i = 0; i < s.size(); ++i) if (counts(s[i], e)) { const double d = length(s[i].at - e), t = clamp((d - s[i].near) / std::max(s[i].far - s[i].near, 1e-3), 0, 1); order.emplace_back(-s[i].volume * std::pow(std::min(1., s[i].near / std::max(d, .01)), .8) * (1 - t * t * t * t), i); }
        const std::size_t n = std::min<std::size_t>(kMost, order.size()); std::partial_sort(order.begin(), order.begin() + static_cast<std::ptrdiff_t>(n), order.end());
        for (std::size_t k = 0; k < n; ++k) { Heard& h = s[order[k].second]; One& o = all[h.key]; const bool fresh = o.at < 0; if (fresh || (step && static_cast<int>(k % kTurns) == turn)) { o.goal = hidden(p, e, h.at) ? 1 : 0; o.at = clock; if (fresh) o.now = o.goal; } }
        for (Heard& h : s) { const auto i = all.find(h.key); if (i == all.end() || h.head) continue; One& o = i->second; if (step) o.now = towards(o.now, o.goal, dt / .3); o.seen = clock; h.behind = o.now * (h.stops ? .45 : 1); h.volume *= 1 - .55 * h.behind; }          // of a voice every word has to stay clear
        for (auto i = all.begin(); i != all.end();) if (i->second.seen < clock - 2 || i->second.seen > clock + 1) i = all.erase(i); else ++i;
    }
};

}}  // namespace gl::rooms
