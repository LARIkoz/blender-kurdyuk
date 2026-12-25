"""splice.py <name> <pass>:<frames> [<pass>:<frames> ...] : one film out of several passes; later ones win. Makes out/<name> (and <name>-mask) with links, no copies.
PAD=33 = the last picture stands until the number of pictures can be divided by 33 (full sheets for a page that plays them)"""
import os
import sys

from framelist import frames_of

O = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/out/'
n = sys.argv[1]


def link(d, i, k, j=None):
    """picture i of folder d (with corners and mask) stands as picture j of the film"""
    for m in ('', '-mask'):
        for e in ('png', 'json'):
            s, t = f'{O}{d}{m}/{i:04d}.{e}', f'{O}{k}{m}/{i if j is None else j:04d}.{e}'
            if e == 'png' and os.path.exists(t) and not os.path.islink(t):
                raise SystemExit(f'STOP: {t} is a real picture, not a link. Take another name for the joined film')
            if os.path.exists(s):
                os.makedirs(os.path.dirname(t), exist_ok=True)
                os.symlink(os.path.realpath(s), t + '.new')
            elif os.path.lexists(t) and e == 'json':             # this pass has its words already or no mask: the corners of the earlier pass must not count any more
                with open(t + '.new', 'w') as h:
                    h.write('{}')
            else:
                continue
            os.replace(t + '.new', t)


miss = []
for a in sys.argv[2:]:
    d, f = a.split(':', 1)
    for i in frames_of(f):
        if os.path.exists(f'{O}{d}/{i:04d}.png'):
            link(d, i, n)
        else:
            miss.append(i)
F = sorted(int(f[:4]) for f in os.listdir(O + n) if f.endswith('.png'))
pad = int(os.environ.get('PAD', 0))
for i in range(F[-1] + 1, F[-1] + 1 + (-len(F) % pad if pad else 0)):
    link(n, F[-1], n, i)
print(n, len(F), 'pictures, missing', sorted(set(miss)))
