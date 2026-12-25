"""flicker.py <pass> <frames a-b> ["name=x0,y0,x1,y1;..." in units] : how much still parts of the picture boil from frame to frame. Without regions: the calmest and the wildest of 3 x 4 fields.
Name parts where nothing moves; what moves counts as boiling."""
import os
import sys

import numpy as np
from PIL import Image

from framelist import frames_of

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/out/' + sys.argv[1]
A = [np.asarray(Image.open(f'{D}/{i:04d}.png').convert('RGB')).astype(np.float32) for i in frames_of(sys.argv[2])]
H, W, _ = A[0].shape
if len(sys.argv) > 3:
    R = {n: [float(v) * W / 390 for v in b.split(',')] for n, b in (q.split('=') for q in sys.argv[3].split(';'))}
else:
    R = {f'field {c + 1},{r + 1}': (W * c / 3, H * r / 4, W * (c + 1) / 3, H * (r + 1) / 4) for r in range(4) for c in range(3)}
L = []
for k, (x0, y0, x1, y1) in R.items():
    c = [a[int(y0):int(y1), int(x0):int(x1)] for a in A]
    # second difference: slow drift of the camera falls out, boiling stays
    d = np.stack([np.abs(c[i] - (c[i - 1] + c[i + 1]) / 2) for i in range(1, len(c) - 1)])
    L.append((d.mean(), k, np.percentile(d, 99)))
for m, k, p in sorted(L) if len(sys.argv) <= 3 else L:
    print(f'{k:14s} mean {m:.3f}  worst 1 % of points {p:.2f}  of 255')
