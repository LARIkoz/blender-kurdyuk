"""strip.py <pass> <frames> <x0,y0,x1,y1 in units | all> <width of one> <out.jpg> [columns] : the same part of finished pictures side by side, with number and time, words laid over (BARE=1 = without). No new render"""
import sys

from PIL import Image

import picture
import reel
from framelist import frames_of

d, fr, box, w, out = reel.O + sys.argv[1], frames_of(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]
cols = min(len(fr), int(sys.argv[6]) if len(sys.argv) > 6 else len(fr))
s = None
for k, i in enumerate(fr):
    im = reel.finish(d, i)
    if box != 'all':
        im = im.crop([round(float(v) * im.width / picture.U) for v in box.split(',')])
    h = round(w * im.height / im.width)
    s = s or Image.new('RGB', (cols * (w + 4), -(-len(fr) // cols) * (h + 4)), (56, 60, 62))
    s.paste(reel.tag(im.resize((w, h), Image.LANCZOS), i), ((k % cols) * (w + 4), (k // cols) * (h + 4)))
s.save(reel.O + out, quality=90)
print(reel.O + out, s.size)
