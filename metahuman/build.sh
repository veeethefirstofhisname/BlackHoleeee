#!/bin/bash
# Compiles Epic's OpenRigLogic (MIT licence, in openriglogic/) into lib/, for the Python that has Blender's `bpy` module. About a minute, once.
#   metahuman/build.sh [python3]        needs cmake, ninja, a C++ compiler and that Python's headers
set -e
cd "$(dirname "$0")"; PY=$(command -v "${1:-python3}"); V=$("$PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])'); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
"$PY" -m venv "$T/swig"; "$T/swig/bin/pip" install -q --disable-pip-version-check swig==4.2.1        # newer ones cannot read Epic's bindings
PATH="$T/swig/bin:$PATH" cmake -G Ninja -S openriglogic -B "$T/build" -DCMAKE_BUILD_TYPE=Release -DRL_BUILD_PYTHON_WRAPPER="$V" -DPython3_EXECUTABLE="$PY" -DRL_BUILD_TESTS=OFF -DRL_BUILD_BENCHMARKS=OFF -DRL_BUILD_EXAMPLES=OFF > "$T/log" 2>&1 || { tail -20 "$T/log"; exit 1; }
PATH="$T/swig/bin:$PATH" ninja -C "$T/build" py3dna py3riglogic > "$T/log" 2>&1 || { grep -E 'error|FAILED' "$T/log" | head; exit 1; }
rm -rf lib; mkdir lib; cp -P "$T"/build/python/dna/{dna.py,_py3dna*} "$T"/build/python/riglogic/{riglogic.py,_py3riglogic*} lib/
"$PY" -c 'import sys; sys.path.insert(0, "lib"); import dna, riglogic; print("ready: Epic OpenRigLogic for Python", sys.version.split()[0])'
