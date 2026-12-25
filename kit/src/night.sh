#!/bin/bash
# night.sh <name> <px> <samples> <procs> <frames>=<since> ... : passrun2.py until every picture is there. Runs on the render machine in the folder of the sources; start it with bgrun.
# Same words again = goes on. Settings by environment as in passrun2.py (H, SHAPE, NOISE, SLICE, STALL). Log tmp/<name>.night.log
# Every 20 minutes the finished pictures are copied to the disk (KEEP/PROJECT-render/out/<name>): the memory of the machine is empty after a restart. They come back from there by themselves.
# TRIES=20 starts at most; it gives up earlier when three starts in a row bring no new picture (a fault in the sources, not of the machine).
cd "$(dirname "$0")" || exit 1
S=${SHAPE:-}; . ./project.env; [ -n "$S" ] && export SHAPE=$S          # a SHAPE said for this pass wins over the one of the project
case ${KEEP:-} in /*) ;; *) KEEP=$HOME/${KEEP:-.};; esac
case ${CY:-} in OPTIX|CPU) ;; *) echo "STOP: CY is '${CY:-}'. Say CY=OPTIX (graphics card) or CY=CPU"; exit 1;; esac
[ $# -ge 5 ] || { sed -n 2,5p "$0"; exit 1; }
N=$1; R=$(cd .. && pwd); DISK=${DISK:-$KEEP/$PROJECT-render/out}/$N; OUT=$R/out/$N; LOG=$R/tmp/$N.night.log; EVERY=${EVERY:-1200}
mkdir -p "$OUT" "$DISK"
exec 9> "$R/tmp/$N.night.lock"; flock -n 9 || { echo "$N runs already"; exit 2; }
save() { ionice -c3 nice -n 19 rsync -a "$OUT/" "$DISK/" >> "$LOG" 2>&1; }
count() { ls "$OUT" | grep -c png; }
rsync -a --ignore-existing "$DISK/" "$OUT/" >> "$LOG" 2>&1
( trap 'kill $Z 2>/dev/null; exit' TERM; while :; do sleep "$EVERY" & Z=$!; wait $Z; save; done ) 9>&- & COPY=$!
PASS=; trap 'kill $COPY; [ -n "$PASS" ] && kill $PASS && wait $PASS; echo "$(date +%T) stopped from outside" >> "$LOG"; exit 1' TERM INT
E=1; SAME=0
for k in $(seq 1 "${TRIES:-20}"); do
  A=$(count); echo "$(date +%T) try $k, $A pictures there" >> "$LOG"
  python3 passrun2.py "$@" 9>&- & PASS=$!
  wait $PASS; E=$?; PASS=
  [ $E = 0 ] && break
  tail -n 3 "$R/tmp/$N.log" >> "$LOG"
  [ "$(count)" = "$A" ] && SAME=$((SAME + 1)) || SAME=0
  [ $SAME -ge 3 ] && { echo "$(date +%T) three starts without a new picture: read tmp/$N.film*.log and tmp/$N.model.log" >> "$LOG"; break; }
  sleep "${PAUSE:-30}"
done
kill $COPY; save
echo "$(date +%T) END code $E, $(count) pictures, on the disk $(ls "$DISK" | grep -c png)" >> "$LOG"
exit $E
