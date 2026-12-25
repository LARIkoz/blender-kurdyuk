#!/bin/bash
# new-project.sh <name> [folder] : a clean project out of this kit. Name = letters, digits, dash. Default folder: ~/blender-films/<name>
# SETTINGS=<file> new-project.sh ... : take HOST, LOCK, BLENDER ... from a project.env of your own instead of the neutral one beside this script
K=$(cd "$(dirname "$0")" && pwd); N=${1:-}; E=${SETTINGS:-$K/project.env}
[[ $N =~ ^[A-Za-z0-9][A-Za-z0-9-]{0,39}$ ]] || { echo "Name please: letters, digits and dash only, at most 40. Example: new-project.sh coffee-ad"; exit 1; }
D=${2:-$HOME/blender-films/$N}
[ -e "$D" ] && { echo "The folder is there already, nothing done: $D"; exit 1; }
[ -f "$E" ] || { echo "No settings at $E"; exit 1; }
mkdir -p "$D" && D=$(cd "$D" && pwd) || exit 1
cp "$K"/{far.sh,prepare.sh,rr,bgrun,pv,quick,README.md} "$D/" && cp -R "$K/src" "$D/src" || exit 1
sed "s/^PROJECT=.*/PROJECT=$N/" "$E" > "$D/project.env"
echo "Made: $D"
. "$D/far.sh"
[ "$HOST" = render-host ] && { echo "Next: cd '$D', write your render machine into project.env (HOST=), then ./prepare.sh"; exit 0; }
far "K=$(printf %q "${KEEP:-.}"); case \$K in /*) ;; *) K=\$HOME/\$K;; esac
  for d in $MEM/$N \"\$K/$N-render\"; do [ -e \"\$d\" ] && echo \"ATTENTION: \$d is there already; if it is not yours, take another name\"; done; true" \
  && "$D/prepare.sh" -n || echo "The render machine is not ready. Correct $D/project.env if a path or name is wrong; ./prepare.sh fetches Blender and makes the lock"
echo "Next: cd '$D' && ./rr 'python3 shapes3d.py'"
