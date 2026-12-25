"""boil.py "<x,y,w,h=name;...>" <refA.png> <refB.png> <variant A> <variant B> [<A> <B> ...] : trembling against the truth, for choosing samples and noise threshold.
A, B = two neighbour frames; reference = the same two with 1024 samples and --n 0.001. Regions in points of the picture.
e = picture - reference; jump = |e(A) - e(B)| of the 3 x 3 mean = what trembles between two neighbours, fault = |e| = steady error. One still never shows trembling."""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter

L = lambda f: np.asarray(Image.open(f).convert('RGB'), np.float32)
reg = [(n, *map(int, c.split(','))) for c, n in (q.split('=') for q in sys.argv[1].split(';'))]
ra, rb = L(sys.argv[2]), L(sys.argv[3])
for a, b in zip(sys.argv[4::2], sys.argv[5::2]):
    ea, eb = uniform_filter(L(a) - ra, (3, 3, 0)), uniform_filter(L(b) - rb, (3, 3, 0))
    j, s = np.abs(ea - eb).max(2), (np.abs(ea).max(2) + np.abs(eb).max(2)) / 2
    print(f'{"/".join(a.split("/")[-2:]):18s} all: jump {j.mean():.2f} p99 {np.percentile(j, 99):.1f} fault {s.mean():.2f} | '
          + ' | '.join(f'{n} jump {j[y:y + h, x:x + w].mean():.2f} p99 {np.percentile(j[y:y + h, x:x + w], 99):.1f} fault {s[y:y + h, x:x + w].mean():.2f}' for n, x, y, w, h in reg))
