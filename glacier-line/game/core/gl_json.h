// Reads JSON: the headers of the models, lists of looks and sounds. A missing key or a wrong kind gives nothing (0, "", an empty list) instead of a crash:
//   gl::Json j; std::string error; if (!gl::Json::parse(text, j, error)) ...;   j["size"][2].number(), j["name"].text("?"), for (const gl::Json& p : j["parts"]) ...
// Strict: one value, utf-8, no comments, no comma at the end, no NaN. Of two equal keys the last one counts.
#pragma once
#include <charconv>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

namespace gl {

class Json {
public:
    enum class Kind : std::uint8_t { Null, Bool, Number, Text, List, Object };

    Kind kind() const { return kind_; }
    bool is_null() const { return kind_ == Kind::Null; }
    bool is_bool() const { return kind_ == Kind::Bool; }
    bool is_number() const { return kind_ == Kind::Number; }
    bool is_text() const { return kind_ == Kind::Text; }
    bool is_list() const { return kind_ == Kind::List; }
    bool is_object() const { return kind_ == Kind::Object; }

    bool truth(bool other = false) const { return kind_ == Kind::Bool ? number_ > 0 : other; }
    double number(double other = 0) const { return kind_ == Kind::Number ? number_ : other; }
    /// whole number from lo to hi; anything else (also 1.5) gives `other`
    std::int64_t whole(std::int64_t lo, std::int64_t hi, std::int64_t other) const {
        if (kind_ != Kind::Number || !(std::abs(number_) <= 9007199254740992.0) || number_ != std::floor(number_)) return other;
        const std::int64_t x = static_cast<std::int64_t>(number_); return x < lo || x > hi ? other : x;
    }
    std::string text(const std::string& other = std::string()) const { return kind_ == Kind::Text ? text_ : other; }
    /// all numbers of a list
    std::vector<double> numbers() const { std::vector<double> v; v.reserve(list_.size()); for (const Json& j : list_) v.push_back(j.number()); return v; }

    /// members of a list or of an object (in the order of the file)
    std::size_t size() const { return list_.size(); }
    std::vector<Json>::const_iterator begin() const { return list_.begin(); }
    std::vector<Json>::const_iterator end() const { return list_.end(); }
    /// name of member i of an object
    const std::string& key(std::size_t i) const { return i < keys_.size() ? keys_[i] : nothing().text_; }
    bool has(const std::string& name) const { return find(name) != nullptr; }
    const Json& operator[](const std::string& name) const { const Json* j = find(name); return j ? *j : nothing(); }
    const Json& operator[](const char* name) const { return (*this)[std::string(name)]; }
    template <class I, class = typename std::enable_if<std::is_integral<I>::value>::type>
    const Json& operator[](I i) const { return i >= 0 && static_cast<std::uint64_t>(i) < list_.size() ? list_[static_cast<std::size_t>(i)] : nothing(); }

    /// false: broken, `error` says what and where; then out is null
    static bool parse(const char* d, std::size_t n, Json& out, std::string& error) {
        Reader r{d, d + n, nullptr}; out = Json(); if (n >= 3 && d[0] == '\xEF' && d[1] == '\xBB' && d[2] == '\xBF') r.p += 3;
        if (r.value(out, 0)) { r.space(); if (r.p == r.end) return true; r.wrong = "something behind the end"; }
        std::size_t line = 1, column = 1; for (const char* q = d; q < r.p; ++q) { ++column; if (*q == '\n') { ++line; column = 1; } }
        error = std::string("JSON, line ") + std::to_string(line) + ", column " + std::to_string(column) + ": " + (r.wrong ? r.wrong : "broken"); out = Json(); return false;
    }
    static bool parse(const std::string& s, Json& out, std::string& error) { return parse(s.data(), s.size(), out, error); }
    static bool parse(const std::vector<std::uint8_t>& d, Json& out, std::string& error) { return parse(reinterpret_cast<const char*>(d.data()), d.size(), out, error); }

private:
    Kind kind_ = Kind::Null; double number_ = 0; std::string text_; std::vector<Json> list_; std::vector<std::string> keys_;      // list_: also the members of an object, keys_: their names

    static const Json& nothing() { static const Json j; return j; }                                       // never changes, so all threads may share it
    const Json* find(const std::string& name) const { for (std::size_t i = keys_.size(); i-- > 0;) if (keys_[i] == name) return &list_[i]; return nullptr; }

    struct Reader {
        const char* p; const char* const end; const char* wrong;
        bool bad(const char* why) { if (!wrong) wrong = why; return false; }
        void space() { while (p < end && (*p == ' ' || *p == '\n' || *p == '\r' || *p == '\t')) ++p; }
        bool word(const char* w) { const char* q = p; for (; *w; ++w, ++q) if (q >= end || *q != *w) return bad("unknown word"); p = q; return true; }
        bool digit() const { return p < end && *p >= '0' && *p <= '9'; }

        bool value(Json& j, int depth) {
            space(); if (p >= end) return bad("the text ends too early");
            if (depth > 100) return bad("too many lists inside each other");
            switch (*p) {
                case '{': j.kind_ = Kind::Object; return members(j, depth, '}');
                case '[': j.kind_ = Kind::List; return members(j, depth, ']');
                case '"': j.kind_ = Kind::Text; return text(j.text_);
                case 't': j.kind_ = Kind::Bool; j.number_ = 1; return word("true");
                case 'f': j.kind_ = Kind::Bool; return word("false");
                case 'n': return word("null");
                default: j.kind_ = Kind::Number; return number(j.number_);
            }
        }
        bool members(Json& j, int depth, char close) {
            ++p; space(); if (p < end && *p == close) { ++p; return true; }
            for (;;) {
                if (close == '}') {
                    space(); if (p >= end || *p != '"') return bad("a name in quotes is missing");
                    std::string k; if (!text(k)) return false;
                    space(); if (p >= end || *p != ':') return bad("a colon is missing");
                    ++p; j.keys_.push_back(std::move(k));
                }
                j.list_.emplace_back(); if (!value(j.list_.back(), depth + 1)) return false;
                space(); if (p >= end) return bad("the text ends too early");
                if (*p == close) { ++p; return true; }
                if (*p != ',') return bad("a comma or the end of the list is missing");
                ++p;
            }
        }
        bool number(double& x) {
            const char* const a = p; bool minus = false; if (p < end && *p == '-') { minus = true; ++p; }
            if (!digit()) { p = a; return bad("this is no value"); }
            std::uint64_t m = 0; int digits = 0, scale = 0; const char* const first = p;                  // m: the digits as a whole number, as long as there are at most 15
            const auto take = [&] { if (m || *p != '0') ++digits; if (digits <= 15) m = m * 10 + static_cast<std::uint64_t>(*p - '0'); ++p; };
            while (digit()) take();
            if (*first == '0' && p - first > 1) { p = first; return bad("a number starts with 0"); }
            if (p < end && *p == '.') { ++p; if (!digit()) return bad("digits are missing behind the point"); while (digit()) { take(); if (scale < 100000) ++scale; } }
            int e = 0; if (p < end && (*p == 'e' || *p == 'E')) {
                ++p; bool down = false; if (p < end && (*p == '+' || *p == '-')) { down = *p == '-'; ++p; }
                if (!digit()) return bad("digits are missing in the exponent");
                while (digit()) { if (e < 1000000) e = e * 10 + (*p - '0'); ++p; }
                if (down) e = -e;
            }
            e -= scale;
            if (digits <= 15 && e >= -22 && e <= 22) {                                                    // both numbers are exact, so one step gives the nearest double
                static constexpr double ten[23] = {1e0, 1e1, 1e2, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9, 1e10, 1e11, 1e12, 1e13, 1e14, 1e15, 1e16, 1e17, 1e18, 1e19, 1e20, 1e21, 1e22};
                x = static_cast<double>(m); x = e < 0 ? x / ten[-e] : x * ten[e]; if (minus) x = -x; return true;
            }
#if defined(__cpp_lib_to_chars) && !defined(GL_JSON_STRTOD)
            if (std::from_chars(a, p, x).ec == std::errc()) return true;                                  // out of range: strtod knows whether that is 0 or too large
#endif
            x = std::strtod(std::string(a, p).c_str(), nullptr); return std::isfinite(x) || bad("the number is too large");
        }
        bool hex4(std::uint32_t& u) {
            if (end - p < 4) return bad("\\u needs four digits");
            u = 0;
            for (int i = 0; i < 4; ++i, ++p) {
                const char c = *p; const int h = c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
                if (h < 0) return bad("\\u needs four digits");
                u = u << 4 | static_cast<std::uint32_t>(h);
            }
            return true;
        }
        static void utf8(std::string& s, std::uint32_t u) {
            const auto put = [&s](std::uint32_t b) { s.push_back(static_cast<char>(static_cast<unsigned char>(b))); };
            if (u < 0x80) put(u);
            else if (u < 0x800) { put(0xC0 | u >> 6); put(0x80 | (u & 63)); }
            else if (u < 0x10000) { put(0xE0 | u >> 12); put(0x80 | (u >> 6 & 63)); put(0x80 | (u & 63)); }
            else { put(0xF0 | u >> 18); put(0x80 | (u >> 12 & 63)); put(0x80 | (u >> 6 & 63)); put(0x80 | (u & 63)); }
        }
        bool text(std::string& s) {
            ++p;
            for (;;) {
                const char* const a = p; while (p < end && *p != '"' && *p != '\\' && static_cast<unsigned char>(*p) >= 32) ++p;
                s.append(a, p); if (p >= end) return bad("a text has no end");
                if (*p == '"') { ++p; return true; }
                if (*p != '\\') return bad("a text goes over the end of the line");
                if (++p >= end) return bad("a text has no end");
                switch (*p++) {
                    case '"': s += '"'; break;
                    case '\\': s += '\\'; break;
                    case '/': s += '/'; break;
                    case 'b': s += '\b'; break;
                    case 'f': s += '\f'; break;
                    case 'n': s += '\n'; break;
                    case 'r': s += '\r'; break;
                    case 't': s += '\t'; break;
                    case 'u': {
                        std::uint32_t u = 0; if (!hex4(u)) return false;
                        if (u >= 0xD800 && u < 0xDC00 && end - p >= 6 && p[0] == '\\' && p[1] == 'u') {   // signs above 0xFFFF come in two halves
                            const char* const back = p; std::uint32_t v = 0; p += 2; if (!hex4(v)) return false;
                            if (v >= 0xDC00 && v < 0xE000) u = 0x10000 + ((u - 0xD800) << 10 | (v - 0xDC00));
                            else p = back;
                        }
                        utf8(s, u >= 0xD800 && u < 0xE000 ? 0xFFFD : u); break;                           // a single half means nothing
                    }
                    default: --p; return bad("unknown sign behind a backslash");
                }
            }
        }
    };
};

}  // namespace gl
