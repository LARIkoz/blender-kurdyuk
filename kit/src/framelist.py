"""frames_of('0-9,20-40:4,57') -> list of frame numbers. A file of its own, so that the checks load nothing else."""


def frames_of(a):
    out = []
    for w in str(a).split(','):
        if '-' in w:
            x, y = w.split('-')
            y, st = y.split(':') if ':' in y else (y, 1)
            out += list(range(int(x), int(y) + 1, int(st)))
        elif w.strip():
            out.append(int(w))
    return out
