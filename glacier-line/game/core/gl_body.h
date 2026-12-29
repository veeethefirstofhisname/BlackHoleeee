// From what a person does to the place and the turn of every bone: weight, delay, small things. The movements come from data/moves.bin (recorded from real people);
// until a movement is there, one made by formula stands in for it, so this works without any file.
//
//   body::Moves moves; moves.read(bytes of moves.bin);  body::Rig rig = body::Rig::from(people["mira"]);      once
//   body::Person who(rig, seed);                                                                               one for each person
//   who.step(moves, ask, dt);  who.pose.at[b], who.pose.turn[b]                                                each picture
//
// Person space: metres, x to the person's right, y ahead, z up, zero on the ground between the feet; the engine puts it at ask.at with ask.yaw. turn[b] takes the bone from
// the rest pose to now (tool/PEOPLE.md, section 2). In person space a turn about +x lifts what looks ahead, about +y leans to the right, about -z turns to the right.
// Sitting and driving: ask.at is the place on the floor under the hips, as the seats of gl_rides.h have it.
#pragma once
#include "gl_json.h"
#include "gl_trail.h"

namespace gl {
namespace body {

// ---------------------------------------------------------------------------------------------------------------- bones
/// the left side and the right side lie behind each other in the same order: bone + kSide is the same bone of the right side
enum Bone : int {
    b_root, b_pelvis, b_spine_01, b_spine_02, b_spine_03, b_spine_04, b_spine_05, b_neck_01, b_neck_02, b_head, b_jaw, b_tongue, b_lip_up, b_lip_low,
    b_eye, b_lid_up, b_lid_low, b_brow_in, b_brow_out, b_cheek, b_lip_corner,
    b_clavicle, b_shoulder_half, b_upperarm, b_upperarm_twist_01, b_elbow_half, b_lowerarm, b_lowerarm_twist_01, b_lowerarm_twist_02, b_hand,
    b_thumb_01, b_thumb_02, b_thumb_03, b_index_metacarpal, b_index_01, b_index_02, b_index_03, b_middle_metacarpal, b_middle_01, b_middle_02, b_middle_03,
    b_ring_metacarpal, b_ring_01, b_ring_02, b_ring_03, b_pinky_metacarpal, b_pinky_01, b_pinky_02, b_pinky_03,
    b_thigh, b_hip_half, b_thigh_twist_01, b_knee_half, b_calf, b_calf_twist_01, b_foot, b_ball, b_right
};
constexpr int kSide = b_right - b_eye, kBones = b_right + kSide, kCore = 25;

struct BoneSheet { const char* name; int parent; };
inline const std::array<BoneSheet, b_right>& bone_sheet() {
    static const std::array<BoneSheet, b_right> s{{{"root", -1}, {"pelvis", b_root}, {"spine_01", b_pelvis}, {"spine_02", b_spine_01}, {"spine_03", b_spine_02}, {"spine_04", b_spine_03}, {"spine_05", b_spine_04}, {"neck_01", b_spine_05}, {"neck_02", b_neck_01}, {"head", b_neck_02},
        {"jaw", b_head}, {"tongue", b_jaw}, {"lip_up", b_head}, {"lip_low", b_jaw}, {"eye", b_head}, {"lid_up", b_head}, {"lid_low", b_head}, {"brow_in", b_head}, {"brow_out", b_head}, {"cheek", b_head}, {"lip_corner", b_head},
        {"clavicle", b_spine_05}, {"shoulder_half", b_clavicle}, {"upperarm", b_clavicle}, {"upperarm_twist_01", b_upperarm}, {"elbow_half", b_upperarm}, {"lowerarm", b_upperarm}, {"lowerarm_twist_01", b_lowerarm}, {"lowerarm_twist_02", b_lowerarm}, {"hand", b_lowerarm},
        {"thumb_01", b_hand}, {"thumb_02", b_thumb_01}, {"thumb_03", b_thumb_02}, {"index_metacarpal", b_hand}, {"index_01", b_index_metacarpal}, {"index_02", b_index_01}, {"index_03", b_index_02}, {"middle_metacarpal", b_hand}, {"middle_01", b_middle_metacarpal}, {"middle_02", b_middle_01}, {"middle_03", b_middle_02},
        {"ring_metacarpal", b_hand}, {"ring_01", b_ring_metacarpal}, {"ring_02", b_ring_01}, {"ring_03", b_ring_02}, {"pinky_metacarpal", b_hand}, {"pinky_01", b_pinky_metacarpal}, {"pinky_02", b_pinky_01}, {"pinky_03", b_pinky_02},
        {"thigh", b_pelvis}, {"hip_half", b_pelvis}, {"thigh_twist_01", b_thigh}, {"knee_half", b_thigh}, {"calf", b_thigh}, {"calf_twist_01", b_calf}, {"foot", b_calf}, {"ball", b_foot}}};
    return s;
}
inline int parent_of(int b) { const bool r = b >= b_right; const int p = bone_sheet()[static_cast<std::size_t>(r ? b - kSide : b)].parent; return r && p >= b_eye ? p + kSide : p; }
inline std::string bone_name(int b) { const bool r = b >= b_right; const std::string n = bone_sheet()[static_cast<std::size_t>(r ? b - kSide : b)].name; return b < b_eye ? n : n + (r ? "_r" : "_l"); }
inline int bone_number(const std::string& n) { for (int b = 0; b < kBones; ++b) if (bone_name(b) == n) return b; return -1; }
/// the bones that a recorded movement knows; everything else is added here
inline const std::array<int, kCore>& core_bones() {
    static const std::array<int, kCore> c{{b_pelvis, b_spine_01, b_spine_02, b_spine_03, b_spine_04, b_spine_05, b_neck_01, b_neck_02, b_head, b_clavicle, b_upperarm, b_lowerarm, b_hand, b_thigh, b_calf, b_foot, b_ball,
        b_clavicle + kSide, b_upperarm + kSide, b_lowerarm + kSide, b_hand + kSide, b_thigh + kSide, b_calf + kSide, b_foot + kSide, b_ball + kSide}};
    return c;
}
enum Core : int { c_pelvis, c_spine_01, c_spine_02, c_spine_03, c_spine_04, c_spine_05, c_neck_01, c_neck_02, c_head, c_clavicle, c_upperarm, c_lowerarm, c_hand, c_thigh, c_calf, c_foot, c_ball, c_side = 8 };

// ---------------------------------------------------------------------------------------------------------------- turns
inline Quat inv(const Quat& q) { return {q.w, -q.x, -q.y, -q.z}; }
inline Quat rx(double a) { return {std::cos(a / 2), std::sin(a / 2), 0, 0}; }
inline Quat ry(double a) { return {std::cos(a / 2), 0, std::sin(a / 2), 0}; }
inline Quat rz(double a) { return {std::cos(a / 2), 0, 0, std::sin(a / 2)}; }
/// a turn as axis times angle, and back
inline V3 log_of(Quat q) { if (q.w < 0) q = {-q.w, -q.x, -q.y, -q.z}; const V3 v(q.x, q.y, q.z); const double n = length(v); return n < 1e-9 ? v * 2.0 : v * (2 * std::atan2(n, q.w) / n); }
inline Quat turn_of(const V3& v) { const double n = length(v); if (n < 1e-9) return Quat{1, v.x / 2, v.y / 2, v.z / 2}; const double s = std::sin(n / 2) / n; return {std::cos(n / 2), v.x * s, v.y * s, v.z * s}; }
inline Quat part_of(const Quat& q, double k) { return turn_of(log_of(q) * k); }
inline double angle_of(const Quat& q) { return length(log_of(q)); }
/// the shortest turn from one direction to another
inline Quat between(const V3& a, const V3& b) {
    const V3 u = unit(a), v = unit(b); const double c = dot(u, v); if (c < -.99999) { const V3 n = std::abs(u.x) < .8 ? cross(u, V3(1, 0, 0)) : cross(u, V3(0, 1, 0)); return Quat::about(n, kPi); }
    const V3 n = cross(u, v); Quat q{1 + c, n.x, n.y, n.z}; q.tidy(); return q;
}
/// the part of a turn that goes round this axis (q = swing * twist)
inline Quat twist_of(const Quat& q, const V3& axis) { const double p = q.x * axis.x + q.y * axis.y + q.z * axis.z; Quat t{q.w, axis.x * p, axis.y * p, axis.z * p}; const double n = std::sqrt(t.w * t.w + p * p); if (n < 1e-9) return {}; t.tidy(); return t.w < 0 ? Quat{-t.w, -t.x, -t.y, -t.z} : t; }
inline double wrap(double a) { return std::remainder(a, 2 * kPi); }
inline double yaw_of_turn(const Quat& q) { const V3 f = q.turn({0, 1, 0}); return std::atan2(f.x, f.y); }                 // grows to the right
/// yaw to the right and pitch up of a direction, and back
inline double dir_yaw(const V3& d) { return std::atan2(d.x, d.y); }
inline double dir_pitch(const V3& d) { return std::atan2(d.z, std::sqrt(d.x * d.x + d.y * d.y)); }
inline V3 dir_of(double yaw, double pitch) { return {std::sin(yaw) * std::cos(pitch), std::cos(yaw) * std::cos(pitch), std::sin(pitch)}; }

/// goes to its goal like a mass on a spring that never swings over; w: how fast (1/s)
struct Soft { double x = 0, v = 0; void set(double q) { x = q; v = 0; } void go(double goal, double w, double dt) { const double e = std::exp(-w * dt), d = x - goal, k = v + w * d; x = goal + (d + k * dt) * e; v = (v - w * k * dt) * e; } };
struct Soft3 { V3 x, v; void set(const V3& q) { x = q; v = V3(); } void go(const V3& goal, double w, double dt) { const double e = std::exp(-w * dt); const V3 d = x - goal, k = v + d * w; x = goal + (d + k * dt) * e; v = (v - k * (w * dt)) * e; } };

/// a turn that would jump goes over to its new value instead; most: radians a second that still are no jump
struct Easy { Soft3 off; Quat shown; bool any = false; Quat go(const Quat& q, double most, double w, double dt) { off.go(V3(), w, dt); Quat o = turn_of(off.x) * q; if (any && angle_of(o * inv(shown)) > most * dt) { off.x = log_of(shown * inv(q)); off.v = V3(); o = shown; } any = true; shown = o; return o; } };

/// random numbers that belong to one person: the same seed always gives the same life
struct Dice { std::uint32_t seed = 1, n = 0; double operator()() { return square_random(seed, ++n); } double in(double a, double b) { return lerp(a, b, (*this)()); } };
/// a number between -1 and 1 that wanders softly; rate: how often per second it turns round
inline double wander(std::uint32_t seed, std::uint32_t k, double t) { const double f = std::floor(t); const auto i = static_cast<std::uint32_t>(static_cast<std::int64_t>(f)); const double u = t - f, a = square_random(seed ^ (k * 7919u), i), b = square_random(seed ^ (k * 7919u), i + 1); return 2 * lerp(a, b, u * u * u * (u * (u * 6 - 15) + 10)) - 1; }

// ---------------------------------------------------------------------------------------------------------------- the body at rest
struct Rig {
    std::array<V3, kBones> at; double height = 1.75, age = 35, seat = .10; bool woman = false; double arms_out = 0;           // arms_out: how much further (radians) the arms hang away from a broad body or a thick jacket; seat: how high the pelvis is above what one sits on
    double lid = .52;                                                                                    // how far (radians) the upper lid turns about the middle of the eye until it is closed
    // found by prepare()
    std::array<double, 2> thigh{}, calf{}, upper{}, lower{}; std::array<V3, 2> palm, ahead, inner, knuckles, heel, ball; double hips = .93, face = 1;                   // palm: what the hand holds, seen from the hand bone; ahead, inner, knuckles: along the fingers, out of the palm, from little finger to forefinger
    std::array<double, kBones> along{};                                                                  // twist bones: how far down the limb they sit, 0 to 1

    V3 bone(int child, int from) const { return at[static_cast<std::size_t>(child)] - at[static_cast<std::size_t>(from)]; }
    void prepare() {
        for (int s = 0; s < 2; ++s) {
            const int d = s * kSide; const std::size_t i = static_cast<std::size_t>(s); thigh[i] = length(bone(b_calf + d, b_thigh + d)); calf[i] = length(bone(b_foot + d, b_calf + d)); upper[i] = length(bone(b_lowerarm + d, b_upperarm + d)); lower[i] = length(bone(b_hand + d, b_lowerarm + d));
            ahead[i] = unit(bone(b_middle_01 + d, b_hand + d)); V3 k = bone(b_index_01 + d, b_pinky_01 + d); k = unit(k - ahead[i] * dot(k, ahead[i])); knuckles[i] = k; V3 n = cross(ahead[i], k); if (n.x * (s ? -1 : 1) < 0) n = -n; inner[i] = n;
            const double L = length(bone(b_middle_01 + d, b_hand + d)); palm[i] = ahead[i] * (.86 * L) + n * (.27 * L); const V3 a = at[static_cast<std::size_t>(b_foot + d)], b = at[static_cast<std::size_t>(b_ball + d)]; heel[i] = V3(a.x, a.y - .30 * length(V3(b.x - a.x, b.y - a.y, 0)), 0) - a; ball[i] = V3(b.x, b.y, 0) - a;
            static const std::array<std::array<int, 3>, 5> limbs{{{{b_upperarm_twist_01, b_upperarm, b_lowerarm}}, {{b_lowerarm_twist_01, b_lowerarm, b_hand}}, {{b_lowerarm_twist_02, b_lowerarm, b_hand}}, {{b_thigh_twist_01, b_thigh, b_calf}}, {{b_calf_twist_01, b_calf, b_foot}}}}; for (const auto& t : limbs) { const V3 q = bone(t[2] + d, t[1] + d); along[static_cast<std::size_t>(t[0] + d)] = clamp(dot(bone(t[0] + d, t[1] + d), q) / std::max(dot(q, q), 1e-9), 0, 1); }
        }
        hips = std::max(.2, at[b_pelvis].z); face = clamp(length(bone(b_eye + kSide, b_eye)) / .062, .5, 1.5);
    }
    /// somebody of middle build
    static Rig make(double tall = 1.75) {
        Rig r; r.height = tall; const double k = tall / 1.75; auto& a = r.at; const auto put = [&](int b, double x, double y, double z) { a[static_cast<std::size_t>(b)] = V3(x, y, z); };
        put(b_root, 0, 0, 0); put(b_pelvis, 0, -.005, .945); put(b_spine_01, 0, -.02, 1.00); put(b_spine_02, 0, -.022, 1.07); put(b_spine_03, 0, -.018, 1.14); put(b_spine_04, 0, -.018, 1.225); put(b_spine_05, 0, -.022, 1.32); put(b_neck_01, 0, -.018, 1.470); put(b_neck_02, 0, -.004, 1.528); put(b_head, 0, .012, 1.590);
        const V3 h = a[b_head]; const auto face_ = [&](int b, double x, double y, double z) { put(b, h.x + x, h.y + y, h.z + z); }; face_(b_jaw, 0, .013, .007); face_(b_tongue, 0, .055, -.045); face_(b_lip_up, 0, .110, -.0145); face_(b_lip_low, 0, .108, -.031);
        for (int s = 0; s < 2; ++s) {
            const double q = s ? 1 : -1; const int d = s * kSide; face_(b_eye + d, q * .031, .077, .041); face_(b_lid_up + d, q * .031, .077, .041); face_(b_lid_low + d, q * .031, .077, .041); face_(b_brow_in + d, q * .016, .103, .063); face_(b_brow_out + d, q * .045, .088, .060); face_(b_cheek + d, q * .049, .084, 0); face_(b_lip_corner + d, q * .025, .097, -.0235);
            put(b_clavicle + d, q * .022, .005, 1.435); const V3 sh(q * .178, -.018, 1.415); const V3 u(q * .5, 0, -.8660254), f = Quat::about(cross(u, V3(0, 1, 0)), .2094).turn(u); const V3 el = sh + u * .285, wr = el + f * .255; const auto set = [&](int b, const V3& p) { a[static_cast<std::size_t>(b + d)] = p; };
            set(b_shoulder_half, sh); set(b_upperarm, sh); set(b_upperarm_twist_01, sh + u * .142); set(b_elbow_half, el); set(b_lowerarm, el); set(b_lowerarm_twist_02, el + f * .085); set(b_lowerarm_twist_01, el + f * .170); set(b_hand, wr);
            const V3 k1 = unit(V3(0, 1, 0) - f * f.y); V3 n = cross(f, k1); if (n.x * q > 0) n = -n; const auto go = [&](int b, double out, double len, double l1, double l2, double meta) { const V3 base = wr + f * len + k1 * out; set(b, wr + f * .022 + k1 * (out * .6)); set(b + 1, base); (void)meta; const V3 ax = cross(f, n); const V3 d1 = Quat::about(ax, .30).turn(f), d2 = Quat::about(ax, .70).turn(f); set(b + 2, base + d1 * l1); set(b + 3, base + d1 * l1 + d2 * l2); };
            go(b_index_metacarpal, .027, .092, .043, .025, 0); go(b_middle_metacarpal, .006, .095, .047, .029, 0); go(b_ring_metacarpal, -.014, .089, .043, .027, 0); go(b_pinky_metacarpal, -.032, .080, .034, .020, 0); const V3 th = unit(f * .75 + k1 * .58 + n * .32); set(b_thumb_01, wr + f * .024 + k1 * .026 + n * .010); set(b_thumb_02, a[static_cast<std::size_t>(b_thumb_01 + d)] + th * .043); set(b_thumb_03, a[static_cast<std::size_t>(b_thumb_02 + d)] + unit(th + f * .3) * .033);
            put(b_thigh + d, q * .092, .002, .925); put(b_hip_half + d, q * .092, .002, .925); put(b_calf + d, q * .098, .016, .505); put(b_knee_half + d, q * .098, .016, .505); put(b_foot + d, q * .10, -.040, .082); put(b_ball + d, q * .114, .090, .022); put(b_thigh_twist_01 + d, q * .095, .009, .715); put(b_calf_twist_01 + d, q * .099, -.012, .294);
        }
        for (V3& p : a) p *= k; r.seat = .10 * k; r.prepare(); return r;
    }
    /// one person of data/people.json: { "height": 1.7, "age": 22, "woman": true, "seat": .1, "lid": .5, "bones": { "pelvis": [0, 0, .9], ... } }. What is missing comes from the figure above
    static Rig from(const Json& j) {
        Rig r = make(clamp(j["height"].number(1.75), .6, 2.3)); r.age = j["age"].number(35); r.woman = j["woman"].truth(); r.seat = j["seat"].number(r.seat); r.lid = j["lid"].number(r.lid); r.arms_out = j["arms_out"].number(0); const Json& all = j.has("bones") ? j["bones"] : j["rest"];
        for (std::size_t i = 0; i < all.size(); ++i) { const int b = bone_number(all.key(i)); if (b >= 0 && all[i].size() >= 3) r.at[static_cast<std::size_t>(b)] = V3(all[i][0].number(), all[i][1].number(), all[i][2].number()); } r.prepare(); return r;
    }
};

struct Bones { std::array<V3, kBones> at; std::array<Quat, kBones> turn; };
/// the point that the hand holds (side 0 left, 1 right): in the middle of the closed fingers
inline V3 held_point(const Rig& r, const Bones& p, int side) { const auto h = static_cast<std::size_t>(b_hand + side * kSide); return p.at[h] + p.turn[h].turn(r.palm[static_cast<std::size_t>(side)]); }
/// a point under the shoe: under the heel or under the ball of the foot
inline V3 sole_point(const Rig& r, const Bones& p, int side, bool under_ball) { const auto f = static_cast<std::size_t>(b_foot + side * kSide), i = static_cast<std::size_t>(side); return p.at[f] + p.turn[f].turn(under_ball ? r.ball[i] : r.heel[i]); }

/// two bones and a point that their end has to reach. pole: where the joint in the middle goes. Gives back the place of that joint; goal is moved when it is too far away
inline V3 two_bones(const V3& from, V3& goal, double a, double b, const V3& pole, double stretch = .999) {
    V3 d = goal - from; double n = length(d); const double far_ = (a + b) * stretch, close = std::abs(a - b) + .26 * (a + b); const V3 u = n > 1e-9 ? d / n : V3(0, 0, -1); if (n > far_) { n = far_; goal = from + u * n; } if (n < close) { n = close; goal = from + u * n; }
    V3 s = pole - u * dot(pole, u); if (length(s) < 1e-6) s = std::abs(u.y) < .9 ? V3(0, 1, 0) - u * u.y : V3(1, 0, 0) - u * u.x; s = unit(s); const double x = (a * a - b * b + n * n) / (2 * n); return from + u * x + s * std::sqrt(std::max(0., a * a - x * x));
}

// ---------------------------------------------------------------------------------------------------------------- movements
/// one moment of a movement. pelvis: away from its rest place, in parts of its height; q: turn of every core bone against the bone that carries it; touch: 1 left heel, 2 left ball, 4 right heel, 8 right ball stand on the ground
struct Frame { V3 pelvis; std::array<Quat, kCore> q; unsigned touch = 15; };
inline int core_parent(int c) { static const std::array<int, kCore> p{{-1, 0, 1, 2, 3, 4, 5, 6, 7, 5, 9, 10, 11, 0, 13, 14, 15, 5, 17, 18, 19, 0, 21, 22, 23}}; return p[static_cast<std::size_t>(c)]; }
inline void blend(Frame& a, const Frame& b, double u) { a.pelvis = lerp(a.pelvis, b.pelvis, u); for (std::size_t i = 0; i < kCore; ++i) a.q[i] = turn_mix(a.q[i], b.q[i], u); if (u >= .5) a.touch = b.touch; }

struct Clip {
    enum : unsigned { Loop = 1, Goes = 2, Upper = 4, Once = 8 };
    std::string name; int frames = 0; double fps = 30; unsigned flags = Loop; double way = 0; std::size_t first = 0; double strike = 0; bool made = false; V3 middle, stance;                // strike: where in the loop (0 to 1) the left heel comes down; made: by formula; middle: mean place of the pelvis; stance: how far the feet stand from where the rest pose has them
    double seconds() const { return frames / fps; }
    bool seated() const { for (const char* n : {"sit", "drive", "row", "tiller", "stand_up"}) if (name.compare(0, std::strlen(n), n) == 0) return true; return false; }
    bool has(unsigned f) const { return (flags & f) != 0; }
};

namespace made {        // movements made by formula: simple, but right in weight and time
struct Man { Frame f; Man() { f.pelvis = V3(); } Quat& operator[](int c) { return f.q[static_cast<std::size_t>(c)]; }
    void both(int c, double x, double y, double z) { for (int s = 0; s < 2; ++s) { const double k = s ? 1 : -1; f.q[static_cast<std::size_t>(c + s * c_side)] = rz(-k * z) * ry(-k * y) * rx(x); } }        // y: away from the body, z: turned outwards
    void back_(double x, double y, double z) { for (int c = c_spine_01; c <= c_spine_05; ++c) f.q[static_cast<std::size_t>(c)] = rz(-z / 5) * ry(y / 5) * rx(x / 5); }
};
/// the legs reach for two feet: place of the ankles seen from their rest place, pitch of the feet (toes up), bend of the toes
struct Feet { std::array<V3, 2> at; std::array<double, 2> pitch{{0, 0}}, toes{{0, 0}}, out{{0, 0}}, knee{{0, 0}}; };
inline void legs(Man& m, const Rig& r, const Feet& g) {
    const V3 pel = r.at[b_pelvis] + m.f.pelvis * r.hips; const Quat& Q = m.f.q[c_pelvis];
    for (int s = 0; s < 2; ++s) {
        const std::size_t i = static_cast<std::size_t>(s); const int d = s * kSide; const double k = s ? 1 : -1; const V3 H = pel + Q.turn(r.bone(b_thigh + d, b_pelvis)); V3 T = r.at[static_cast<std::size_t>(b_foot + d)] + g.at[i]; const V3 fwd = dir_of(k * (g.out[i] + g.knee[i]), 0);
        const V3 K = two_bones(H, T, r.thigh[i], r.calf[i], fwd + V3(0, 0, .3)); const auto limb = [&](const V3& rest, const V3& now) { const V3 pole = rz(-k * (g.out[i] + g.knee[i])).turn({1, 0, 0}); const auto frame = [](const V3& u, const V3& p) { const V3 x = unit(p - u * dot(p, u)); return Quat::axes(x, unit(cross(u, x)), u); }; return frame(unit(now), pole) * inv(frame(unit(rest), V3(1, 0, 0))); };
        const Quat th = limb(r.bone(b_calf + d, b_thigh + d), K - H), ca = limb(r.bone(b_foot + d, b_calf + d), T - K), fo = rz(-k * g.out[i]) * rx(g.pitch[i]); m[c_thigh + s * c_side] = inv(Q) * th; m[c_calf + s * c_side] = inv(th) * ca; m[c_foot + s * c_side] = inv(ca) * fo; m[c_ball + s * c_side] = rx(g.toes[i]);
    }
}
inline double bump(double a, double b, double x) { return x <= a || x >= b ? 0 : std::pow(std::sin(kPi * (x - a) / (b - a)), 2); }
/// one foot of a walk (0: heel comes down). S: way of a loop, D: how long the foot stands
inline void step(const Rig& r, double u, double S, double D, double lift, double heel, double toe, V3& at, double& pitch, double& toes, unsigned& touch) {
    const double hb = r.at[b_foot].z * .55, bb = r.at[b_ball].y - r.at[b_foot].y, ha = r.at[b_foot].z, c0 = S * D * .47; u -= std::floor(u);
    const auto stand = [&](double f, V3& p, double& q) { const double a = c0 - S * f, f1 = D * .15, f2 = D * .55; if (f < f1) { q = heel * (1 - f / f1); p = V3(0, a - hb + hb * std::cos(q) - ha * std::sin(q), hb * std::sin(q) + ha * std::cos(q) - ha); } else if (f < f2) { q = 0; p = V3(0, a, 0); } else { q = -toe * std::pow((f - f2) / (D - f2), 1.6); p = V3(0, a + bb - bb * std::cos(q) - ha * std::sin(q), -bb * std::sin(q) + ha * std::cos(q) - ha); } };
    if (u < D) { stand(u, at, pitch); toes = pitch < 0 ? -pitch * .8 : 0; touch = u < D * .15 ? 1u : u < D * .55 ? 3u : 2u; return; }
    V3 A, B, A1, B1; double pa, pb, q1, q2; const double e = 1e-3; stand(D, A, pa); stand(0, B, pb); stand(D - e, A1, q1); stand(e, B1, q2); const double h = 1 - D, w = (u - D) / h; at = curve(A, (A - A1) / e, B, (B1 - B) / e, w, h); at.z = std::max(lerp(A.z, B.z, soft(0, 1, w)), at.z * .3) + lift * bump(-.25, .85, w); pitch = w < .75 ? lerp(pa, pb * .6, soft(0, .75, w)) : lerp(pb * .6, pb, soft(.75, 1, w)); toes = std::max(0., -pa * .8 * (1 - w * 3)); touch = 0;
}
struct Sheet { const char* name; double seconds, way; unsigned flags; };
inline const std::vector<Sheet>& sheets() {
    static const std::vector<Sheet> s{{"stand_1", 9, 0, 1}, {"stand_2", 11, 0, 1}, {"listen_1", 10, 0, 1}, {"talk_1", 6, 0, 5}, {"talk_2", 7, 0, 5}, {"walk_1", 1.06, 1.56, 3}, {"walk_2", 1.02, 1.50, 3}, {"walk_old", 1.12, 1.04, 3}, {"jog", .74, 2.05, 3}, {"run", .69, 3.10, 3}, {"crouch", 6, 0, 1}, {"crouch_walk", 1.2, 1.0, 3}, {"sit_1", 9, 0, 1}, {"sit_2", 11, 0, 1}, {"drive_car", 7, 0, 1}, {"drive_bus", 7, 0, 1}, {"drive_train", 8, 0, 1},
        {"swim", 1.7, 1.5, 3}, {"tread_water", 1.9, 0, 1}, {"fall", 1.1, 0, 1}, {"point_r", 3, 0, 5}, {"point_l", 3, 0, 5}, {"wave", 1.2, 0, 5}, {"come_here", 1.3, 0, 5}, {"wait_there", 3, 0, 5}, {"thumb_up", 3, 0, 5}, {"arms_crossed", 8, 0, 5}, {"hands_hips", 8, 0, 5}, {"read", 8, 0, 5}, {"phone", 8, 0, 5}, {"photo", 6, 0, 5}, {"carry", 6, 0, 5}, {"clap", .4, 0, 5}, {"hand_to_mouth", 7, 0, 5}};
    return s;
}
inline Frame frame(const Rig& r, const std::string& n, double u) {
    Man m; Feet g; const double w = 2 * kPi * u; const bool walk = n.compare(0, 4, "walk") == 0, run = n == "run" || n == "jog", crawl = n == "crouch_walk"; unsigned touch = 15;
    m.both(c_upperarm, .02, -.36, 0); m.both(c_lowerarm, .10, 0, 0);
    if (walk || run || crawl) {
        const bool old = n == "walk_old", she = n == "walk_2", fast = n == "run"; double way = 1.5; for (const Sheet& q : sheets()) if (n == q.name) way = q.way; way *= r.hips; touch = 0;
        for (int s = 0; s < 2; ++s) { unsigned t = 0; const auto i = static_cast<std::size_t>(s); const double x = s ? u + .5 : u; if (run) step(r, x, way, fast ? .33 : .40, fast ? .30 : .20, fast ? .04 : .10, .80, g.at[i], g.pitch[i], g.toes[i], t); else step(r, x, way, old ? .66 : .62, old ? .02 : .045, old ? .12 : .32, old ? .5 : .90, g.at[i], g.pitch[i], g.toes[i], t); touch |= s ? t << 2 : t; g.at[i].x = (s ? -1 : 1) * (run ? .055 : she ? .055 : .04) * r.hips; }
        const double up = std::cos(2 * w - (run ? 1.9 : 3.5)), c = std::cos(w), low = run ? (fast ? -.085 : -.07) : old ? -.045 : crawl ? -.30 : -.028, side = -.018 * std::cos(w - 1.95); const double tw = (she ? .11 : .085) * c, tilt = (she ? .065 : .042) * std::sin(w + .35), lean = run ? (fast ? -.19 : -.12) : old ? -.20 : crawl ? -.75 : -.045;
        m.f.pelvis = V3(side, crawl ? -.10 : 0, low + (run ? .035 : .018) * up); m[c_pelvis] = rz(-tw) * ry(-tilt) * rx(lean * .35); m.back_(lean * .65, tilt, -tw * 1.9); m[c_neck_01] = rz(tw * -.4) * rx(-lean * .3); m[c_head] = rz(tw * -.5) * rx(-lean * .6);
        for (int s = 0; s < 2; ++s) { const double k = s ? 1 : -1, sw = (s ? 1. : -1.) * c; const int q = s * c_side; const double a = run ? (fast ? .75 : .55) : old ? .22 : crawl ? .2 : she ? .42 : .38; m[c_upperarm + q] = ry(k * (run ? .24 : .36)) * rx(a * sw + (run ? -.12 : .02)); m[c_lowerarm + q] = rx(run ? 1.45 + .25 * sw : .14 + .22 * std::max(0., sw + .2) + (crawl ? .5 : 0)); m[c_hand + q] = rx(.04 * std::sin(w + k)); m[c_clavicle + q] = rz(k * -.05 * sw); }
    } else if (n == "swim") {
        m.f.pelvis = V3(0, -.05, .40); m[c_pelvis] = rx(-1.25); m[c_neck_01] = rx(.5); m[c_head] = rx(.55); const double pull = .5 - .5 * std::cos(w), kick = std::pow(.5 - .5 * std::cos(w + 2.2), 2); touch = 0;
        for (int s = 0; s < 2; ++s) { const int q = s * c_side; const double k = s ? 1 : -1; m[c_upperarm + q] = rz(-k * 1.0 * pull) * ry(k * (.5 - .2 * pull)) * rx(2.75 - 1.1 * pull); m[c_lowerarm + q] = rx(.15 + 1.6 * std::pow(std::sin(w / 2), 6) * .8); m[c_thigh + q] = ry(-k * .45 * kick) * rx(1.15 * kick); m[c_calf + q] = rx(-1.9 * kick - .1); m[c_foot + q] = rx(-.9 + .9 * kick); }
    } else if (n == "tread_water") {
        m.f.pelvis = V3(0, 0, .02 * std::sin(w)); m[c_pelvis] = rx(-.22); m.back_(.05, 0, 0); m[c_head] = rx(.15); touch = 0;
        for (int s = 0; s < 2; ++s) { const int q = s * c_side; const double k = s ? 1 : -1, v = w + s * kPi; m[c_upperarm + q] = rz(-k * .35 * std::sin(w)) * ry(-k * .35) * rx(.75); m[c_lowerarm + q] = rz(k * .3 * std::sin(w)) * rx(1.0); m[c_hand + q] = ry(k * .35 * std::cos(w)); m[c_thigh + q] = ry(-k * .18) * rx(.75 + .35 * std::sin(v)); m[c_calf + q] = rx(-1.15 + .45 * std::cos(v)); m[c_foot + q] = rx(-.6); }
    } else if (n == "fall") {
        m[c_pelvis] = rx(-.10); m.back_(-.15, 0, 0); m[c_head] = rx(-.1); touch = 0; for (int s = 0; s < 2; ++s) { const int q = s * c_side; const double k = s ? 1 : -1; m[c_upperarm + q] = ry(-k * (.35 + .12 * std::sin(w + s))) * rx(.35 + .15 * std::cos(w + 2 * s)); m[c_lowerarm + q] = rx(.7); m[c_thigh + q] = ry(-k * .08) * rx(s ? .65 : .35); m[c_calf + q] = rx(s ? -.95 : -.6); m[c_foot + q] = rx(-.3); }
    } else if (n.compare(0, 3, "sit") == 0 || n.compare(0, 5, "drive") == 0) {
        const bool two = n == "sit_2", car = n == "drive_car", bus = n == "drive_bus", rail_ = n == "drive_train"; const double seat = (.46 + r.seat * .5) / r.hips, a = std::sin(w), b = std::cos(w); m.f.pelvis = V3(.004 * a, (car ? -.55 : -.42) / 1.0, (car ? .30 : seat) - 1 + .001 * b); m[c_pelvis] = rx(car ? .28 : .10) * ry(.012 * a); m.back_(car ? -.12 : bus ? -.12 : -.10 + .012 * b, -.012 * a, .02 * b); m[c_neck_01] = rx(-.05); m[c_head] = rx(car ? -.12 : .02) * rz(.02 * a);
        for (std::size_t i = 0; i < 2; ++i) { g.at[i] = V3((i ? 1 : -1) * (two && i ? -.10 : .015), two ? (i ? -.02 : .06) : car ? .02 - .05 * static_cast<double>(i) : 0, 0); g.out[i] = .10; g.knee[i] = rail_ || two ? .05 : .12; } legs(m, r, g);
        for (int s = 0; s < 2; ++s) { const int q = s * c_side; const double k = s ? 1 : -1; if (car || bus) { m[c_upperarm + q] = rz(-k * -.15) * ry(k * .15) * rx(car ? .75 : .55); m[c_lowerarm + q] = rx(car ? .85 : 1.05); m[c_hand + q] = rx(.1); } else { const bool lever = rail_ && s; m[c_upperarm + q] = rz(k * (lever ? 0. : .22)) * ry(k * .30) * rx(lever ? .62 : .33 + .01 * a); m[c_lowerarm + q] = rz(k * (lever ? 0. : .35)) * rx(lever ? .92 : 1.02); m[c_hand + q] = ry(-k * -1.0) * rx(-.15); } }
        return m.f;
    } else if (n == "crouch") {
        m.f.pelvis = V3(0, -.22, -.42 + .004 * std::sin(w)); m[c_pelvis] = rx(-.35); m.back_(-.45, 0, 0); m[c_neck_01] = rx(.3); m[c_head] = rx(.42); g.at[0] = V3(0, .10, 0); g.at[1] = V3(0, -.18, .05); g.pitch[1] = -.55; g.toes[1] = .5; touch = 11; legs(m, r, g); m.both(c_upperarm, .55, -.25, 0); m.both(c_lowerarm, .75, 0, 0); Frame f = m.f; f.touch = touch; return f;
    } else {        // everything one does standing: the weight goes slowly from leg to leg
        const bool other = n == "stand_2" || n == "listen_1"; const double side = other ? .038 * soft(-.6, .6, std::sin(w)) * 2 - .038 : .022 * std::sin(w) + .012, tip = -side * 1.4; m.f.pelvis = V3(side, .004 * std::sin(w + 1), -.006 - 2.5 * side * side); m[c_pelvis] = ry(tip) * rz(side * .8) * rx(-.02); m.back_(-.01 + .010 * std::sin(w * 2), -tip * 1.1, -side * .6); m[c_neck_01] = ry(.01); m[c_head] = ry(side * .5) * rx(.01); g.out[0] = .04; g.out[1] = other ? .16 : .02; g.at[1] = V3(.01, other ? .05 : .01, 0);
        const auto arm = [&](int s, double fwd, double off, double out, double el, double in, double tw) { const int q = s * c_side; const double k = s ? 1 : -1; m[c_upperarm + q] = rz(-k * out) * ry(-k * off) * rx(fwd); m[c_lowerarm + q] = rz(k * in) * rx(el); m[c_hand + q] = Quat::about(V3(k * .5, .2, -.85), k * tw); };
        if (n == "talk_1" || n == "talk_2") { const double a = std::sin(w), b = std::sin(2 * w + 1), c = std::sin(3 * w + 2); const bool one = n == "talk_1"; arm(1, .42 + .10 * a, -.22 + .05 * b, .10, 1.25 + .16 * b + .08 * c, .25 + .12 * a, -.9 - .25 * b); if (one) arm(0, .10, -.33, 0, .30 + .05 * a, .05, 0); else arm(0, .38 + .08 * b, -.22, .08, 1.18 + .14 * a + .08 * c, .28, -.8 - .2 * c); }
        else if (n == "point_r" || n == "point_l") arm(n == "point_r", 1.32 + .02 * std::sin(w), -.18, .22, .18, 0, .3);
        else if (n == "wave") { m[c_upperarm + c_side] = ry(-1.25) * rx(.35); m[c_lowerarm + c_side] = ry(-1.35 + .30 * std::sin(w)) * rx(.2); m[c_hand + c_side] = rz(1.2); }
        else if (n == "come_here") arm(1, .95, -.26, .12, 1.15 + .42 * std::sin(w), .12, -1.25);          // the forearm calls, the palm looks up
        else if (n == "wait_there") { arm(1, 1.12 + .015 * std::sin(w), -.20, .10, .42, .05, 0); m[c_hand + c_side] = rx(1.05) * Quat::about(V3(.5, .2, -.85), 1.35); }          // the flat hand against the other one
        else if (n == "thumb_up") arm(1, .72, -.24, .04, 1.22 + .03 * std::sin(w), .08, -.05);
        else if (n == "arms_crossed") { arm(0, .55, -.30, -.25, 1.55, .95, 0); arm(1, .62, -.30, -.30, 1.62, .95, 0); }
        else if (n == "hands_hips") { for (int s = 0; s < 2; ++s) { const double k = s ? 1 : -1; m[c_upperarm + s * c_side] = ry(-k * .42) * rx(-.42); m[c_lowerarm + s * c_side] = rz(k * 1.2) * rx(1.45); } }
        else if (n == "clap") { const double o = 1.24 * std::pow(std::sin(kPi * u), .8) - .24; for (int s = 0; s < 2; ++s) { const double k = s ? 1 : -1, e = s ? .03 : -.03; arm(s, lerp(.426, .269, o) + e, lerp(-.510, -.458, o), lerp(-.221, .095, o), lerp(1.125, 1.254, o) + e, lerp(.977, .998, o), lerp(-.017, .166, o)); Quat& h = m[c_hand + s * c_side]; h = h * rx(lerp(.136, .239, o)) * rz(k * lerp(.072, .220, o)); } }          // the palms meet at the beginning of every round
        else if (n == "hand_to_mouth") { arm(1, .318, .333, -1.256, 2.355 + .012 * std::sin(w), .847, .079); m[c_hand + c_side] = m[c_hand + c_side] * rx(-.042) * rz(-.128); arm(0, .30, -.30, -.10, 1.20, .85, 0); m[c_neck_01] = rx(-.05); m[c_head] = rx(-.03); }
        else if (n == "read" || n == "phone" || n == "photo" || n == "carry") { const bool up = n == "photo", low = n == "carry"; for (int s = 0; s < 2; ++s) { if (n == "phone" && s == 0) continue; arm(s, up ? .95 : low ? .25 : .55, -.30, -.05, up ? 2.05 : low ? 1.15 : 1.45, up ? .35 : .30, -.5); } if (!up && !low) { m[c_neck_01] = rx(-.18); m[c_head] = rx(-.30); } }
        else if (other && n != "listen_1") { arm(0, .05, -.34, 0, .22, .06, 0); arm(1, .02, -.36, 0, .14, .02, 0); }
    }
    if (!(n == "swim" || n == "tread_water" || n == "fall")) legs(m, r, g); m.f.touch = touch; return m.f;
}
}  // namespace made

/// all movements. Reads data/moves.bin; what is missing there is made by formula
class Moves {
public:
    struct Group { int n = 0; std::array<int, 8> i{}; int pick(std::uint32_t k) const { return n ? i[k % static_cast<std::uint32_t>(n)] : -1; } };
    std::vector<Clip> clips; Group stand, listen, talk, sit, sit_talk;
    int walk_man = -1, walk_woman = -1, walk_old = -1, jog = -1, run = -1, back = -1, crouch = -1, crouch_walk = -1, car = -1, bus = -1, train = -1, swim = -1, tread = -1, fall = -1;

    Moves() { make_missing(); }
    int find(const char* n) const { for (std::size_t i = 0; i < clips.size(); ++i) if (clips[i].name == n) return static_cast<int>(i); return -1; }
    const Clip& operator[](int i) const { return clips[static_cast<std::size_t>(i)]; }
    /// false: the file is broken (then the movements by formula stay)
    bool read(const std::vector<std::uint8_t>& d) {
        std::size_t p = 0; const auto left = [&](std::uint64_t n) { return n <= d.size() - p; }; const auto u32 = [&] { std::uint32_t v = 0; if (left(4)) std::memcpy(&v, &d[p], 4); p = left(4) ? p + 4 : d.size(); return v; }; const auto f32 = [&] { const std::uint32_t v = u32(); float f = 0; std::memcpy(&f, &v, 4); return static_cast<double>(f); };
        const auto name = [&] { std::string s; for (std::size_t i = 0; i < 32 && d[p + i]; ++i) s += static_cast<char>(d[p + i]); p += 32; return s; };
        if (d.size() < 12 || std::memcmp(d.data(), "GLV1", 4) != 0) return false; p = 4; const std::uint32_t nb = u32(); if (nb == 0 || nb > 256 || !left(33ull * nb + 4)) return false;
        std::vector<int> core(nb, -1), up(nb, -1); std::array<int, kCore> have; have.fill(-1); for (std::uint32_t i = 0; i < nb; ++i) { const int b = bone_number(name()); for (int c = 0; c < kCore; ++c) if (core_bones()[static_cast<std::size_t>(c)] == b) { core[i] = c; have[static_cast<std::size_t>(c)] = static_cast<int>(i); } } for (std::uint32_t i = 0; i < nb; ++i) { up[i] = static_cast<std::int8_t>(d[p++]); if (up[i] >= static_cast<int>(i)) return false; }
        const std::uint32_t nc = u32(); if (nc > 4096 || !left(52ull * nc)) return false; std::vector<Clip> list; for (std::uint32_t i = 0; i < nc; ++i) { Clip c; c.name = name(); c.frames = static_cast<int>(std::min(u32(), 1000000u)); c.fps = f32(); c.flags = u32(); c.way = f32(); c.first = u32(); if (c.frames < 1 || !(c.fps > .1 && c.fps < 1000) || !(std::abs(c.way) < 100)) return false; list.push_back(c); }
        const std::size_t one = 8 + 8 * static_cast<std::size_t>(nb), start = p; for (const Clip& c : list) if ((c.first + static_cast<std::uint64_t>(c.frames)) * one > d.size() - start) return false;
        clear(); std::vector<Quat> all(nb); const auto i16 = [&](std::size_t at) { std::int16_t v; std::memcpy(&v, &d[at], 2); return static_cast<double>(v); };
        for (Clip& c : list) { const std::size_t from = start + c.first * one; c.first = where.size(); for (int k = 0; k < c.frames; ++k) { const std::size_t at = from + static_cast<std::size_t>(k) * one; Frame f; f.pelvis = V3(i16(at), i16(at + 2), i16(at + 4)) / 16384; std::uint16_t t; std::memcpy(&t, &d[at + 6], 2); f.touch = t & 15u;
                for (std::size_t b = 0; b < nb; ++b) { Quat q{i16(at + 14 + 8 * b), i16(at + 8 + 8 * b), i16(at + 10 + 8 * b), i16(at + 12 + 8 * b)}; if (q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z < 1e6) q = Quat{}; else q.tidy(); all[b] = q; }
                for (std::size_t j = 0; j < kCore; ++j) { const int b = have[j]; if (b < 0) { f.q[j] = Quat{}; continue; } int over = core_parent(static_cast<int>(j)); while (over >= 0 && have[static_cast<std::size_t>(over)] < 0) over = core_parent(over); f.q[j] = over < 0 ? all[static_cast<std::size_t>(b)] : inv(all[static_cast<std::size_t>(have[static_cast<std::size_t>(over)])]) * all[static_cast<std::size_t>(b)]; } keep(f); } add(c); }
        make_missing(); return true;
    }
    /// a moment of a movement, t in seconds; loops go round, others stay at their end
    void sample(int clip, double t, Frame& o) const {
        const Clip& c = (*this)[clip]; double x = t * c.fps; const bool loop = c.has(Clip::Loop); if (!(std::abs(x) < 1e12)) x = 0; if (loop) { x = std::fmod(x, c.frames); if (x < 0) x += c.frames; } else x = clamp(x, 0, c.frames - 1);
        int i = std::min(static_cast<int>(x), c.frames - 1), j = i + 1; if (j >= c.frames) j = loop ? 0 : c.frames - 1; const double u = x - i; load(c.first + static_cast<std::size_t>(i), o); if (u > 1e-6 && i != j) { Frame b; load(c.first + static_cast<std::size_t>(j), b); const unsigned t0 = o.touch; blend(o, b, u); o.touch = u < .5 ? t0 : b.touch; }
    }
private:
    std::vector<std::array<float, 4 * kCore>> turns; std::vector<std::array<float, 3>> where; std::vector<std::uint8_t> touches;
    void clear() { clips.clear(); turns.clear(); where.clear(); touches.clear(); }
    void keep(const Frame& f) { std::array<float, 4 * kCore> q{}; for (std::size_t i = 0; i < kCore; ++i) { q[4 * i] = static_cast<float>(f.q[i].w); q[4 * i + 1] = static_cast<float>(f.q[i].x); q[4 * i + 2] = static_cast<float>(f.q[i].y); q[4 * i + 3] = static_cast<float>(f.q[i].z); } turns.push_back(q); where.push_back({{static_cast<float>(f.pelvis.x), static_cast<float>(f.pelvis.y), static_cast<float>(f.pelvis.z)}}); touches.push_back(static_cast<std::uint8_t>(f.touch)); }
    void load(std::size_t k, Frame& o) const { const auto& q = turns[k]; for (std::size_t i = 0; i < kCore; ++i) { o.q[i].w = static_cast<double>(q[4 * i]); o.q[i].x = static_cast<double>(q[4 * i + 1]); o.q[i].y = static_cast<double>(q[4 * i + 2]); o.q[i].z = static_cast<double>(q[4 * i + 3]); } o.pelvis = V3(static_cast<double>(where[k][0]), static_cast<double>(where[k][1]), static_cast<double>(where[k][2])); o.touch = touches[k]; }
    void add(Clip c) { const std::size_t n = static_cast<std::size_t>(c.frames); for (std::size_t i = 0; i < n; ++i) { const auto& w = where[c.first + i]; c.middle += V3(static_cast<double>(w[0]), static_cast<double>(w[1]), static_cast<double>(w[2])) / static_cast<double>(n); if ((touches[c.first + i] & 1u) && !(touches[c.first + (i + n - 1) % n] & 1u)) c.strike = static_cast<double>(i) / static_cast<double>(n); } if (!c.has(Clip::Goes) && std::abs(c.way) < .2) { const Rig g = Rig::make(); Frame f; int k = 0; for (std::size_t i = 0; i < n; i += 1 + n / 24, ++k) { load(c.first + i, f); for (int s = 0; s < 2; ++s) { const std::size_t j = static_cast<std::size_t>(s * c_side); const int d = s * kSide; const Quat p = f.q[c_pelvis], t = p * f.q[c_thigh + j], q = t * f.q[c_calf + j]; const V3 a = g.at[b_pelvis] + f.pelvis * g.hips + p.turn(g.bone(b_thigh + d, b_pelvis)) + t.turn(g.bone(b_calf + d, b_thigh + d)) + q.turn(g.bone(b_foot + d, b_calf + d)); c.stance += (a - g.at[static_cast<std::size_t>(b_foot + d)]) * (.5 / g.hips); } } c.stance = c.stance / k; c.stance.z = 0; } clips.push_back(c); }
    void make_missing() {
        const Rig r = Rig::make(); for (const made::Sheet& s : made::sheets()) { if (find(s.name) >= 0) continue; const std::string n = s.name; if ((n == "stand_2" && find("stand_1") >= 0 && !clips[static_cast<std::size_t>(find("stand_1"))].made) || (n == "sit_2" && find("sit_1") >= 0 && !clips[static_cast<std::size_t>(find("sit_1"))].made)) continue;
            Clip c; c.name = n; c.fps = 30; c.flags = s.flags; c.way = s.way; c.first = where.size(); c.frames = std::max(2, static_cast<int>(std::lround(s.seconds * c.fps))); c.fps = c.frames / s.seconds; c.made = true; for (int i = 0; i < c.frames; ++i) keep(made::frame(r, n, static_cast<double>(i) / c.frames)); add(c); }
        const auto group = [&](const char* n) { Group g; for (int k = 1; k <= 8; ++k) { const int i = find((std::string(n) + "_" + std::to_string(k)).c_str()); if (i >= 0) g.i[static_cast<std::size_t>(g.n++)] = i; } return g; }; stand = group("stand"); listen = group("listen"); talk = group("talk"); sit = group("sit"); sit_talk = group("sit_talk");
        walk_man = find("walk_1"); walk_woman = find("walk_2"); walk_old = find("walk_old"); jog = find("jog"); run = find("run"); back = find("walk_back"); crouch = find("crouch"); crouch_walk = find("crouch_walk"); car = find("drive_car"); bus = find("drive_bus"); train = find("drive_train"); swim = find("swim"); tread = find("tread_water"); fall = find("fall");
    }
};

// ---------------------------------------------------------------------------------------------------------------- the mouth
/// what a mouth does with one letter. jaw: open; wide: +1 corners apart, -1 round; shut: lips together; tuck: lower lip at the upper teeth; tongue: its tip up
struct Mouth { double jaw = 0, wide = 0, shut = 0, tuck = 0, tongue = 0; };
class Speech {
public:
    /// how long somebody needs to say this
    static double seconds_of(const char* text) { Speech s; s.set(text, 0); return s.total; }
    /// length: seconds of the recorded voice, 0: as fast as one speaks
    void set(const char* text, double length_) {
        n = 0; total = 0; if (!text) return; const auto* c = reinterpret_cast<const unsigned char*>(text); bool new_word = true, stressed = false; int vowels = 0; double t = .06; const auto put = [&](int kind, double d, bool strong) { if (n < kMost) { parts[static_cast<std::size_t>(n)] = {static_cast<float>(t), static_cast<float>(d), static_cast<std::uint8_t>(kind), static_cast<std::uint8_t>(strong)}; ++n; } t += d; };
        for (std::size_t i = 0; c[i]; ++i) {
            const auto low = [](unsigned ch) { return ch >= 'A' && ch <= 'Z' ? ch + 32 : ch; }; const unsigned a = low(c[i]), b = low(c[i + 1]); if (new_word && a >= 'a') { int len = 0; while (low(c[i + static_cast<std::size_t>(len)]) >= 'a') ++len; stressed = len >= 4 || (c[i] < 'a' && i > 0); vowels = 0; new_word = false; }
            const auto vowel = [&](int kind) { const bool strong = stressed && vowels == 0; put(kind, strong ? .125 : .085, strong); ++vowels; };
            if (a == ' ') { t += .012; new_word = true; } else if (a == ',') pause(t, .22, new_word); else if (a == ';' || a == ':') pause(t, .30, new_word); else if (a == '.' || a == '!' || a == '?') pause(t, c[i + 1] == '.' ? .20 : .42, new_word); else if (a == '\n') pause(t, .45, new_word); else if (a == '-' && b == ' ') pause(t, .25, new_word); else if (a == '-') new_word = true;
            else if (a >= '0' && a <= '9') { put(S, .07, false); vowel(E); put(T, .07, false); }
            else if (a == 0xC3) { const unsigned u = c[i + 1] | 32u; if (!c[i + 1]) break; ++i; vowel(u == 0xBC || u == 0xBB || u == 0xBA ? U : u == 0xB6 || u == 0xB4 ? O : u == 0xA4 || (u >= 0xA8 && u <= 0xAB) ? E : c[i] == 0x9F ? S : A); }
            else if (a == 0xE2 && c[i + 1] == 0x80 && c[i + 2]) { const unsigned u = c[i + 2]; i += 2; if (u == 0x93 || u == 0x94 || u == 0xA6) pause(t, .30, new_word); }
            else if (a == 'a') vowel(A); else if (a == 'e') { if (b == 'e' || b == 'a') { vowel(I); ++i; } else if (new_end(c[i + 1]) && vowels > 0) { } else vowel(E); } else if (a == 'i' || a == 'y') vowel(I); else if (a == 'o') { if (b == 'o' || b == 'u') ++i; vowel(b == 'o' ? U : O); } else if (a == 'u') vowel(U);
            else if (a == 'm' || a == 'b' || a == 'p') { if (b == a) ++i; put(M, .080, false); } else if (a == 'f' || a == 'v') { if (b == a) ++i; put(F, .075, false); } else if (a == 't' && b == 'h') { ++i; put(Th, .07, false); } else if (a == 't' || a == 'd' || a == 'n' || a == 'l') { if (b == a) ++i; put(T, .055, false); } else if ((a == 's' || a == 'c') && b == 'h') { ++i; put(Sh, .085, false); } else if (a == 's' || a == 'z' || a == 'x') { if (b == a) ++i; put(S, .075, false); } else if (a == 'j' || (a == 'g' && b == 'e')) put(Sh, .07, false);
            else if (a == 'w' || a == 'q') put(W, .065, false); else if (a == 'r') put(R, .055, false); else if (a == 'g' && b == 'h') ++i; else if (a >= 'a' && a <= 'z') put(K, .055, false); else if (a >= 0xC0) while ((c[i + 1] & 0xC0) == 0x80) ++i;
        }
        total = t + .05; if (length_ > .2 && total > 0) { const float k = static_cast<float>(length_ / total); for (int i = 0; i < n; ++i) { parts[static_cast<std::size_t>(i)].from *= k; parts[static_cast<std::size_t>(i)].takes *= k; } total = length_; }
    }
    double seconds() const { return total; }
    /// the mouth of a recorded voice, made with it: a letter for what the mouth does (AEIOU vowels, M lips together, F teeth on the lip, T tongue, S, R, H as in ship, K, D as in this, W), a capital one where the stress lies, a point for silence;
    /// after each the time it takes, in frames of 25 ms. false: there is nothing, all stays as it was
    bool play(const char* s) {
        if (!s || !*s) return false; int m = 0, now = 0; for (const char* c = s; *c;) {
            const char k = *c++; int d = 0; while (*c >= '0' && *c <= '9' && d < 100000) d = d * 10 + (*c++ - '0'); if (d <= 0) d = 1; const char up = k >= 'a' && k <= 'z' ? static_cast<char>(k - 32) : k; static const char names[] = "AEIOUMFTSRHKDW"; const char* const at_ = up == '.' ? nullptr : std::strchr(names, up);
            if (at_ && *at_ && m < kMost) { parts[static_cast<std::size_t>(m)] = {static_cast<float>(now * .025), static_cast<float>(d * .025), static_cast<std::uint8_t>(at_ - names), static_cast<std::uint8_t>(k == up)}; ++m; } now += d;
        }
        n = m; total = now * .025; return true;
    }
    /// the mouth t seconds after the beginning: neighbours pull at every letter, closed lips really close
    Mouth at(double t) const {
        Mouth o; if (n == 0 || t < -.2 || t > total + .3) return o; int lo = 0, hi = n; while (lo < hi) { const int m = (lo + hi) / 2; if (static_cast<double>(parts[static_cast<std::size_t>(m)].from) < t) lo = m + 1; else hi = m; }
        double sum = .10, shut = 0, tuck = 0; for (int i = std::max(0, lo - 4); i < std::min(n, lo + 4); ++i) { const Bit& p = parts[static_cast<std::size_t>(i)]; const double d = static_cast<double>(p.takes), c = static_cast<double>(p.from) + d / 2, far_ = std::abs(t - c), w = std::exp(-far_ / .042) * (p.strong ? 1.5 : 1.); const Mouth& m = shape(p.kind); sum += w; o.jaw += w * m.jaw * (p.strong ? 1.25 : 1); o.wide += w * m.wide; o.tongue += w * m.tongue; shut = std::max(shut, m.shut * (1 - soft(d * .25, d * .5 + .040, far_))); tuck = std::max(tuck, m.tuck * (1 - soft(d * .25, d * .5 + .045, far_))); }
        o.jaw = o.jaw / sum * (1 - .85 * shut) * (1 - .4 * tuck); o.wide /= sum; o.tongue /= sum; o.shut = shut; o.tuck = tuck * (1 - shut); return o;
    }
    /// true if a stressed syllable begins between a and b; talking: false in a pause
    bool beat(double a, double b) const { for (int i = first_after(a); i < n && static_cast<double>(parts[static_cast<std::size_t>(i)].from) <= b; ++i) if (parts[static_cast<std::size_t>(i)].strong) return true; return false; }
    bool talking(double t) const { const int i = first_after(t); if (t < 0 || t > total) return false; if (i < n && static_cast<double>(parts[static_cast<std::size_t>(i)].from) - t < .10) return true; if (i == 0) return false; const Bit& p = parts[static_cast<std::size_t>(i - 1)]; return t < static_cast<double>(p.from) + static_cast<double>(p.takes) + .10; }
private:
    enum Kind : std::uint8_t { A, E, I, O, U, M, F, T, S, R, Sh, K, Th, W };                // in this order in play() and shape()
    static constexpr int kMost = 900;
    struct Bit { float from, takes; std::uint8_t kind, strong; }; std::array<Bit, kMost> parts{}; int n = 0; double total = 0;
    static bool new_end(unsigned ch) { return !((ch >= 'a' && ch <= 'z') || (ch >= 'A' && ch <= 'Z')); }
    static void pause(double& t, double d, bool& w) { t += d; w = true; }
    int first_after(double t) const { int lo = 0, hi = n; while (lo < hi) { const int m = (lo + hi) / 2; if (static_cast<double>(parts[static_cast<std::size_t>(m)].from) <= t) lo = m + 1; else hi = m; } return lo; }
    static const Mouth& shape(int k) { static const std::array<Mouth, 14> s{{{1.0, .15, 0, 0, 0}, {.55, .55, 0, 0, .1}, {.32, .85, 0, 0, .25}, {.62, -.70, 0, 0, 0}, {.28, -1.0, 0, 0, 0}, {.05, 0, 1, 0, 0}, {.12, .10, 0, 1, 0}, {.22, .20, 0, 0, .9}, {.10, .45, 0, 0, .5}, {.22, -.40, 0, 0, .4}, {.16, -.60, 0, 0, .4}, {.35, .15, 0, 0, 0}, {.24, .15, 0, 0, 1.0}, {.18, -.95, 0, 0, 0}}}; return s[static_cast<std::size_t>(k)]; }
};

// ---------------------------------------------------------------------------------------------------------------- what somebody does
enum class Mood : std::uint8_t { Calm, Glad, Sad, Worried, Angry, Surprised, Tired };
/// something that a hand holds or touches: the point in the middle of the closed fingers. along: direction of a bar, a rim, an oar (nothing: the hand stays as the arm brings it; twice as long as a direction: it surely runs from the little finger to the forefinger, and the thing rides on him, so he does not bend after it; three times as long: he stands still like a statue as well); grip: 1 fist, .6 around a rail, 0 loose, -.2 flat on a table
struct Hold { bool on = false; V3 at; V3 along; double grip = .6; };
/// All places are in the same frame as at: the valley, or the vehicle that carries the person (never the valley for somebody in a vehicle that moves). Everything but at, yaw and act may stay as it is.
struct Ask {
    V3 at; double yaw = 0; Act act = Act::Stand;                                    // yaw: 0 looks to +y, grows towards +x
    const char* doing = "";                                                         // name of a movement that one is busy with ("read", "point_r", "wave", "drive_train"); nothing: chosen here
    bool looks = false; V3 look;                                                    // the point one looks at (the eyes of somebody else); false: looks around as people do
    const char* says = ""; double said_for = 0, say_takes = 0; const char* sounds = "";                // what one says now, seconds since it began, length of the recorded voice (0: Speech::seconds_of), what the mouth does then (Speech::play; nothing: made from the letters)
    bool listens = false; Mood mood = Mood::Calm;
    std::array<Hold, 2> hold;                                                       // left hand, right hand
    double seat = 0;                                                                // height of the seat above at; 0: a chair
    double feet_from = -9, feet_to = 9, feet_side = 0;                              // feet_side: puts them so far to the right. seated: how far ahead of at the ankles have room (behind the front seats of a car)
    bool uneven = false; std::array<double, 2> floor{{0, 0}}; V3 floor_up{0, 0, 1};     // height of the ground (z) at probe[0] and probe[1] of the last step, and its direction
    V3 push;                                                                        // how the vehicle speeds up (m/s2, x right, y ahead, seen from the person): passengers sway
    bool free = true;                                                               // may turn round by itself to face what it looks at (players: false)
    double beat = -1;                                                               // 0 to 1: where in the movement `doing` it is (somebody who rows keeps time with the oars); less than 0: it runs by itself
};

/// the names of gl_show.h
inline Act act_named(const std::string& n) { static const char* const all[] = {"stand", "walk", "run", "crouch", "swim", "fall", "sit", "drive"}; for (int i = 0; i < 8; ++i) if (n == all[i]) return static_cast<Act>(i); return Act::Stand; }
/// both hands at a steering wheel (at ten and two o'clock). axis: from the wheel to the driver; turned: radians, grows to the right. When it is turned far, the rim slides through the hands
inline void hold_wheel(Ask& a, const V3& middle, const V3& axis, double radius, double turned) {
    const V3 n = unit(axis), up = unit(V3(0, 0, 1) - n * n.z), right = cross(up, n); const double go = 1.05 * std::tanh(turned / 1.05); for (std::size_t s = 0; s < 2; ++s) { const double q = go + (s ? .95 : -.95); Hold& h = a.hold[s]; h.on = true; h.at = middle + (up * std::cos(q) + right * std::sin(q)) * radius; h.along = right * std::cos(q) - up * std::sin(q); h.grip = .72; }
}

class Person {
public:
    Bones pose;                                                                     // person space at Ask::at, Ask::yaw
    std::array<V3, 2> probe;                                                        // where the next step wants to know the height of the ground
    double blink = 0; Mouth mouth;                                                  // for the engine: lids closed (0 to 1), the mouth now

    explicit Person(const Rig& rig_, std::uint32_t seed_ = 1) : r(rig_), seed(seed_ * 2654435761u + 77u) { dice.seed = seed; r.prepare(); smile_side = dice.in(-.22, .22); opens = dice.in(.72, 1.05); lively = dice.in(.6, 1.15); tilt_side = dice() < .5 ? -1 : 1; next_blink = dice.in(.3, 4); clock = dice.in(0, 500); breath = dice(); first_foot = dice() < .5 ? 0 : 1; walk_own = dice.in(.94, 1.06); for (std::size_t i = 0; i < kBones; ++i) pose.at[i] = r.at[i]; }
    const Rig& rig() const { return r; }
    /// what this foot stands on: 0 nothing, 1 the heel, 2 the ball of the foot
    int stands(int side) const { const Foot& f = foot[ix(side)]; return f.down ? f.kind + 1 : 0; }

    void step(const Moves& m, const Ask& ask, double dt_) {
        if (!(dt_ > 0) && begun) return; dt = clamp(dt_ > 0 ? dt_ : 1e-3, 1e-4, .1); Ask a = ask; tidy(a); clock += dt; motion(a); speaking(a); choose(m, a); Frame f; source(m, f); inertia(m, f); life(a);
        base(m, a, f); feet(a); trunk(a, f); if (!begun && a.act == Act::Swim) { water.set(1.47 * r.height / 1.75 - at(b_head).z); for (Foot& g : foot) g = Foot(); base(m, a, f); feet(a); trunk(a, f); }
        arms(a, f); limbs(); face(a); out(a); was_act = a.act; begun = true;
    }

private:
    Rig r; std::uint32_t seed; Dice dice; bool begun = false; double clock = 0, dt = 1. / 60; Act was_act = Act::Stand;
    double smile_side, opens, lively, tilt_side, walk_own; int first_foot;
    // movement of the whole person
    V3 last; double last_yaw = 0; V3 went; Soft3 vel; double speed = 0, facing = 0, facing_v = 0, turned_for = 0, extra = 0; bool carried = false, moving = false, turning = false, jumped_ = false;
    // clips
    int clip = -1, clip_b = -1, over = -1; double mix_b = 0, time = 0, over_time = 0, phase = 0, stay = 0, over_g = 0; bool loco = false, reverse = false; Soft pace, gait, stretch, way_angle; std::array<char, 32> doing{}; int doing_clip = -1; bool doing_over = false; double fell = 0;
    std::array<Quat, kCore> shown; std::array<Soft3, kCore> rest_q; std::array<V3, kCore> shown_v; V3 shown_p, shown_pv; Soft3 rest_p; bool fresh = true; double soft_w = 11;
    // feet
    struct Foot { V3 line, was; Easy easy; bool down = false, blocked = false, steps = false; int kind = 0; V3 lock; double yaw = 0, turn = 0, turn0 = 0, t = 0, takes = .3, lift = 0; Soft3 o; V3 o0; Soft z, toes; V3 A, K; Quat R, toe; }; std::array<Foot, 2> foot; double calm = 0; Soft drop, dip, seat_z, sits, narrow; Soft3 up;
    // life
    double breath = 0, breath_pace = .25, tired = 0; Soft lean_x, lean_y, reach, slump; Soft3 sway;
    // gaze
    double eye_yaw = 0, eye_pitch = 0, off_yaw = 0, off_pitch = 0, jump_t = 1, jump_takes = .05, fix_left = 0, small_left = 0, glance_yaw = 0, glance_pitch = -.05, small_yaw = 0, small_pitch = 0, react = 0, goal_yaw = 0, goal_pitch = 0; int mode = 0; Soft head_yaw, head_pitch, chest_yaw, tilt, rules; bool had_look = false; double eye_far = 5;
    double next_blink = 2, blink_t = 9; bool twice = false; double nod_t = 9, nod_amp = 0, nod_n = 1, next_nod = 3;
    // speech and face
    Speech speech; std::uint32_t said = 0; double said_at = 0, said_before = 0, gesture = .6; bool speaks = false, talks = false; std::array<Soft, 10> look_; Soft brow_beat, jaw_;
    std::array<std::array<Soft, 5>, 2> curl; std::array<Soft, 2> holds, aim; std::array<Quat, 2> aim_at; std::array<V3, 2> hold_at, hold_along; std::array<double, 2> hold_side{{0, 0}}; std::array<bool, 2> grips{{false, false}}, pole_any{{false, false}}; std::array<Soft3, 2> pole_soft; std::array<double, 2> wrist{{0, 0}}; std::array<std::array<Easy, 2>, 2> lower_easy; std::array<std::array<Easy, 2>, 2> arm_easy; std::array<std::array<Easy, 4>, 2> half_easy; std::array<Easy, 2> thigh_easy, round_easy, twist_easy, hand_easy; std::array<Soft3, 2> hold_soft;

    static std::size_t ix(int i) { return static_cast<std::size_t>(i); }
    V3& at(int b) { return pose.at[ix(b)]; } Quat& turn(int b) { return pose.turn[ix(b)]; }
    static bool fine(double x) { return std::isfinite(x) && std::abs(x) < 1e7; } static bool fine(const V3& v) { return fine(v.x) && fine(v.y) && fine(v.z); }
    void tidy(Ask& a) const {
        if (!fine(a.at)) a.at = last; if (!fine(a.yaw)) a.yaw = last_yaw; if (!fine(a.look)) a.looks = false; if (!a.says) a.says = ""; if (!a.doing) a.doing = ""; if (!a.sounds) a.sounds = ""; if (!fine(a.said_for)) a.said_for = 0; if (!fine(a.say_takes)) a.say_takes = 0; if (!fine(a.seat)) a.seat = 0; if (!fine(a.push)) a.push = V3(); if (!fine(a.floor[0]) || !fine(a.floor[1]) || !fine(a.floor_up) || a.floor_up.z < .2) a.uneven = false;
        a.seat = clamp(a.seat, 0, 1.2); const double p = length(a.push); if (p > 15) a.push *= 15 / p; for (Hold& h : a.hold) if (!fine(h.at) || !fine(h.along) || !fine(h.grip)) h.on = false;
    }
    /// between the frame of Ask::at and the space of the body, which looks along facing
    V3 to_body(const V3& p, const V3& o) const { const V3 d = p - o; const double s = std::sin(facing), c = std::cos(facing); return {d.x * c - d.y * s, d.x * s + d.y * c, d.z}; }
    V3 to_frame(const V3& p, const V3& o) const { const double s = std::sin(facing), c = std::cos(facing); return {o.x + p.x * c + p.y * s, o.y - p.x * s + p.y * c, o.z + p.z}; }

    void motion(const Ask& a) {
        jumped_ = !begun || length(a.at - last) > .4 + 14 * dt; went = jumped_ ? V3() : a.at - last; last = a.at; if (jumped_) { vel = Soft3(); facing = a.yaw; facing_v = 0; extra = 0; for (Foot& f : foot) f = Foot(); }
        const bool still = a.act == Act::Stand || a.act == Act::Sit || a.act == Act::Drive; V3 v(went.x / dt, went.y / dt, 0); carried = still && length(V3(vel.x.x, vel.x.y, 0)) > (carried ? 1.2 : 1.8); if (a.act == Act::Sit || a.act == Act::Drive || a.act == Act::Fall) v = V3(); vel.go(v, 16, dt); speed = carried ? 0 : length(vel.x);
        const bool can = a.act == Act::Stand || a.act == Act::Walk || a.act == Act::Run || a.act == Act::Crouch; moving = can && !carried && speed > (moving ? .12 : .22);
        // somebody who stands turns round with small steps; who walks follows the way
        double goal = a.yaw; if (a.free && a.looks && !moving && (a.act == Act::Stand)) { const V3 q = a.look - a.at; if (q.x * q.x + q.y * q.y > .09) { const double d = wrap(std::atan2(q.x, q.y) - facing); if (std::abs(d) > .95) extra += dt; else if (!turning) extra = std::max(0., extra - dt); if (extra > .5 || turning) goal = std::atan2(q.x, q.y); else goal = facing; } } else if (a.free && !moving && !a.looks && a.act == Act::Stand) extra = 0;
        const double off = wrap(goal - facing); if (jumped_ || ((a.act == Act::Sit || a.act == Act::Drive) && std::abs(off) < .02)) { facing = a.yaw; facing_v = 0; turning = false; last_yaw = a.yaw; return; } last_yaw = a.yaw;
        if (moving || !can) { turning = false; turned_for = 0; spring_yaw(clamp(off, -1.4, 1.4), 11); return; } turned_for = std::abs(off) > .14 ? turned_for + dt : 0; if (!turning && (std::abs(off) > .75 || turned_for > 1.1)) turning = true; if (turning && std::abs(off) < .03 && std::abs(facing_v) < .1) { turning = false; turned_for = 0; }
        if (turning) spring_yaw(clamp(off, -1.2, 1.2), !a.free && std::abs(off) > 1.2 ? 10 : 4.2); else { facing_v *= std::exp(-10 * dt); facing += facing_v * dt; } facing = wrap(facing);
    }
    void spring_yaw(double off, double w) { Soft s; s.x = 0; s.v = facing_v; s.go(off, w, dt); facing = wrap(facing + s.x); facing_v = s.v; }

    void speaking(const Ask& a) {
        std::uint32_t h = 2166136261u; for (const char* c = a.says; *c; ++c) h = (h ^ static_cast<unsigned char>(*c)) * 16777619u; if (!*a.says) { speaks = talks = false; said = 0; return; }
        if (h != said || a.said_for < said_at - .5) { if (h != said && !speech.play(a.sounds)) speech.set(a.says, a.say_takes); said = h; gesture = dice.in(.35, 1) * lively; said_before = a.said_for - 1e-3; } else said_before = said_at; said_at = a.said_for; speaks = said_at < speech.seconds(); talks = speaks && speech.talking(said_at);
    }

    // ------------------------------------------------------------------------------------------------------------ which movement
    /// the movement changes: what was shown runs on and dies away, so nothing jumps
    void change(double w) { fresh = true; soft_w = w; }
    static double natural(const Clip& c, double hips) { return c.way > .05 ? c.way * hips / c.seconds() : 0; }
    void set_clip(int c, double w, double from = 0) { if (c < 0 || (c == clip && !loco)) return; clip = c; clip_b = -1; mix_b = 0; loco = false; time = from; stay = 0; change(w); }
    void choose(const Moves& m, const Ask& a) {
        if (std::strncmp(doing.data(), a.doing, 31) != 0) { doing.fill(0); for (std::size_t i = 0; i < 31 && a.doing[i]; ++i) doing[i] = a.doing[i]; doing_clip = *a.doing ? m.find(doing.data()) : -1; doing_over = false; }
        // pointed or waved once: the hand comes down again
        if (doing_clip >= 0 && (over == doing_clip || clip == doing_clip) && !m[doing_clip].has(Clip::Loop) && (over == doing_clip ? over_time : time) > m[doing_clip].seconds() - .35) doing_over = true; const int work = doing_over ? -1 : doing_clip; const bool on_seat = a.act == Act::Sit || a.act == Act::Drive, whole = work >= 0 && m[work].seated(), top = work >= 0 && (m[work].has(Clip::Upper) || (moving && !m[work].has(Clip::Goes)) || (on_seat && !whole) || m[work].name == "carry" || (a.act == Act::Crouch && m[work].has(Clip::Once))); const int clip_was = clip; const double time_was = time, over_was = over == work ? over_time : 0; fell = a.act == Act::Fall ? fell + dt : fell; const bool falls = a.act == Act::Fall && fell > .14; stay += dt;
        if (a.act != Act::Fall && fell > 0) { if (fell > .14) dip.v -= clamp(9.81 * fell * .42, .3, 3.2); fell = 0; }
        const auto life_clip = [&](const Moves::Group& g, double lo, double hi) { bool in = false; for (int k = 0; k < g.n; ++k) in = in || g.i[ix(k)] == clip; if (!in || loco) set_clip(g.pick(static_cast<std::uint32_t>(dice.in(0, 999))), 8, dice.in(0, 5)); else if (g.n > 1 && stay > lerp(lo, hi, square_random(seed, static_cast<std::uint32_t>(clip)))) { int k = clip; while (k == clip) k = g.pick(static_cast<std::uint32_t>(dice.in(0, 999))); set_clip(k, 4.5, dice.in(0, 5)); } };
        const double s = pace.x; if (falls) set_clip(m.fall, 9); else if (a.act == Act::Fall) { } else if (a.act == Act::Swim) set_clip(speed > (clip == m.swim ? .2 : .4) ? m.swim : m.tread, 5);
        else if (a.act == Act::Sit) { if (work >= 0 && !top) set_clip(work, 7); else if (speaks && m.sit_talk.n) life_clip(m.sit_talk, 6, 14); else life_clip(m.sit, 14, 40); } else if (a.act == Act::Drive) set_clip(work >= 0 && !top ? work : m.car, 7);
        else if (moving) going(m, a, s); else if (a.act == Act::Crouch) set_clip(m.crouch, 9); else if (work >= 0 && !top) set_clip(work, 8, over_was); else if (a.listens && !speaks && m.listen.n) life_clip(m.listen, 9, 20); else life_clip(m.stand, 10, 26);
        if (clip < 0) set_clip(m.stand.pick(seed), 9);
        pace.go(speed, 13, dt); gait.go(moving ? speed : 0, 5.5, dt); const double slowly = a.hold[0].on ? clamp(3 - length(a.hold[0].along), 0, 1) : 1; time += dt * slowly; if (a.beat >= 0 && work >= 0 && clip == work && !top) time = std::min(a.beat, 1.) * m[clip].seconds(); if (!moving) stretch.go(1, 8, dt);
        // hands that speak or do something while the legs do something else
        int want = -1; const bool hands = !falls && a.act != Act::Swim && a.act != Act::Drive && !(work >= 0 && !top); if (top && !falls && a.act != Act::Swim) want = work; else if (hands && speaks && gesture > .45 && speed < 2.3 && !(a.act == Act::Sit && m.sit_talk.n)) { want = over; bool in = false; for (int k = 0; k < m.talk.n; ++k) in = in || m.talk.i[ix(k)] == over; if (!in) want = m.talk.pick(static_cast<std::uint32_t>(dice.in(0, 999))); }
        if (want != over) { over = want; over_time = want >= 0 && !top ? dice.in(0, 4) : top && clip_was == want ? time_was : 0; if (top) over_g = 1; change(top ? 8 : 6); } over_time += dt * slowly; if (a.beat >= 0 && top && over == work) over_time = std::min(a.beat, 1.) * m[over].seconds(); double g = top ? 1 : speaks ? clamp(gesture * (talks ? 1. : .75), .3, 1) : 0; over_g += (g - over_g) * (1 - std::exp(-4 * dt)); if (want < 0) over_g = top ? 1 : .5;
        { bool in = false; for (int k = 0; k < m.sit_talk.n; ++k) in = in || m.sit_talk.i[ix(k)] == clip; narrow.go(a.act == Act::Sit && in ? 1 : 0, 6, dt); if (!begun) narrow.x = a.act == Act::Sit && in; }
    }
    void going(const Moves& m, const Ask& a, double s) {
        const int walk = r.age > 68 && m.walk_old >= 0 ? m.walk_old : r.woman && m.walk_woman >= 0 ? m.walk_woman : m.walk_man; const V3 d = to_body(to_v(vel.x), V3()); double angle = std::atan2(d.x, d.y); const bool rev = std::abs(angle) > (reverse ? 1.65 : 1.95); if (rev) angle = wrap(angle + kPi);
        int A = walk, B = -1; double u = 0; if (a.act == Act::Crouch) A = m.crouch_walk; else if (rev && m.back >= 0) A = m.back; else if (!rev) { const double v1 = 1.95, v2 = 2.65, vr = std::max(3.2, natural(m[m.run], r.hips)); const double g = gait.x; if (g > v1) { if (g < v2) { B = m.jog; u = soft(v1, v2, g); } else { A = m.jog; B = m.run; u = soft(v2, vr, g); } } }
        if (!loco || rev != reverse || ((a.act == Act::Crouch) != (clip == m.crouch_walk))) { if (!loco) { int lead = first_foot; const double y0 = foot[0].A.y, y1 = foot[1].A.y; if (std::abs(y0 - y1) > .06) lead = y0 < y1 ? 0 : 1; phase = lead == 0 ? .60 : .10; way_angle.x = clamp(angle, -1.2, 1.2); way_angle.v = 0; } change(11); } loco = true; reverse = rev; clip = A; clip_b = B; mix_b = u; way_angle.go(clamp(angle, -1.6, 1.6), 9, dt);
        const double h = r.hips / .945, v = std::max(s, .15) / std::sqrt(h), side = std::abs(std::sin(way_angle.x)); double S = v < 2.2 ? 1.22 * std::pow(v, .58) : lerp(1.22 * std::pow(v, .58), 2 * v / (2.5 + .085 * v), soft(2.0, 2.7, v)); S *= h * walk_own * (1 - .3 * side) * (1 - .30 * soft(.4, 2.2, std::abs(facing_v))) * (rev ? .78 : 1) * (r.age > 68 ? .82 : 1) * (a.act == Act::Crouch ? .72 : 1);
        const double own = std::max(.3, std::abs(lerp(m[A].way, B >= 0 ? m[B].way : m[A].way, u)) * r.hips); stretch.go(clamp(S / own, .25, 1.7), 14, dt); const double way = std::sqrt(went.x * went.x + went.y * went.y); phase += std::min(way / (stretch.x * own), 1.75 * dt / std::sqrt(h)) * (rev && m.back < 0 ? -1 : 1); phase -= std::floor(phase);
    }
    static V3 to_v(const V3& v) { return v; }
    void source(const Moves& m, Frame& f) const { read(m, f, 0); }
    void read(const Moves& m, Frame& f, double later) const {
        if (loco) { const double p = phase + later * speed / std::max(.3, stretch.x * std::abs(m[clip].way) * r.hips); m.sample(clip, (p + m[clip].strike) * m[clip].seconds(), f); if (clip_b >= 0 && mix_b > 1e-3) { Frame g; m.sample(clip_b, (p + m[clip_b].strike) * m[clip_b].seconds(), g); blend(f, g, mix_b); } } else m.sample(clip, time + later, f);
        if (over < 0) return; Frame g; m.sample(over, over_time + later, g); static const std::array<double, 9> share{{0, .12, .25, .45, .7, .9, .5, .4, .4}}; for (std::size_t i = 1; i < kCore; ++i) { const double k = i < 9 ? share[i] : (i - 9) % 8 < 4 ? 1 : 0; if (k > 0) f.q[i] = turn_mix(f.q[i], g.q[i], k * over_g); }
    }
    /// what was shown before the last change runs on like a mass and goes over into the new movement
    void inertia(const Moves& m, Frame& f) {
        if (jumped_ && !begun) { for (std::size_t i = 0; i < kCore; ++i) { shown[i] = f.q[i]; shown_v[i] = V3(); rest_q[i] = Soft3(); } shown_p = f.pelvis; shown_pv = V3(); rest_p = Soft3(); fresh = false; }
        if (fresh) { Frame g; read(m, g, .01); for (std::size_t i = 0; i < kCore; ++i) { rest_q[i].x = log_of(shown[i] * inv(f.q[i])) ; const double n = length(rest_q[i].x); if (n > 2.9) rest_q[i].x *= 2.9 / n; const V3 v = log_of(g.q[i] * inv(f.q[i])) * 100.; rest_q[i].v = shown_v[i] - v; const double k = length(rest_q[i].v); if (k > 9) rest_q[i].v *= 9 / k; } rest_p.x = shown_p - f.pelvis; rest_p.v = shown_pv - (g.pelvis - f.pelvis) * 100.; const double k = length(rest_p.v); if (k > 2) rest_p.v *= 2 / k; fresh = false; }
        for (std::size_t i = 0; i < kCore; ++i) { Soft3& s = rest_q[i]; s.go(V3(), soft_w, dt); Quat q = turn_of(s.x) * f.q[i]; V3 v = log_of(q * inv(shown[i])) / dt; const double n = length(v); if (n > 17) { v *= 17 / n; q = turn_of(v * dt) * shown[i]; s.x = log_of(q * inv(f.q[i])); s.v = V3(); } shown_v[i] = lerp(shown_v[i], v, .6); shown[i] = q; f.q[i] = q; }
        rest_p.go(V3(), soft_w, dt); f.pelvis += rest_p.x; shown_pv = lerp(shown_pv, (f.pelvis - shown_p) / dt, .6); shown_p = f.pelvis;
    }

    // ------------------------------------------------------------------------------------------------------------ small things that never stop
    struct Look { double smile, in, out, frown, squint, jaw, slump, lids; };        // in 1: 6.6 mm, out 1: 5.0 mm up, frown 1: 4.2 mm towards the nose and 3.6 mm down, smile 1: corners 8.5 mm. A grown face shows sorrow with 2 mm at the inner ends of the brows, anger with 3 mm inwards and down, surprise with 4
    static constexpr double kLids = .04;                                            // awake and at rest the upper lid stands 3.5 to 4.5 mm above the middle of the pupil and covers the iris by one or two millimetres. The figures are built exactly so (lids= in gp_face.py, a millimetre lower than when this was .19): more here, and everybody looks half asleep
    static const Look& mood_of(Mood m) { static const std::array<Look, 7> l{{{.07, 0, 0, 0, 0, 0, 0, 0}, {.72, .10, .14, 0, .42, .02, -.02, 0}, {-.30, .36, -.10, .10, .08, 0, .09, .10}, {-.15, .36, .08, .26, .12, 0, .02, 0}, {-.24, -.16, -.10, .72, .32, 0, -.03, 0}, {.05, .62, .72, 0, -.40, .20, -.05, -.08}, {-.08, .08, -.12, 0, .10, .02, .08, .16}}}; return l[std::min<std::size_t>(static_cast<std::size_t>(m), 6)]; }
    Soft bob; Soft3 mid, stance; V3 eyes_b{0, .1, 1.63}, head_f; double head_goal = 0, head_goal_p = 0, chest_goal = 0;
    double age_share() const { return clamp((r.age - 60) / 25, 0, 1); }

    void life(const Ask& a) {
        const double work = clamp(speed / 4.5, 0, 1); tired += (work - tired) * (1 - std::exp(-dt / (work > tired ? 22 : 45))); const double goal = speaks ? (talks ? .16 : .75) : lerp(.23, .62, tired) * (1 + .15 * wander(seed, 3, clock * .1)); breath_pace += (goal - breath_pace) * (1 - std::exp(-3 * dt)); breath += breath_pace * dt; breath -= std::floor(breath);
        const V3 ac = to_body(vel.v, V3()); lean_x.go(moving ? clamp(-ac.y * .022, -.13, .13) : 0, 7, dt); lean_y.go(moving ? clamp(speed * facing_v / kGravity * .75, -.2, .2) : 0, 6, dt); slump.go(mood_of(a.mood).slump + .10 * age_share(), 1.5, dt); sway.go(a.push * -.022, 4.5, dt); dip.go(0, 8.5, dt); if (dip.x < -.36 * r.hips) { dip.x = -.36 * r.hips; dip.v = std::max(0., dip.v); }
        bob.go(0, 9, dt); brow_beat.go(0, 7, dt); if (speaks && speech.beat(said_before, said_at)) { if (dice() < .65) bob.v -= dice.in(.35, 1.1) * lively; if (dice() < .30) brow_beat.v += dice.in(4, 9) * lively; }
        gaze(a);
    }
    void jump_to(double yaw, double pitch) { off_yaw = clamp(wrap(eye_yaw - yaw), -2.5, 2.5); off_pitch = eye_pitch - pitch; const double n = std::sqrt(off_yaw * off_yaw + off_pitch * off_pitch); jump_t = 0; jump_takes = .022 + .125 * std::min(n, 1.2); goal_yaw = yaw; goal_pitch = pitch; if (n > .32 && blink_t > .7 && dice() < .55) blink_t = 0; }
    void gaze(const Ask& a) {
        const V3 E = to_frame(eyes_b, a.at); double yaw = facing, pitch = 0; bool fresh_ = false; fix_left -= dt; small_left -= dt; eye_far = 12;
        if (a.looks) {
            const V3 d = a.look - E; eye_far = std::max(.15, length(d)); yaw = dir_yaw(d); pitch = clamp(dir_pitch(d), -1.3, 1.3); if (!had_look) { mode = 0; fix_left = dice.in(2, 4); glance_yaw = glance_pitch = 0; }
            if (fix_left <= 0) { if (mode == 0 && !a.doing[0]) { mode = 1; fresh_ = true; const double k = dice() < .5 ? -1 : 1; glance_yaw = k * dice.in(.14, .50); glance_pitch = speaks && dice() < .45 ? dice.in(.05, .20) : dice.in(-.30, .02); fix_left = speaks ? dice.in(.6, 1.7) : a.listens ? dice.in(.35, 1.0) : dice.in(.6, 2.2); } else { mode = 0; fresh_ = true; glance_yaw = glance_pitch = 0; fix_left = speaks ? dice.in(1.5, 3.6) : a.listens ? dice.in(3, 7.5) : dice.in(2, 5); } }
            if (small_left <= 0) { fresh_ = fresh_ || mode == 0; const double q = dice(); const double k = .032 / eye_far; small_yaw = q < .38 ? -k : q < .76 ? k : 0; small_pitch = q < .76 ? 0 : -2.1 * k; small_left = dice.in(.45, 1.7); }
        } else {
            if (had_look) fix_left = std::min(fix_left, .1);
            if (fix_left <= 0) { fresh_ = true; const double q = dice(), k = dice() < .5 ? -1 : 1; if (a.act == Act::Drive) { glance_yaw = q < .80 ? dice.in(-.14, .14) : q < .90 ? k * .60 : 0; glance_pitch = q < .90 ? dice.in(-.09, .0) : -.50; fix_left = q < .80 ? dice.in(.8, 3) : dice.in(.35, .7); } else if (speed > 2.2) { glance_yaw = k * dice.in(0, .12); glance_pitch = dice.in(-.24, -.08); fix_left = dice.in(.6, 2); } else if (moving) { glance_yaw = q < .72 ? k * dice.in(0, .16) : k * dice.in(.25, .85); glance_pitch = q < .35 ? dice.in(-.42, -.26) : dice.in(-.15, .02); fix_left = dice.in(.7, 2.8); } else { glance_yaw = q < .4 ? k * dice.in(0, .2) : k * dice.in(.2, .95); glance_pitch = q > .85 ? dice.in(-.55, -.3) : dice.in(-.20, .07); fix_left = dice.in(1.1, 4.8); } }
            if (small_left <= 0) { small_yaw = dice.in(-.012, .012); small_pitch = dice.in(-.009, .009); small_left = dice.in(.25, 1.1); fresh_ = true; } yaw += moving ? clamp(facing_v * .40, -.7, .7) : 0;
        }
        const double Y = yaw + glance_yaw + small_yaw, P = clamp(pitch + glance_pitch + small_pitch, -1.35, 1.3); const double far_ = std::abs(wrap(Y - goal_yaw)) + std::abs(P - goal_pitch); if (jumped_) { goal_yaw = Y; goal_pitch = P; jump_t = 9; react = 0; if (!begun) { head_yaw.x = 0; } }
        if (fresh_ && a.looks == had_look) { jump_to(Y, P); react = 0; } else if (a.looks != had_look || far_ > .09 || react > 0) { if (react <= 0) react = a.looks ? dice.in(.12, .24) : .05; react -= dt; if (react <= 0) { react = 0; jump_to(Y, P); had_look = a.looks; } } else { goal_yaw = Y; goal_pitch = P; }
        jump_t += dt; const double k = 1 - soft(0, jump_takes, jump_t); eye_yaw = goal_yaw + off_yaw * k; eye_pitch = goal_pitch + off_pitch * k;
        // the head follows a moment later and not all the way, the chest later still
        const double A = clamp(wrap(goal_yaw - facing), -2.2, 2.2), aA = std::abs(A), small_ = mode == 1 && a.looks ? .45 : 1; if (jump_t > .07) { head_goal = clamp(A * (.38 + .50 * soft(.08, .75, aA)) * small_, -1.30, 1.30); head_goal_p = clamp(goal_pitch * (.42 + .35 * soft(.1, .8, std::abs(goal_pitch))) * small_, -.75, .55); } if (jump_t > .20) chest_goal = sign(A) * std::min(.45, .40 * std::max(0., aA - .42));
        if (aA > 2.0) { head_goal *= .3; chest_goal = 0; } const double tempo = lerp(1, .68, age_share()); head_yaw.x -= facing_v * dt * .7; head_yaw.go(head_goal, 7.2 * tempo, dt); head_pitch.go(head_goal_p, 7.2 * tempo, dt); chest_yaw.go(moving ? chest_goal * .5 : chest_goal, 3.4 * tempo, dt); tilt.go(tilt_side * (a.listens ? .075 : .02) + .035 * wander(seed, 9, clock * .13) + (a.mood == Mood::Sad ? .04 : 0), 2.2, dt); rules.go(!a.looks && ((doing_clip >= 0 && a.act != Act::Drive) || a.act == Act::Swim) ? 0 : 1, 5, dt); if (!begun) { rules.x = 1; rules.v = 0; }
        // nodding while one listens
        next_nod -= a.listens && a.looks && !speaks ? dt : 0; if (next_nod <= 0) { nod_t = 0; nod_amp = dice.in(.045, .11); nod_n = std::floor(dice.in(1, 3.99)); next_nod = dice.in(2.6, 7.5); } nod_t += dt;
        next_blink -= dt * (a.mood == Mood::Worried ? 1.5 : 1) * (speaks ? 1.35 : 1); blink_t += dt; if (next_blink <= 0) { blink_t = 0; twice = dice() < .12; next_blink = dice.in(2.0, 6.8); } if (twice && blink_t > .27) { blink_t = 0; twice = false; }
        const double b = blink_t, was = blink; blink = b < .065 ? soft(0, .065, b) : b < .085 ? 1 : 1 - soft(.085, .20, b); if (std::strstr(doing.data(), "sleep")) blink = 1; blink = towards(was, blink, 17 * dt);
    }
    double nodding() const { const double f = 2.0, end_ = nod_n / f; if (nod_t > end_) return 0; const double s = std::sin(kPi * f * nod_t); return -nod_amp * s * s * (1 - .55 * nod_t / end_); }

    // ------------------------------------------------------------------------------------------------------------ feet and pelvis
    void base(const Moves& m, const Ask& a, const Frame& f) {
        const bool on_seat = a.act == Act::Sit || a.act == Act::Drive; if (!begun) { sits.x = on_seat; mid.x = m[clip].middle; stance.x = loco ? V3() : m[clip].stance; pace.x = 0; stretch.x = 1; } sits.go(on_seat ? 1 : 0, 7, dt); if (on_seat) mid.go(m[clip].middle, 7, dt); stance.go(loco || a.act == Act::Swim || a.act == Act::Fall ? V3() : m[clip].stance, 11, dt);
        at(b_root) = V3(); turn(b_root) = Quat{}; water.go(deep, 6, dt); at(b_pelvis) = r.at[b_pelvis] + V3(0, 0, water.x) + (f.pelvis - V3(mid.x.x, mid.x.y, 0) * sits.x - stance.x * (1 - sits.x)) * r.hips; turn(b_pelvis) = f.q[c_pelvis]; const double k = loco ? stretch.x : 1, th = loco ? way_angle.x : 0;
        for (int s = 0; s < 2; ++s) {
            const int d = s * kSide, c = s * c_side; Foot& g = foot[ix(s)]; const Quat t = turn(b_pelvis) * f.q[ix(c_thigh + c)], u = t * f.q[ix(c_calf + c)], v = u * f.q[ix(c_foot + c)]; const V3 H = at(b_pelvis) + turn(b_pelvis).turn(r.bone(b_thigh + d, b_pelvis)), K = H + t.turn(r.bone(b_calf + d, b_thigh + d)); V3 A = K + u.turn(r.bone(b_foot + d, b_calf + d)); turn(b_thigh + d) = t; turn(b_calf + d) = u; g.R = v; turn(b_ball + d) = f.q[ix(c_ball + c)]; g.K = K - H; g.line = A - H;
            if (loco) { const V3 rest = r.at[ix(b_foot + d)]; const double y = (A.y - rest.y) * k; A.x += std::sin(th) * y; A.y = rest.y + std::cos(th) * y; if (k < 1) { A.z = rest.z + (A.z - rest.z) * lerp(.55, 1, k); g.R = turn_mix(rz(-yaw_of_turn(v)), v, lerp(.45, 1, k)); } } g.A = A;
        }
        want_touch = f.touch;
    }
    unsigned want_touch = 15;

    void feet(const Ask& a) {
        const bool ground = a.act != Act::Swim && a.act != Act::Fall; const V3 n = a.uneven ? unit(a.floor_up) : V3(0, 0, 1); if (begun) up.go(to_body(n, V3()), 12, dt); else up.set(to_body(n, V3())); const Quat slope = between({0, 0, 1}, up.x); calm += dt; const bool other_steps[2] = {foot[1].steps, foot[0].steps}; double need = 0, soft_need = 0; const double L_ = sits.x > .5 ? .94 : .9965;
        for (int s = 0; s < 2; ++s) {
            const std::size_t i = ix(s); Foot& g = foot[i]; const double z0 = a.uneven ? clamp(a.floor[i] - a.at.z, -.6, .6) : 0; if (begun) g.z.go(z0, g.down ? 22 : 16, dt); else g.z.set(z0); const unsigned bits = (want_touch >> (2 * s)) & 3u; V3 A = g.A; A.z += g.z.x; if (a.act == Act::Sit) A.x += a.feet_side; if (a.act == Act::Sit && a.feet_to < 5 && a.feet_from <= a.feet_to) A.y = clamp(A.y, a.feet_from, a.feet_to); Quat R = part_of(slope, bits ? 1 : .6) * g.R; const double lean = yaw_of_turn(R);
            const int kind = bits & 2u ? 1 : 0; const V3& pt = kind ? r.ball[i] : r.heel[i]; const bool want = ground && bits != 0; if (!want || (sits.x >= .5 && length(g.o.x) < .03)) g.blocked = false; if (carried || (a.act == Act::Sit || a.act == Act::Drive)) if (g.down) g.lock += went;
            if (g.steps) {
                g.t += dt / g.takes; const double u = g.t, q = 1 - soft(0, 1, u); g.o.x = V3(g.o0.x * q, g.o0.y * q, g.o0.z * q + g.lift * std::pow(std::sin(kPi * std::min(u, 1.)), 1.4)); g.o.v = V3(); g.turn = g.turn0 * q; if (u >= 1 || !ground) { g.steps = false; calm = 0; }
            } else if (g.down && !want) { g.down = false; g.o.v = V3(); }
            Quat Rn = rz(-g.turn) * R;
            if (!g.steps && want && !g.blocked && (!g.down || kind != g.kind)) { const V3 C = A + g.o.x + Rn.turn(pt); if (g.down || C.z - g.z.x < (loco ? .05 : .022)) { g.kind = kind; g.lock = to_frame(C, a.at); if (!g.down || !loco) g.yaw = facing + lean + g.turn; g.down = true; } }
            if (g.down) {
                g.lock.z += (a.at.z + z0 - g.lock.z) * (1 - std::exp(-30 * dt)); double w = wrap(g.yaw - facing - lean); if (loco) { const double c = clamp(w, -.62, .62); g.yaw += c - w; w = c; } g.turn = w; Rn = rz(-w) * R; const V3 C = to_body(g.lock, a.at); g.o.x = C - Rn.turn(pt) - A; const double e = std::sqrt(g.o.x.x * g.o.x.x + g.o.x.y * g.o.x.y);
                if (loco) { if (e > .30 * std::max(1., stretch.x)) { g.down = false; g.blocked = true; } }
                else if (sits.x < .5 && !other_steps[s] && !foot[ix(1 - s)].steps && (e > .085 || std::abs(w) > .40 || (calm > 1.6 && (e > .055 || std::abs(w) > .22)))) { g.steps = true; g.down = false; g.t = 0; g.o0 = g.o.x; g.turn0 = w; g.takes = clamp(.27 + .35 * e, .27, .42); g.lift = clamp(.028 + .12 * e, .028, .075); }
                else if (sits.x >= .5 && e > .12) { g.down = false; g.blocked = true; }
            } else if (!g.steps) { g.o.go(V3(), loco ? 11 : 9, dt); g.turn *= std::exp(-9 * dt); }
            A += g.o.x; { const V3 F = to_body(g.was, a.at), D = A - F; const double n_ = length(D), top_ = 13 * dt; if (begun && !jumped_ && n_ > top_) { const V3 B = F + D * (top_ / n_); g.o.x += B - A; g.o.v = V3(); A = B; } g.was = to_frame(A, a.at); } Rn = rz(-g.turn) * R;
            // no shoe below the ground
            const double low = std::min((A + Rn.turn(r.heel[i])).z, (A + Rn.turn(r.ball[i])).z) - g.z.x; if (ground && low < 0) A.z += std::min(-low, .03 + 3 * dt * (begun ? 1 : 1e4)); const double pitch = std::asin(clamp(Rn.turn({0, 1, 0}).z, -1, 1)); g.toes.go(g.down && g.kind ? clamp(-pitch, 0, 1.0) : 0, 30, dt); g.R = Rn = g.easy.go(Rn, 19, 14, dt); g.A = A; const V3 S = sole(A, Rn, r.ball[i]); probe[i] = to_frame(S, a.at);
            // how deep the pelvis has to be so that this leg reaches
            if (ground) { const V3 H = at(b_pelvis) + turn(b_pelvis).turn(r.bone(b_thigh + s * kSide, b_pelvis)); const double L = (r.thigh[i] + r.calf[i]) * L_, x = H.x - A.x, y = H.y - A.y, h2 = L * L - x * x - y * y, z = A.z + std::sqrt(std::max(h2, .01)) - H.z; soft_need = std::min(soft_need, z); if (g.down) need = std::min(need, z); }
        }
        const double follow = a.uneven ? .5 * (foot[0].z.x + foot[1].z.x) : 0; V3& P = at(b_pelvis); if (sits.x > .5 || !ground) { need = 0; soft_need = 0; } drop.go(std::min(soft_need, follow), 17, dt); if (!begun) { drop.x = std::min(need, follow); drop.v = 0; } if (drop.x > need) { drop.x = need; } P.z += drop.x + dip.x; if (ground && sits.x < .9) { double low = -9; for (int s = 0; s < 2; ++s) { const std::size_t i = ix(s); if (foot[i].down) low = std::max(low, foot[i].A.z + .40 * (r.thigh[i] + r.calf[i])); } if (P.z < low) { P.z = low; dip.v = std::max(dip.v, 0.); } }
        { const double off = a.seat > 0 && (a.act == Act::Sit || a.act == Act::Drive) ? a.seat + r.seat - P.z : 0; if (begun) seat_z.go(off, 7, dt); else seat_z.set(off); P.z += seat_z.x; }
    }
    static V3 sole(const V3& A, const Quat& R, const V3& pt) { return A + R.turn(pt); }

    void trunk(const Ask& a, const Frame& f) {
        const double amp = 1 + 2.6 * tired, b = breath < .40 ? soft(0, .40, breath) : 1 - soft(.40, .93, breath), bent = lean_x.x - slump.x - reach.x + dip.x * .55 / r.hips + sway.x.y, roll = lean_y.x + sway.x.x; chest_in = b * amp; const double quiet = moving ? .4 : 1;
        // the legs reach for the feet from the pelvis that leans a little too
        turn(b_pelvis) = rz(-chest_yaw.x * .10) * ry(roll * .5 + .006 * quiet * wander(seed, 21, clock * .21)) * rx(bent * .35) * turn(b_pelvis); at(b_pelvis) += V3(.004 * wander(seed, 22, clock * .17), .004 * wander(seed, 23, clock * .23), 0) * (quiet * (1 - sits.x));
        for (int s = 0; s < 2; ++s) {
            const int d = s * kSide; const std::size_t i = ix(s); Foot& g = foot[i]; const V3 H = at(b_pelvis) + turn(b_pelvis).turn(r.bone(b_thigh + d, b_pelvis)); V3 A = g.A; const V3 u = unit(A - H); const V3 bent_knee = turn(b_thigh + d).turn({0, 1, 0}) * .04 + g.K - g.line * (dot(g.K, g.line) / std::max(1e-6, dot(g.line, g.line))); const V3 pole = rz(-g.turn * .6).turn(between(g.line, u).turn(bent_knee)); const V3 K = two_bones(H, A, r.thigh[i], r.calf[i], pole, sits.x > .5 ? .95 : .9995);
            const Quat t0 = rz(-g.turn * .5) * turn(b_thigh + d), c0 = rz(-g.turn * .8) * turn(b_calf + d), t = between(t0.turn(r.bone(b_calf + d, b_thigh + d)), K - H) * t0, c = between(c0.turn(r.bone(b_foot + d, b_calf + d)), A - K) * c0; at(b_thigh + d) = H; turn(b_thigh + d) = t; at(b_calf + d) = K; turn(b_calf + d) = c; at(b_foot + d) = A; turn(b_foot + d) = g.R; at(b_ball + d) = A + g.R.turn(r.bone(b_ball + d, b_foot + d)); const Quat own = turn(b_ball + d); const double w = clamp(g.toes.x / .15, 0, 1); { Quat q = turn_mix(own, rx(g.toes.x), w); const V3 v = log_of(q * inv(g.toe)); const double n = length(v), top_ = 11 * dt; if (begun && n > top_) q = turn_of(v * (top_ / n)) * g.toe; g.toe = q; turn(b_ball + d) = g.R * q; }
        }
        for (int i = 0; i < 5; ++i) { const int k = b_spine_01 + i; const double in = i >= 3 ? .010 * amp * b : 0; const Quat add = rz(-chest_yaw.x * .18) * ry(roll * .10 + (i < 3 ? .003 * quiet * wander(seed, 24 + static_cast<std::uint32_t>(i), clock * .19) : 0)) * rx(bent * .13 + in); at(k) = joint(k); turn(k) = turn(k - 1) * add * f.q[ix(c_spine_01 + i)]; }
        // neck and head: where the movement has them, turned to where one looks
        const Quat n1 = turn(b_spine_05) * f.q[c_neck_01], n2 = n1 * f.q[c_neck_02], h = n2 * f.q[c_head]; const V3 now = h.turn({0, 1, 0}), chest = turn(b_spine_05).turn({0, 1, 0}); const double cy = dir_yaw(V3(chest.x, std::max(chest.y, .05), 0)) * (a.act == Act::Swim ? 0 : 1); double y = head_yaw.x + .02 * wander(seed, 31, clock * .33), p = head_pitch.x + .014 * wander(seed, 32, clock * .41); y = lerp(dir_yaw(now), clamp(y, cy - 1.15, cy + 1.15), rules.x); p = lerp(dir_pitch(now), p, rules.x) + nodding() + bob.x + .10 * sway.v.y; const Quat D = ry(tilt.x - roll * .55) * between(now, dir_of(y, clamp(p, -.95, .7)));
        const V3 turn_ = log_of(D); const double big = length(turn_); const Quat D_ = big > 1.75 ? turn_of(turn_ * (1.75 / big)) : D; at(b_neck_01) = joint(b_neck_01); turn(b_neck_01) = part_of(D_, .28) * n1; at(b_neck_02) = joint(b_neck_02); turn(b_neck_02) = part_of(D_, .62) * n2; at(b_head) = joint(b_head); turn(b_head) = D_ * h; eyes_b = at(b_head) + turn(b_head).turn((r.bone(b_eye, b_head) + r.bone(b_eye + kSide, b_head)) * .5);
    }
    double chest_in = 0;
    V3 joint(int b) const { const std::size_t p = ix(parent_of(b)); return pose.at[p] + pose.turn[p].turn(r.at[ix(b)] - r.at[p]); }

    // ------------------------------------------------------------------------------------------------------------ arms and hands
    void arms(const Ask& a, const Frame& f) {
        double far_ = -1;
        for (int s = 0; s < 2; ++s) {
            const int d = s * kSide, c = s * c_side; const std::size_t i = ix(s); const double k = s ? 1 : -1; const Hold& h = a.hold[i]; Soft& w = holds[i]; { const V3 G = to_body(h.at, a.at); grips[i] = h.on && a.act != Act::Fall && a.act != Act::Swim && G.y > -.12 && length(G - at(b_spine_05)) < r.upper[i] + r.lower[i] + .55; } const bool on = grips[i]; w.go(on ? 1 : 0, 9, dt); if (!begun) w.x = on;
            const int cl = b_clavicle + d, ua = b_upperarm + d, la = b_lowerarm + d, ha = b_hand + d; at(cl) = joint(cl); turn(cl) = turn(b_spine_05) * ry(-k * (.022 * chest_in * (1 + tired) + (a.mood == Mood::Worried ? .05 : 0))) * f.q[ix(c_clavicle + c)]; at(ua) = joint(ua);
            const double lag = moving ? 0 : .010; turn(ua) = turn(cl) * ry(lag * wander(seed, 40 + static_cast<std::uint32_t>(s), clock * .27)) * rx(lag * wander(seed, 42 + static_cast<std::uint32_t>(s), clock * .22) - .4 * bent_()) * f.q[ix(c_upperarm + c)]; { const V3 down = inv(turn(b_spine_05)).turn(turn(ua).turn(unit(r.bone(la, ua)))); const double off = std::asin(clamp(k * down.x, -1, 1)), hang = soft(-.72, -.92, down.z) * (doing_clip >= 0 ? .3 : 1); const Quat C = turn(b_spine_05); turn(ua) = C * ry(k * hang * (.62 * std::max(0., off - .15) - r.arms_out)) * inv(C) * turn(ua); }          // recorded arms hang a little too far away
            at(la) = joint(la); turn(la) = turn(ua) * f.q[ix(c_lowerarm + c)]; at(ha) = joint(ha); turn(ha) = turn(la) * f.q[ix(c_hand + c)];
            // whoever talks on a seat keeps the elbows at the body and the hands in front of it: beside him are armrests and other people
            if (narrow.x > 1e-3) {
                const V3 S = at(ua), E0 = at(la), W0 = at(ha), u0 = unit(E0 - S); const double size = r.height / 1.7, x0 = k * W0.x, x1 = x0 > .19 * size ? (.19 + .12 * std::tanh((x0 / size - .19) / .24)) * size : x0, off = std::asin(clamp(k * u0.x, -1, 1)), off1 = off > .24 ? .24 + .22 * std::tanh((off - .24) / .5) : off;
                const V3 u1 = V3(k * std::sin(off1), 0, 0) + unit(V3(0, u0.y, u0.z)) * std::cos(off1); V3 W = lerp(W0, V3(k * x1, W0.y + .55 * (x0 - x1), W0.z + .10 * (x0 - x1)), narrow.x); const V3 E = two_bones(S, W, r.upper[i], r.lower[i], lerp(u0, u1, narrow.x), .97);
                const Quat ua0 = turn(ua), la0 = turn(la); turn(ua) = between(ua0.turn(r.bone(la, ua)), E - S) * ua0; turn(la) = between(la0.turn(r.bone(ha, la)), W - E) * la0; at(la) = joint(la); at(ha) = joint(ha); turn(ha) = turn(la) * f.q[ix(c_hand + c)];
            }
            // who points at something, points at what he looks at
            { const bool point = a.looks && !doing_over && std::strncmp(doing.data(), "point_", 6) == 0 && (doing[6] == 'r') == (s == 1); const V3 have = unit(at(ha) - at(ua)), want = unit(to_body(a.look, a.at) - at(ua)); aim[i].go(point ? soft(-.75, -.25, have.z) * (1 - soft(1.1, 1.6, std::acos(clamp(dot(have, want), -1, 1)))) : 0, 9, dt); if (aim[i].x > .01) { if (point) aim_at[i] = between(have, want); const Quat D = part_of(aim_at[i], aim[i].x); turn(ua) = D * turn(ua); turn(la) = D * turn(la); turn(ha) = D * turn(ha); at(la) = joint(la); at(ha) = joint(ha); } }
            if (on) { const V3 G = to_body(h.at, a.at), B = to_body(h.along, V3()); if (w.x > 1e-3 && length(G - hold_at[i]) > .02 + 3 * dt) { hold_soft[i].x += hold_at[i] - G; hold_soft[i].v = V3(); } hold_at[i] = G; hold_along[i] = B; } hold_soft[i].go(V3(), 9, dt); if (w.x < 1e-3) { hold_soft[i] = Soft3(); hold_side[i] = 0; hand_easy[i].any = pole_any[i] = arm_easy[i][0].any = arm_easy[i][1].any = false; continue; }
            const double u = w.x > .985 && on ? 1 : clamp(w.x, 0, 1); const V3 goal = lerp(held_point(r, pose, s), hold_at[i] + hold_soft[i].x, u), S = at(ua); const double L = (r.upper[i] + r.lower[i]); const V3 pole0 = at(la) - S, chest = turn(b_spine_05).turn(V3(k * .42, -.40, -.80)); const V3 lo0 = at(ha) - at(la); Quat hand = turn(ha); const Quat ua0 = turn(ua), la0 = turn(la); V3 E = at(la), W;
            { const V3 line = unit(goal - S), want = unit(lerp(pole0 - line * dot(pole0, line), (chest - line * dot(chest, line)) * L * .5, u)); if (pole_any[i]) pole_soft[i].go(want, 11, dt); else pole_soft[i].set(want); pole_any[i] = true; } const V3 pole = pole_soft[i].x;
            for (int n = 0; n < 6; ++n) {
                W = goal - hand.turn(r.palm[i]); V3 G = W; E = two_bones(S, G, r.upper[i], r.lower[i], pole, .9985); const V3 fore = unit(G - E); if (n == 5) { W = G; break; } if (n == 4) { hand = hand_easy[i].go(hand, 9, 12, dt); continue; }
                const Quat plain = between(lo0, fore) * turn(ha); if (length(hold_along[i]) > 1e-6) { V3 K = unit(hold_along[i]); if (hold_side[i] == 0 || length(hold_along[i]) > 1.5) hold_side[i] = length(hold_along[i]) <= 1.5 && dot(K, plain.turn(r.knuckles[i])) < 0 ? -1 : 1; K *= hold_side[i]; V3 F = fore - K * dot(fore, K); if (length(F) < .25) F += V3(0, .3, .1) - K * dot(V3(0, .3, .1), K); F = unit(F); hand = turn_mix(plain, Quat::axes(F, K, cross(F, K)) * inv(Quat::axes(r.ahead[i], r.knuckles[i], cross(r.ahead[i], r.knuckles[i]))), u); } else hand = plain;
            }
            turn(ua) = between(ua0.turn(r.bone(la, ua)), E - S) * ua0; turn(la) = between(la0.turn(r.bone(ha, la)), W - E) * la0; turn(ua) = arm_easy[i][0].go(turn(ua), 17, 13, dt); turn(la) = arm_easy[i][1].go(turn(la), 17, 13, dt); at(la) = joint(la); at(ha) = joint(ha); turn(ha) = hand; if (on && length(hold_along[i]) <= 1.5) far_ = std::max(far_, length(goal - hand.turn(r.palm[i]) - S) - .955 * L);
        }
        // what is too far away: the back bends towards it
        if (far_ > 0) reach.x = std::min(1.1, reach.x + std::min(far_ * 30, 2.2) * dt); else if (far_ < -.05) reach.x = std::max(0., reach.x - .5 * dt * std::min(1., -far_ * 4));
    }
    double bent_() const { return lean_x.x - slump.x; }

    void limbs() {
        for (int s = 0; s < 2; ++s) {
            const int d = s * kSide; const std::size_t i = ix(s); const int cl = b_clavicle + d, ua = b_upperarm + d, la = b_lowerarm + d, ha = b_hand + d, th = b_thigh + d, ca = b_calf + d, fo = b_foot + d;
            // the elbow only bends: what turns the forearm round belongs to its lower end
            { const Quat q = inv(turn(ua)) * turn(la); turn(la) = turn(ua) * q * inv(round_easy[i].go(twist_of(q, unit(r.bone(ha, la))), 14, 10, dt)); }
            const auto twist = [&](int b, int limb, int low, bool upper) { const V3 ax = unit(r.bone(low, limb)); const double u = r.along[ix(b)]; at(b) = joint(b); if (upper) { const Quat t = twist_of(inv(turn(parent_of(limb))) * turn(limb), ax); turn(b) = turn(limb) * part_of(t, u - 1); } else turn(b) = turn(limb) * part_of(twist_of(inv(turn(limb)) * turn(low), ax), u); };
            twist(b_upperarm_twist_01 + d, ua, la, true); { const int b = b_upperarm_twist_01 + d; turn(b) = turn(ua) * twist_easy[i].go(inv(turn(ua)) * turn(b), 12, 10, dt); } { const V3 ax = unit(r.bone(ha, la)); const V3 v = log_of(twist_of(inv(turn(la)) * turn(ha), ax)); double& w = wrist[i]; w = begun ? w + wrap(dot(v, ax) - w) : dot(v, ax); if (std::abs(w) > 4.2) w -= sign(w) * 2 * kPi; for (const int b : {b_lowerarm_twist_01 + d, b_lowerarm_twist_02 + d}) { at(b) = joint(b); turn(b) = turn(la) * lower_easy[ix(b - b_lowerarm_twist_01 - d)][i].go(Quat::about(ax, w * r.along[ix(b)]), 14, 10, dt); } }
            twist(b_thigh_twist_01 + d, th, ca, true); { const int b = b_thigh_twist_01 + d; turn(b) = turn(th) * thigh_easy[i].go(inv(turn(th)) * turn(b), 12, 10, dt); } twist(b_calf_twist_01 + d, ca, fo, false);
            const auto half = [&](std::size_t n, int b, int over_, int low) { at(b) = joint(b); turn(b) = turn(over_) * half_easy[i][n].go(turn_mix(Quat{}, inv(turn(over_)) * turn(low), .5), 14, 10, dt); }; half(0, b_shoulder_half + d, cl, ua); half(1, b_elbow_half + d, ua, la); half(2, b_hip_half + d, b_pelvis, th); half(3, b_knee_half + d, th, ca);
            // fingers: every one a little different, a little later
            const char* n = doing_over ? "" : doing.data(); const bool point = std::strncmp(n, "point_", 6) == 0 && (n[6] == 'r') == (s == 1), full = holds[i].x > .4; double fist = full ? hold_grip[i] : speed > 2.4 ? .55 : speaks && over >= 0 ? -.05 + .12 * wander(seed, 60 + static_cast<std::uint32_t>(s), clock * .8) : !std::strcmp(n, "read") || !std::strcmp(n, "phone") || !std::strcmp(n, "photo") || !std::strcmp(n, "carry") ? .5 : !std::strcmp(n, "wave") ? -.22 : !std::strcmp(n, "clap") ? -.10 : mood_now == Mood::Angry ? .5 : .06; if (point) fist = .95; const bool mine = s == 1, thumb = mine && !std::strcmp(n, "thumb_up") && !full; if (thumb) fist = .98; else if (mine && !full && !std::strcmp(n, "come_here")) fist = .42 - .34 * std::sin(2 * kPi * over_time / 1.3); else if (mine && !full && !std::strcmp(n, "wait_there")) fist = -.12;
            const V3 ax = cross(r.ahead[i], r.inner[i]); for (int q = 0; q < 4; ++q) { const double small_ = full ? 0 : .055 * wander(seed, 50 + static_cast<std::uint32_t>(q + 4 * s), clock * (.18 + .03 * q)); Soft& c = curl[i][ix(q)]; c.go((point && q == 0 ? -.25 : fist * (1 + .05 * q)) + small_, 11 - q * .9, dt); if (!begun) c.x = fist; const int b = b_index_metacarpal + d + 4 * q; const double g = c.x, spread = (g < 0 ? -g : 0) * (1.5 - q) * .10; at(b) = joint(b); turn(b) = turn(ha) * Quat::about(ax, .10 * std::max(0., g) * q * .5); at(b + 1) = joint(b + 1); turn(b + 1) = turn(b) * Quat::about(r.inner[i], spread * (dot(cross(r.inner[i], r.ahead[i]), r.knuckles[i]) > 0 ? 1 : -1)) * Quat::about(ax, 1.15 * g); at(b + 2) = joint(b + 2); turn(b + 2) = turn(b + 1) * Quat::about(ax, 1.45 * g); at(b + 3) = joint(b + 3); turn(b + 3) = turn(b + 2) * Quat::about(ax, .80 * g); }
            Soft& t = curl[i][4]; t.go(thumb ? -.35 : fist, 10, dt); if (!begun) t.x = fist; const int b = b_thumb_01 + d; const double g = std::max(-.15, t.x); const V3 dir = unit(r.bone(b + 1, b)), bend = unit(cross(dir, r.inner[i] * .7 - r.knuckles[i])), oppose = cross(r.knuckles[i], r.inner[i]); at(b) = joint(b); turn(b) = turn(ha) * Quat::about(oppose, .75 * std::max(0., g)) * Quat::about(bend, .15 * g); at(b + 1) = joint(b + 1); turn(b + 1) = turn(b) * Quat::about(bend, .55 * g); at(b + 2) = joint(b + 2); turn(b + 2) = turn(b + 1) * Quat::about(bend, .70 * g);
        }
    }
    std::array<double, 2> hold_grip{{.6, .6}}; Mood mood_now = Mood::Calm;

    // ------------------------------------------------------------------------------------------------------------ the face
    void face(const Ask& a) {
        const Look& l = mood_of(a.mood); const double alive = .82 + .30 * wander(seed, 70, clock * .16), k_ = r.face, still = std::strstr(doing.data(), "sleep") ? 0 : 1; mouth = speaks ? speech.at(said_at) : Mouth(); const double w = 5;
        const std::array<double, 7> goal{{l.smile * alive, l.in * alive, l.out * alive, l.frown * alive, l.squint * alive + .10 * tired, l.jaw + (tired > .45 && !speaks ? .16 * (tired - .45) + .05 * chest_in * tired : 0), l.lids}}; for (std::size_t i = 0; i < 7; ++i) { if (begun) look_[i].go(goal[i] * still, i == 0 ? w * .7 : w, dt); else look_[i].set(goal[i] * still); } if (!still) look_[5].go(.10, 1, dt);
        const double smile = look_[0].x, open = clamp(mouth.jaw * opens * .62 + look_[5].x * (1 - mouth.shut), 0, 1.4), wide = mouth.wide * .75 + std::max(0., smile) * .55, round = std::max(0., -wide), out_ = std::max(0., wide), beat_ = std::min(std::max(0., brow_beat.x) * .5, .45) * (1 - .6 * clamp(look_[1].x / .4, 0, 1));                                   // while speaking the brows jump by at most 3 mm, less where the mood has lifted them already
        const Quat H = turn(b_head); const auto put = [&](int b, const V3& off) { at(b) = joint(b) + turn(parent_of(b)).turn(off * k_); };
        // jaw: turns and slides a little ahead when it opens
        put(b_jaw, V3(0, .002 * open, -.0015 * open)); turn(b_jaw) = H * rx(-.27 * open); put(b_tongue, V3(0, .002 * mouth.tongue, .003 * mouth.tongue)); turn(b_tongue) = turn(b_jaw) * rx(.30 * mouth.tongue); const double shut = mouth.shut, tuck = mouth.tuck;
        put(b_lip_up, V3(0, .0045 * round - .0012 * shut, .0012 * open + .0012 * out_ - .0016 * shut + .0014 * std::max(0., smile))); turn(b_lip_up) = H * rx(.10 * round); put(b_lip_low, V3(0, .0045 * round - .0012 * shut - .0036 * tuck, .0022 * shut + .0040 * tuck - .0012 * out_ * open)); turn(b_lip_low) = turn(b_jaw) * rx(-.10 * round + .12 * tuck);
        for (int s = 0; s < 2; ++s) {
            const int d = s * kSide; const double k = s ? 1 : -1, own = 1 + k * smile_side, up_ = smile * own; const V3 rest = r.bone(b_lip_corner + d, b_head), low = r.bone(b_lip_corner + d, b_jaw); const V3 off(k * (.0050 * out_ - .0075 * round + .0048 * std::max(0., up_)), -.0030 * out_ + .0030 * round - .0022 * std::abs(up_), .0085 * up_ - .0008 * shut); const Quat half = turn_mix(H, turn(b_jaw), .5); at(b_lip_corner + d) = (at(b_head) + H.turn(rest) + at(b_jaw) + turn(b_jaw).turn(low)) * .5 + half.turn(off * k_); turn(b_lip_corner + d) = half;
            put(b_cheek + d, V3(k * .0008 * up_, .0014 * std::max(0., up_) + .0010 * round * -1, .0068 * std::max(0., up_) + .0014 * look_[4].x)); turn(b_cheek + d) = H; const double in = look_[1].x + beat_, ou = look_[2].x + beat_ * (1 + .4 * k * smile_side), fr = look_[3].x; put(b_brow_in + d, V3(-k * .0042 * fr, .0010 * fr, .0066 * in - .0036 * fr)); turn(b_brow_in + d) = H; put(b_brow_out + d, V3(0, 0, .0050 * ou - .0008 * fr)); turn(b_brow_out + d) = H;
            // the eyes look at the point, both at the same one; the lids go with them
            const int e = b_eye + d; at(e) = joint(e); const V3 mid_ = eyes_b + dir_of(wrap(eye_yaw - facing), eye_pitch) * eye_far, q = inv(H).turn(mid_ - at(e)); double y = std::atan2(q.x, std::max(q.y, .1 * length(q))), p = dir_pitch(q); const bool page = !std::strcmp(doing.data(), "read"); y = lerp(.12 * wander(seed, 81, clock * (page ? 1.1 : .4)), y, rules.x); p = lerp(page ? -.22 : -.04, p, rules.x);
            const double m = std::max(std::abs(y) / .62, p > 0 ? p / .42 : -p / .55); if (m > 1) { y /= m; p /= m; } { V3& was = ey[ix(s)]; V3 go(y - was.x, p - was.y, 0); const double n = length(go), top_ = 11 * dt; if (begun && n > top_) go *= top_ / n; was += go; y = was.x; p = was.y; } turn(e) = H * rz(-y) * rx(p); const double sq = look_[4].x, close = clamp(blink + (1 - blink) * (look_[6].x + kLids), -.2, 1); const double follow = p * (p < 0 ? .72 : .80) + (sq < 0 ? -.10 * sq : -.06 * sq), lid_ = lerp(clamp(follow, -r.lid * .85, .30), -r.lid, clamp(close, 0, 1)) + (close < 0 ? -.2 * close : 0);
            at(b_lid_up + d) = joint(b_lid_up + d); turn(b_lid_up + d) = H * rx(lid_) * rz(-y * .10); at(b_lid_low + d) = joint(b_lid_low + d); turn(b_lid_low + d) = H * rx(clamp(p * .25, -.12, .06) + .06 * std::max(0., sq) + .05 * std::max(0., up_) + .07 * blink) * rz(-y * .10);
        }
    }
    std::array<V3, 2> ey;

    /// from the space of the body to the space of Ask::yaw; who swims lies in the water with the head at its height
    void out(const Ask& a) {
        for (std::size_t i = 0; i < 2; ++i) if (a.hold[i].on) hold_grip[i] = clamp(a.hold[i].grip, -.25, 1); mood_now = a.mood; deep = a.act == Act::Swim ? 1.47 * r.height / 1.75 - (at(b_head).z - water.x) : 0; const double d = wrap(facing - a.yaw); const bool same = std::abs(d) < 1e-9; const Quat q = rz(-d);
        for (std::size_t b = 0; b < kBones; ++b) { if (b == b_root) continue; V3& p = pose.at[b]; if (!same) { p = q.turn(p); pose.turn[b] = q * pose.turn[b]; } pose.turn[b].tidy(); }
    }
    Soft water; double deep = 0;
};

}  // namespace body
}  // namespace gl
