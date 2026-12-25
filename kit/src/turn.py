"""Frames for a Blender that lives through a whole pass (started by passrun2.py). Several of them share the frames; they film only while passrun2 holds the card.
frames(list, '') just gives the list: then film.py works as before."""
import os
import time

PARENT = os.getppid()                                            # passrun2.py; when it is gone this Blender ends too


def put(f, s):
    with open(f + '.n', 'w') as h:
        h.write(s)
    os.replace(f + '.n', f)


def get(f):
    try:
        with open(f) as h:
            return h.read()
    except OSError:
        return ''


def frames(fr, d, piece):
    """d = folder of the pass (state, need, claims), piece = function: frame -> file that must be newer than need/<frame>"""
    if not d:
        yield from fr
        return
    me = f'{d}/w{os.getpid()}'
    put(me, 'built')
    for i in fr:
        try:
            os.close(os.open(f'{d}/{i:04d}.mine', os.O_CREAT | os.O_EXCL))
        except FileExistsError:
            continue
        since = float(get(f'{d}/{i:04d}.need') or 0)
        while True:
            p = piece(i)
            ready = os.path.exists(p) and os.path.getmtime(p) >= since
            if not ready:
                s = 'no pieces'
            elif get(f'{d}/state') == 'run':
                put(me, 'busy')
                if get(f'{d}/state') == 'run':
                    break
                s = 'want'
            else:
                s = 'want'
            if get(f'{d}/state') == 'stop' or os.getppid() != PARENT:       # the pass is over, or passrun2 is gone
                return
            if get(me) != s:
                put(me, s)
            time.sleep(.05)
        yield i
    put(me, 'end')
