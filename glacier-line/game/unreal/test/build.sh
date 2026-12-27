#!/bin/bash
# Compiles the C++ of the project with g++ against the stand-ins in fake/ and runs the test program: finds wrong names, types, const, missing includes and mistakes in the logic without Unreal.
#   ./build.sh check          every source file of both modules alone, as in the editor and as in the finished game. Writes nothing but what is wrong
#   ./build.sh                the same, then the libraries and the test program
#   ./build.sh run [words]    ... and runs the test program with these words (run_game.cpp says which)
# Variables: OUT folder of the results, KIND "editor" or "game" (otherwise both), ONLY part of a file name, CXX compiler, SAN=1 with the checks for memory and undefined steps, JOBS how many at once
set -u; H=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); S=$H/../Source; C=$H/../../core; OUT=${OUT:-${TMPDIR:-/tmp}/glacier-line-test}; CXX=${CXX:-g++}; JOBS=${JOBS:-2}; ONLY=${ONLY:-}; what=${1:-build}; [ $# -gt 0 ] && shift
mkdir -p "$OUT"; export PYTHONDONTWRITEBYTECODE=1; bad=0; python3 "$H/headers.py" "$S" "$OUT/gen" > "$OUT/headers.txt" || { bad=1; grep error "$OUT/headers.txt"; }
# the switches of the real build that matter here: no exceptions, no type information, hidden names; warnings that the build tool of Unreal turns into errors
W="-Wall -Wextra -Wshadow -Wundef -Wno-misleading-indentation -Werror=narrowing -Werror=vla -Werror=return-type -Wno-unknown-pragmas"; [[ $CXX == *clang* ]] && W="$W -Wno-gnu-string-literal-operator-template -Wno-unused-private-field"
F="-std=c++20 -fPIC -fno-exceptions -fno-rtti -fvisibility=hidden -fvisibility-inlines-hidden -DWITH_ENGINE=1 -DUE_BUILD_DEBUG=0 -DUE_BUILD_TEST=0 -DUE_PROJECT_NAME=GlacierLine -DUE_PLUGIN_NAME="; [ "${SAN:-0}" = 1 ] && F="$F -g -fsanitize=address,undefined -fno-sanitize=vptr -fno-sanitize-recover=undefined"
editor="-DUE_EDITOR=1 -DUE_GAME=0 -DWITH_EDITOR=1 -DWITH_EDITORONLY_DATA=1 -DUE_BUILD_DEVELOPMENT=1 -DUE_BUILD_SHIPPING=0"; game="-DUE_EDITOR=0 -DUE_GAME=1 -DWITH_EDITOR=0 -DWITH_EDITORONLY_DATA=0 -DUE_BUILD_DEVELOPMENT=0 -DUE_BUILD_SHIPPING=1"
for kind in ${KIND:-editor game}; do
	mk=$OUT/$kind.mk; o=$OUT/$kind; mkdir -p "$o"; : > "$mk"; all=""; libs=""
	one() { echo "$2: $1 $OUT/headers.txt; @$CXX $W $F ${!kind} $3 -MMD -MP -c \$< -o \$@ > \$@.log 2>&1 || { rm -f \$@; touch \$@.bad; exit 1; }; rm -f \$@.bad" >> "$mk"; echo "-include ${2%.o}.d" >> "$mk"; }
	for m in GlacierLine GlacierLineEditor; do
		[ $kind = game ] && [ $m = GlacierLineEditor ] && continue
		mkdir -p "$o/$m"; objects=""; api="-DGLACIERLINE_API=$([ $m = GlacierLine ] && echo DLLEXPORT || echo DLLIMPORT) -DGLACIERLINEEDITOR_API=$([ $m = GlacierLineEditor ] && echo DLLEXPORT || echo DLLIMPORT) -DUE_MODULE_NAME=\\\"$m\\\""
		for f in $(find "$S/$m" "$OUT/gen/$m" -name '*.cpp' | sort); do [[ $(basename "$f") == *$ONLY* ]] || continue; x=$o/$m/$(basename "$f" .cpp).o; one "$f" "$x" "$api -I$H/fake -I$S -I$OUT/gen/$m -I$C"; objects="$objects $x"; done
		all="$all $objects"; libs="$libs $o/lib$m.so"
	done
	{ echo ".DEFAULT_GOAL := check"; echo "check:$all"; } >> "$mk"
	make -k -s -j"$JOBS" -f "$mk" check > "$OUT/make.txt" 2>&1 || bad=1
	for l in $(find "$o" -name '*.o.log' -size +0 | sort); do echo "== $kind: $(basename "$l" .o.log)"; cat "$l"; done
done
[ "$what" = check ] && exit $bad
exit $bad
