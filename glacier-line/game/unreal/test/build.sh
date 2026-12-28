#!/bin/bash
# Compiles the C++ of the project with g++ against the stand-ins in fake/ and runs the test program: finds wrong names, types, const, missing includes and mistakes in the logic without Unreal.
#   ./build.sh check          every source file of both modules alone, as in the editor and as in the finished game. Writes nothing but what is wrong
#   ./build.sh                the same, then the modules as libraries of their own (finds functions without a body and modules missing in the Build.cs) and the test program
#   ./build.sh run [words]    ... and runs the test program with these words (run_game.cpp says which)
# Variables: OUT folder of the results, KIND "editor", "game" or "windows" (the editor again with the lines inside #if PLATFORM_WINDOWS, only check) or several of them, otherwise the first two, ONLY part of a file name, CXX compiler, FRIENDS 0 as if there were no settings for friends (without it: 1, and GlFriends.cpp is checked without them as well; another number needs another OUT), SAN=1 with the checks for memory and undefined steps, SAN=thread for threads that disturb each other, OPT -O0 ..., JOBS how many at once
set -u; H=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); S=$(cd "$H/../Source" && pwd); C=$(cd "$H/../../core" && pwd); OUT=${OUT:-${TMPDIR:-/tmp}/glacier-line-test}; CXX=${CXX:-g++}; JOBS=${JOBS:-2}; ONLY=${ONLY:-}; FRIENDS=${FRIENDS:-1}; what=${1:-build}; [ $# -gt 0 ] && shift
# keep FILE: FILE.new takes the place of FILE only when it says something else, so nothing is compiled again because of it
keep() { if cmp -s "$1.new" "$1"; then rm -f "$1.new"; else mv -f "$1.new" "$1"; fi; }
mkdir -p "$OUT"; export PYTHONDONTWRITEBYTECODE=1; bad=0; good=1; python3 "$H/headers.py" "$S" "$OUT/gen" > "$OUT/headers.txt.new" || good=0; keep "$OUT/headers.txt"; [ $good = 1 ] || { bad=1; grep error "$OUT/headers.txt"; }
# the switches of the real build that matter here: no exceptions, no type information, hidden names; warnings that the build tool of Unreal turns into errors
W="-Wall -Wextra -Wshadow -Wundef -Wno-misleading-indentation -Werror=narrowing -Werror=vla -Werror=return-type -Wno-unknown-pragmas"; [[ $CXX == *clang* ]] && W="$W -Wno-gnu-string-literal-operator-template -Wno-unused-private-field -Wno-string-plus-int"
F="${OPT:--O1} -std=c++20 -fPIC -fno-exceptions -fno-rtti -fvisibility=hidden -fvisibility-inlines-hidden -DWITH_ENGINE=1 -DUE_BUILD_DEBUG=0 -DUE_BUILD_TEST=0 -DUE_PROJECT_NAME=GlacierLine -DUE_PLUGIN_NAME="; L=""; case ${SAN:-0} in 1) L="-fsanitize=address,undefined -fno-sanitize=vptr"; F="$F -g1 $L -fno-sanitize-recover=undefined";; thread) L="-fsanitize=thread"; F="$F -g1 $L";; esac
editor="-DUE_EDITOR=1 -DUE_GAME=0 -DWITH_EDITOR=1 -DWITH_EDITORONLY_DATA=1 -DUE_BUILD_DEVELOPMENT=1 -DUE_BUILD_SHIPPING=0"; game="-DUE_EDITOR=0 -DUE_GAME=1 -DWITH_EDITOR=0 -DWITH_EDITORONLY_DATA=0 -DUE_BUILD_DEVELOPMENT=0 -DUE_BUILD_SHIPPING=1"; windows="$editor -DPLATFORM_WINDOWS=1"
for kind in ${KIND:-editor game}; do
	mk=$OUT/$kind.mk; o=$OUT/$kind; mkdir -p "$o/fake"; : > "$mk"; all=""; libs=""; every=""; echo "$CXX $W $F ${!kind}" > "$o/how.txt.new"; keep "$o/how.txt"
	# one FILE RESULT WORDS: a rule of the makefile. The messages stay beside the result, a file that failed is tried again the next time
	one() { echo "$2: $1 $OUT/headers.txt $o/how.txt; @$CXX $W $F ${!kind} $3 -MMD -MP -c \$< -o \$@ > \$@.log 2>&1 || { rm -f \$@; exit 1; }" >> "$mk"; echo "-include ${2%.o}.d" >> "$mk"; }
	for m in GlacierLine GlacierLineEditor; do
		[ $kind = game ] && [ $m = GlacierLineEditor ] && continue
		mkdir -p "$o/$m"; objects=""; api="-DGLACIERLINE_API=$([ $m = GlacierLine ] && echo DLLEXPORT || echo DLLIMPORT) -DGLACIERLINEEDITOR_API=$([ $m = GlacierLineEditor ] && echo DLLEXPORT || echo DLLIMPORT) -DUE_MODULE_NAME=\\\"$m\\\""
		for f in $(find "$S/$m" "$OUT/gen/$m" -name '*.cpp' | sort); do [[ $(basename "$f") == *$ONLY* ]] || continue; x=$o/$m/$(basename "$f" .cpp).o; more=""; [ "$(basename "$f")" = GlFriends.cpp ] && { more="-DGL_FRIENDS=$FRIENDS "; [ $FRIENDS = 1 ] && { one "$f" "$o/fake/without_GlFriends.o" "$api -DGL_FRIENDS=0 -I$H/fake -I$S -I$OUT/gen/$m -I$C"; one "$f" "$o/fake/direct_GlFriends.o" "$api -DGL_FRIENDS=1 -DGL_FRIENDS_PLUGIN=0 -I$H/fake -I$S -I$OUT/gen/$m -I$C"; all="$all $o/fake/without_GlFriends.o $o/fake/direct_GlFriends.o"; }; }; one "$f" "$x" "$more$api -I$H/fake -I$S -I$OUT/gen/$m -I$C"; objects="$objects $x"; done
		{ echo "$o/lib$m.so: $objects $o/libfake.so $libs; @$CXX $L -shared -Wl,--no-undefined -o \$@ $objects $libs $o/libfake.so -lpthread > \$@.log 2>&1"; } >> "$mk"; all="$all $objects"; every="$every $objects"; libs="$libs $o/lib$m.so"
	done
	fakes=""; for f in "$H"/fake/*.cpp; do x=$o/fake/$(basename "$f" .cpp).o; one "$f" "$x" "-I$H/fake"; fakes="$fakes $x"; done; [ -f "$H/run_game.cpp" ] && one "$H/run_game.cpp" "$o/run_game.o" "-DGLACIERLINE_API=DLLIMPORT -DGLACIERLINEEDITOR_API=DLLIMPORT -DUE_MODULE_NAME=\\\"Test\\\" -I$H/fake -I$S -I$S/GlacierLine -I$S/GlacierLineEditor -I$OUT/gen/GlacierLine -I$OUT/gen/GlacierLineEditor -I$C"
	{ echo ".DEFAULT_GOAL := check"; echo "$o/libfake.so: $fakes; @$CXX $L -shared -Wl,--no-undefined -o \$@ $fakes -lpthread > \$@.log 2>&1"; echo "$o/run_game: $o/run_game.o $every $o/libfake.so; @$CXX $L -o \$@ $o/run_game.o $every -Wl,-rpath,'\$\$ORIGIN' $o/libfake.so -lpthread > \$@.log 2>&1"; echo "check:$all"; echo "libs:$libs"; echo "game: $o/run_game"; } >> "$mk"
	find "$o" -name '*.log' -delete; goals=check; [ "$what" != check ] && [ -z "$ONLY" ] && [ $kind != windows ] && goals="check libs game"; make -k -s -j"$JOBS" -f "$mk" $goals > "$OUT/make.txt" 2>&1 || bad=1
	for l in $(find "$o" -name '*.log' -size +0 | sort); do n=$(basename "$l" .log); echo "== $kind: ${n%.o}"; if [[ $n == *.so ]]; then grep -oE "undefined reference to .*|multiple definition of .*|cannot find .*" "$l" | sort | uniq -c | head -40; else cat "$l"; fi; done
	[[ $goals == *libs* ]] && for m in GlacierLine GlacierLineEditor; do [ -d "$o/$m" ] && ls "$o/$m"/*.o > /dev/null 2>&1 && { nm -uC "$o/$m"/*.o | python3 "$H/headers.py" --links "$S" $m || bad=1; }; done
done
[ "$what" = run ] && { k=${KIND:-editor}; [ -x "$OUT/$k/run_game" ] || exit 1; ( cd "$H" && "$OUT/$k/run_game" "$@" ) || bad=1; }
exit $bad
