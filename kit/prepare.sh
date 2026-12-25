#!/bin/bash
# prepare.sh : once per render machine. Looks whether everything needed is there, fetches Blender 4.5.9 if it is missing (compares its sha256), makes the lock file if there is none.
# prepare.sh -n : only look, change nothing. Needs no root; what is missing in the system it only names.
D=$(cd "$(dirname "$0")" && pwd); . "$D/far.sh"
far "bash -s -- $(printf '%q %q %q' "$LOCK" "$BLENDER" "${1:-go}")" <<'S'
p() { case $1 in /*) echo "$1";; *) echo "$HOME/$1";; esac; }
LOCK=$(p "$1"); BLENDER=$(p "$2"); DO=$3; BAD=0
SUM=dcdc3eca6c9825bb35a8033b689c053f3cb5a9b0cd2a61b2eac2a49436b4ad3d          # blender-4.5.9-linux-x64.tar.xz, as published in blender-4.5.9.sha256
URL=https://download.blender.org/release/Blender4.5/blender-4.5.9-linux-x64.tar.xz
no() { echo "MISSING: $1"; BAD=1; }
[ "$(uname -sm)" = "Linux x86_64" ] || no "Linux on x86-64 (this is $(uname -sm))"
for t in python3 ffmpeg g++ rsync flock setsid ionice curl tar xz sha256sum; do command -v $t > /dev/null || no "$t"; done
python3 -c 'import numpy, scipy, PIL' 2> /dev/null || no "python3 with numpy, scipy and Pillow"
[ -f /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf ] || no "font DejaVu Sans Bold (package fonts-dejavu-core), or name another font in src/post.py"
[ -w /dev/nvidia0 ] && echo "graphics card: there" || echo "graphics card: no NVIDIA card for this user, only CY=CPU will work (about 19 times slower)"
if [ -x "$BLENDER" ]; then echo "Blender: $("$BLENDER" --version | head -1)"
elif [ "$DO" = -n ]; then no "Blender at $BLENDER"
elif [ -e "$(dirname "$BLENDER")" ]; then echo "STOP: $(dirname "$BLENDER") is there already, but without a Blender in it"; exit 1
else
  T=$(dirname "$(dirname "$BLENDER")"); mkdir -p "$T" && W=$(mktemp -d "$T/blender-fetch.XXXXXX") || exit 1
  trap 'rm -r "$W"' EXIT
  echo "fetching $URL ..."
  curl -fL --retry 3 -sS -o "$W/b.tar.xz" "$URL" || { echo "STOP: the download failed"; exit 1; }
  echo "$SUM  $W/b.tar.xz" | sha256sum -c --quiet || { echo "STOP: the sha256 is not the published one, nothing unpacked"; exit 1; }
  echo "sha256: as published"
  mkdir "$W/x" && tar -xJf "$W/b.tar.xz" -C "$W/x" --strip-components=1 && mv "$W/x" "$(dirname "$BLENDER")" || exit 1
  "$BLENDER" --version > "$W/version" 2>&1 || { cat "$W/version"; echo "STOP: Blender does not start. BLENDER= in project.env must end with /blender; a line about a missing library names what the system lacks"; exit 1; }
  echo "Blender: $(head -1 "$W/version")"
fi
if [ -e "$LOCK" ]; then echo "render lock: $LOCK"
elif [ "$DO" = -n ]; then no "render lock $LOCK"
else mkdir -p "$(dirname "$LOCK")" && : >> "$LOCK" && echo "render lock: made, $LOCK. Everybody who renders on this card has to use this file"; fi
[ $BAD = 0 ] && echo READY || { echo "NOT READY, see MISSING above"; exit 1; }
S
