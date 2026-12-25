# tools.sh : the two words that every command of ./rr and ./bgrun knows. Runs in the folder of the sources on the render machine.
#   bl45 film.py -- ...     Blender, one render at a time: waits for the lock that everybody uses who renders on this card
#   blcheck stale.py -- ... Blender without the lock, for checks that render nothing
# A fault in the Python file ends with a fault here too (Blender itself would say 0)
NOISY='^(Fra:|Blender quit|Saved:| *Time:|Read blend:|Blender [0-9]|Warning: .*Color management|$)'
bl45() {
  flock -n ../tmp/render.lock true || echo "somebody else renders, waiting for the lock ..."
  flock ../tmp/render.lock ../blender/blender -b --python-exit-code 1 -P "$@" 2>&1 | grep -vE "$NOISY"; return "${PIPESTATUS[0]}"
}
blcheck() { ../blender/blender -b --python-exit-code 1 -P "$@" 2>&1 | grep -vE "$NOISY"; return "${PIPESTATUS[0]}"; }
