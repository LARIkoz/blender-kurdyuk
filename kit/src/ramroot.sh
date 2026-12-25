#!/bin/bash
# ramroot.sh      : builds (again) the working place of the project in the memory of the render machine, MEM/PROJECT/{src,mesh/anim,tex,out,tmp}. Safe at any time, every ./rr does it.
# ramroot.sh save : copies the hard parts (mesh/*.npz) and tex/ to the disk, KEEP/PROJECT-render; every ./rr does that too. Pieces of single frames, trial pictures and temp files never touch the disk.
# On the disk stay: hard parts, tex, finished passes out/<name> (night.sh), films you put there. Everything else is gone after a restart of the machine.
cd "$(dirname "$0")" || exit 1
. ./project.env
[[ $PROJECT =~ ^[A-Za-z0-9][A-Za-z0-9-]*$ ]] || { echo "project.env: PROJECT is '$PROJECT'"; exit 1; }
case ${KEEP:-} in /*) ;; *) KEEP=$HOME/${KEEP:-.};; esac
M=${MEM:-/dev/shm}/$PROJECT; D=$KEEP/$PROJECT-render
shopt -s nullglob
if [ "$1" = save ]; then
  H=($M/mesh/*.npz); [ ${#H[@]} -gt 0 ] && { mkdir -p $D/mesh; rsync -a --update "${H[@]}" $D/mesh/; }
  X=($M/tex/*); [ ${#X[@]} -gt 0 ] && { mkdir -p $D/tex; rsync -a --update $M/tex/ $D/tex/; }
  exit 0
fi
case $LOCK in /*) ;; *) LOCK=$HOME/$LOCK;; esac
case $BLENDER in /*) ;; *) BLENDER=$HOME/$BLENDER;; esac
[ -x "$BLENDER" ] || { echo "STOP: no Blender at $BLENDER. Correct BLENDER= in project.env, or ./prepare.sh fetches it"; exit 1; }
[ -e "$LOCK" ] || { echo "STOP: the shared render lock is not at $LOCK. Do not make a new one before you know who renders here; correct LOCK= in project.env, or ./prepare.sh makes it"; exit 1; }
mkdir -p $M/src $M/mesh/anim $M/tex $M/out $M/tmp
ln -sfn "$LOCK" $M/tmp/render.lock                 # the same lock as every other render on the card
ln -sfn "$(dirname "$BLENDER")" $M/blender
[ -e $M/mesh/.hard ] || { [ -d $D/mesh ] && rsync -a --update $D/mesh/ $M/mesh/; touch $M/mesh/.hard; }          # after a restart the hard parts come back
[ -e $M/tex/.there ] || { [ -d $D/tex ] && rsync -a --update $D/tex/ $M/tex/; touch $M/tex/.there; }
exit 0
