// smallest possible test helper
#pragma once
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>
static int g_bad = 0, g_all = 0;
#define CHECK(ok, ...) do { ++g_all; if (!(ok)) { ++g_bad; std::printf("  WRONG %s:%d  %s   ", __FILE__, __LINE__, #ok); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)
inline std::vector<std::uint8_t> read_file(const std::string& p) { std::ifstream f(p, std::ios::binary); return {std::istreambuf_iterator<char>(f), {}}; }
inline std::string data_dir() { const char* e = std::getenv("GL_DATA"); return e ? e : "../data/"; }
inline int done(const char* n) { std::printf("%s: %d of %d checks right\n", n, g_all - g_bad, g_all); return g_bad ? 1 : 0; }
