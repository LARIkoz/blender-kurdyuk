"""joins.py <pass:frame> <pass:frame> ... : difference of neighbours in a row of pictures (mean and largest field of 26 units, of 255): is there a jump where two passes meet?
Give some frames before and after the join: the step at the join should not stand out."""
import os
import sys

import numpy as np
from PIL import Image

O = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/out/'
L = []
for a in sys.argv[1:]:
    d, i = a.split(':')
    im = Image.open(f'{O}{d}/{int(i):04d}.png').convert('RGB')
    L.append((a, np.asarray(im.resize((390, max(1, round(15 * im.height / im.width)) * 26), Image.BOX), float)))
for (a, x), (b, y) in zip(L, L[1:]):
    if x.shape != y.shape:
        print(f'{a} -> {b}: different shapes of picture')
        continue
    q = np.abs(x - y).mean(2)
    k = q.reshape(q.shape[0] // 26, 26, 15, 26).mean((1, 3))
    r, c = np.unravel_index(k.argmax(), k.shape)
    print(f'{a:12s} -> {b:12s} mean {q.mean():5.2f}  worst field {k.max():6.2f} at {c * 26 + 13},{r * 26 + 13}')
