// What stands where in the valley and never moves: models, their places, lamps. The file data/world.bin is made by tool/world_data.py, its format stands in unreal/DESIGN.md (section 4).
// Only read and passed on to the engine: feet and wheels do not need it, they have the solid world of gl_hull.h.
#pragma once
#include "gl_math.h"
#include "gl_xz.h"

namespace gl {

enum class What : std::uint8_t { Land, Rock, FarLand, Road, Bridge, Track, Wall, Tunnel, Stone, House, Thing, Tree, Bush, Wood, FarWood, Stream, Lake, Fall, Spray };
constexpr std::size_t kWhats = 19;
inline const char* what_name(What w) { static const char* const n[kWhats] = {"land", "rock", "far land", "road", "bridge", "track", "wall", "tunnel", "stone", "house", "thing", "tree", "bush", "wood", "far wood", "stream", "lake", "fall", "spray"}; const auto i = static_cast<std::size_t>(w); return i < kWhats ? n[i] : "?"; }

/// kind: 0 solid, 1 glass, 2 water, 3 spray. radius around at. far: not drawn beyond, 0 = always. The same name can come twice (a piece of forest near and far): the number counts, not the name
struct WorldModel { std::string name; std::uint8_t kind = 0; What what = What::Land; bool shadow = true; float radius = 0, far = 0; V3 at; };

/// copies of one model: 12 numbers each, 3 rows of 4, metres. The points of a model are seen from at, so a point p of the file stands at M * (p + at)
struct WorldGroup {
    std::uint32_t model = 0, count = 0; std::vector<float> m;
    V3 put(std::size_t i, const V3& p) const { const float* k = m.data() + 12 * i; return {k[0] * p.x + k[1] * p.y + k[2] * p.z + k[3], k[4] * p.x + k[5] * p.y + k[6] * p.z + k[7], k[8] * p.x + k[9] * p.y + k[10] * p.z + k[11]}; }
};

/// a lamp that never moves. to: direction in which it shines (length 1). inner, outer: half the angle of the cone, outer 0 = all around. Colour linear
struct WorldLamp { V3 at, to{0, 0, -1}; float r = 1, g = 1, b = 1, lumen = 0, reach = 0, inner = 0, outer = 0, size = 0; bool dark_only = false; };

struct WorldList {
    std::vector<WorldModel> models; std::vector<WorldGroup> groups; std::vector<WorldLamp> lamps;

    /// adds a file to the list; several files one after the other are allowed. A broken file changes nothing and gives false
    bool read(const std::vector<std::uint8_t>& packed) {
        std::vector<std::uint8_t> d; if (packed.empty() || !unxz(packed.data(), packed.size(), d)) return false;
        std::size_t at = 0; bool ok = true; const auto left = [&] { return d.size() - at; }; const auto get = [&](void* to, std::size_t n) { if (!ok || left() < n) { ok = false; std::memset(to, 0, n); return; } std::memcpy(to, d.data() + at, n); at += n; };
        char tag[4]; get(tag, 4); if (!ok || std::memcmp(tag, "GLW1", 4) != 0) return false;
        std::vector<WorldModel> M; std::vector<WorldGroup> G; std::vector<WorldLamp> L; const auto base = static_cast<std::uint32_t>(models.size()); std::uint32_t n = 0;
        get(&n, 4); if (!ok || n > left() / 38) return false; M.reserve(n);                                              // 38: bytes of a model without its name, so a broken number cannot ask for all memory
        for (std::uint32_t i = 0; i < n && ok; ++i) {
            WorldModel q; std::uint16_t l = 0; std::uint8_t b[4]; double p[3]; get(&l, 2); if (!ok || left() < l) return false; q.name.assign(reinterpret_cast<const char*>(d.data()) + at, l); at += l;
            get(b, 4); get(&q.radius, 4); get(&q.far, 4); get(p, 24); if (!ok || b[0] > 3 || b[1] >= kWhats || q.name.empty()) return false; q.kind = b[0]; q.what = static_cast<What>(b[1]); q.shadow = b[2] != 0; q.at = {p[0], p[1], p[2]}; M.push_back(std::move(q));
        }
        get(&n, 4); if (!ok || n > left() / 8) return false; G.reserve(n);
        for (std::uint32_t i = 0; i < n && ok; ++i) { WorldGroup g; get(&g.model, 4); get(&g.count, 4); if (!ok || g.model >= M.size() || g.count > left() / 48) return false; g.m.resize(static_cast<std::size_t>(g.count) * 12); if (g.count) get(g.m.data(), g.m.size() * 4); g.model += base; G.push_back(std::move(g)); }
        get(&n, 4); if (!ok || n > left() / 64) return false; L.reserve(n);
        for (std::uint32_t i = 0; i < n && ok; ++i) { float f[16]; get(f, 64); WorldLamp q; q.at = {f[0], f[1], f[2]}; q.to = {f[3], f[4], f[5]}; q.r = f[6]; q.g = f[7]; q.b = f[8]; q.lumen = f[9]; q.reach = f[10]; q.inner = f[11]; q.outer = f[12]; q.size = f[13]; q.dark_only = f[14] > .5f; L.push_back(q); }
        if (!ok || at != d.size()) return false;
        models.insert(models.end(), std::make_move_iterator(M.begin()), std::make_move_iterator(M.end())); groups.insert(groups.end(), std::make_move_iterator(G.begin()), std::make_move_iterator(G.end())); lamps.insert(lamps.end(), L.begin(), L.end()); return true;
    }
    std::size_t things() const { std::size_t n = 0; for (const auto& g : groups) n += g.count; return n; }
};

}  // namespace gl
