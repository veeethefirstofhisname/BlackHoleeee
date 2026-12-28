// Where the story happens: story/places.txt names every place, thing, person and vehicle, this file turns each line into a point of the valley or a point in a vehicle.
//
//   name   kind   where   reach   [conditions] what it is | what the key E does   stop   new
//
//   kind    spot (go there), thing (use, look at, see), person (talk to), vehicle (get in), item (only the name of something that is carried; where is -)
//   where   x,y,z[,yaw]                       metres of the valley; +z counts from the ground (roofs, bridges and walls do not count as ground); yaw in degrees: 0 looks to +y, grows towards +x
//           rail:metre[:right,up[,yaw]]       on or beside the railway; right of the direction in which the metres grow (downhill), up from the top of the rails
//           road:east:metre[:right,up[,yaw]]  the same for a line of data/road_east.line; path: and lane: work alike
//           in:vehicle:x,y,z[,yaw]            in a vehicle: x right, y ahead, z up from its origin
//           at:name[:x,y,z[,yaw]]             where another entry is, moved by some metres
//   reach   how near one has to be, metres
//   [...]   the same conditions as in story.txt: a vehicle that is locked until somebody has its key
//   stop    a train has to stand here, driving past is not enough
//   new     the model still has to be built. planned=other: the room around it as well, nobody can get there yet; until then people are put to the other place
#pragma once
#include "gl_hull.h"
#include "gl_line.h"
#include "gl_story.h"

namespace gl {

enum class SpotKind : std::uint8_t { Spot, Thing, Person, Vehicle, Item };

struct Spot {
    std::string name; SpotKind kind = SpotKind::Spot;
    std::string in; V3 at;                             // in empty: a point of the valley. Otherwise the name of the vehicle and a point in it: x right, y ahead, z up
    double yaw = 0; bool turned = false;               // turned: a direction is known. Vehicles and persons look there, at a place to match the player has to look there. Radians; in a vehicle seen from the vehicle
    double reach = 2;
    std::string text, hint;                            // "the wheel of the iron door", "Turn the wheel"
    bool fresh = false, planned = false, stop = false; std::string instead;                      // instead: where people are put as long as it is planned only
    std::string line; double metre = 0;                // the line it was measured on ("rail", "road_east") and the metre
    std::vector<std::string> need;
};

/// a point in a vehicle (x right, y ahead, z up) as a point of the valley, and back
inline V3 from_ride(const Pose& p, const V3& q) { return p.at - p.left * q.x + p.forward * q.y + p.up * q.z; }
inline V3 to_ride(const Pose& p, const V3& w) { const V3 d = w - p.at; return {-dot(d, p.left), dot(d, p.forward), dot(d, p.up)}; }
/// the direction of a yaw, and the yaw of a direction
inline V3 yaw_forward(double yaw) { return {std::sin(yaw), std::cos(yaw), 0}; }
inline double yaw_of(const V3& d) { return std::atan2(d.x, d.y); }

class PlaceBook {
public:
    using Lines = std::function<const Line*(const std::string&)>;                     // "rail", "road_east", "path_trail", "lane_water": names of the files in data/ without .line
    std::vector<Spot> spots; std::vector<std::string> errors;

    /// reads places.txt. false: something was wrong (see errors); everything that could be read is there all the same. Without a solid world "+z" counts from height 0
    bool read(const std::string& text, const Lines& lines, const Hull* solid) {
        spots.clear(); errors.clear(); index.clear(); std::vector<std::string> later; std::istringstream f(text); std::string raw; int n = 0;
        while (std::getline(f, raw)) {
            ++n; const std::string l = trim(raw); if (l.empty() || l[0] == '#') continue; const std::string before = "places line " + std::to_string(n) + ": "; const auto w = words(l); Spot s; s.name = w[0];
            if (w.size() < 5) { errors.push_back(before + s.name + " needs a kind, a place, a reach and a text"); continue; }
            if (index.count(s.name)) { errors.push_back(before + "twice: " + s.name); continue; }
            static const char* const kinds[] = {"spot", "thing", "person", "vehicle", "item"}; int k = 0; while (k < 5 && w[1] != kinds[k]) ++k; if (k == 5) { errors.push_back(before + "what is a " + w[1]); continue; } s.kind = static_cast<SpotKind>(k);
            if (!number(w[3], s.reach) || s.reach < 0) { errors.push_back(before + "how near is " + w[3]); continue; }
            std::string wrong, other; if (s.kind != SpotKind::Item) wrong = where(s, w[2], lines, solid, other); if (!wrong.empty()) { errors.push_back(before + s.name + ": " + wrong); continue; }
            // the rest of the line: marks at the end (two blanks before them, so that a text can end with the word stop), conditions in front, what the key does behind |
            std::size_t b = 0; for (int i = 0; i < 4; ++i) { b = l.find_first_not_of(" \t", b); b = l.find_first_of(" \t", b); } std::string t = trim(l.substr(b));
            for (std::size_t e = 1; e > 0;) { e = std::max(t.rfind("  ") + 1, t.rfind('\t') + 1); if (!e) break; const auto m = words(t.substr(e)); for (const std::string& q : m) if (q != "new" && q != "stop" && q.compare(0, 8, "planned=") != 0) e = 0; if (!e) break; t = trim(t.substr(0, e)); for (const std::string& q : m) { if (q == "stop") s.stop = true; else s.fresh = true; if (q.size() > 8) { s.planned = true; s.instead = q.substr(8); } } }
            if (t[0] == '[') { const std::size_t e = t.find(']'); if (e == std::string::npos) { errors.push_back(before + s.name + ": [ without ]"); continue; } s.need = words(t.substr(1, e - 1)); t = trim(t.substr(e + 1)); }
            const std::size_t bar = t.find('|'); if (bar != std::string::npos) { s.hint = trim(t.substr(bar + 1)); t = trim(t.substr(0, bar)); } s.text = t; if (s.text.empty()) { errors.push_back(before + s.name + " without a text"); continue; }
            if (s.hint.empty() && s.kind != SpotKind::Spot && s.kind != SpotKind::Item) s.hint = (s.kind == SpotKind::Person ? "Talk to " : s.kind == SpotKind::Vehicle ? "Get into " : "Look at ") + s.text.substr(0, s.text.find(','));
            index[s.name] = spots.size(); spots.push_back(s); later.push_back(other);
        }
        // places that lean on another entry: that one may come later in the file and may lean on a third one
        std::vector<char> ready(spots.size()); for (std::size_t i = 0; i < spots.size(); ++i) ready[i] = later[i].empty();
        for (bool more = true; more;) { more = false; for (std::size_t i = 0; i < spots.size(); ++i) { if (ready[i]) continue; const auto o = index.find(later[i]); if (o == index.end()) { errors.push_back("places: " + spots[i].name + " is at " + later[i] + ", which is not there"); ready[i] = 1; continue; } if (!ready[o->second]) continue; Spot& s = spots[i]; const Spot& q = spots[o->second]; s.at += q.at; s.in = q.in; if (!s.turned) { s.yaw = q.yaw; s.turned = q.turned; } if (s.line.empty()) { s.line = q.line; s.metre = q.metre; } ready[i] = 1; more = true; } }
        for (std::size_t i = 0; i < spots.size(); ++i) if (!ready[i]) errors.push_back("places: " + spots[i].name + " and " + later[i] + " lean on each other");
        for (const Spot& s : spots) if (s.planned) { const Spot* o = find(s.instead); if (!o || o->planned) errors.push_back("places: " + s.name + " is planned, and " + s.instead + " is no place for the time until then"); }
        for (const Spot& s : spots) if (!s.in.empty() && s.in != "loco" && s.in.compare(0, 6, "coach_") != 0) { const Spot* v = find(s.in); if (!v || v->kind != SpotKind::Vehicle) errors.push_back("places: " + s.name + " is in " + s.in + ", which is no vehicle"); }
        return errors.empty();
    }
    const Spot* find(const std::string& name) const { const auto i = index.find(name); return i == index.end() ? nullptr : &spots[i->second]; }

    /// height of the ground seen from above. Roofs, bridges, walls and landing stages are not the ground
    static bool land(const Hull& h, double x, double y, double& z) {
        double top = 6000; for (int i = 0; i < 200; ++i) { const Touch t = h.down({x, y, top}, top + 1000); if (!t.ok) return false; if (t.kind != Ground::Wood && t.kind != Ground::Stone && t.kind != Ground::Metal) { z = t.at.z; return true; } top = t.at.z - .01; } return false;
    }

    /// a free place on foot at or near a point: ground under the feet, room for the body, nothing between it and the point. i: people who come together stand side by side, 0 is the first
    static bool stand(const Hull& h, const V3& at, int i, V3& feet, double far = 3) {
        const Touch roof = h.ray(at + V3(0, 0, .02), {0, 0, 1}, 1.5), under = h.down(at + V3(0, 0, .02), 4); const bool gallery = roof.ok && under.ok && roof.t + under.t > 1.7; const double high = roof.ok ? clamp(roof.t - .1, .1, 1.2) : 1.2;      // a low room in which one can stand: the search has to begin below its ceiling, not on its roof
        std::vector<V3> taken; for (double r = 0; r <= far + 1e-9; r += .4) { const int n = r < .1 ? 1 : static_cast<int>(std::ceil(2 * kPi * r / .5)); for (int k = 0; k < n; ++k) {
            const double a = 2 * kPi * k / n + r; const V3 p = at + V3(std::cos(a) * r, std::sin(a) * r, 0); Touch t = h.down(p + V3(0, 0, 1.2), 4.2); const bool low = gallery && t.ok && t.at.z > at.z + .3; if (low) t = h.down(p + V3(0, 0, high), high + 3); if (!t.ok || t.n.z < .77 || t.t < .02) continue; bool ok = true;
            for (const V3& q : taken) ok = ok && std::hypot(q.x - t.at.x, q.y - t.at.y) > .7; if (!ok) continue; for (int e = 0; e < 6 && ok; ++e) { const Touch u = h.down(t.at + V3(std::cos(e * kPi / 3) * .2, std::sin(e * kPi / 3) * .2, .5), 1.1); ok = u.ok; }          // no edge under one foot
            if (ok) h.touching(t.at + V3(0, 0, .72), t.at + V3(0, 0, 1.52), .27, [&](const V3&, const V3&, const V3&, Ground) { ok = false; });
            if (ok && r > .1) ok = h.free(at + V3(0, 0, low ? high : std::max(t.at.z - at.z, 0.) + 1.2), t.at + V3(0, 0, 1.2)); if (!ok) continue; taken.push_back(t.at); if (static_cast<int>(taken.size()) > i) { feet = t.at; return true; } } }
        return false;
    }

private:
    std::map<std::string, std::size_t> index;
    static bool number(const std::string& s, double& v) { if (s.empty()) return false; char* e = nullptr; v = std::strtod(s.c_str(), &e); return *e == 0 && std::isfinite(v); }
    /// "a,b,c" or "a,b,c,yaw"; up says that c began with a plus. Two numbers and a yaw for places beside a line
    static bool numbers(const std::string& s, std::size_t least, std::vector<double>& v, bool& up) { v.clear(); up = false; for (const std::string& q : split(s, ',')) { double x = 0; if (!number(q, x)) return false; if (v.size() == 2 && q[0] == '+') up = true; v.push_back(x); } return v.size() == least || v.size() == least + 1; }
    static std::string where(Spot& s, const std::string& w, const Lines& lines, const Hull* solid, std::string& other) {
        const auto p = split(w, ':'); std::vector<double> v; bool up = false; const auto look = [&](double degrees) { s.yaw = degrees * kPi / 180; s.turned = true; };
        if (p[0] == "rail" || p[0] == "siding" || p[0] == "road" || p[0] == "path" || p[0] == "lane") {
            const std::size_t i = p[0] == "rail" || p[0] == "siding" ? 1 : 2; if (p.size() < i + 1 || p.size() > i + 2) return "cannot read " + w; s.line = i == 1 ? p[0] : p[0] + "_" + p[1]; const Line* l = lines ? lines(s.line) : nullptr; if (!l || l->empty()) return "there is no line " + s.line;
            if (!number(p[i], s.metre)) return "which metre is " + p[i]; if (s.metre < l->begin() || s.metre > l->end()) return s.line + " goes from " + std::to_string(static_cast<int>(l->begin())) + " to " + std::to_string(static_cast<int>(l->end()));
            const Pose q = l->pose(s.metre); s.at = q.at; s.yaw = yaw_of(q.forward); s.turned = true; if (p.size() == i + 2) { if (!numbers(p[i + 1], 2, v, up)) return "cannot read " + p[i + 1]; s.at = q.at - q.left * v[0] + V3(0, 0, v[1]); if (v.size() > 2) look(v[2]); } return "";
        }
        if (p[0] == "in") { if (p.size() != 3 || p[1].empty() || !numbers(p[2], 3, v, up)) return "cannot read " + w; s.in = p[1]; s.at = {v[0], v[1], v[2]}; if (v.size() > 3) look(v[3]); return ""; }
        if (p[0] == "at") { if (p.size() < 2 || p.size() > 3 || p[1].empty()) return "cannot read " + w; other = p[1]; if (p.size() == 3) { if (!numbers(p[2], 3, v, up)) return "cannot read " + p[2]; s.at = {v[0], v[1], v[2]}; if (v.size() > 3) look(v[3]); } return ""; }
        if (p.size() != 1 || !numbers(p[0], 3, v, up)) return "cannot read " + w;
        s.at = {v[0], v[1], v[2]}; if (v.size() > 3) look(v[3]); if (up && solid) { double z = 0; if (!land(*solid, v[0], v[1], z)) return "no ground at " + w; s.at.z += z; } return "";
    }
};

}  // namespace gl
