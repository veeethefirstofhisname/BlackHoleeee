#!/usr/bin/env bash
# Fetches the CC0 inputs used by the Blender pipeline into $FB_SRC.
set -euo pipefail
: "${FB_SRC:=$(cd "$(dirname "$0")/../.." && pwd)/.sources}"
mkdir -p "$FB_SRC/mh/zip"
[ -d "$FB_SRC/mpfb2" ] || GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 https://github.com/makehumancommunity/mpfb2 "$FB_SRC/mpfb2"
B=https://files.makehumancommunity.org
{ echo $B/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
  echo $B/functional/faceunits01.zip
  for p in skins01 skins02 eyebrows01 eyelashes01; do echo $B/asset_packs/$p/${p}_cc0.zip; done
} | (cd "$FB_SRC/mh/zip" && xargs -P 6 -I{} curl -sSfO "{}")
for z in "$FB_SRC"/mh/zip/*.zip; do d="$FB_SRC/mh/$(basename "${z%.zip}")"; mkdir -p "$d"; unzip -qn "$z" -d "$d"; done
python3 "$(dirname "$0")/fetch_polyhaven.py"
