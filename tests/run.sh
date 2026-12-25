#!/bin/bash
# tests/run.sh : checks that need no Blender, no graphics card and no render machine. Needs python3 with numpy (PYTHON=... to choose one); with Pillow it also lays a word.
cd "$(dirname "$0")/.." || exit 1
E=0
for f in kit/{rr,bgrun,pv,quick,*.sh} kit/src/*.sh tests/run.sh; do bash -n "$f" || { echo "FAULT in $f"; E=1; }; done
PYTHONDONTWRITEBYTECODE=1 JIT=${JIT:-0} "${PYTHON:-python3}" -m unittest discover -s tests -v || E=1
[ $E = 0 ] && echo "ALL GOOD" || echo "FAULTS, see above"
exit $E
