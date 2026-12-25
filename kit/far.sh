# far.sh : read by rr, bgrun, prepare.sh and new-project.sh. Settings of the project and the one way to the render machine. D = folder of the project.
. "$D/project.env" || exit 1
MEM=${MEM:-/dev/shm}
[[ $PROJECT =~ ^[A-Za-z0-9][A-Za-z0-9-]*$ ]] || { echo "project.env: PROJECT is '$PROJECT', only letters, digits and dash are possible"; exit 1; }
[[ $MEM =~ ^/[A-Za-z0-9._/-]+$ ]] || { echo "project.env: MEM is '$MEM', it has to be a whole path from /"; exit 1; }
SSH=(-o ConnectTimeout=20 -o ConnectionAttempts=3)
if [ "$HOST" = local ]; then
  [ "$(uname -s)" = Linux ] || { echo "HOST=local works on Linux only (memory folder, flock, /proc). From another system name a Linux machine: HOST=user@address"; exit 1; }
  AT=; far() { bash -c "$1"; }
else
  AT="$HOST:"; far() { ssh "${SSH[@]}" "$HOST" "$1"; }
fi
