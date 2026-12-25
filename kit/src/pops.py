"""pops.py <pass> <frames> [how many] : pictures that do not fit between their neighbours (a thing that is there for one picture only, a jump at a join).
For every picture: difference to the middle of the one before and the one after, largest of the fields 10 x 10 of a picture 270 wide, compared with the pictures around it.
A real hit in the story also comes first here: look at the list, it is no verdict. x, y in units of the picture (390 wide)."""
import multiprocessing as mp
import os
import sys

import numpy as np
from PIL import Image

from framelist import frames_of

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/out/' + sys.argv[1]
fr = [i for i in frames_of(sys.argv[2]) if os.path.exists(f'{D}/{i:04d}.png')]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 14


def load(i):
    im = Image.open(f'{D}/{i:04d}.png').convert('RGB')
    return np.asarray(im.resize((270, max(1, round(27 * im.height / im.width)) * 10), Image.BOX)).astype(np.float32)


with mp.get_context('fork').Pool(4) as p:
    A = dict(zip(fr, p.map(load, fr, chunksize=8)))
E = {}
for i in fr:
    if i - 1 in A and i + 1 in A:
        d = np.abs(A[i] - (A[i - 1] + A[i + 1]) / 2).mean(2)
        b = d.reshape(d.shape[0] // 10, 10, 27, 10).mean((1, 3))
        k = np.unravel_index(b.argmax(), b.shape)
        E[i] = (float(b.max()), float(d.mean()), round((k[1] + .5) * 390 / 27), round((k[0] + .5) * 390 / 27))
R = []
for i in E:
    near = [E[j][0] for j in range(i - 4, i + 5) if j in E and abs(j - i) > 1]
    R.append((E[i][0] / (np.median(near) + 2.0) if near else 0, i))
for q, i in sorted(R, reverse=True)[:n]:
    print(f'{i}: {q:4.1f} times its neighbours, field {E[i][0]:5.1f} of 255 at x {E[i][2]}, y {E[i][3]}, whole picture {E[i][1]:.2f}')
