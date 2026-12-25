"""passrun2.py <name> <px> <samples> <procs> <frames>=<since> [<frames>=<since> ...] : one pass with a Blender that stays alive. Log tmp/<name>.log. Usually started by night.sh.
Models only frames whose pieces are older than <since>. since = src (time of the last change in the sources that make the picture: the usual word), or 1 (take what is there, also old shapes), or clock seconds (date +%s).
It also films only what is missing, broken, of another size, or older than its pieces and <since>; started again with the same words it goes on where it was.
Every stretch is built BEFORE the lock is taken and stays loaded to its end. A stretch = neighbouring frames with the same act.scene(i): scenes that do not share their things get different numbers there.
The lock is given back every SLICE seconds and whenever there is nothing to film.
Environment: CY=OPTIX or CPU, H=<height in points> (else SHAPE), NOISE=0.04 (threshold where a point has enough samples), SLICE=60 seconds, STALL=600 seconds without a new picture = this Blender hangs and is ended,
LOCK=<file>, FILMS=1 (two Blenders at once on one card are SLOWER: 7.1 against 6.5 s a picture, measured).
Ends with 0 only when every picture is there and whole; night.sh starts it again until then."""
import fcntl
import os
import shutil
import signal
import struct
import subprocess
import sys
import time

import act
import picture
from framelist import frames_of
from turn import get, put

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, px, smp, procs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
NOISE, H = os.environ.get('NOISE', '0.04'), os.environ.get('H', '')
SIZE = picture.size(px, int(H or 0))
FILMS, SLICE, STALL = int(os.environ.get('FILMS', 1)), float(os.environ.get('SLICE', 60)), float(os.environ.get('STALL', 600))
LOCK = os.environ.get('LOCK', f'{R}/tmp/render.lock')
MESH = os.environ['MESH_DIR'] = os.path.abspath(os.environ.get('MESH_DIR') or f'{R}/mesh')          # bgrun gives every job its own folder; frameparts.py and film.py get the same
B = f'{R}/blender/blender'
if os.environ.get('CY') not in ('OPTIX', 'CPU'):
    raise SystemExit('STOP: CY is not set. Say CY=OPTIX (graphics card) or CY=CPU')
log = open(f'{R}/tmp/{name}.log', 'a')
say = lambda *a: print(time.strftime('%H:%M:%S'), *a, file=log, flush=True)
mt = lambda f: os.path.getmtime(f) if os.path.exists(f) else 0.0
piece = lambda i: f'{MESH}/anim/{i:04d}.json'


def pic(i):
    """time of the picture, 0 if it is missing, was not written to its end or has another size (an older trial of the same name)"""
    f = f'{R}/out/{name}/{i:04d}.png'
    try:
        with open(f, 'rb') as h:
            if struct.unpack('>II', h.read(24)[16:]) != SIZE:
                return 0.0
            h.seek(-12, 2)
            if h.read() != b'\0\0\0\0IEND\xaeB`\x82' or not os.path.exists(f[:-3] + 'json'):
                return 0.0
        return os.path.getmtime(f)
    except (OSError, struct.error):
        return 0.0


AFTER = 'boil coplanar cropsheet flicker joins lut mask matsheet passrun2 pops post prev probe reel sheet splice stale strip turn whatis'.split()      # work on finished pictures or beside the film
S = os.path.dirname(os.path.abspath(__file__))
SRC = min(time.time(), max(mt(f'{S}/{f}') for f in os.listdir(S) if f.endswith('.py') and f[:-3] not in AFTER))      # a change in any other file makes old pieces and pictures wrong
since, groups = {}, []
for a in sys.argv[5:]:
    f, s = a.split('=')
    s = SRC if s == 'src' else s
    if float(s) > time.time():
        raise SystemExit(f'STOP: since {s} lies ahead of the clock')
    last = None
    for i in frames_of(f):
        since[i] = float(s)
        if pic(i) and pic(i) >= max(mt(piece(i)), since[i]):
            continue                                            # is there already
        if last != act.scene(i):
            groups.append([])
            last = act.scene(i)
        groups[-1].append(i)
order = [i for g in groups for i in g]
t0 = time.time()
turn = lambda k: f'{R}/tmp/{name}.turn-{int(t0)}-{k}'           # every stretch has its own signal: the next one must not film while this one does
for k, g in enumerate(groups):
    os.makedirs(turn(k))
    for i in g:
        put(f'{turn(k)}/{i:04d}.need', str(since[i]))
    put(f'{turn(k)}/state', 'pause')
todo = [i for i in order if mt(piece(i)) < max(since[i], 1)]
say(f'START frames {len(order)}, to model {len(todo)}, stretches', [f'{g[0]}-{g[-1]}' for g in groups])
if not order:
    say('DONE missing [], everything was there')
    sys.exit(0)
mod = None
if todo:
    mod = subprocess.Popen(['python3', 'frameparts.py', '1.0', ','.join(map(str, todo)), procs], stdout=open(f'{R}/tmp/{name}.model.log', 'w'), stderr=subprocess.STDOUT, start_new_session=True)        # a group of its own, so that its workers end with it


def start(k, j):
    g, L = groups[k], f'{R}/tmp/{name}.film{k}-{j}.log'
    p = subprocess.Popen([B, '-b', '--python-exit-code', '1', '-P', 'film.py', '--', '--frames', ','.join(map(str, g)), '--px', px, '--s', smp, '--n', NOISE, '--out', name, '--keep', '1', '--turn', turn(k)] + (['--h', H] if H else []),
                         stdout=open(L, 'a'), stderr=subprocess.STDOUT)
    KIDS.append(p)
    return p, L


def left(k):
    return [i for i in groups[k] if not os.path.exists(f'{turn(k)}/{i:04d}.mine')]


def states(P, k):
    return [get(f'{turn(k)}/w{p.pid}') if p.poll() is None else 'end' for p, _ in P]


def stop(*_):
    """ended from outside: nobody stays behind (the pictures that are there stay)"""
    for k in range(len(groups)):
        put(f'{turn(k)}/state', 'stop')
    for q in KIDS:
        if q.poll() is None:
            try:
                os.killpg(q.pid, signal.SIGTERM) if q is mod else q.terminate()
            except ProcessLookupError:                          # ended just now
                pass
    say('STOPPED')
    os._exit(1)


KIDS = [mod] if mod else []
signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)
lk = open(LOCK, 'a')
nxt, held = None, 0.0
for k, g in enumerate(groups):
    P = nxt or [start(k, j) for j in range(min(FILMS, len(g)))]
    nxt = None
    while any(s != 'end' for s in states(P, k)):
        if mod and mod.poll() not in (None, 0):
            say('line 0: modelling FAILED, see', f'tmp/{name}.model.log')
            stop()
        if nxt is None and k + 1 < len(groups) and len(left(k)) <= 5:                      # the next stretch is built while this one ends
            nxt = [start(k + 1, j) for j in range(min(FILMS, len(groups[k + 1])))]
        if 'want' not in states(P, k):
            time.sleep(.1)
            continue
        fcntl.flock(lk, fcntl.LOCK_EX)
        a = time.time()
        put(f'{turn(k)}/state', 'run')
        idle, new, n = 0, a, len(left(k))
        while (time.time() - a < SLICE and idle < 5) or 'busy' in states(P, k):
            if time.time() - a >= SLICE or idle >= 5:
                put(f'{turn(k)}/state', 'pause')               # the frame that is being filmed ends, no new one begins
            time.sleep(.1)
            idle = 0 if any(s in ('want', 'busy') for s in states(P, k)) else idle + 1
            if len(left(k)) != n:
                new, n = time.time(), len(left(k))
            if time.time() - new > STALL and 'busy' in states(P, k):
                say(f'line 0: no new picture for {STALL:.0f}s, this Blender is ended')
                for p, _ in P:
                    if p.poll() is None:
                        p.kill()
                        p.wait()
        put(f'{turn(k)}/state', 'pause')
        fcntl.flock(lk, fcntl.LOCK_UN)
        held += time.time() - a
        say(f'{sum(pic(i) > t0 for i in order)} of {len(order)} pictures, card held {held:.0f}s of {time.time() - t0:.0f}s')
        time.sleep(.5)                                         # who waits for the card gets it now
    for p, L in P:
        p.wait()
        if p.returncode:
            say(f'line 0: a Blender ended with fault {p.returncode}, see', L)
for k in range(len(groups)):
    shutil.rmtree(turn(k), ignore_errors=True)
miss = [i for i in order if not pic(i) or pic(i) < max(t0, mt(piece(i)))]
say(f'DONE missing {miss}, {time.time() - t0:.0f}s, card held {held:.0f}s = {held / max(1, len(order)):.2f}s a picture')
sys.exit(1 if miss else 0)
