// The whole game as one class for the engine around it: gl::Session. Give it the hands of the player and the time, take a list of what is to be seen and heard (gl_show.h).
//
//   one player   Session s(valley, {"Jonas", true, "c1"});  every picture: s.hands(h); s.step(seconds); s.show(show);
//   host         the same, and: s.came(n) / s.gone(n) when guest n (1 to 7) is connected or has left, s.receive(n, bytes) for what comes from him, for (auto& p : s.take()) send p.bytes to p.to
//   guest        Settings::host = false; s.receive(0, bytes), and s.take() sends everything to number 0
//   parcels      safe: must arrive, in the order they were sent; otherwise: may be lost or overtake each other, never longer than 900 bytes. Safe ones can be longer: the engine cuts them into pieces
//   saving       when Show::saves has grown: write s.save() to the disk; Settings::saved brings it back
#pragma once
#include "gl_away.h"
#include "gl_saved.h"
#include "gl_stage.h"

namespace gl {

class Session {
public:
    struct Parcel { int to = 0; bool safe = false; std::vector<std::uint8_t> bytes; };
    static constexpr std::uint32_t kVersion = 4;                                         // players can only meet with the same number

    Session(std::shared_ptr<const Valley> v, const Settings& s) : play(std::move(v), s.host), name(tidy_name(s.name)) {
        play.own().name = name; play.friends = s.friends || !s.host; if (s.host) { play.move = [this](int i, const Stand& t) { Pack p = head(Kind::Go); write(p, t); post(i, true, p); }; play.shout = [this](const Bang& b) { Pack p = head(Kind::Sound); p.text(b.sound); p.place(b.at); p.share(b.loud); p.f32(b.pitch); p.f32(b.near); p.f32(b.far); for (int i = 1; i < kPlayers; ++i) if (guest[index(i)].in) post(i, true, p); };
            play.push_on = [this](int i, int r, const V3& at, const V3& q) { Pack p = head(Kind::Push); p.u8(static_cast<std::uint32_t>(r)); p.place(at); p.vector(q / 1000, 60); post(i, true, p); }; in = true; if (!s.saved.empty()) loaded = load(s.saved); if (!loaded) { play.begin(s.chapter); if (s.friends && !s.chapter.empty()) play.plot.meeting = true; } else if (!s.friends) play.plot.meeting = false; if (s.friends) { const bool old = std::any_of(play.names.begin(), play.names.end(), [&](const auto& n) { return n.second == name; }); if (old) cast::arrive(play, 0); else if (!play.plot.meeting) cast::claim(play, 0, 0); } }
        else { play.send = [this](const Ask& a) { ask(a); }; play.black = 1; hello(); }
        stage.move(play, 0);
    }

    void hands(const Hands& h) { play.now = h; if (gone_) away::stop(play, play.now); }
    /// the player is not at the keys now (gl::Away): what he drives comes softly to a stop, and the others read it behind his name
    void away(bool on) { gone_ = on; }
    /// host: every friend gets a copy of the game as it is now. It happens by itself whenever Show::saves grows
    void share() { for (Extra& e : extra) e.keep = .2; }
    /// what the player has chosen, and which keys he knows already (Teach::text). stage.teach.news grows when there is something new to keep
    void likes(const Likes& l) { play.likes = l; }
    void learned(const std::string& t) { stage.teach.read(t); }
    std::string learned() const { return stage.teach.text(); }
    /// a long picture is cut into parts. The rules take keys out of the hands (gl_cast.h, gl_sign.h), so every part gets the same hands again: otherwise a key that is held counts as let go as soon as a picture takes longer than .05 s
    void step(double seconds) {
        const double all = clamp(seconds, 0, .5); const int n = std::max(1, static_cast<int>(std::ceil(all / .05 - 1e-9))); const Hands held = play.now; for (int i = 0; i < n; ++i) { const double dt = all / n; here += dt; play.now = held; if (!in) { play.black = 1; if ((again -= dt) < 0) hello(); continue; } if (!play.host) keep_time(dt); play.step(dt); }
        stage.move(play, all); if (!in) return; if ((next -= all) <= 0) { next = std::max(next + .05, -.05); if (play.host) for (int i = 1; i < kPlayers; ++i) { if (guest[index(i)].in) state(i); } else mine(); ++sent; } if (play.host) news(all); extras(all);
    }
    void show(Show& s) const { stage.fill(play, s); if (!in) { s.words = Words(); s.words.black = 1; s.words.title = refused.empty() ? "Connecting" : refused; s.words.title_left = 1; } else if (note_left > 0) s.words.news.push_back(note); }
    /// what has to be sent now
    std::vector<Parcel> take() { std::vector<Parcel> o; o.swap(out); return o; }
    void came(int i) { if (play.host && i > 0 && i < kPlayers) { guest[index(i)] = Guest(); guest[index(i)].there = true; } }
    void gone(int i) { if (!play.host || i <= 0 || i >= kPlayers) return; guest[index(i)] = Guest(); Person& p = play.people[index(i)]; if (p.here) { play.free_seat(i); const std::string role = p.role; p = Person(); p.role = role; ++play.news; } }
    bool ready() const { return in; }                                                       // guests: the host has let us in

    /// the game as text. A guest gives back the copy that the host has sent him last, with the line "with Jonas" in it: whoever loads it goes on as the host. Nothing: there is none yet
    std::string save() const {
        if (!play.host) return kept; std::ostringstream o; char b[200]; std::snprintf(b, sizeof b, "glacier 1\nhour %.4f %d\nmood %s\n", play.weather.hour, play.weather.day, play.weather.now.c_str()); o << b; o << "game " << game << "\nmade " << play.v->edition.sign() << ' ' << (play.v->edition.date.empty() ? "-" : play.v->edition.date) << "\n"; const Stand& s = play.safe; std::snprintf(b, sizeof b, "stand %.3f %.3f %.3f %.3f\n", s.at.x, s.at.y, s.at.z, s.yaw); if (s.ride < 0) o << b;
        for (const auto& n : play.names) o << "cast " << n.first << ' ' << n.second << "\n";
        const Stand& h = play.people[0].s; if (h.ride >= 0 && h.seat >= 0) o << "sits " << Play::sheet(h.ride).name << ' ' << h.seat << "\n";
        for (int r = 0; r < static_cast<int>(Play::rides()); ++r) if (play.mach(r).there) { Pose p; play.pose(r, p); std::snprintf(b, sizeof b, "ride %s %.3f %.3f %.3f %.4f\n", Play::sheet(r).name.c_str(), p.at.x, p.at.y, p.at.z, Play::heading(p)); o << b; if (mates::tied_up(play, r)) o << "tied " << Play::sheet(r).name << "\n"; }
        std::snprintf(b, sizeof b, "train %d %.3f", (play.rail.uphill ? 1 : 0) + (play.rail.side ? 2 : 0), play.rail.t.x); o << b; for (std::size_t i = 0; i < play.rail.ride.size(); ++i) o << ' ' << Play::sheet(play.rail.ride[i]).name << (play.rail.back[i] ? ":back" : ""); o << "\nplot\n" << play.plot.text(); return o.str();
    }

    bool loaded = false;                                                                   // Settings::saved could be read. Otherwise the chapter has begun instead
    Play play; Stage stage;                                                                // open for tests

private:
    enum class Kind : std::uint8_t { Hello = 1, Welcome, Refused, State, Mine, Ask_, Answer, News, Go, Push, Sound };
    struct Guest { bool there = false, in = false; std::uint32_t stamp = 0; double stamp_at = 0, heard = -1; std::uint32_t mine = 0, moor = 0; unsigned news = ~0u, plot = ~0u; bool sky = false, comes = false; };
    std::array<Guest, kPlayers> guest; std::vector<Parcel> out; std::string name, refused; double here = 0, next = 0, again = 0, news_wait = 0; bool in = false; std::uint32_t sent = 0, serial = 0;
    struct Beat { double at, off; }; std::deque<Beat> beats; double trip = .08, trip_at = -1e9, last_state = -1e9; bool first = true, known = false;                                                   // guests: clock of the host minus the clock here

    static std::size_t index(int i) { return static_cast<std::size_t>(i); }
    static Pack head(Kind k) { Pack p; p.u8(static_cast<std::uint32_t>(k)); return p; }
    void post(int to, bool safe, Pack& p) { Parcel q; q.to = to; q.safe = safe; q.bytes = p.b; out.push_back(std::move(q)); }

    // ------------------------------------------------------------------ guests
    void hello() { again = 3; if (!refused.empty()) return; Pack p = head(Kind::Hello); p.u16(kVersion); p.text(name); p.text(play.v->edition.sign()); p.text(play.v->edition.date); post(0, true, p); }
    void ask(const Ask& a) { Pack p = head(Kind::Ask_); p.u16(++serial); p.u8(static_cast<std::uint32_t>(a.what)); p.u8(static_cast<std::uint32_t>(a.ride + 1)); p.u8(static_cast<std::uint32_t>(a.seat + 1)); p.u8(static_cast<std::uint32_t>(clamp(a.number, 0, 255))); p.text(a.place); p.place(a.at); p.vector(a.impulse / 1000, 60); write(p, a.b, true); post(0, true, p); }
    void keep_time(double dt) {
        if (beats.empty()) return; double best = -1e18; for (const Beat& b : beats) best = std::max(best, b.off); const double want = here + best + trip / 2, away = want - (play.clock + dt); if (std::abs(away) > .5) { play.clock = want - dt; for (Person& p : play.people) p.trail.clear(); for (Machine& m : play.machine) m.trail.clear(); } else play.clock += clamp(away * dt * 2, -.06 * dt, .06 * dt);
    }
    void mine() {
        Pack p = head(Kind::Mine); p.u16(sent); p.u32(static_cast<std::uint32_t>(std::llround(here * 1000))); p.f64(play.clock); const Person& q = play.own(); write(p, q.s); const int r = q.s.ride; const bool drives = q.s.act == Act::Drive && r >= 0;
        if (drives && r == 0) { p.u8(2); const TrainHands& t = q.train; p.part(t.lever, 1); p.share(t.air); p.u8(t.emergency | (t.sand << 1) | (q.horn << 2)); p.part(t.reverser, 1); } else if (drives && play.mach(r).there && play.mach(r).driver == play.me) { p.u8(1); p.u8(static_cast<std::uint32_t>(r)); machine(p, r); } else if (r >= 0 && q.mate.bits()) { p.u8(3); p.u8(static_cast<std::uint32_t>(r)); p.u8(q.mate.bits()); } else p.u8(0); post(0, false, p);
    }

    // ------------------------------------------------------------------ one car or boat as bytes: what it does, who drives it, where it is
    void machine(Pack& p, int r) const {
        const Machine& m = play.mach(r); const bool moves = m.there && !m.moored && (m.driver >= 0 || !m.d.asleep); p.u8(m.there | (m.moored << 1) | (m.lamps << 2) | (m.horn << 3) | (m.dead << 4) | (moves << 5)); p.u8(static_cast<std::uint32_t>(m.driver + 1)); if (!m.there) return;
        if (m.moored) { p.place(m.berth); p.angle(m.yaw); return; } write(p, m.b, moves); if (moves) { p.part(m.gas, 1.5); p.part(m.steer, 1.5); p.f32(m.rpm); p.u8(static_cast<std::uint32_t>(std::lround(clamp(m.water, 0, 1) * 255))); }
    }
    struct Word { bool there = false, moored = false, lamps = false, horn = false, dead = false, moves = false; int driver = -1; V3 berth; double yaw = 0, gas = 0, steer = 0, rpm = 0, water = 0; Body b; };
    static Word machine(Unpack& u) {
        Word w; const std::uint32_t f = u.u8(); w.there = f & 1; w.moored = f & 2; w.lamps = f & 4; w.horn = f & 8; w.dead = f & 16; w.moves = f & 32; w.driver = static_cast<int>(u.u8()) - 1; if (w.driver >= kPlayers) u.ok = false; if (!w.there) return w;
        if (w.moored) { w.berth = u.place(); w.yaw = u.angle(); return w; } w.b = read_body(u, w.moves); if (w.moves) { w.gas = u.part(1.5); w.steer = u.part(1.5); w.rpm = clamp(u.f32(), -1e5, 1e5); w.water = u.u8() / 255.; } return w;
    }
    void take_over(Machine& m, const Word& w, double when) {
        if (w.moored) { if (!m.moored) { m.from = m.b; m.ease = 0; m.moored = true; } m.berth = w.berth; m.yaw = w.yaw; m.trail.clear(); return; } m.moored = false; m.gas = w.gas; m.steer = w.steer; m.rpm = w.rpm; if (w.moves) { m.water = w.water; if (m.d.boat) { const BoatSetup& c = m.d.boat->c; m.d.boat->water = w.water * c.length * c.beam * c.side * 420; } } m.trail.add(when, w.b, play.clock); if (!w.moves) m.b.speed = m.b.spin = V3();
    }

    // ------------------------------------------------------------------ host
    void state(int i) {
        Guest& g = guest[index(i)]; Pack p = head(Kind::State); p.f64(play.clock); p.u32(g.stamp); p.u16(static_cast<std::uint32_t>(clamp((here - g.stamp_at) * 1000, 0, 65535))); const bool sky = !g.sky || sent % 10 == 0; p.u8(sky); play.rail.write(p); play.traffic.write(p); if (sky) { play.weather.write(p); g.sky = true; }
        std::uint32_t n = 0; for (int k = 0; k < kPlayers; ++k) n += k != i && play.people[index(k)].here; p.u8(n); for (int k = 0; k < kPlayers; ++k) if (k != i && play.people[index(k)].here) { p.u8(static_cast<std::uint32_t>(k)); write(p, play.people[index(k)].s); p.u8(play.people[index(k)].mate.bits()); }
        // first everything that moves, then two of those that stand still, one after the other
        const auto all = static_cast<std::uint32_t>(Play::rides()); std::vector<int> list; for (std::uint32_t k = 0; k < all; ++k) { const int r = static_cast<int>(k); const Machine& m = play.mach(r); if (m.there && !m.moored && (m.driver >= 0 || !m.d.asleep) && m.driver != i) list.push_back(r); } for (int k = 0; k < 2; ++k) { g.moor = (g.moor + 1) % all; if (std::find(list.begin(), list.end(), static_cast<int>(g.moor)) == list.end()) list.push_back(static_cast<int>(g.moor)); }
        for (const int r : list) { if (p.b.size() > 830) break; p.u8(static_cast<std::uint32_t>(r)); machine(p, r); } p.u8(255); post(i, false, p);
    }
    /// everything that changes seldom: who is here, what the story says, what is open
    void news(double dt) {
        if ((news_wait -= dt) > 0) return; news_wait = .1; const unsigned a = play.news, b = play.plot.version(); Pack p; for (int i = 1; i < kPlayers; ++i) {
            Guest& g = guest[index(i)]; if (!g.in || (g.news == a && g.plot == b)) continue; g.news = a; g.plot = b; if (p.b.empty()) {
                p = head(Kind::News); for (const Person& q : play.people) { p.u8(q.here); if (q.here) { p.text(q.name); p.text(q.role); p.u8(static_cast<std::uint32_t>(q.part + 1) | (q.sure ? 16u : 0u)); } } p.u8(static_cast<std::uint32_t>(std::min<std::size_t>(play.on.size(), 255))); std::size_t k = 0; for (const std::string& s : play.on) if (k++ < 255) p.text(s);
                p.u8(static_cast<std::uint32_t>(play.fixed.size())); for (const auto& f : play.fixed) { p.u8(static_cast<std::uint32_t>(f.first)); p.place(f.second.at); p.turn(Quat::axes(f.second.forward, f.second.left, f.second.up)); } p.text(play.plot.text()); } post(i, true, p); if (g.comes) { g.comes = false; beside_host(i); } }
    }
    /// whoever comes while the host rides sits down with him, or stands beside him in the carriage: otherwise he would be alone in the village, kilometres away. Not before the first news: until then the guest does not know where the carriage is
    void beside_host(int i) {
        Person& p = play.people[index(i)]; const Stand h = play.people[0].s; if (h.ride >= 0 && p.s.ride < 0 && p.ride < 0) { Stand t = h; t.act = Act::Stand; t.speed = 0; t.seat = -1; const auto& all = Play::sheet(h.ride).seats; double best = 1e9; for (std::size_t q = 0; q < all.size(); ++q) { const double d = length(all[q].at - h.at); if (!all[q].drives && !play.taken(h.ride, static_cast<int>(q)) && d < best) { best = d; t.seat = static_cast<int>(q); } } if (t.seat >= 0) { t.at = all[index(t.seat)].at; t.yaw = all[index(t.seat)].yaw; p.ride = t.ride; p.seat = t.seat; } if (t.seat >= 0 || (h.seat < 0 && all.empty())) play.move(i, t); }
    }
    void welcome(int i) { Pack p = head(Kind::Welcome); p.u8(static_cast<std::uint32_t>(i)); p.f64(play.clock); write(p, play.people[index(i)].s); post(i, true, p); }

public:
    /// bytes from another computer. They were written by somebody else: everything is checked, and what makes no sense is thrown away
    void receive(int from, const std::uint8_t* d, std::size_t n) {
        Unpack u(d, n); if (n < 1) return; const std::uint32_t k = u.u8(); if (play.host) { if (from <= 0 || from >= kPlayers || !guest[index(from)].there) return; at_host(from, static_cast<Kind>(k), u); } else at_guest(static_cast<Kind>(k), u);
    }

private:
    static bool sane(const Stand& s) {
        if (s.ride >= static_cast<int>(Play::rides()) || (s.ride < 0 && s.seat >= 0)) return false; if (s.ride >= 0) { const RideSheet& c = Play::sheet(s.ride); if (s.seat >= static_cast<int>(c.seats.size())) return false; if (std::abs(s.at.x) > c.half.x + 3 || std::abs(s.at.y) > c.half.y + 3 || std::abs(s.at.z) > 8) return false; } return std::abs(s.at.x) < 2e4 && std::abs(s.at.y) < 2e4 && std::abs(s.at.z) < 6e3;
    }
    void at_host(int i, Kind k, Unpack& u) {
        Guest& g = guest[index(i)]; Person& p = play.people[index(i)];
        if (k == Kind::Hello) {
            const std::uint32_t v = u.u16(); const std::string s = u.text(200); if (!u.ok) return; if (v != kVersion) { Pack q = head(Kind::Refused); q.text("This game has another version than the one of the host."); post(i, true, q); return; }
            if (!same_game(i, tidy_name(s), u)) return;
            if (!g.in) { g.in = g.comes = true; const std::string role = p.role; p = Person(); p.role = role; p.here = true; p.name = tidy_name(s); cast::arrive(play, i); p.s = play.spawn_near(i); ++play.news; } welcome(i); return;
        }
        if (!g.in) return;
        if (at_both(i, k, u)) return;
        if (k == Kind::Mine) {
            const std::uint32_t number = u.u16(), stamp = u.u32(); const double when = u.f64(); Stand s = read_stand(u); const std::uint32_t what = u.u8(); if (!u.ok || !sane(s) || (g.heard >= 0 && static_cast<std::int16_t>(static_cast<std::uint16_t>(number - g.mine)) <= 0)) return; g.mine = number; g.heard = here; g.stamp = stamp; g.stamp_at = here;
            if (s.seat >= 0 && (p.ride != s.ride || p.seat != s.seat)) return; const double t = clamp(when, play.clock - 1.5, play.clock + .3); p.trail.add(t, s, play.clock); p.horn = false; p.mate = MateHands();
            if (what == 2) { TrainHands h; h.lever = u.part(1); h.air = u.share(); const std::uint32_t f = u.u8(); h.reverser = u.part(1) < 0 ? -1 : 1; if (!u.ok) return; h.emergency = f & 1; h.sand = f & 2; p.train = h; p.horn = f & 4; }
            else if (what == 1) { const int r = static_cast<int>(u.u8()); if (!u.ok || r >= static_cast<int>(Play::rides())) return; const Word w = machine(u); if (!u.ok || !w.there) return; Machine& m = play.mach(r); if (m.driver != i || !m.there) return; m.lamps = w.lamps; m.horn = w.horn; if (w.moored) return; Word q = w; q.moves = true; take_over(m, q, t); } else if (what == 3) { const int r = static_cast<int>(u.u8()); const MateHands h = MateHands::of(u.u8()); if (u.ok && r == s.ride && s.seat >= 0 && r == p.ride && s.seat == p.seat) p.mate = mates::may(Play::sheet(r), p.seat, h); } return;
        }
        if (k != Kind::Ask_) return; Ask a; const std::uint32_t number = u.u16(), what = u.u8(); a.ride = static_cast<int>(u.u8()) - 1; a.seat = static_cast<int>(u.u8()) - 1; a.number = static_cast<int>(u.u8()); a.place = u.text(200); a.at = u.place(); a.impulse = u.vector(60) * 1000; a.b = read_body(u, true); if (!u.ok || what > static_cast<std::uint32_t>(Wish::Fetch) || a.ride >= static_cast<int>(Play::rides())) return; a.what = static_cast<Wish>(what);
        switch (a.what) {
            case Wish::Sit: { const bool ok = play.grant(i, a.ride, a.seat); if (ok) ++play.news; Pack q = head(Kind::Answer); q.u16(number); q.u8(ok); q.u8(static_cast<std::uint32_t>(a.ride + 1)); q.u8(static_cast<std::uint32_t>(a.seat + 1)); const bool has = ok && a.ride >= 0 && play.mach(a.ride).there; q.u8(has); if (has) machine(q, a.ride); post(i, true, q); break; }
            case Wish::Rise: if (p.ride == a.ride && p.seat == a.seat && a.ride >= 0) { Machine& m = play.mach(a.ride); if (m.there && m.driver == i && length(a.b.at - m.b.at) < 80) { m.b = a.b; m.trail.clear(); } play.free_seat(i); ++play.news; } break;
            case Wish::Use: play.plot.use(i, a.place); break;
            case Wish::Next: play.plot.next(i); break;
            case Wish::Answer: play.plot.answer(i, a.number); break;
            case Wish::Push: if (length(a.impulse) < 60000 && a.ride >= 0 && play.mach(a.ride).there && length(a.at - play.mach(a.ride).b.at) < 12) play.shove(a.ride, a.at, a.impulse); break;
            case Wish::Role: cast::claim(play, i, a.number); break;
            case Wish::Fetch: cast::fetch(play, i); break;
            case Wish::Halt: { const int c = play.traffic.index(a.ride); if (c >= 0 && p.s.ride == a.ride) play.traffic.car[index(c)].halt = 1; break; }
        }
    }
    void at_guest(Kind k, Unpack& u) {
        if (k == Kind::Refused) { refused = u.text(300); return; }
        if (k == Kind::Welcome) { const int i = static_cast<int>(u.u8()); const double c = u.f64(); const Stand s = read_stand(u); if (!u.ok || in || i < 1 || i >= kPlayers || !sane(s)) return; for (Person& p : play.people) { p.here = false; p.part = -1; } play.table = {}; play.me = i; play.own().here = true; play.own().name = name; play.clock = c; play.place_me(s); play.black = 1; in = true; first = true; known = false; beats.clear(); return; }
        if (!in) return;
        if (at_both(0, k, u)) return;
        if (k == Kind::State) {
            const double when = u.f64(); const std::uint32_t echo = u.u32(); const double age = u.u16() / 1000.; const bool sky = u.u8() != 0; if (!u.ok || std::abs(when) > 1e9) return; beats.push_back({here, when - here}); while (beats.size() > 60) beats.pop_front(); if (echo) { const double t = here - echo / 1000. - age; if (t >= 0 && t < 3 && (t < trip || here - trip_at > 10)) { trip = t; trip_at = here; } }
            if (first) { play.clock = when + trip / 2; } if (!first && when < last_state) return; last_state = when; play.rail.read(u, when, play.clock); play.traffic.read(u, when, play.clock, play.routes); if (sky) play.weather.read(u, first); if (sky) first = false; const std::uint32_t n = u.u8();
            for (std::uint32_t j = 0; j < n && u.ok; ++j) { const std::uint32_t i = u.u8(); const Stand s = read_stand(u); const MateHands h = MateHands::of(u.u8()); if (!u.ok || i >= kPlayers || !sane(s)) return; if (static_cast<int>(i) != play.me) play.people[i].mate = h; if (static_cast<int>(i) != play.me) play.people[i].trail.add(when, s, play.clock); }
            while (u.ok) { const std::uint32_t r = u.u8(); if (!u.ok || r == 255 || r >= Play::rides()) return; const Word w = machine(u); if (!u.ok) return; Machine& m = play.mach(static_cast<int>(r)); if (m.driver == play.me && play.own().s.ride == static_cast<int>(r) && play.own().s.seat == 0) { m.dead = w.dead; continue; } m.there = w.there; m.driver = w.driver; m.lamps = w.lamps; m.horn = w.horn; m.dead = w.dead; if (m.there) { if (!m.d.s) m.d.make(Play::sheet(static_cast<int>(r))); take_over(m, w, when); } } return;
        }
        if (k == Kind::Answer) {
            u.u16(); const bool ok = u.u8() != 0; const int r = static_cast<int>(u.u8()) - 1, seat = static_cast<int>(u.u8()) - 1; const bool has = u.u8() != 0; Word w; if (has) w = machine(u); if (!u.ok) return; play.waits = false; if (!ok || r < 0 || r >= static_cast<int>(Play::rides()) || seat < 0 || seat >= static_cast<int>(Play::sheet(r).seats.size())) return;
            if (has && Play::sheet(r).seats[index(seat)].drives) { Machine& m = play.mach(r); m.there = true; if (!m.d.s) m.d.make(Play::sheet(r)); if (w.moored) take_over(m, w, play.clock); else { m.moored = false; m.b = w.b; } } play.sit(r, seat); return;
        }
        if (k == Kind::News) {
            std::array<Person, kPlayers> q; for (Person& p : q) { p.here = u.u8() != 0; if (p.here) { p.name = tidy_name(u.text(200)); p.role = u.text(40); const std::uint32_t c = u.u8(); p.part = std::min(static_cast<int>(c & 15u), kPlayers) - 1; p.sure = (c & 16u) != 0; } } const std::uint32_t n = u.u8(); std::set<std::string> on; for (std::uint32_t i = 0; i < n && u.ok; ++i) on.insert(u.text(100)); const std::uint32_t m = u.u8(); std::map<int, Pose> fixed;
            for (std::uint32_t i = 0; i < m && u.ok; ++i) { const int r = static_cast<int>(u.u8()); Body b; b.at = u.place(); b.turn = u.turn(); if (r >= static_cast<int>(Play::rides())) return; Pose p; p.at = b.at; p.forward = b.turn.turn({1, 0, 0}); p.left = b.turn.turn({0, 1, 0}); p.up = b.turn.turn({0, 0, 1}); fixed[r] = p; } const std::string text = u.text(65535); if (!u.ok) return;
            for (int i = 0; i < kPlayers; ++i) { Person& p = play.people[index(i)]; const Person& w = q[index(i)]; p.part = w.part; p.sure = w.sure; if (i == play.me) { p.role = w.role; continue; } if (p.here != w.here) p.trail.clear(); p.here = w.here; p.name = w.name; p.role = w.role; } play.on = on; play.fixed = fixed; play.plot.from(text); if (!known) { known = true; play.moved.clear(); } return;      // who joins finds the gates as they are
        }
        if (k == Kind::Go) { const Stand s = read_stand(u); if (u.ok && sane(s)) play.go(s); return; }
        if (k == Kind::Push) { const int r = static_cast<int>(u.u8()); const V3 at = u.place(), q = u.vector(60) * 1000; if (u.ok && r < static_cast<int>(Play::rides()) && play.mach(r).there && play.mine(r)) play.shove(r, at, q); return; }
        if (k == Kind::Sound) { Bang b; b.sound = u.text(60); b.at = u.place(); b.loud = u.share(); b.pitch = clamp(u.f32(), .1, 4); b.near = clamp(u.f32(), .1, 1e4); b.far = clamp(u.f32(), 1, 1e4); if (u.ok) play.bang(b.sound, b.at, b.loud, b.pitch, b.near, b.far); return; }
    }

    // ------------------------------------------------------------------ a saved game
    bool load(const std::string& t) {
        const std::size_t e = t.find("\nplot\n"); if (t.compare(0, 9, "glacier 1") != 0 || e == std::string::npos) return false; std::istringstream f(t.substr(0, e)); std::string l; double hour = -1; int day = 0; std::string mood_; Stand s; bool stands = false; struct At { int r; V3 at; double yaw; }; std::vector<At> rides; int sits = -1, seat = -1; std::set<int> tied; bool train = false, up = false, aside = false; double x = 0; std::vector<int> cars; std::vector<char> back;
        while (std::getline(f, l)) { std::istringstream w(l); std::string k; w >> k; if (k == "hour") w >> hour >> day; else if (k == "mood") w >> mood_; else if (k == "stand") { w >> s.at.x >> s.at.y >> s.at.z >> s.yaw; stands = !w.fail(); } else if (k == "sits") { std::string n; w >> n >> seat; sits = w.fail() ? -1 : ride_number(n); } else if (k == "tied") { std::string n; w >> n; tied.insert(ride_number(n)); } else if (k == "ride") { std::string n; At a; w >> n >> a.at.x >> a.at.y >> a.at.z >> a.yaw; a.r = ride_number(n); if (!w.fail() && a.r >= 0) rides.push_back(a); }
            else if (k == "cast") { int q = -1; std::string n; w >> q; std::getline(w, n); n = tidy_name(trim(n)); if (!w.fail() && q >= 0 && q < cast::kParts) play.names[q] = n; }
            else if (k == "train") { int d = 0; w >> d >> x; if (w.fail()) continue; up = (d & 1) != 0; aside = (d & 2) != 0; std::string n; train = true; while (w >> n) { const std::size_t q = n.find(":back"); const int r = ride_number(n.substr(0, q)); if (r < 0 || (Play::sheet(r).kind != RideKind::Coach && Play::sheet(r).kind != RideKind::Engine)) { train = false; break; } cars.push_back(r); back.push_back(q != std::string::npos); } if (cars.empty() || cars[0] != 0) train = false; } }
        if (t.find("\nover 1\n", e) != std::string::npos) { hour = 8.6; ++day; mood_ = "fair"; train = false; }                                 // saved while the last words were on the screen: the next morning
        if (!std::isfinite(hour + x + s.at.x + s.at.y + s.at.z + s.yaw)) return false; if (!play.start_from(t.substr(e + 6))) return false; if (hour >= 0 && hour < 24) { play.weather.hour = hour; play.weather.day = static_cast<int>(clamp(day, 0, 100000)); } if (play.weather.by_itself && !mood_.empty()) play.weather.set(mood_, true);
        if (train) { play.rail.compose(cars); play.rail.back = back; play.rail.place(clamp(x, up ? -5000 : -1500, 5000), up, aside); for (const int r : cars) play.fixed.erase(r); } for (const At& a : rides) if (std::isfinite(a.at.x + a.at.y + a.at.z + a.yaw) && std::abs(a.at.x) < 2e4 && std::abs(a.at.y) < 2e4 && std::abs(a.at.z) < 6e3 && std::abs(a.yaw) < 100 && play.v->world.down(a.at + V3(0, 0, 3), 200).ok) { const RideKind k = Play::sheet(a.r).kind; if (k == RideKind::Car || k == RideKind::Boat) play.put(a.r, a.at, a.yaw); }
        V3 g; if (stands && play.weather.by_itself && sane(s) && std::abs(s.yaw) < 100 && play.ground(s.at + V3(0, 0, .3), 1.4, g) && play.roomy(g)) { s.at = g; play.place_me(s); }
        if (sits >= 0 && (Play::sheet(sits).kind == RideKind::Car || Play::sheet(sits).kind == RideKind::Boat || play.rail.index(sits) >= 0) && seat >= 0 && seat < static_cast<int>(Play::sheet(sits).seats.size()) && play.people[0].s.ride != sits && (play.mach(sits).there || play.rail.index(sits) >= 0) && play.traffic.index(sits) < 0) { Stand k; k.ride = sits; k.seat = seat; play.go(k); play.arrive(); play.black = 1; Machine& m = play.mach(sits); if (m.there && m.driver == play.me && !tied.count(sits)) m.moored = false; }       // who was on the lake is there again, and not on the shore without the boat
        { const Saved q = read_saved(t); if (q.with.empty() && !q.game.empty()) game = q.game; }          // the copy of a friend becomes a game of its own: so neither overwrites the other, whoever goes on
        return true;
    }

    // ------------------------------------------------------------------ friends keep the game, too; who is away; the same game on both sides
    static constexpr Kind kKeep = static_cast<Kind>(40), kAway = static_cast<Kind>(41);
    struct Extra { bool in = false; double keep = -1; }; std::array<Extra, kPlayers> extra; std::string game = new_game(), kept, note; double note_left = 0; bool gone_ = false; unsigned shared = 0; std::uint32_t told_away = 0; bool told_mine = false;      // keep: seconds until this guest gets his copy, below 0: nothing to send
    void extras(double dt) {
        note_left = std::max(0., note_left - dt); play.absent[index(play.me)] = gone_; if (!play.host) { if (told_mine != gone_) { told_mine = gone_; Pack p = head(kAway); p.u8(gone_); post(0, true, p); } return; }
        if (shared != play.saves) { shared = play.saves; for (int i = 1; i < kPlayers; ++i) extra[index(i)].keep = .3 * i; } std::uint32_t bits = 0; bool fresh = false;
        for (int i = 1; i < kPlayers; ++i) { Extra& e = extra[index(i)]; const bool there = guest[index(i)].in; if (there && !e.in) { e.keep = 6; fresh = true; } e.in = there; if (!there) { e.keep = -1; play.absent[index(i)] = false; } }          // one guest after the other: a copy is long
        for (int i = 0; i < kPlayers; ++i) bits |= play.absent[index(i)] ? 1u << i : 0u; if (bits != told_away || fresh) { told_away = bits; for (int i = 1; i < kPlayers; ++i) if (extra[index(i)].in) { Pack p = head(kAway); p.u8(bits); post(i, true, p); } }
        for (int i = 1; i < kPlayers; ++i) { Extra& e = extra[index(i)]; if (e.keep < 0 || (e.keep -= dt) >= 0) continue; e.keep = -1; if (play.credits() >= 0) continue; const std::string t = save(); if (t.size() > 65000) continue; Pack p = head(kKeep); p.text(t); post(i, true, p); }
    }
    /// true: it was one of these
    bool at_both(int from, Kind k, Unpack& u) {
        if (k == kAway) { const std::uint32_t b = u.u8(); if (!u.ok) return true; if (play.host) play.absent[index(from)] = b & 1; else for (int i = 0; i < kPlayers; ++i) if (i != play.me) play.absent[index(i)] = (b >> i) & 1; return true; }
        if (k != kKeep) return false; if (play.host) return true; const std::string t = u.text(65535); if (!u.ok || !read_saved(t, &play.v->story).ok) return true; kept = friends_copy(t, play.people[0].name); ++play.saves; return true;
    }
    /// host: only the same game may come in. Both read who has the older one
    bool same_game(int i, const std::string& who, Unpack& u) {
        const Edition& e = play.v->edition; const std::string s = u.text(16), d = u.text(16); if (u.ok && s == e.sign()) return true; const std::string his = u.ok ? d : std::string();
        Pack q = head(Kind::Refused); q.text(Edition::differ(his, e.date, name)); post(i, true, q); note = (who.empty() ? std::string("Somebody") : who) + " could not come in. " + Edition::differ(e.date, his, who); note_left = 25; return false;
    }
};

}  // namespace gl
