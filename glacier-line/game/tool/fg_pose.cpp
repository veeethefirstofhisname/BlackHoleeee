// figure: how a person of data/people.json stands, sits, drives, walks or does something else after some seconds: one line for every bone, its place and its turn (w x y z), in person space.
// fg_pose people.json WHO stand|sit|drive|walk|run|crouch|name of a movement [seconds] [seed]        GL_DATA: folder of moves.bin        figure.py compiles and calls it
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iterator>

#include "gl_body.h"
using namespace gl;
using namespace gl::body;
static std::vector<std::uint8_t> bytes(const std::string& p) { std::ifstream f(p, std::ios::binary); return std::vector<std::uint8_t>(std::istreambuf_iterator<char>(f), std::istreambuf_iterator<char>()); }
int main(int c, char** v) {
    if (c < 4) return 2;
    Json j; std::string why; if (!Json::parse(bytes(v[1]), j, why)) { std::fprintf(stderr, "%s\n", why.c_str()); return 3; }
    Moves m; const char* d = std::getenv("GL_DATA"); const std::vector<std::uint8_t> b = bytes(std::string(d ? d : "") + "moves.bin"); if (!b.empty() && !m.read(b)) return 4;
    const Rig r = Rig::from(j[v[2]]); Person p(r, static_cast<std::uint32_t>(c > 5 ? std::atoi(v[5]) : 3)); const std::string n = v[3]; const int k = static_cast<int>((c > 4 ? std::atof(v[4]) : 6) * 60);
    for (int i = 0; i < k; ++i) { Ask a; if (n == "sit") a.act = Act::Sit; else if (n == "drive") { a.act = Act::Drive; a.seat = .22; hold_wheel(a, V3(0, .40, .66), V3(0, -.94, .35), .18, 0); } else if (n == "walk" || n == "run") { a.act = act_named(n); a.at = V3(0, (n == "run" ? 3.6 : 1.4) * i / 60, 0); } else if (n == "crouch") a.act = Act::Crouch; else if (n != "stand") a.doing = n.c_str(); p.step(m, a, 1. / 60); }
    for (int i = 0; i < kBones; ++i) { const auto q = static_cast<std::size_t>(i); const V3& a = p.pose.at[q]; const Quat& t = p.pose.turn[q]; std::printf("%s %.6f %.6f %.6f %.7f %.7f %.7f %.7f\n", bone_name(i).c_str(), a.x, a.y, a.z, t.w, t.x, t.y, t.z); }
    return 0;
}
