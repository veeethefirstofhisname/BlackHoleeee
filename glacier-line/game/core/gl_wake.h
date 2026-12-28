// The wake: waves and foam behind boats and swimmers. Only for the eye. Nobody swims on them, nothing of it travels to other computers, every computer reckons its own around its own eye.
// The waves are those of deep water: every length runs at its own speed. So the two long lines behind a boat, the short waves beside them and the wide ones across come by themselves.
// A boat is a pressure on the water, as deep as its hull. One step: press, turn every wave by its own angle (this is exact, so no step can be too long), calm the rim, spread and fade the foam.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <functional>
#include <map>
#include <string>
#include <utility>
#include <vector>
#include "gl_math.h"
#include "gl_show.h"

namespace gl {

/// somebody who moves through the water. ahead: the way it goes, length 1, flat
struct Swell { V3 at, ahead{0, 1, 0}; double speed = 0, length = 4.8, width = 1.6, depth = .2, wash = 0; };       // wash 0..1: how much white water a propeller makes

/// finds the boats and swimmers in what is drawn, and how fast they are. Call it once per picture
class Swells {
public:
    std::vector<Swell> look(const Show& s, double dt) {
        std::vector<Swell> o; std::map<std::uint64_t, Before> now;
        if (dt <= 0) return o;
        for (const Drawn& d : s.things) {
            if (d.on || std::abs(d.at.at.x - s.view.at.x) > kReach || std::abs(d.at.at.y - s.view.at.y) > kReach) continue;
            Swell w; const bool swims = d.act == "swim";
            if (d.at.at.z > 1 || d.at.at.z < -3) continue;                                  // on land, or deep below
            if (d.model == "boat_a") { w.length = 4.1; w.width = 1.35; w.depth = .13; }
            else if (d.model == "boat_b") { w.length = 4.6; w.width = 1.5; w.depth = .19; w.wash = 1; }
            else if (d.model == "sail_0") { w.length = 7.2; w.width = 2.1; w.depth = .24; }
            else if (d.model == "sail_1") { w.length = 6.0; w.width = 1.8; w.depth = .21; }
            else if (swims) { w.length = 1.1; w.width = .75; w.depth = .10; }
            else continue;
            const auto old = before.find(d.key); Before b; b.at = d.at.at;
            if (old != before.end()) {
                const V3 gone = d.at.at - old->second.at; const V3 v{gone.x / dt, gone.y / dt, 0}; const double k = 1 - std::exp(-dt / .12);
                b.speed = old->second.speed; b.since = old->second.since + dt;
                if (length(v) > 25) b.speed = {}, b.since = 0; else b.speed = b.speed + (v - b.speed) * k;          // a jump is no journey
            }
            now[d.key] = b; w.speed = length(b.speed); if (w.speed < .25) continue;
            const V3 f = d.at.forward; w.ahead = b.speed * (1 / w.speed);
            // boats show how they lie, and that need not be the way they go. Which end is the bow, tells the way they go
            if (!swims) { const double flat = std::hypot(f.x, f.y); if (flat > .1) { const double turn = f.x * w.ahead.x + f.y * w.ahead.y < 0 ? -1 : 1; w.ahead = {turn * f.x / flat, turn * f.y / flat, 0}; } }
            w.at = {d.at.at.x + b.speed.x * dt, d.at.at.y + b.speed.y * dt, 0};                              // the picture with this wake comes one picture later
            w.depth *= soft(.25, 1.2, w.speed) * soft(0, 1.5, b.since); o.push_back(w);
        }
        before = std::move(now); return o;
    }
private:
    struct Before { V3 at, speed; double since = 0; }; static constexpr double kReach = 75; std::map<std::uint64_t, Before> before;
};

/// the water around the eye. A square of side() metres that is fixed to the world and closed in itself like a ring: whoever wants the cell of a place takes the rest of a division. So nothing has to be moved when the eye moves
class Wake {
public:
    static constexpr double kCell = .25;
    struct Cell { float east = 0, north = 0, height = 0, foam = 0; };                      // how steep it rises to the east and to the north, metres, 0..1

    /// n: cells along one side, 256 or 512
    explicit Wake(int n = 512) : N(n) {
        const std::size_t all = std::size_t(N) * std::size_t(N); for (auto* a : {&h, &p, &x1, &y1, &x2, &y2, &foam, &foam2}) a->assign(all, 0.f);
        out.assign(all, Cell()); small_.assign(all * 4, 0); const int m = N / 2 + 1; turn.assign(std::size_t(m) * std::size_t(m), 0.f); up = down = calm = turn;
        for (int j = 0; j < m; ++j) for (int i = 0; i < m; ++i) {
            const double k = std::hypot(i, j) * 2 * kPi / side(), w = std::sqrt(kGravity * k); const auto a = std::size_t(j * m + i);
            turn[a] = float(w); up[a] = k > 0 ? float(k / w) : 0.f; down[a] = k > 0 ? float(kGravity / w) : 0.f; calm[a] = float(.035 + .010 * k * k);
        }
        wr.resize(std::size_t(N)); wi.resize(std::size_t(N)); for (int i = 0; i < N; ++i) { wr[std::size_t(i)] = float(std::cos(2 * kPi * i / N)); wi[std::size_t(i)] = float(-std::sin(2 * kPi * i / N)); }
        rim.assign(std::size_t(N), 0.f); strip.assign(std::size_t(N) * kStrip * 4 * kParts, 0.f);
    }
    double side() const { return N * kCell; }
    int cells() const { return N; }
    bool still() const { return !awake; }                                                  // nothing to be seen: the picture may be left out
    /// the same as picture(), as numbers of 16 bits, four for every cell: what a graphics card reads (RGBA, half floats)
    const std::vector<std::uint16_t>& halves() const { return small_; }
    const std::vector<Cell>& picture() const { return out; }                                // cell i, j lies at ((i + .5) * kCell, (j + .5) * kCell) and all places that are side() metres away
    double middle_x() const { return cx; }
    double middle_y() const { return cy; }
    double half() const { return side() / 2 - kRim; }                                       // beyond this distance from the middle everything is calm

    /// If somebody has more than one thread: calls the function with 0 .. n-1, in any order and at the same time, and comes back when all are done
    std::function<void(int n, const std::function<void(int)>&)> spread;

    /// eye: where the player looks from
    void step(const V3& eye, const std::vector<Swell>& who, double dt) {
        if (awake && std::max(std::abs(eye.x - cx), std::abs(eye.y - cy)) > 24) sleep();          // the eye has jumped to another place: what was here stays behind
        if (!awake && who.empty()) { cx = std::floor(eye.x); cy = std::floor(eye.y); return; }
        awake = true; clock += dt;
        for (int k = 0; dt > 1e-4 && k < 4; ++k) { const double t = std::min(dt, .04); small(eye, who, t, k == 0); dt -= t; }
        show(who.empty());
    }

private:
    int N; bool awake = false; double cx = 0, cy = 0, clock = 0;
    using Row = std::vector<float>; static constexpr double kRim = 9; static constexpr std::size_t kStrip = 16; static constexpr int kParts = 8;
    Row h, p, x1, y1, x2, y2, foam, foam2, turn, up, down, calm, wr, wi, rim, strip; std::vector<Cell> out; std::vector<std::uint16_t> small_;
    /// use(first row, behind the last row, number of the part)
    template <class Use> void rows(int all, Use use) { const auto part = [&](int k) { use(all * k / kParts, all * (k + 1) / kParts, k); }; if (spread) spread(kParts, part); else for (int k = 0; k < kParts; ++k) part(k); }
    std::size_t at(int i, int j) const { return std::size_t(j & (N - 1)) * std::size_t(N) + std::size_t(i & (N - 1)); }

    /// use(cell, along, across): for all cells within r of a place. along, across: metres in the frame of the boat
    template <class Use> void around(const V3& c, const V3& f, double r, Use use) {
        const int i0 = int(std::floor((c.x - r) / kCell)), i1 = int(std::floor((c.x + r) / kCell)), j0 = int(std::floor((c.y - r) / kCell)), j1 = int(std::floor((c.y + r) / kCell));
        for (int j = j0; j <= j1; ++j) for (int i = i0; i <= i1; ++i) { const double x = (i + .5) * kCell - c.x, y = (j + .5) * kCell - c.y; use(at(i, j), x * f.x + y * f.y, x * f.y - y * f.x, i, j); }
    }
    /// how much of the water lets waves live: 1 around the eye, 0 at the rim, where the ring closes
    double alive(double x, double y) const { const double d = std::max(std::abs(x - cx), std::abs(y - cy)); return soft(side() / 2 - 1, side() / 2 - kRim, d); }

    void white(const V3& c, double r, double much) {
        if (much <= .01) return;
        around(c, {0, 1, 0}, r, [&](std::size_t a, double u, double v, int i, int j) {
            const double d = (u * u + v * v) / (r * r); if (d >= 1) return;
            const double grain = .55 + .45 * square_random(square_hash(i, j, 77), std::uint32_t(clock * 7)); foam[a] = std::max(foam[a], float(much * grain * (1 - d * d)));
        });
    }
    void small(const V3& eye, const std::vector<Swell>& who, double dt, bool first) {
        cx = std::floor(eye.x / kCell) * kCell; cy = std::floor(eye.y / kCell) * kCell;
        for (const Swell& w : who) {
            const double L = w.length / 2, B = w.width / 2, live = alive(w.at.x, w.at.y); if (live <= 0) continue;
            const double press = kGravity * w.depth * live * dt;
            around(w.at, w.ahead, L + .5, [&](std::size_t a, double u, double v, int, int) {
                const double t = u / L, body = 1 - t * t * (t > 0 ? 1 : .35); if (std::abs(t) >= 1 || body <= 0) return;                 // sharp in front, broad behind
                const double b = std::abs(v) / (B * std::sqrt(body) + .12); if (b < 1) p[a] -= float(press * (1 - b * b) * std::min(1., (1 - std::abs(t)) * 5));
            });
            if (!first) continue;
            const V3 f = w.ahead, r{f.y, -f.x, 0}; const auto place = [&](double u, double v) { return V3{w.at.x + f.x * u + r.x * v, w.at.y + f.y * u + r.y * v, 0}; };
            if (w.length < 2) { white(place(-.5, 0), .55, .42 * soft(.3, 1.3, w.speed)); continue; }                                      // legs of a swimmer
            const double go = soft(1.0, 5.5, w.speed), hard = soft(2.2, 7, w.speed); const int tail = std::max(1, int(std::ceil(w.speed * dt / .3)));
            for (int k = 0; k < tail; ++k) { const double back = -L - .15 - w.speed * dt * k / tail; white(place(back, 0), .34 * w.width + .18, (.30 + .70 * w.wash) * go); }
            if (w.wash > 0) white(place(-L - .5, 0), .42, w.wash * soft(.5, 3, w.speed));
            for (const double s : {-1., 1.}) { white(place(.70 * L, s * .62 * B), .30, .55 * hard); white(place(.25 * L, s * 1.12 * B), .34, .80 * hard); white(place(-.35 * L, s * 1.28 * B), .38, .70 * hard); }
        }
        waves(dt);
        // the rim, and the foam: fresh foam bursts fast, the last thin lace stays long
        const auto keeps = [&](int i, double c) { double x = (i + .5) * kCell - c; x -= side() * std::round(x / side()); return float(soft(side() / 2 - 1, side() / 2 - kRim, std::abs(x))); };
        for (int i = 0; i < N; ++i) rim[std::size_t(i)] = keeps(i, cx);
        const float spreads = float(.055 * dt / (kCell * kCell)), slow = float(.085 * dt), fast = float(.95 * dt); const std::size_t n = std::size_t(N);
        rows(N, [&](int from, int behind, int) {
            for (int j = from; j < behind; ++j) {
                const std::size_t o = std::size_t(j) * n; const float ky = keeps(j, cy); const float *a = &foam[o], *b = &foam[at(0, j - 1)], *c = &foam[at(0, j + 1)], *m = rim.data(); float *q = &foam2[o], *u = &h[o], *v = &p[o];
                for (std::size_t i = 1; i + 1 < n; ++i) { const float f = a[i]; q[i] = f + spreads * (a[i - 1] + a[i + 1] + b[i] + c[i] - 4 * f) - f * (slow + fast * f * f); }
                for (const std::size_t i : {std::size_t(0), n - 1}) { const float f = a[i]; q[i] = f + spreads * (a[(i + n - 1) % n] + a[(i + 1) % n] + b[i] + c[i] - 4 * f) - f * (slow + fast * f * f); }
                for (std::size_t i = 0; i < n; ++i) { const float k = m[i] < ky ? m[i] : ky; q[i] *= k; u[i] *= k; v[i] *= k; }
            }
        });
        foam.swap(foam2);
    }

    // ---- the waves: into their lengths, turn each by its angle, and back
    /// One direction of the transform, for all columns, 16 at a time: so much stays in the fast memory of the processor. The result lies turned over its diagonal, so the same again gives the other direction and the old order
    void fourier(const Row& ar, const Row& ai, Row& br, Row& bi) {
        const std::size_t c = std::size_t(N);
        rows(N / int(kStrip), [&](int first, int behind, int part) { for (std::size_t b = std::size_t(first) * kStrip; b < std::size_t(behind) * kStrip; b += kStrip) {
            float *xr = strip.data() + std::size_t(part) * c * kStrip * 4, *xi = xr + c * kStrip, *yr = xi + c * kStrip, *yi = yr + c * kStrip;
            for (std::size_t r = 0; r < c; ++r) { std::memcpy(xr + r * kStrip, &ar[r * c + b], kStrip * 4); std::memcpy(xi + r * kStrip, &ai[r * c + b], kStrip * 4); }
            std::size_t n = c, s = 1;
            for (; n >= 4; n /= 4, s *= 4) {
                const std::size_t n1 = n / 4 * s * kStrip;
                for (std::size_t q = 0; q < n / 4; ++q) {
                    const float r1 = wr[q * s], i1 = wi[q * s], r2 = wr[2 * q * s], i2 = wi[2 * q * s], r3 = wr[(3 * q * s) % c], i3 = wi[(3 * q * s) % c];
                    for (std::size_t u = 0; u < s; ++u) {
                        const std::size_t f = (u + s * q) * kStrip, g = (u + s * 4 * q) * kStrip, d = s * kStrip;
                        butterfly(xr + f, xi + f, xr + f + n1, xi + f + n1, xr + f + 2 * n1, xi + f + 2 * n1, xr + f + 3 * n1, xi + f + 3 * n1, yr + g, yi + g, yr + g + d, yi + g + d, yr + g + 2 * d, yi + g + 2 * d, yr + g + 3 * d, yi + g + 3 * d, r1, i1, r2, i2, r3, i3);
                    }
                }
                std::swap(xr, yr); std::swap(xi, yi);
            }
            if (n == 2) {
                const std::size_t d = s * kStrip;
                for (std::size_t i = 0; i < d; ++i) { yr[i] = xr[i] + xr[i + d]; yi[i] = xi[i] + xi[i + d]; yr[i + d] = xr[i] - xr[i + d]; yi[i + d] = xi[i] - xi[i + d]; }
                std::swap(xr, yr); std::swap(xi, yi);
            }
            for (std::size_t r = 0; r < c; r += kStrip) for (std::size_t u = 0; u < kStrip; ++u) {
                float *o = &br[(b + u) * c + r], *w = &bi[(b + u) * c + r]; const float *v = xr + r * kStrip + u, *e = xi + r * kStrip + u;
                for (std::size_t i = 0; i < kStrip; ++i) { o[i] = v[i * kStrip]; w[i] = e[i * kStrip]; }
            }
        } });
    }
#if defined(_MSC_VER)
#define GL_ALONE __restrict
#else
#define GL_ALONE __restrict__
#endif
    static void butterfly(const float* GL_ALONE ar, const float* GL_ALONE ai, const float* GL_ALONE br, const float* GL_ALONE bi, const float* GL_ALONE cr, const float* GL_ALONE ci, const float* GL_ALONE dr, const float* GL_ALONE di,
        float* GL_ALONE pr, float* GL_ALONE pi, float* GL_ALONE qr, float* GL_ALONE qi, float* GL_ALONE rr, float* GL_ALONE ri, float* GL_ALONE sr, float* GL_ALONE si, float r1, float i1, float r2, float i2, float r3, float i3) {
        for (std::size_t i = 0; i < kStrip; ++i) {
            const float ur = ar[i] + cr[i], ui = ai[i] + ci[i], vr = ar[i] - cr[i], vi = ai[i] - ci[i], tr = br[i] + dr[i], ti = bi[i] + di[i], jr = di[i] - bi[i], ji = br[i] - dr[i];        // j = i (b - d)
            pr[i] = ur + tr; pi[i] = ui + ti;
            const float er = vr - jr, ei = vi - ji, fr = ur - tr, fi = ui - ti, gr = vr + jr, gi = vi + ji;
            qr[i] = er * r1 - ei * i1; qi[i] = er * i1 + ei * r1; rr[i] = fr * r2 - fi * i2; ri[i] = fr * i2 + fi * r2; sr[i] = gr * r3 - gi * i3; si[i] = gr * i3 + gi * r3;
        }
    }
#undef GL_ALONE
    void waves(double dt) {
        fourier(h, p, x1, y1); fourier(x1, y1, x2, y2);
        // x2 + i y2 = height + i potential, both real before: so the wave and its mirror wave together tell which is which
        const int m = N / 2 + 1; const std::size_t c = std::size_t(N); const float one = 1 / float(double(N) * N), d = float(dt);
        rows(m, [&](int first, int behind, int) { std::vector<float> cs(c), as(c), gs(c), ar(c), ai(c), br(c), bi(c); for (int j = first; j < behind; ++j) {
            const std::size_t row = std::size_t(j) * std::size_t(m); const int o = (N - j) % N;
            for (int i = 0; i < m; ++i) {
                const std::size_t a = row + std::size_t(i), k = std::size_t(i); const float t = turn[a] * d, q = t * t, quiet = one * std::max(0.f, 1 - calm[a] * d);
                const float sn = t * (1 - q * (1.f / 6) * (1 - q * (1.f / 20) * (1 - q * (1.f / 42)))) * quiet, co = (1 - q * .5f * (1 - q * (1.f / 12) * (1 - q * (1.f / 30) * (1 - q * (1.f / 56))))) * quiet;
                cs[k] = co; as[k] = .5f * sn * up[a]; gs[k] = .5f * sn * down[a];
            }
            for (int i = m; i < N; ++i) { const std::size_t k = std::size_t(i), l = std::size_t(N - i); cs[k] = cs[l]; as[k] = as[l]; gs[k] = gs[l]; }
            float *zr = &x2[std::size_t(j) * c], *zi = &y2[std::size_t(j) * c], *mr = &x2[std::size_t(o) * c], *mi = &y2[std::size_t(o) * c];
            for (std::size_t i = 0; i < c; ++i) { const std::size_t l = (c - i) & (c - 1); ar[i] = zr[i]; ai[i] = zi[i]; br[i] = mr[l]; bi[i] = mi[l]; }                       // b = the mirror wave
            for (std::size_t i = 0; i < c; ++i) {
                zr[i] = cs[i] * ar[i] + as[i] * (ai[i] + bi[i]) + gs[i] * (ai[i] - bi[i]); zi[i] = cs[i] * ai[i] - as[i] * (ar[i] - br[i]) - gs[i] * (ar[i] + br[i]);
            }
            if (o != j) for (std::size_t i = 0; i < c; ++i) {
                const std::size_t l = (c - i) & (c - 1);
                mr[l] = cs[i] * br[i] + as[i] * (bi[i] + ai[i]) + gs[i] * (bi[i] - ai[i]); mi[l] = cs[i] * bi[i] - as[i] * (br[i] - ar[i]) - gs[i] * (br[i] + ar[i]);
            }
        } });
        x2[0] = y2[0] = 0;
        // back again: the same way with the two parts changed over
        fourier(y2, x2, y1, x1); fourier(y1, x1, p, h);
    }
    void show(bool alone) {
        const std::size_t n = std::size_t(N); const float k = float(.5 / kCell); float high[kParts] = {}; static_assert(sizeof(Cell) == 16, "four numbers in a row");
        rows(N, [&](int first, int behind, int part) {
            std::vector<float> e(n), u(n), g(n); float most = 0; const auto narrow = [](float x, float w) { return x < -w ? -w : x > w ? w : x; };
            for (int j = first; j < behind; ++j) {
                const std::size_t o = std::size_t(j) * n; const float *a = &h[o], *b = &h[at(0, j - 1)], *c = &h[at(0, j + 1)]; float* f = &foam[o]; Cell* q = &out[o];
                for (std::size_t i = 1; i + 1 < n; ++i) e[i] = (a[i + 1] - a[i - 1]) * k;
                e[0] = (a[1] - a[n - 1]) * k; e[n - 1] = (a[0] - a[n - 2]) * k;
                for (std::size_t i = 0; i < n; ++i) { u[i] = (c[i] - b[i]) * k; g[i] = e[i] * e[i] + u[i] * u[i]; }
                for (std::size_t i = 0; i < n; ++i) if (g[i] > .10f) f[i] = std::max(f[i], std::min(.75f, (std::sqrt(g[i]) - .316f) * 2.2f));                                       // too steep to stand: it breaks
                for (std::size_t i = 0; i < n; ++i) { q[i].east = narrow(e[i], .7f); q[i].north = narrow(u[i], .7f); q[i].height = narrow(a[i], .6f); q[i].foam = f[i] < .004f ? 0.f : f[i]; }
                for (std::size_t i = 0; i < n; i += 2) { const float x = std::abs(a[i]) * 4, y = f[i]; most = x > most ? x : most; most = y > most ? y : most; }
                const float* v = &q[0].east; std::uint16_t* w = &small_[4 * o];
                for (std::size_t i = 0; i < 4 * n; ++i) { const float x = v[i] * 1.925929944387236e-34f; std::uint32_t s; std::memcpy(&s, &x, 4); w[i] = std::uint16_t(((s >> 16) & 0x8000u) | (((s & 0x7fffffffu) + 0x1000u) >> 13)); }      // times 2 to the -112: then the bits only have to be shifted
            }
            high[part] = most;
        });
        if (alone && *std::max_element(high, high + kParts) < .02f) sleep();
    }
    void sleep() { awake = false; for (Row* a : {&h, &p, &foam}) std::fill(a->begin(), a->end(), 0.f); std::fill(out.begin(), out.end(), Cell()); std::fill(small_.begin(), small_.end(), std::uint16_t(0)); }
};

}  // namespace gl
