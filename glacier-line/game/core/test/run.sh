#!/bin/bash
# compiles and runs all tests of the game rules, side by side
cd "$(dirname "$0")"; mkdir -p "${GL_BUILD:=/tmp/gl_build}"; bad=0; pids=()
for f in test_*.cpp; do n=${f%.cpp}; (g++ -std=c++17 -O2 -Wall -Wextra -Wshadow -Wno-misleading-indentation -Werror -pthread -o "$GL_BUILD/$n" "$f" && GL_DATA="$(cd ../../data && pwd)/" "$GL_BUILD/$n") > "$GL_BUILD/$n.log" 2>&1 & pids+=($!); done
for p in "${pids[@]}"; do wait "$p" || bad=1; done
cat "$GL_BUILD"/test_*.log; exit $bad
