// A body that meets the solid world: cars against walls and trees, boats against the shore, cars against each other.
// The body is made of some balls. Steps of a few milliseconds; the places nearby are looked up once for many steps.
#pragma once
#include "gl_hull.h"

namespace gl {

struct Ball { V3 at; double r = .25; };                            // seen from the centre of mass: forward, left, up

/// everything solid around a body
struct Nearby {
    const Hull* h = nullptr; std::vector<std::uint32_t> list; std::vector<Post> trunks;
    void gather(const Hull& hull, const V3& at, double r) { h = &hull; hull.gather(at - V3(r, r, r), at + V3(r, r, r), list); trunks.clear(); hull.posts_near(at.x, at.y, r, [&](const Post& p) { trunks.push_back(p); }); }
    Touch ray(const V3& from, const V3& d, double far) const { Touch best; best.t = far; const V3 e = from + d * far; for (const std::uint32_t i : list) { const Place& q = h->places[i]; if (std::min(from.x, e.x) > q.hi.x || std::max(from.x, e.x) < q.lo.x || std::min(from.y, e.y) > q.hi.y || std::max(from.y, e.y) < q.lo.y || std::min(from.z, e.z) > q.hi.z || std::max(from.z, e.z) < q.lo.z) continue; h->hit(i, from, d, best); } return best; }
    template <class F> void ball(const V3& c, double r, F&& use) const {
        for (const std::uint32_t i : list) h->touch(i, c, c, r, use);
        for (const Post& t : trunks) { V3 d(c.x - t.x, c.y - t.y, 0); const double e = length(d); if (e > r + t.r || c.z < t.z - .3 || c.z > t.z + t.h) continue; d = e > 1e-6 ? d / e : V3(1, 0, 0); use(c, V3(t.x + d.x * t.r, t.y + d.y * t.r, c.z), d, Ground::Wood); }
    }
};

/// a big box that moves: another car, a coach. mass 0: nothing can push it
struct MovingBox { int id = -1; Pose at; V3 half; mutable V3 speed; V3 spin; double mass = 0; };      // half: right, ahead, up

/// the hardest blow of a step
struct Blow { double speed = 0; V3 at, n; Ground kind = Ground::Rock; int id = -1; };

struct Crash {
    double mass = 1500; V3 inertia{600, 2400, 2700}; double slide = .42, bounce = .12;      // slide: friction between body and wall
    std::vector<Ball> balls; Blow blow; struct Push { int id; V3 at, impulse; }; std::vector<Push> pushes;      // what the other bodies feel

    void step(Body& b, const Nearby& w, const std::vector<MovingBox>& boxes) {
        const auto lazy = [&](const V3& v) { const V3 q = b.turn.back(v); return b.turn.turn({q.x / inertia.x, q.y / inertia.y, q.z / inertia.z}); };
        const auto meet = [&](const V3& p, const V3& n, double deep, const V3& other, double other_mass, Ground kind, int id) {
            const V3 r = p - b.at, v = b.speed + cross(b.spin, r) - other; const double vn = dot(v, n); const auto K = [&](const V3& a) { const V3 c = cross(r, a); return 1 / mass + dot(cross(lazy(c), r), a) + (other_mass > 0 ? 1.7 / other_mass : 0); };
            if (vn < 0) { double j = -(1 + (vn < -1.5 ? bounce : 0)) * vn / K(n); const V3 along = v - n * vn; const double s = length(along); V3 J = n * j; if (s > 1e-4) { const V3 t = along / s; J -= t * std::min(slide * j, s / K(t)); } b.speed += J / mass; b.spin += lazy(cross(r, J)); if (other_mass > 0) pushes.push_back({id, p, -J}); if (-vn > blow.speed) blow = {-vn, p, n, kind, id}; }
            b.at += n * (std::max(deep - .004, 0.) * (other_mass > 0 ? .3 : .5));
        };
        for (const Ball& q : balls) {
            for (int k = 0; k < 2; ++k) {
                const V3 c = b.at + b.turn.turn(q.at); double most = 1e-3; V3 at, n; Ground kind = Ground::Rock;
                w.ball(c, q.r, [&](const V3&, const V3& on, const V3& face, Ground g) { V3 d = c - on; double e = length(d); if (e < 1e-6) { d = dot(b.speed, face) <= 0 ? face : -face; e = 0; } else d = d / e; if (q.r - e > most) { most = q.r - e; at = on; n = d; kind = g; } });
                if (most <= 1e-3) break; meet(at, n, most, V3(), 0, kind, -1);
            }
            const V3 c = b.at + b.turn.turn(q.at);
            for (const MovingBox& m : boxes) {
                const V3 d = c - m.at.at; const double x = -dot(d, m.at.left), y = dot(d, m.at.forward), z = dot(d, m.at.up); if (std::abs(x) > m.half.x + q.r || std::abs(y) > m.half.y + q.r || std::abs(z) > m.half.z + q.r) continue;
                V3 o(clamp(x, -m.half.x, m.half.x), clamp(y, -m.half.y, m.half.y), clamp(z, -m.half.z, m.half.z)), l(x - o.x, y - o.y, z - o.z); double e = length(l), deep;
                if (e > 1e-6) { if (e > q.r) continue; l = l / e; deep = q.r - e; } else { const double ax = m.half.x - std::abs(x), ay = m.half.y - std::abs(y); if (ax < ay) { l = V3(x < 0 ? -1 : 1, 0, 0); deep = ax + q.r; } else { l = V3(0, y < 0 ? -1 : 1, 0); deep = ay + q.r; } }
                const V3 n = -m.at.left * l.x + m.at.forward * l.y + m.at.up * l.z, p = c - n * q.r; const std::size_t before = pushes.size(); meet(p, n, std::min(deep, .5), m.speed + cross(m.spin, p - m.at.at), m.mass, Ground::Metal, m.id); if (pushes.size() > before) m.speed += pushes.back().impulse / m.mass;                    // the other one gives way at once, or it would be a wall until its own next step
               
            }
        }
    }
};

}  // namespace gl
