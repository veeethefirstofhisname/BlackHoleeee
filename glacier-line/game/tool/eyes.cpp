// eyes: looks at the really drawn valley (data/world.bin, models/*.glm) from many points. Started by tool/eyes.py, which also builds it. See there.
//   eyes DIR see EYES OUT THREADS     a cube of six pictures for every eye: backs of one sided surfaces, holes, surfaces in the same place, things too near
//   eyes DIR feet OUT                 what floats above or lies below the drawn ground (DIR/near.txt: points of the ways)
//   eyes DIR way OUT                  what stands inside the free space of the ways (DIR/ways.txt)
//   eyes DIR room SEEDS OUT           standing points in rooms, found by walking from the seeds
//   eyes DIR pic X Y Z OUT N          the raw cube of one eye
// DIR/models.txt: number, what, kind, file, flags of the slots (1 both sides, 2 see-through picture, 4 glass or spray), two coarse files
#include "../core/gl_world.h"
#include "../core/gl_model.h"
#include <atomic>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <list>
#include <map>
#include <memory>
#include <mutex>
#include <set>
#include <sstream>
#include <thread>
#include <unordered_map>
#include <vector>
using namespace std; typedef uint32_t u32;
struct V { double x, y, z; V operator-(const V& o) const { return {x - o.x, y - o.y, z - o.z}; } V operator+(const V& o) const { return {x + o.x, y + o.y, z + o.z}; } V operator*(double s) const { return {x * s, y * s, z * s}; } };
static inline double dot(const V& a, const V& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(const V& a, const V& b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline double len(const V& a) { return sqrt(dot(a, a)); }
struct Cluster { float c[3], r; u32 first, count; uint8_t part; };
struct Mesh { vector<float> p; vector<u32> f; vector<Cluster> k; size_t bytes() const { return p.size() * 4 + f.size() * 4 + k.size() * sizeof(Cluster); } V at(u32 i) const { return {p[3 * i], p[3 * i + 1], p[3 * i + 2]}; } };
struct Info { int what, kind; string file, name, lod[2]; vector<uint8_t> flag; vector<string> slot; float far; double radius; V at; };
struct Draw { u32 model; double m[12]; bool turned; V c; double r; V put(const V& p) const { return {m[0] * p.x + m[1] * p.y + m[2] * p.z + m[3], m[4] * p.x + m[5] * p.y + m[6] * p.z + m[7], m[8] * p.x + m[9] * p.y + m[10] * p.z + m[11]}; } };
static vector<Info> I; static vector<Draw> D; static string DIR;
enum { LAND, ROCK, FARLAND, ROAD, BRIDGE, TRACK, WALL, TUNNEL, STONE, HOUSE, THING, TREE, BUSH, WOOD, FARWOOD, STREAM, LAKE, FALL, SPRAY };
static bool green(int w) { return w >= TREE && w <= FARWOOD; }
static bool earth(int w) { return w == LAND || w == ROCK || w == FARLAND || w == ROAD || w == STREAM || w == LAKE; }

static void clusters(Mesh& m, const vector<array<u32, 2>>& parts) {
    for (size_t q = 0; q < parts.size(); ++q) for (u32 a = parts[q][0], e = a + parts[q][1]; a < e; a += 96) {
        Cluster k; k.first = a; k.count = min<u32>(96, e - a); k.part = (uint8_t)min<size_t>(q, 255); float lo[3] = {1e30f, 1e30f, 1e30f}, hi[3] = {-1e30f, -1e30f, -1e30f};
        for (u32 i = 3 * a; i < 3 * (a + k.count); ++i) for (int j = 0; j < 3; ++j) { float x = m.p[3 * m.f[i] + j]; lo[j] = min(lo[j], x); hi[j] = max(hi[j], x); }
        float r = 0; for (int j = 0; j < 3; ++j) { k.c[j] = (lo[j] + hi[j]) / 2; r += (hi[j] - lo[j]) * (hi[j] - lo[j]) / 4; } k.r = sqrt(r); m.k.push_back(k);
    }
}
static vector<uint8_t> slurp(const string& p) { ifstream f(p, ios::binary); return vector<uint8_t>((istreambuf_iterator<char>(f)), {}); }
static shared_ptr<Mesh> load(u32 i, int lod) {
    auto m = make_shared<Mesh>(); vector<array<u32, 2>> parts;
    if (lod) { auto b = slurp(I[i].lod[lod - 1]); const u32* h = (const u32*)b.data(); u32 nv = h[0], nt = h[1], np = h[2]; h += 3; for (u32 q = 0; q < np; ++q, h += 2) parts.push_back({h[0], h[1]}); m->p.assign((const float*)h, (const float*)h + 3 * nv); h += 3 * nv; m->f.assign(h, h + 3 * nt); }
    else { auto b = slurp(I[i].file); gl::Model g; string e; if (!gl::read_model(b.data(), b.size(), g, e)) { fprintf(stderr, "cannot read %s: %s\n", I[i].file.c_str(), e.c_str()); return m; } m->p.swap(g.point); m->f.swap(g.corner); for (auto& q : g.parts) parts.push_back({q.first, q.count}); }
    clusters(*m, parts); return m;
}
// models in memory, the longest unused one goes first
static mutex MX; static size_t HAVE = 0, MOST = 1900000000; struct Slot { shared_ptr<Mesh> m; list<u32>::iterator it; }; static unordered_map<u32, Slot> CACHE; static list<u32> ORDER;
static shared_ptr<Mesh> get(u32 i, int lod) {
    u32 key = i * 4 + lod; { lock_guard<mutex> l(MX); auto q = CACHE.find(key); if (q != CACHE.end()) { ORDER.splice(ORDER.begin(), ORDER, q->second.it); return q->second.m; } }
    auto m = load(i, lod); lock_guard<mutex> l(MX); if (CACHE.count(key)) return CACHE[key].m; ORDER.push_front(key); CACHE[key] = {m, ORDER.begin()}; HAVE += m->bytes();
    while (HAVE > MOST && ORDER.size() > 1) { u32 o = ORDER.back(); ORDER.pop_back(); HAVE -= CACHE[o].m->bytes(); CACHE.erase(o); } return m;
}
static void world(const string& path) {
    ifstream f(DIR + "/models.txt"); string line; while (getline(f, line)) { istringstream s(line); vector<string> c; string t; while (getline(s, t, '\t')) c.push_back(t); Info q; q.name = c[0]; q.what = stoi(c[1]); q.kind = stoi(c[2]); q.file = c[3]; for (char x : c[4]) q.flag.push_back(x - '0'); istringstream a(c[5]); while (getline(a, t, '|')) q.slot.push_back(t); q.lod[0] = c[6] == "-" ? "" : c[6]; q.lod[1] = c[7] == "-" ? "" : c[7]; I.push_back(q); }
    gl::WorldList w; if (!w.read(slurp(path)) || w.models.size() != I.size()) { fprintf(stderr, "world.bin and models.txt do not fit: %zu %zu\n", w.models.size(), I.size()); exit(1); }
    for (size_t i = 0; i < I.size(); ++i) { auto& q = w.models[i]; if (q.name != I[i].name) { fprintf(stderr, "wrong order %s\n", q.name.c_str()); exit(1); } I[i].far = q.far; I[i].radius = q.radius; I[i].at = {q.at.x, q.at.y, q.at.z}; }
    for (auto& g : w.groups) for (u32 i = 0; i < g.count; ++i) { Draw d; d.model = g.model; const float* k = g.m.data() + 12 * i; for (int j = 0; j < 12; ++j) d.m[j] = k[j]; V a = I[g.model].at; V p = d.put(a); d.c = p; d.m[3] = p.x; d.m[7] = p.y; d.m[11] = p.z; double s = 0; for (int j = 0; j < 3; ++j) s = max(s, sqrt(d.m[j] * d.m[j] + d.m[4 + j] * d.m[4 + j] + d.m[8 + j] * d.m[8 + j])); d.r = I[g.model].radius * s;
        d.turned = dot(cross(V{d.m[0], d.m[4], d.m[8]}, V{d.m[1], d.m[5], d.m[9]}), V{d.m[2], d.m[6], d.m[10]}) < 0; D.push_back(d); }
}
struct Px { float t = 1e30f; u32 draw = ~0u, tri = 0; uint8_t part = 0, lod = 0; };
static const V R_[6] = {{1, 0, 0}, {0, -1, 0}, {-1, 0, 0}, {0, 1, 0}, {1, 0, 0}, {1, 0, 0}}, U_[6] = {{0, 0, 1}, {0, 0, 1}, {0, 0, 1}, {0, 0, 1}, {0, -1, 0}, {0, 1, 0}}, F_[6] = {{0, 1, 0}, {1, 0, 0}, {0, -1, 0}, {-1, 0, 0}, {0, 0, 1}, {0, 0, -1}};  // north east south west up down
// the farthest thing in every little square of the pictures: what lies behind it need not be drawn
struct Far { int N, K = 0; vector<float> z[6]; long work = 0; void make(const vector<Px>* c, int n) { N = n; K = (n + 7) / 8; for (int f = 0; f < 6; ++f) { z[f].assign(K * K, 0); for (int j = 0; j < n; ++j) for (int i = 0; i < n; ++i) { float& q = z[f][(j >> 3) * K + (i >> 3)]; q = max(q, c[f][j * n + i].t); } } work = 0; }
    bool hides(int f, double x, double y, double zc, double r) const { if (!K) return false; double zn = zc - r; if (zn < .05) return false; double h = N * .5, a = 1 / zn, b = 1 / (zc + r); auto lo = [&](double u) { return u * (u < 0 ? a : b); }; auto hi = [&](double u) { return u * (u > 0 ? a : b); }; int i0 = max(0, (int)floor(lo(x - r) * h + h - 1)) >> 3, i1 = min(N - 1, (int)ceil(hi(x + r) * h + h + 1)) >> 3, j0 = max(0, (int)floor(h - hi(y + r) * h - 1)) >> 3, j1 = min(N - 1, (int)ceil(h - lo(y - r) * h + 1)) >> 3; for (int j = j0; j <= j1; ++j) for (int i = i0; i <= i1; ++i) if (z[f][j * K + i] + .25f > zn) return false; return true; } };
struct Eye { string name; V p; double drop; };
struct Cube { int N; vector<Px> front[6], back[6]; explicit Cube(int n) : N(n) { for (int f = 0; f < 6; ++f) { front[f].resize(n * n); back[f].resize(n * n); } } void clear() { for (int f = 0; f < 6; ++f) { fill(front[f].begin(), front[f].end(), Px()); fill(back[f].begin(), back[f].end(), Px()); } }
    V ray(int f, int i, int j) const { double u = (2. * i + 1) / N - 1, v = 1 - (2. * j + 1) / N; return F_[f] + R_[f] * u + U_[f] * v; } };
template <class T> static void raster(const Draw& d, const Mesh& m, const V& eye, int N, const vector<uint8_t>& flag, float nearer, Far* hz, T&& hit) {
    double s = 0; for (int j = 0; j < 3; ++j) s = max(s, sqrt(d.m[j] * d.m[j] + d.m[4 + j] * d.m[4 + j] + d.m[8 + j] * d.m[8 + j]));
    for (auto& k : m.k) {
        uint8_t fl = k.part < flag.size() ? flag[k.part] : 1; if (fl & 4) continue; V c = d.put({k.c[0], k.c[1], k.c[2]}) - eye; double r = k.r * s + 1e-4, cc = dot(c, c); if (nearer > 0 && sqrt(cc) - r > nearer) continue; bool box[6], any = false;
        for (int f = 0; f < 6; ++f) { double z = dot(c, F_[f]), x = fabs(dot(c, R_[f])), y = fabs(dot(c, U_[f])); box[f] = z > -r && (x - z) < 1.41422 * r && (y - z) < 1.41422 * r && !(hz && hz->hides(f, dot(c, R_[f]), dot(c, U_[f]), z, r)); any |= box[f]; } if (!any) continue; if (hz) hz->work += k.count;
        // all corners of the piece at once: most triangles are smaller than a picture point and are gone after this
        float X[3][96], Y[3][96], Z[3][96], M[12]; for (int q = 0; q < 12; ++q) M[q] = (float)d.m[q]; const float ox = (float)(d.m[3] - eye.x), oy = (float)(d.m[7] - eye.y), oz = (float)(d.m[11] - eye.z); const int cnt = (int)k.count;
        for (int q = 0; q < 3; ++q) for (int t = 0; t < cnt; ++t) { const float* v = &m.p[3 * m.f[3 * (k.first + t) + q]]; X[q][t] = M[0] * v[0] + M[1] * v[1] + M[2] * v[2] + ox; Y[q][t] = M[4] * v[0] + M[5] * v[1] + M[6] * v[2] + oy; Z[q][t] = M[8] * v[0] + M[9] * v[1] + M[10] * v[2] + oz; }
        for (int f = 0; f < 6; ++f) if (box[f]) {
            float lx[96], hx[96], ly[96], hy[96], lz[96]; for (int t = 0; t < cnt; ++t) { lx[t] = ly[t] = lz[t] = 1e30f; hx[t] = hy[t] = -1e30f; } const float h = N * .5f; const V &rr = R_[f], &uu = U_[f], &ff = F_[f]; const float r0 = rr.x, r1 = rr.y, u1 = uu.y, u2 = uu.z, f0 = ff.x, f1 = ff.y, f2 = ff.z;
            for (int q = 0; q < 3; ++q) for (int t = 0; t < cnt; ++t) { float x = X[q][t] * r0 + Y[q][t] * r1, y = Y[q][t] * u1 + Z[q][t] * u2, z = X[q][t] * f0 + Y[q][t] * f1 + Z[q][t] * f2, w = 1 / z, a = x * w * h + h - .5f, b = h - y * w * h - .5f; lx[t] = a < lx[t] ? a : lx[t]; hx[t] = a > hx[t] ? a : hx[t]; ly[t] = b < ly[t] ? b : ly[t]; hy[t] = b > hy[t] ? b : hy[t]; lz[t] = z < lz[t] ? z : lz[t]; }
            for (int t0 = 0; t0 < cnt; ++t0) {
                int i0 = 0, i1 = N - 1, j0 = 0, j1 = N - 1; if (lz[t0] > .01f) { const float g = 2e-3f; if (hx[t0] < -g || hy[t0] < -g || lx[t0] > N - 1 + g || ly[t0] > N - 1 + g || ceil(lx[t0] - g) > floor(hx[t0] + g) || ceil(ly[t0] - g) > floor(hy[t0] + g)) continue; i0 = max(0, (int)ceil(lx[t0] - g)); i1 = min(N - 1, (int)floor(hx[t0] + g)); j0 = max(0, (int)ceil(ly[t0] - g)); j1 = min(N - 1, (int)floor(hy[t0] + g)); }
                V a{X[0][t0], Y[0][t0], Z[0][t0]}, b{X[1][t0], Y[1][t0], Z[1][t0]}, e{X[2][t0], Y[2][t0], Z[2][t0]}; V A{dot(a, rr), dot(a, uu), dot(a, ff)}, B{dot(b, rr), dot(b, uu), dot(b, ff)}, C{dot(e, rr), dot(e, uu), dot(e, ff)}; if (A.z <= 0 && B.z <= 0 && C.z <= 0) continue;
                if (lz[t0] <= .01f) { double x0 = 1e30, x1 = -1e30, y0 = 1e30, y1 = -1e30; const double z0 = 1e-3; auto pt = [&](const V& q) { double x = q.x / q.z * N * .5 + N * .5 - .5, y = N * .5 - q.y / q.z * N * .5 - .5; x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y); }; const V* c3[3] = {&A, &B, &C}; for (int q = 0; q < 3; ++q) { const V &g = *c3[q], &o = *c3[(q + 1) % 3]; if (g.z >= z0) pt(g); if ((g.z < z0) != (o.z < z0)) pt(g + (o - g) * ((z0 - g.z) / (o.z - g.z)) * 1.); }
                    if (x0 > x1 || x1 < -1 || y1 < -1 || x0 > N || y0 > N) continue; i0 = (int)max(0., floor(x0)); j0 = (int)max(0., floor(y0)); i1 = (int)min(N - 1., ceil(x1)); j1 = (int)min(N - 1., ceil(y1)); }
                V n = cross(b - a, e - a); double na = dot(n, a); if (na == 0) continue; bool fr = (na < 0) != d.turned; u32 t = k.first + t0;
                V e0 = cross(A, B), e1 = cross(B, C), e2 = cross(C, A); V nf{dot(n, rr), dot(n, uu), dot(n, ff)}; double iv = 2. / N;
                for (int j = j0; j <= j1; ++j) { double v = 1 - (j + .5) * iv; for (int i = i0; i <= i1; ++i) { double u = (i + .5) * iv - 1; double w0 = e0.x * u + e0.y * v + e0.z, w1 = e1.x * u + e1.y * v + e1.z, w2 = e2.x * u + e2.y * v + e2.z; if (!((w0 >= 0 && w1 >= 0 && w2 >= 0) || (w0 <= 0 && w1 <= 0 && w2 <= 0))) continue; double q = nf.x * u + nf.y * v + nf.z; if (q == 0) continue; double z = na / q; if (z > 1e-3) hit(f, j * N + i, z, fr, fl, t, k.part, n, q); } }
            }
        }
    }
}
static int pick(const Draw& d, double dist, int N) { double px = max(dist, .01) * 2 / N; if (px * .5 > .24 && !I[d.model].lod[1].empty()) return 2; if (px * .5 > .025 && !I[d.model].lod[0].empty()) return 1; return 0; }
static void look(const V& eye, Cube& c, bool trees = false) {
    c.clear(); vector<pair<double, u32>> o; for (u32 i = 0; i < D.size(); ++i) { auto& d = D[i]; auto& q = I[d.model]; if (green(q.what) && !trees) continue; if (q.kind == 1 || q.kind == 3 || q.what == FALL) continue; double s = len(d.c - eye) - d.r; if (q.far > 0 && s > q.far) continue; if (green(q.what) && s > 60) continue; if (q.what == TRACK && s > 110 && q.name.find('/') == string::npos) continue; if (d.r / max(s, .01) * c.N < .7) continue; o.push_back({s, i}); }
    sort(o.begin(), o.end()); Far hz; hz.N = c.N; for (auto& q : o) { auto& d = D[q.second]; if (hz.work > 60000) hz.make(c.front, c.N); if (hz.K && q.first > 0) { V b = d.c - eye; bool any = false; for (int f = 0; f < 6 && !any; ++f) { double z = dot(b, F_[f]), x = dot(b, R_[f]), y = dot(b, U_[f]); any = z > -d.r && (fabs(x) - z) < 1.41422 * d.r && (fabs(y) - z) < 1.41422 * d.r && !hz.hides(f, x, y, z, d.r); } if (!any) continue; } int l = pick(d, q.first, c.N); auto m = get(d.model, l); u32 id = q.second; raster(d, *m, eye, c.N, I[d.model].flag, 0, &hz, [&](int f, int p, double z, bool fr, uint8_t fl, u32 t, uint8_t part, const V&, double) { Px& x = (fr || (fl & 1)) ? c.front[f][p] : c.back[f][p]; if (z < x.t) { x.t = (float)z; x.draw = id; x.tri = t; x.part = part; x.lod = l; } }); }
}
// first drawn surface along a ray; front sides only when asked
static bool shoot(const V& a, const V& dir, double most, double& t, u32* who = nullptr, bool fronts = false) {
    t = most; bool ok = false; double L = len(dir); V e = dir * (1 / L);
    for (u32 i = 0; i < D.size(); ++i) { auto& d = D[i]; auto& q = I[d.model]; if (green(q.what) || q.kind == 3 || q.what == FALL || q.name.compare(0, 7, "ballast") == 0) continue; V c = d.c - a; double s = dot(c, e); if (s < -d.r || s - d.r > t || dot(c, c) - s * s > d.r * d.r) continue; auto m = get(d.model, 0); double sc = d.r / max(1e-6, I[d.model].radius);
        for (auto& k : m->k) { V o = d.put({k.c[0], k.c[1], k.c[2]}) - a; double r = k.r * sc + 1e-3, w = dot(o, e); if (w < -r || w - r > t || dot(o, o) - w * w > r * r) continue; for (u32 j = k.first; j < k.first + k.count; ++j) { V A = d.put(m->at(m->f[3 * j])) - a, B = d.put(m->at(m->f[3 * j + 1])) - a, C = d.put(m->at(m->f[3 * j + 2])) - a; double w0 = dot(cross(A, B), e), w1 = dot(cross(B, C), e), w2 = dot(cross(C, A), e); if (!((w0 >= 0 && w1 >= 0 && w2 >= 0) || (w0 <= 0 && w1 <= 0 && w2 <= 0))) continue; V n = cross(B - A, C - A); double qn = dot(n, e); if (qn == 0) continue; if (fronts && ((qn < 0) == d.turned)) continue; double z = dot(n, A) / qn; if (z > 1e-6 && z < t) { t = z; ok = true; if (who) *who = i; } } } }
    return ok;
}
static vector<Eye> eyes(const string& p) { vector<Eye> o; ifstream f(p); string l; while (getline(f, l)) { istringstream s(l); Eye e; if (s >> e.name >> e.p.x >> e.p.y >> e.p.z >> e.drop) o.push_back(e); } return o; }
static string slot(const Px& x) { auto& q = I[D[x.draw].model]; return x.part < q.slot.size() ? q.slot[x.part] : "?"; }
static V normal(const Px& x) { auto& d = D[x.draw]; auto m = get(d.model, x.lod); V a = d.put(m->at(m->f[3 * x.tri])), b = d.put(m->at(m->f[3 * x.tri + 1])), c = d.put(m->at(m->f[3 * x.tri + 2])); V n = cross(b - a, c - a); return n * (1 / max(1e-30, len(n))); }
struct Sum { double share = 0, dist = 1e30, gap = 0; int px = 0, hole = 0; V at{0, 0, 0}, to{0, 0, 0}; };
static void see(const Eye& e0, Cube& c, string& out) {
    Eye e = e0; char b[900]; const int N = c.N;
    if (e.drop > 0) { double t; V a = e.p; a.z += e.drop; if (shoot(a, {0, 0, -1}, 12, t)) { double z = a.z - t; snprintf(b, sizeof b, "ground\t%s\t%.2f\t%.2f\t%.2f\t%.3f\n", e.name.c_str(), e.p.x, e.p.y, e.p.z, z - e.p.z); out += b; e.p.z = z + 1.66; } else { snprintf(b, sizeof b, "noground\t%s\t%.2f\t%.2f\t%.2f\t0\n", e.name.c_str(), e.p.x, e.p.y, e.p.z); out += b; e.p.z += 1.66; } }
    look(e.p, c); vector<float> W(N * N); double all = 0; for (int j = 0; j < N; ++j) for (int i = 0; i < N; ++i) { double u = (2. * i + 1) / N - 1, v = (2. * j + 1) / N - 1; W[j * N + i] = pow(1 + u * u + v * v, -1.5); all += 6 * W[j * N + i]; }
    map<string, Sum> bk, nr, fl; double inside = 0;
    for (int f = 0; f < 6; ++f) for (int p = 0; p < N * N; ++p) {
        Px &x = c.front[f][p], &y = c.back[f][p]; V r = c.ray(f, p % N, p / N); double L = len(r), w = W[p] / all;
        if (y.t * 1.0005 + .004 < x.t) { double d = y.t * L; if (d < 1.2) inside += w; Sum& s = bk[I[D[y.draw].model].name + "\t" + slot(y) + "\t" + to_string(y.draw)]; s.share += w; ++s.px; if (x.t > 1e29) ++s.hole; if (d < s.dist) { s.dist = d; s.at = e.p + r * y.t; } }
        if (x.t < 1e29 && x.t * L < .45) { int k = I[D[x.draw].model].what; if (!(k == LAND || k == ROAD || k == ROCK)) { double d = x.t * L; Sum& s = nr[I[D[x.draw].model].name + "\t" + slot(x) + "\t" + to_string(x.draw)]; s.share += w; ++s.px; if (d < s.dist) { s.dist = d; s.at = e.p + r * x.t; } } }
    }
    auto put = [&](const char* k, map<string, Sum>& M, int least) { for (auto& q : M) if (q.second.px >= least) { Sum& s = q.second; snprintf(b, sizeof b, "%s\t%s\t%.2f\t%.2f\t%.2f\t%s\t%d\t%.6f\t%.2f\t%.2f\t%.2f\t%.2f\t%d\t%.4f\n", k, e.name.c_str(), e.p.x, e.p.y, e.p.z, q.first.c_str(), s.px, s.share, s.dist, s.at.x, s.at.y, s.at.z, s.hole, s.px ? s.gap / s.px : 0); out += b; } };
    put("back", bk, 1); put("near", nr, 3); if (inside > .03) { snprintf(b, sizeof b, "inside\t%s\t%.2f\t%.2f\t%.2f\t%.3f\n", e.name.c_str(), e.p.x, e.p.y, e.p.z, inside); out += b; }
    // holes: joined empty pixels
    vector<uint8_t> done(N * N); vector<int> st; for (int f = 0; f < 6; ++f) { fill(done.begin(), done.end(), 0);
        for (int p0 = 0; p0 < N * N; ++p0) if (!done[p0] && c.front[f][p0].t > 1e29) { st.assign(1, p0); done[p0] = 1; double sh = 0; int px = 0, low = 0, bks = 0; bool edge = false; map<u32, pair<int, float>> nb; Px best; int bp = p0; V dir{0, 0, 0};
            while (!st.empty()) { int p = st.back(); st.pop_back(); ++px; sh += W[p] / all; V r = c.ray(f, p % N, p / N); if (r.z / len(r) < -.0045) ++low; if (c.back[f][p].t < 1e29) ++bks; dir = dir + r; int i = p % N, j = p / N; if (!i || !j || i == N - 1 || j == N - 1) edge = true;
                for (int q = 0; q < 4; ++q) { int a = i + (q == 0) - (q == 1), d = j + (q == 2) - (q == 3); if (a < 0 || d < 0 || a >= N || d >= N) continue; int o = d * N + a; Px& x = c.front[f][o]; if (x.t > 1e29) { if (!done[o]) { done[o] = 1; st.push_back(o); } } else { auto& z = nb[x.draw]; if (!z.first || x.t < z.second) z.second = x.t; ++z.first; if (x.t < best.t) { best = x; bp = o; } } } }
            if (best.t > 1e29) { if (e.name[0] == '!') { snprintf(b, sizeof b, "empty\t%s\t%.2f\t%.2f\t%.2f\t%d\n", e.name.c_str(), e.p.x, e.p.y, e.p.z, f); out += b; } continue; }
            bool soil = !edge; for (auto& q : nb) { int w = I[D[q.first].model].what; if (!(w == LAND || w == ROCK || w == FARLAND || w == TUNNEL || w == ROAD || w == STREAM)) soil = false; }
            const char* kind = low * 2 > px ? "low" : e.name[0] == '!' ? "shut" : soil ? "gap" : nullptr; if (!kind || (kind[0] == 'l' && low == 0)) continue;
            vector<pair<float, u32>> o; for (auto& q : nb) o.push_back({q.second.second, q.first}); sort(o.begin(), o.end()); string n; set<string> have; for (auto& q : o) if (have.size() < 4 && have.insert(I[D[q.second].model].name).second) n += (n.empty() ? "" : "+") + I[D[q.second].model].name; V r = c.ray(f, bp % N, bp / N), at = e.p + r * best.t; dir = dir * (1 / max(1e-9, len(dir)));
            snprintf(b, sizeof b, "hole\t%s\t%.2f\t%.2f\t%.2f\t%s\t%s\t%d\t%.6f\t%.2f\t%.2f\t%.2f\t%.2f\t%d\t%.3f,%.3f,%.3f\n", e.name.c_str(), e.p.x, e.p.y, e.p.z, kind, n.c_str(), px, sh, best.t * len(r), at.x, at.y, at.z, bks, dir.x, dir.y, dir.z); out += b; } }
    // surfaces in the same place
    Far hz; hz.make(c.front, N); for (u32 i = 0; i < D.size(); ++i) { auto& d = D[i]; auto& q = I[d.model]; if (green(q.what) || q.kind == 1 || q.kind == 3 || q.what == FALL || q.what == STONE || q.name.compare(0, 7, "ballast") == 0) continue; double s = len(d.c - e.p) - d.r; if (s > 60) continue; int l = pick(d, s, N); auto m = get(d.model, l); map<uint8_t, V> nn;
        raster(d, *m, e.p, N, q.flag, 60, &hz, [&](int f, int p, double z, bool fr, uint8_t g, u32 t, uint8_t part, const V& n, double qn) { if (!fr && !(g & 1)) return; Px& x = c.front[f][p]; if (x.t > 1e29 || (x.draw == i && (x.part == part || x.tri == t)) || fabs(z - x.t) > .2) return; double nl = len(n), gap = fabs(z - x.t) * fabs(qn) / nl; V r = c.ray(f, p % N, p / N); double dist = x.t * len(r); if (gap > (dist < 20 ? .004 : .02) || dist < .8) return; int wx = I[D[x.draw].model].what; if (wx == STONE) return; V o = normal(x); if (fabs(dot(o, n)) / nl < .998) return;
            string A = I[D[x.draw].model].name + ":" + slot(x), B = q.name + ":" + (part < q.slot.size() ? q.slot[part] : "?"); if (B < A) swap(A, B); Sum& u = fl[A + "\t" + B + "\t" + to_string(i)]; u.share += W[p] / all; ++u.px; u.gap += gap; if (dist < u.dist) { u.dist = dist; u.at = e.p + r * x.t; } }); }
    put("same", fl, 12);
}
static unordered_map<uint64_t, vector<u32>> cells(const vector<V>& P, double s) { unordered_map<uint64_t, vector<u32>> g; for (u32 i = 0; i < P.size(); ++i) g[((uint64_t)(u32)(int)floor(P[i].x / s) << 32) | (u32)(int)floor(P[i].y / s)].push_back(i); return g; }
static uint64_t key(double x, double y, double s) { return ((uint64_t)(u32)(int)floor(x / s) << 32) | (u32)(int)floor(y / s); }
struct Way { V p; string name; double half, lo, hi, tx, ty; int m; };
static void way(const string& out) {
    vector<Way> P; { ifstream f(DIR + "/ways.txt"); string l; while (getline(f, l)) { istringstream s(l); Way w; if (s >> w.name >> w.m >> w.p.x >> w.p.y >> w.p.z >> w.tx >> w.ty >> w.half >> w.lo >> w.hi) P.push_back(w); } } vector<V> Q; for (auto& w : P) Q.push_back(w.p); auto G = cells(Q, 4); set<uint64_t> big; for (auto& q : Q) for (int a = -1; a < 2; ++a) for (int b = -1; b < 2; ++b) big.insert(key(q.x + 32 * a, q.y + 32 * b, 32));
    struct H { int n = 0; V at; double side = 1e9; double lo = 1e9, hi = -1e9; }; map<string, H> R; auto test = [&](const V& p, u32 di, const string& sl) { for (int a = -1; a < 2; ++a) for (int b = -1; b < 2; ++b) { auto g = G.find(key(p.x + 4 * a, p.y + 4 * b, 4)); if (g == G.end()) continue; for (u32 i : g->second) { auto& w = P[i]; double dx = p.x - w.p.x, dy = p.y - w.p.y, z = p.z - w.p.z; if (z < w.lo || z > w.hi || fabs(dx * w.tx + dy * w.ty) > .51) continue; double s = fabs(dx * w.ty - dy * w.tx); if (s > w.half) continue; H& h = R[w.name + "\t" + to_string(w.m / 10 * 10) + "\t" + I[D[di].model].name + "\t" + sl + "\t" + to_string(di)]; ++h.n; if (s < h.side) { h.side = s; h.at = p; } h.lo = min(h.lo, z); h.hi = max(h.hi, z); return; } } };
    map<u32, vector<pair<V, uint8_t>>> low; vector<u32> o(D.size()); for (u32 i = 0; i < o.size(); ++i) o[i] = i; long n = 0;
    for (u32 i : o) { auto& d = D[i]; auto& q = I[d.model]; if (q.what == LAKE || q.what == LAND || q.what == ROAD || q.what == FARLAND || q.what == TRACK || q.kind == 3 || q.name.compare(0, 7, "ballast") == 0) continue; bool nah = false; double r = min(d.r, 90.); for (double x = -r; x <= r + 31 && !nah; x += 32) for (double y = -r; y <= r + 31 && !nah; y += 32) nah = big.count(key(d.c.x + min(x, r), d.c.y + min(y, r), 32)); if (!nah && d.r < 90) continue; ++n;
        if (green(q.what)) { auto L = low.find(d.model); if (L == low.end()) { auto m = get(d.model, 0); set<tuple<int, int, int>> h; vector<pair<V, uint8_t>> v; for (auto& k : m->k) for (u32 t = 3 * k.first; t < 3 * (k.first + k.count); ++t) { V a = m->at(m->f[t]); if (a.z > 9) continue; if (h.insert({(int)floor(a.x / .1), (int)floor(a.y / .1), (int)floor(a.z / .1)}).second) v.push_back({a, k.part}); } L = low.emplace(d.model, v).first; }
            for (auto& a : L->second) { V p = d.put(a.first); if (G.count(key(p.x, p.y, 4)) || true) test(p, i, a.second < q.slot.size() ? q.slot[a.second] : "?"); } }
        else { auto m = get(d.model, 0); double sc = d.r / max(1e-6, I[d.model].radius); for (auto& k : m->k) { V c = d.put({k.c[0], k.c[1], k.c[2]}); double r2 = k.r * sc; if (r2 < 4) { bool any = false; for (int a = -1; a < 2; ++a) for (int b = -1; b < 2; ++b) any |= G.count(key(c.x + 4 * a, c.y + 4 * b, 4)) > 0; if (!any) continue; } string sl = k.part < q.slot.size() ? q.slot[k.part] : "?"; for (u32 t = k.first; t < k.first + k.count; ++t) { V a = d.put(m->at(m->f[3 * t])), b = d.put(m->at(m->f[3 * t + 1])), e = d.put(m->at(m->f[3 * t + 2])); double l = max(len(b - a), max(len(e - a), len(e - b))); int s = min(200, 1 + (int)(l / .3)); for (int x = 0; x <= s; ++x) for (int y = 0; y <= s - x; ++y) test(a + (b - a) * (double(x) / s) + (e - a) * (double(y) / s), i, sl); } } } }
    ofstream f(out); char b[500]; for (auto& q : R) { snprintf(b, sizeof b, "%s\t%d\t%.2f\t%.2f\t%.2f\t%.2f\t%.2f\t%.2f\n", q.first.c_str(), q.second.n, q.second.side, q.second.lo, q.second.hi, q.second.at.x, q.second.at.y, q.second.at.z); f << b; } printf("way: %ld copies near, %zu findings\n", n, R.size());
}
static void feet(const string& out) {
    vector<V> N_; { ifstream f(DIR + "/near.txt"); V p; while (f >> p.x >> p.y >> p.z) N_.push_back(p); } set<uint64_t> nearby; for (auto& q : N_) for (int a = -3; a < 4; ++a) for (int b = -3; b < 4; ++b) nearby.insert(key(q.x + 40 * a, q.y + 40 * b, 40));
    struct Pt { V p; u32 draw; float under = -1e9f, over = 1e9f; u32 who = ~0u; }; vector<Pt> P; map<u32, vector<V>> foot; char b[600];
    for (u32 i = 0; i < D.size(); ++i) { auto& d = D[i]; auto& q = I[d.model]; int w = q.what; if (!(w == STONE || w == HOUSE || w == THING || w == TREE || w == BUSH || w == WOOD || w == WALL) || q.kind || !nearby.count(key(d.c.x, d.c.y, 40))) continue; auto F = foot.find(d.model);
        if (F == foot.end()) { auto m = get(d.model, 0); vector<V> v; size_t nv = m->p.size() / 3; double lo = 1e9; for (u32 j = 0; j < nv; ++j) lo = min(lo, (double)m->p[3 * j + 2]);
            if (w == HOUSE || w == THING || w == WOOD || w == STONE || w == WALL) { double c = w == WOOD ? 2.5 : w == STONE || w == WALL ? max(.1, I[d.model].radius * .5) : I[d.model].radius > 25 ? 1. : I[d.model].radius < 2 ? .15 : .5; map<pair<int, int>, V> g; for (size_t t = 0; t < m->f.size(); t += 3) { V a = m->at(m->f[t]), e = m->at(m->f[t + 1]), h = m->at(m->f[t + 2]); double l = max(len(e - a), max(len(h - a), len(h - e))); int s = min(80, 1 + (int)(l / c)); if (w == WOOD) s = 1; for (int x = 0; x <= s; ++x) for (int y = 0; y <= s - x; ++y) { V z = a + (e - a) * (double(x) / s) + (h - a) * (double(y) / s); auto k = make_pair((int)floor(z.x / c), (int)floor(z.y / c)); auto it = g.find(k); if (it == g.end() || z.z < it->second.z) g[k] = z; } } for (auto& z : g) if (w != WOOD || z.second.z < lo + .8) v.push_back(z.second); }
            else { vector<char> trunk(nv, w != TREE); if (w == TREE) for (auto& k : m->k) if (k.part < q.slot.size() && q.slot[k.part].find("bark") != string::npos) for (u32 t = 3 * k.first; t < 3 * (k.first + k.count); ++t) trunk[m->f[t]] = 1; for (int a = 0; a < 48; ++a) { double u = a * 2.399963, k = 1.2 * sqrt((a + .5) / 48); V dir{cos(u) * k, sin(u) * k, -1}; double best = -1e30; u32 bj = 0; for (u32 j = 0; j < nv; ++j) { V q0 = m->at(j); if (!trunk[j]) continue; double x = dot(q0, dir); if (x > best) { best = x; bj = j; } } v.push_back(m->at(bj)); } }
            F = foot.emplace(d.model, v).first; }
        if (w == HOUSE || w == THING || w == WOOD || w == STONE || w == WALL) for (auto& z : F->second) P.push_back({d.put(z), i}); else { V best{0, 0, 1e30}; for (auto& z : F->second) { V p = d.put(z); if (p.z < best.z) best = p; } P.push_back({best, i}); } }
    vector<V> Q; for (auto& p : P) Q.push_back(p.p); auto G = cells(Q, 1); set<uint64_t> big; for (auto& q : Q) big.insert(key(q.x, q.y, 32)); printf("feet: %zu points\n", P.size()); fflush(stdout);
    for (u32 i = 0; i < D.size(); ++i) { auto& d = D[i]; auto& q = I[d.model]; if (green(q.what) || q.kind || q.name.compare(0, 7, "ballast") == 0 || q.what == FARLAND) continue; double r = d.r; if (r < 200) { bool any = false; for (double x = -r; x <= r + 31 && !any; x += 32) for (double y = -r; y <= r + 31 && !any; y += 32) any = big.count(key(d.c.x + min(x, r), d.c.y + min(y, r), 32)); if (!any) continue; } auto m = get(d.model, 0);
        for (size_t t = 0; t < m->f.size(); t += 3) { V a = d.put(m->at(m->f[t])), e = d.put(m->at(m->f[t + 1])), h = d.put(m->at(m->f[t + 2])); double x0 = min(a.x, min(e.x, h.x)), x1 = max(a.x, max(e.x, h.x)), y0 = min(a.y, min(e.y, h.y)), y1 = max(a.y, max(e.y, h.y)); double den = (e.x - a.x) * (h.y - a.y) - (e.y - a.y) * (h.x - a.x); if (fabs(den) < 1e-12) continue;
            for (int X = (int)floor(x0); X <= (int)floor(x1); ++X) for (int Y = (int)floor(y0); Y <= (int)floor(y1); ++Y) { auto g = G.find(((uint64_t)(u32)X << 32) | (u32)Y); if (g == G.end()) continue; for (u32 j : g->second) { Pt& p = P[j]; if (p.draw == i) continue; double u = ((p.p.x - a.x) * (h.y - a.y) - (p.p.y - a.y) * (h.x - a.x)) / den, v = ((e.x - a.x) * (p.p.y - a.y) - (e.y - a.y) * (p.p.x - a.x)) / den; if (u < 0 || v < 0 || u + v > 1) continue; float z = a.z + u * (e.z - a.z) + v * (h.z - a.z); if (z <= p.p.z + .02) { if (z > p.under) { p.under = z; p.who = i; } } else if (z < p.over && earth(q.what)) p.over = z; } } } }
    ofstream f(out); for (size_t a = 0; a < P.size();) { size_t e = a; while (e < P.size() && P[e].draw == P[a].draw) ++e; u32 i = P[a].draw; double least = 1e9; int gap = 0, n = 0, low = 0; double deep = 1e9; V at = P[a].p; V bad = at; double badgap = 0; for (size_t j = a; j < e; ++j) { auto& p = P[j]; bool sunk = p.over < 1e8 && p.over - p.p.z < 30; double g = sunk ? -(p.over - p.p.z) : p.under > -1e8 ? p.p.z - p.under : 1e8; ++n; if (g < least) { least = g; at = p.p; } if (g < 1.2) ++low; if (g > .12 && g < 1.2) { ++gap; if (g > badgap) { badgap = g; bad = p.p; } } deep = min(deep, g); }
        int w = I[D[i].model].what; bool whole = least > .12, part = (w == HOUSE || w == THING) && gap > 0; if (whole || part || deep < -2.5) { snprintf(b, sizeof b, "%s\t%s\t%u\t%.2f\t%.2f\t%.2f\t%d\t%d\t%d\t%.3f\t%.2f\t%.2f\t%.2f\t%.2f\t%s\n", whole ? "floats" : part ? "partly" : "sunk", I[D[i].model].name.c_str(), i, D[i].c.x, D[i].c.y, D[i].c.z, n, low, gap, least, badgap, bad.x, bad.y, bad.z, P[a].who == ~0u ? "-" : I[D[P[a].who].model].name.c_str()); f << b; } a = e; }
}
int main(int n, char** a) {
    if (n < 4) return 1; DIR = a[1]; string what = a[2]; world(DIR + "/world.bin"); if (getenv("EYES_MB")) MOST = stoull(getenv("EYES_MB")) * 1000000;
    if (what == "see") { auto E = eyes(a[3]); ofstream f(a[4]); int T = atoi(a[5]); int N = getenv("EYES_N") ? atoi(getenv("EYES_N")) : 384; atomic<size_t> next{0}; mutex m; vector<thread> t; for (int k = 0; k < T; ++k) t.emplace_back([&] { Cube c(N); for (;;) { size_t i = next.fetch_add(1); if (i >= E.size()) return; string o; see(E[i], c, o); lock_guard<mutex> l(m); f << o; f.flush(); if (i % 100 == 0) { printf("%zu/%zu %.0f MB\n", i, E.size(), HAVE / 1e6); fflush(stdout); } } }); for (auto& q : t) q.join(); }
    else if (what == "way") way(a[3]); else if (what == "feet") feet(a[3]);
    else if (what == "room") { auto E = eyes(a[3]); ofstream f(a[4]); for (auto& e : E) { double t, up; V s = e.p; s.z += .35; if (!shoot(s, {0, 0, -1}, 6, t)) { f << "# " << e.name << " no floor\n"; continue; } V o{s.x, s.y, s.z - t}; map<pair<int, int>, V> seen; vector<pair<int, int>> q{{0, 0}}; seen[{0, 0}] = o; double st = e.drop; for (size_t i = 0; i < q.size() && q.size() < 60; ++i) { V c = seen[q[i]]; V w{c.x, c.y, c.z + 1.66}; if (!shoot(w, {0, 0, 1}, 9, up) && i) { continue; } f << "!" << e.name << "_" << i << " " << w.x << " " << w.y << " " << w.z << " 0\n"; const int dx[4] = {1, -1, 0, 0}, dy[4] = {0, 0, 1, -1}; for (int k = 0; k < 4; ++k) { auto z = make_pair(q[i].first + dx[k], q[i].second + dy[k]); if (seen.count(z)) continue; double r, l; bool shut = shoot(w, {double(dx[k]), double(dy[k]), 0}, st + .4, r) || shoot({w.x, w.y, w.z - 1.0}, {double(dx[k]), double(dy[k]), 0}, st + .3, r); if (shut) continue; V g{w.x + st * dx[k], w.y + st * dy[k], w.z}; if (!shoot(g, {0, 0, -1}, 3, l) || l < 1.) continue; if (!shoot(g, {0, 0, 1}, 9, up)) continue; g.z = g.z - l; seen[z] = g; q.push_back(z); } } } }
    else if (what == "pic") { V e{atof(a[3]), atof(a[4]), atof(a[5])}; int N = atoi(a[7]); Cube c(N); look(e, c, getenv("EYES_TREES") != nullptr); ofstream f(a[6], ios::binary); for (int k = 0; k < 6; ++k) for (int p = 0; p < N * N; ++p) { Px x = c.front[k][p], y = c.back[k][p]; float o[8] = {x.t, 0, 0, 0, -1, y.t, -1, 0}; if (x.t < 1e29) { V q = normal(x); if (dot(q, c.ray(k, p % N, p / N)) > 0) q = q * -1; o[1] = q.x; o[2] = q.y; o[3] = q.z; o[4] = D[x.draw].model; o[7] = x.part; } if (y.t < 1e29) o[6] = D[y.draw].model; f.write((char*)o, 32); } }
    return 0;
}
