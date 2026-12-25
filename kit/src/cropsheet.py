"""cropsheet.py <pass> <out.jpg> <size> <frame:x:y> ... : five neighbours in a row round every frame, cut round the place. size, x, y in points of the finished picture"""
import os
import sys
from PIL import Image, ImageDraw
O = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/out/'
D, out, z = O + sys.argv[1], sys.argv[2], int(sys.argv[3])
L = [tuple(int(v) for v in a.split(':')) for a in sys.argv[4:]]
c = 260
W = Image.new('RGB', ((5 * c + 8) * min(2, len(L)), c * ((len(L) + 1) // 2)))
for k, (i, x, y) in enumerate(L):
    for j in range(-2, 3):
        f = f'{D}/{i + j:04d}.png'
        if not os.path.exists(f):
            continue
        im = Image.open(f).convert('RGB')
        x0, y0 = min(max(0, x - z // 2), im.width - z), min(max(0, y - z // 2), im.height - z)
        p = im.crop((x0, y0, x0 + z, y0 + z)).resize((c, c), Image.LANCZOS)
        ImageDraw.Draw(p).text((4, 2), str(i + j), fill=(255, 255, 0))
        W.paste(p, ((k % 2) * (5 * c + 8) + (j + 2) * c, k // 2 * c))
W.save(O + out, quality=88)
