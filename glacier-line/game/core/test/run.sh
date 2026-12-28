#!/bin/bash
# compiles and runs all tests of the game rules, JOBS (4) at a time; GL_BUILD: where the programs go; arguments: names of single tests
cd "$(dirname "$0")"; export GL_BUILD=${GL_BUILD:-/tmp/gl_build} GL_DATA="${GL_DATA:-$(cd ../../data && pwd)/}"; mkdir -p "$GL_BUILD"
one() { n=test_$1; { g++ -std=c++17 -O2 -Wall -Wextra -Wshadow -Wno-misleading-indentation -Werror -pthread -I.. -I. -o "$GL_BUILD/$n" "$n.cpp" && "$GL_BUILD/$n"; } > "$GL_BUILD/$n.log" 2>&1; bad=$?; tail -n 1 "$GL_BUILD/$n.log"; [ $bad = 0 ] || echo "   ^ $n: look into $GL_BUILD/$n.log"; exit $bad; }
export -f one; [ $# = 0 ] && set -- $(ls test_*.cpp | sed 's/^test_//;s/\.cpp$//')
printf '%s\n' "$@" | xargs -P "${JOBS:-4}" -I{} bash -c 'one {}'
