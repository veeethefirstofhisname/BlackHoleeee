// the reader of the model files: unpacking, JSON, whole models; also with cut and broken data. In a build with -fsanitize=address,undefined every step outside of a buffer stops the test
#include "../gl_model.h"
#include "check.h"
#include <algorithm>
#include <chrono>
#include <filesystem>
#include <random>
#include <thread>
using namespace gl;
using Bytes = std::vector<std::uint8_t>;

// the same text twice, written by the usual packer: a whole file (lc 2, lp 1, pb 2, CRC64), and one bare chunk (lc 0, lp 0, pb 0) from which the test builds files of its own
static const std::uint8_t kPacked[] = {
    253, 55, 122, 88, 90, 0, 0, 4, 230, 214, 180, 70, 2, 0, 33, 1, 0, 0, 0, 0, 55, 39, 151, 214, 224, 5, 72, 0, 183, 101, 0, 24, 8, 11, 102, 89, 206, 207, 35, 130, 225, 213, 251, 53, 70, 1, 12,
    134, 199, 250, 64, 125, 239, 126, 116, 89, 33, 244, 15, 108, 169, 0, 4, 220, 75, 165, 184, 239, 158, 139, 255, 220, 242, 205, 95, 91, 150, 124, 197, 128, 222, 166, 96, 164, 62, 197, 122,
    166, 13, 141, 56, 232, 239, 148, 67, 202, 35, 79, 102, 147, 152, 103, 122, 22, 145, 82, 172, 71, 120, 199, 193, 153, 42, 165, 209, 43, 36, 41, 57, 48, 29, 97, 253, 14, 151, 41, 147, 72, 43,
    87, 54, 244, 207, 13, 227, 188, 145, 254, 139, 26, 230, 168, 194, 146, 131, 211, 138, 192, 135, 70, 163, 160, 130, 148, 82, 201, 88, 127, 149, 48, 213, 149, 227, 213, 8, 56, 165, 70, 34,
    238, 114, 176, 138, 148, 109, 203, 193, 12, 160, 62, 243, 133, 73, 53, 244, 117, 191, 92, 138, 9, 34, 213, 0, 169, 49, 156, 173, 10, 188, 55, 10, 107, 250, 76, 74, 181, 228, 177, 88, 158,
    248, 230, 162, 190, 0, 0, 86, 2, 172, 220, 31, 145, 99, 105, 0, 1, 211, 1, 201, 10, 0, 0, 182, 183, 77, 108, 177, 196, 103, 251, 2, 0, 0, 0, 0, 4, 89, 90};
static const std::uint8_t kChunk[] = {
    224, 5, 72, 0, 166, 0, 0, 24, 8, 142, 90, 213, 95, 175, 92, 236, 80, 104, 31, 186, 192, 59, 143, 217, 106, 122, 214, 137, 193, 149, 104, 138, 76, 221, 133, 206, 90, 27, 8, 15, 120, 5, 235,
    72, 127, 116, 207, 46, 1, 217, 126, 172, 106, 2, 53, 115, 59, 199, 16, 204, 126, 253, 104, 255, 232, 19, 217, 130, 14, 197, 222, 170, 239, 145, 88, 200, 153, 124, 25, 28, 151, 123, 29, 184,
    163, 100, 99, 93, 192, 47, 211, 46, 54, 83, 252, 231, 231, 147, 203, 136, 82, 189, 209, 187, 121, 157, 122, 147, 71, 65, 31, 3, 10, 19, 164, 49, 230, 52, 24, 46, 204, 150, 74, 99, 0, 150,
    202, 51, 22, 236, 85, 104, 30, 64, 11, 34, 204, 128, 185, 238, 251, 15, 227, 58, 135, 166, 26, 49, 39, 172, 203, 133, 182, 181, 96, 94, 182, 240, 102, 214, 113, 114, 249, 96, 163, 220, 106,
    102, 71, 252, 52, 246, 0};
static std::string words() { std::string s; for (int i = 0; i < 24; ++i) s += std::to_string(i * i % 97) + " wagons climb from the lake to the pass, " + std::to_string(i * 7 % 31) + " come back. "; return s; }

static void add(Bytes& a, const Bytes& b) { a.insert(a.end(), b.begin(), b.end()); }
static void little(Bytes& a, std::uint64_t x, int n) { for (int i = 0; i < n; ++i) a.push_back(static_cast<std::uint8_t>(x >> (8 * i))); }
static void number(Bytes& a, std::uint64_t x) { while (x > 127) { a.push_back(static_cast<std::uint8_t>(x | 128)); x >>= 7; } a.push_back(static_cast<std::uint8_t>(x)); }
/// stored chunk
static Bytes stored(const Bytes& d, bool first) { Bytes c{static_cast<std::uint8_t>(first ? 1 : 2), static_cast<std::uint8_t>((d.size() - 1) >> 8), static_cast<std::uint8_t>(d.size() - 1)}; add(c, d); return c; }
/// the packed chunk as 0xE0 (everything new), 0xC0 (new properties) or 0xA0 (new state): its content never looks at what stands before it
static Bytes packed(std::uint8_t control) { Bytes c(std::begin(kChunk), std::end(kChunk)); c[0] = control; if (control < 0xC0) c.erase(c.begin() + 5); return c; }
struct Block { std::vector<Bytes> chunks; Bytes plain; bool sizes = false; int spare = 0; };                // sizes: written in its header; spare: more zeros in the header (times 4)
static Bytes xz(const std::vector<Block>& blocks, int kind) {
    Bytes f{0xFD, '7', 'z', 'X', 'Z', 0, 0, static_cast<std::uint8_t>(kind)}, index{0}; little(f, xz_crc32(f.data() + 6, 2), 4); number(index, blocks.size());
    for (const Block& b : blocks) {
        Bytes body; for (const Bytes& c : b.chunks) add(body, c);
        body.push_back(0); Bytes h{0, static_cast<std::uint8_t>(b.sizes ? 0xC0 : 0)}; if (b.sizes) { number(h, body.size()); number(h, b.plain.size()); } add(h, {0x21, 1, 22}); while (h.size() & 3) h.push_back(0);
        h.resize(h.size() + static_cast<std::size_t>(b.spare) * 4); h[0] = static_cast<std::uint8_t>(h.size() / 4); little(h, xz_crc32(h.data(), h.size()), 4);
        const std::size_t sum = kind == 1 ? 4 : kind == 4 ? 8 : 0; number(index, h.size() + body.size() + sum); number(index, b.plain.size()); while (body.size() & 3) body.push_back(0);
        add(f, h); add(f, body); if (kind == 1) little(f, xz_crc32(b.plain.data(), b.plain.size()), 4); if (kind == 4) little(f, xz_crc64(b.plain.data(), b.plain.size()), 8);
    }
    while (index.size() & 3) index.push_back(0);
    little(index, xz_crc32(index.data(), index.size()), 4); add(f, index); Bytes foot; little(foot, index.size() / 4 - 1, 4); foot.push_back(0); foot.push_back(static_cast<std::uint8_t>(kind));
    little(f, xz_crc32(foot.data(), 6), 4); add(f, foot); add(f, {'Y', 'Z'}); return f;
}

/// a small model as tool/glm.py writes it, with stored streams
static Bytes planes(const std::vector<std::vector<std::int64_t>>& columns, int bytes, bool differences) {
    Bytes o; for (const auto& c : columns) for (int b = 0; b < bytes; ++b) { std::int64_t was = 0; for (const std::int64_t x : c) { const std::int64_t d = differences ? x - was : x; was = x; o.push_back(static_cast<std::uint8_t>((differences ? (d << 1) ^ (d >> 63) : d) >> (8 * b))); } }
    return o;
}
static Bytes model(const std::string& more = "", const std::vector<std::int64_t>& codes = {0, 0, 0, 2, 1, 0}) {
    const std::vector<Bytes> s{planes({codes}, 1, false), planes({{0, 1000, 0, 70000}, {0, 0, 2000, 5}, {3, 0, 0, 90000}}, 3, true), planes({{0, 0, 2047, -2047}, {0, 1024, 0, -2047}}, 2, true), planes({{0, 256, 0, 255}, {7, 7, 7, 8}}, 2, true)};
    Bytes streams; std::string size; for (const Bytes& b : s) { const Bytes x = xz({{{stored(b, true)}, b}}, 1); size += (size.empty() ? "" : ",") + std::to_string(x.size()); add(streams, x); }
    const std::string h = "{\"nv\":4,\"nt\":2,\"lo\":[-1.5,2.25,0.1],\"step\":0.0005,\"m\":2047,\"cl\":[0.0,-1.0],\"cs\":[0.00390625,1.0],\"parts\":[[\"paint#aabbcc\",0,1],[\"steel\",1,1]],\"size\":[" + size + "],\"bytes\":[1,3,2,2],\"name\":\"yard/test\",\"lib\":\"loco\",\"kind\":\"solid\",\"at\":[860.0,-875.5,287.0]" + more + "}";
    Bytes f{'G', 'L', 'M', '1'}; little(f, h.size(), 4); f.insert(f.end(), h.begin(), h.end()); add(f, streams); return f;
}
static bool near_to(double a, double b, double e = 1e-6) { return std::abs(a - b) <= e; }

static void test_xz() {
    const std::string s = words(); const Bytes text(s.begin(), s.end()), nine{'1', '2', '3', '4', '5', '6', '7', '8', '9'}; Bytes o;
    CHECK(xz_crc32(nine.data(), 9) == 0xCBF43926u && xz_crc64(nine.data(), 9) == 0x995DC9BBDF1939FAull, "checks");
    CHECK(unxz(kPacked, sizeof kPacked, o) && o == text, "file of the usual packer, %zu bytes", o.size());
    const Bytes salt(300, 0x5A); const auto join = [](std::initializer_list<Bytes> l) { Bytes a; for (const Bytes& b : l) add(a, b); return a; };
    struct File { const char* what; Bytes d, plain; }; std::vector<File> files; files.push_back({"usual packer", Bytes(std::begin(kPacked), std::end(kPacked)), text});
    for (const int kind : {0, 1, 4}) {
        const Block a{{packed(0xE0)}, text}, b{{stored(salt, true), packed(0xC0), stored(nine, false), packed(0xA0), packed(0xC0), stored(salt, true), packed(0xC0), packed(0xE0)}, join({salt, text, nine, text, text, salt, text, text}), true, 3}, c{{stored(nine, true)}, nine, true};
        files.push_back({"no block", xz({}, kind), {}}); files.push_back({"empty block", xz({{{}, {}, true}}, kind), {}}); files.push_back({"one chunk", xz({a}, kind), text}); files.push_back({"all kinds of chunks", xz({b}, kind), b.plain});
        files.push_back({"three blocks", xz({a, b, c}, kind), join({text, b.plain, nine})}); files.push_back({"two streams", join({xz({c, a}, kind), Bytes(8), xz({c}, 5 - (kind ? kind : 4)), Bytes(4)}), join({nine, text, nine})});
    }
    std::mt19937 r(614); std::size_t tries = 0, passed = 0;
    for (const File& f : files) {
        CHECK(unxz(f.d.data(), f.d.size(), o) && o == f.plain, "%s: %zu bytes", f.what, o.size()); const int kind = f.d[7]; if (f.plain.size() > 1) CHECK(!unxz(f.d.data(), f.d.size(), o, f.plain.size() - 1) && o.empty(), "%s: larger than allowed", f.what);
        for (std::size_t n = 0; n < f.d.size(); ++n) { const Bytes cut(f.d.begin(), f.d.begin() + static_cast<std::ptrdiff_t>(n)); if (unxz(cut.data(), n, o)) CHECK(std::string(f.what) == "two streams" && o.size() <= f.plain.size() && std::equal(o.begin(), o.end(), f.plain.begin()), "%s cut at %zu", f.what, n); }
        for (int k = 0; k < 2000; ++k) {
            Bytes d = f.d; const std::size_t many = 1 + r() % 3; for (std::size_t i = 0; i < many; ++i) d[r() % d.size()] = static_cast<std::uint8_t>(r());
            ++tries; if (unxz(d.data(), d.size(), o)) { ++passed; CHECK(kind == 0 || std::string(f.what) == "two streams" || o == f.plain, "%s: change not seen", f.what); }
        }
    }
    // broken packed data behind a right frame: the decoder alone must hold its ground
    for (int k = 0; k < 20000; ++k) { Block b{{packed(0xE0)}, text}; Bytes& c = b.chunks[0]; const std::size_t many = 1 + r() % 4; for (std::size_t i = 0; i < many; ++i) c[5 + r() % (c.size() - 5)] = static_cast<std::uint8_t>(r()); const Bytes d = xz({b}, 0); ++tries; passed += unxz(d.data(), d.size(), o) && o.size() == text.size(); }
    std::printf("  %zu files, %zu broken ones, %zu of them without a check looked right\n", files.size(), tries, passed); CHECK(!unxz(nullptr, 0, o), "nothing");
}

static void test_json() {
    Json j; std::string e;
    CHECK(Json::parse(std::string("\xEF\xBB\xBF {\"a\": [1, -2.5, 3e2, 0.1, -1.2278776418928787, 1e-400, 12345678901234567890], \"b\": {\"c\": true, \"d\": null, \"e\": false}, \"t\": \"x\\n\\\"\\\\\\/\\u00e4\\uD83D\\ude82\\ud800.\", \"\": \"empty\", \"b2\": {}, \"l\": [ ], \"twice\": 1, \"twice\": 2 } \n"), j, e), "%s", e.c_str());
    const Json& a = j["a"]; CHECK(a.size() == 7 && a[0].number() == 1 && a[1].number() == -2.5 && a[2].whole(0, 1000, -1) == 300 && a[3].number() == .1 && a[4].number() == -1.2278776418928787 && a[5].number(7) == 0 && a[6].number() == 12345678901234567890.0, "numbers");
    CHECK(j["b"]["c"].truth() && j["b"]["d"].is_null() && !j["b"]["e"].truth(true) && j["b"].has("d") && !j["b"].has("x"), "words"); CHECK(j["t"].text() == "x\n\"\\/\xC3\xA4\xF0\x9F\x9A\x82\xEF\xBF\xBD.", "text %s", j["t"].text().c_str());
    CHECK(j[""].text() == "empty" && j["twice"].number() == 2 && j["b2"].is_object() && j["l"].is_list() && j["l"].size() == 0 && j.key(1) == "b" && j[1]["c"].truth(), "members");
    CHECK(j["none"]["deeper"][3]["x"].number(5) == 5 && a[7].is_null() && a[-1].is_null() && j["t"].number(3) == 3 && a.text("?") == "?" && a[1].whole(-9, 9, 4) == 4 && a[0].whole(2, 3, 0) == 0 && j.key(99).empty(), "what is missing");
    double sum = 0; for (const Json& x : j["b"]) sum += x.truth(); CHECK(sum == 1 && a.numbers().size() == 7, "walk through");
    for (const char* bad : {"", " ", "{", "[", "[1,]", "{\"a\"}", "{\"a\":}", "{\"a\":1,}", "{a:1}", "[1 2]", "01", "-", "1.", ".5", "1e", "+1", "NaN", "tru", "truex", "\"a", "\"\\x\"", "\"\\u12g4\"", "\"a\nb\"", "1 2", "[1]]", "1e999"}) { e.clear(); CHECK(!Json::parse(std::string(bad), j, e) && !e.empty() && j.is_null(), "accepted: %s", bad); }
    CHECK(!Json::parse(std::string("{\n \"a\": 1,\n x}"), j, e) && e.find("line 3, column 2") != std::string::npos, "%s", e.c_str()); CHECK(!Json::parse(std::string(100000, '['), j, e), "very deep"); CHECK(Json::parse(std::string(100, '[') + std::string(100, ']'), j, e), "deep: %s", e.c_str());
    std::mt19937 r(7); int same = 0; for (int i = 0; i < 20000; ++i) { const double x = std::ldexp(static_cast<double>(r()) + r() / 4294967296.0, static_cast<int>(r() % 120) - 80); char s[40]; std::snprintf(s, 40, "%.17g", x); same += Json::parse(std::string(s), j, e) && j.number() == x; } CHECK(same == 20000, "%d of 20000 numbers right to the last bit", same);
}

static void test_glm() {
    Model m; std::string e; const Bytes f = model(); CHECK(read_model(f.data(), f.size(), m, e), "%s", e.c_str());
    CHECK(m.name == "yard/test" && m.lib == "loco" && m.kind == "solid" && m.at.x == 860 && m.at.y == -875.5 && m.at.z == 287 && m.nv == 4 && m.nt == 2 && m.step == .0005 && m.channels == 2 && m.channel_step == std::vector<double>({.00390625, 1}), "header");
    CHECK(m.parts.size() == 2 && m.parts[0].slot == "paint#aabbcc" && m.parts[1].slot == "steel" && m.parts[1].first == 1 && m.parts[1].count == 1, "parts"); CHECK(m.corner == std::vector<std::uint32_t>({0, 1, 2, 1, 2, 3}), "corners");
    const std::vector<double> at{-1.5, 2.25, .1015, -1, 2.25, .1, -1.5, 3.25, .1, 33.5, 2.2525, 45.1}; for (std::size_t i = 0; i < 12; ++i) CHECK(near_to(m.point[i], at[i], 4e-6), "place %zu: %f", i, m.point[i]);
    const double t = 1024 / 2047., q = std::hypot(t, 1 - t); const std::vector<double> n{0, 0, 1, 0, t / q, (1 - t) / q, 1, 0, 0, 0, 0, -1}; for (std::size_t i = 0; i < 12; ++i) CHECK(near_to(m.normal[i], n[i]), "direction %zu: %f", i, m.normal[i]);
    CHECK(m.channel == std::vector<float>({0, 6, 1, 6, 0, 6, .99609375f, 7}), "channels");
    Model h; const std::size_t head = 8 + xz_little32(f.data() + 4); CHECK(read_model(f.data(), head, h, e, true) && h.nv == 4 && h.point.empty() && h.parts.size() == 2, "only the header: %s", e.c_str());
    for (std::size_t k = 0; k < f.size(); ++k) { const Bytes cut(f.begin(), f.begin() + static_cast<std::ptrdiff_t>(k)); e.clear(); CHECK(!read_model(cut.data(), k, m, e) && !e.empty() && m.corner.empty(), "cut at %zu", k); CHECK(read_model(cut.data(), k, m, e, true) == (k >= head), "header, cut at %zu", k); }
    CHECK(!read_model(model("", {0, 0, 0, 2, 4, 0}).data(), f.size(), m, e) && e.find("corners") == 0, "corner below 0: %s", e.c_str()); CHECK(!read_model(model("", {0, 0, 0, 0, 0, 0}).data(), f.size(), m, e) && e.find("corners") == 0, "too many corners: %s", e.c_str());
    for (const char* more : {",\"nv\":5", ",\"nv\":100000000", ",\"nv\":-1", ",\"nt\":1", ",\"nt\":2.5", ",\"nt\":1e300", ",\"bytes\":[1,2,2,2]", ",\"bytes\":[1,5,2,2]", ",\"bytes\":[1,0,2,2]", ",\"cs\":[1]", ",\"step\":0", ",\"m\":0", ",\"lo\":[1]", ",\"parts\":[[\"a\",1,2]]", ",\"parts\":[[1,0,1]]", ",\"size\":[1,2]", ",\"at\":[1]"}) { const Bytes d = model(more); CHECK(!read_model(d.data(), d.size(), m, e) && !e.empty(), "accepted: %s", more); }
    std::mt19937 r(5); int passed = 0;
    for (int k = 0; k < 20000; ++k) {
        Bytes d = f; d[r() % (k & 1 ? head : d.size())] = static_cast<std::uint8_t>(k & 2 ? r() : '0' + r() % 10);
        if (read_model(d.data(), d.size(), m, e)) { ++passed; bool in = m.corner.size() == 6 && m.point.size() == 12 && m.normal.size() == 12 && m.channel.size() == 8; for (const std::uint32_t c : m.corner) in = in && c < m.nv; CHECK(in, "broken model with wrong sizes"); }
    }
    std::printf("  20000 broken models, %d of them readable (another name, place or step)\n", passed);
}

/// real models if they are there: every k-th file, by four threads
static void test_files() {
    namespace fs = std::filesystem; std::error_code none; const fs::path dir = fs::path(data_dir()) / ".." / "models"; std::vector<std::string> all; if (!fs::is_directory(dir, none)) { std::printf("  no folder models: only the small model of the test was read\n"); return; }
    for (fs::recursive_directory_iterator i(dir, none), end; !none && i != end; i.increment(none)) if (i->path().extension() == ".glm") all.push_back(i->path().string());
    std::sort(all.begin(), all.end()); const std::size_t skip = all.size() / 40 + 1; struct Sum { std::size_t files = 0, points = 0, triangles = 0; std::string bad; } sum[4]; std::vector<std::thread> w; const auto t0 = std::chrono::steady_clock::now();
    for (std::size_t k = 0; k < 4; ++k) w.emplace_back([&, k] {
        for (std::size_t i = k * skip; i < all.size(); i += 4 * skip) {
            const Bytes d = read_file(all[i]); Model m; std::string e; Sum& s = sum[k]; if (!read_model(d.data(), d.size(), m, e)) { s.bad += all[i] + ": " + e + "  "; continue; }
            std::uint32_t parts = 0, top = 0; for (const ModelPart& p : m.parts) parts += p.count;
            for (const std::uint32_t c : m.corner) top = std::max(top, c + 1);
            bool good = parts == m.nt && top == m.nv && m.normal.size() == m.point.size(); for (std::size_t j = 0; j + 2 < m.normal.size(); j += 3) good = good && near_to(std::hypot(m.normal[j], m.normal[j + 1], m.normal[j + 2]), 1);
            if (!good) s.bad += all[i] + ": odd content  ";
            ++s.files; s.points += m.nv; s.triangles += m.nt;
        }
    });
    for (auto& t : w) t.join();
    for (std::size_t k = 1; k < 4; ++k) { sum[0].files += sum[k].files; sum[0].points += sum[k].points; sum[0].triangles += sum[k].triangles; sum[0].bad += sum[k].bad; }
    CHECK(sum[0].bad.empty(), "%s", sum[0].bad.c_str()); std::printf("  %zu of %zu models read: %zu points, %zu triangles in %.2f s\n", sum[0].files, all.size(), sum[0].points, sum[0].triangles, std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count());
}

int main() { test_xz(); test_json(); test_glm(); test_files(); return done("model"); }
