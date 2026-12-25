"""post.py : lays a word or a number over a rendered picture: a flat label, stretched onto the four corners of the empty sign, with a halo if it glows.
Corners in units of the picture (390 wide): left bottom, right bottom, right top, left top, as filmkit.signs writes them. Needs PIL, so it runs in python3, not in Blender."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from picture import U

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def coeffs(dst, src):
    """8 numbers of the perspective that takes dst to src"""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        B += [u, v]
    return np.linalg.solve(np.array(A, float), np.array(B, float))


def fit(text, ratio, font=FONT, like=None, wide=.92, high=.78):
    """label for a sign of this width / height, as large as it fits. like = the longest text of the sign: then a number that changes keeps the size of its letters"""
    H = 300
    W = max(40, round(H * ratio))
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    s = 300
    b = d.textbbox((0, 0), like or text, font=ImageFont.truetype(font, s))
    k = min(W * wide / (b[2] - b[0]), H * high / (b[3] - b[1]))
    f = ImageFont.truetype(font, max(8, int(s * k)))
    c, b = d.textbbox((0, 0), like or text, font=f), d.textbbox((0, 0), text, font=f)
    d.text(((W - b[2] - b[0]) / 2, (H - c[3] - c[1]) / 2), text, font=f, fill=255)
    return im


def lay(img, corners, lab, color=(255, 172, 48), glow=0.0, alpha=1.0, tone=None):
    """lab = grey picture of the text (fit), tone = colour of the halo 0..1, usually the colour of the text"""
    k = img.width / U
    tone = tone or tuple(c / 255 for c in color)
    # only the part of the picture round the sign is worked on, as far as the halo reaches; the rest stays as it is
    e = math.ceil(9 * k * 3.5) + 6 if glow > 0 else 8
    bx = [max(0, math.floor(min(x for x, _ in corners) * k) - e), max(0, math.floor(min(y for _, y in corners) * k) - e),
          min(img.width, math.ceil(max(x for x, _ in corners) * k) + e), min(img.height, math.ceil(max(y for _, y in corners) * k) + e)]
    if bx[2] - bx[0] < 2 or bx[3] - bx[1] < 2:
        return img
    whole, part = img.convert('RGB').copy(), img.crop(bx).convert('RGB')
    W, H = part.size
    corners = [(x - bx[0] / k, y - bx[1] / k) for x, y in corners]
    w, h = lab.size
    SS = 3
    dst = [(x * k * SS, y * k * SS) for x, y in corners]                  # left bottom, right bottom, right top, left top
    src = [(0, h), (w, h), (w, 0), (0, 0)]
    m = lab.transform((W * SS, H * SS), Image.Transform.PERSPECTIVE, coeffs(dst, src), Image.Resampling.BICUBIC).resize((W, H), Image.Resampling.LANCZOS)
    out = np.asarray(part).astype(float) / 255
    a = np.asarray(m).astype(float) / 255 * alpha
    # halo first, then the letters themselves
    for r, s in ((3.2 * k, 0.55), (9 * k, 0.42)) if glow > 0 else ():
        g = np.asarray(m.filter(ImageFilter.GaussianBlur(r))).astype(float) / 255
        out = 1 - (1 - out) * (1 - np.clip(g[..., None] * np.array(tone) * s * glow * alpha, 0, 1))
    out = out * (1 - a[..., None]) + np.array(color) / 255 * a[..., None]
    whole.paste(Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)), (bx[0], bx[1]))
    return whole
