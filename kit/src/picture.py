"""picture.py : the shape of the picture, in ONE place. No Blender, no numpy needed.
All places IN the picture are given in units: the picture is always 390 units wide, x from the left, y from the top; its height follows from the shape
(9:16 = 693, 3:4 = 520, 1:1 = 390, 16:9 = 219). So the same numbers hold for a trial of 390 points and for the final film."""
import os

U = 390
HERE = os.path.dirname(os.path.abspath(__file__))


def setting(name, default=''):
    """environment first (export SHAPE=16:9 inside the command of rr or bgrun), then project.env"""
    if os.environ.get(name):
        return os.environ[name]
    try:
        for q in open(os.path.join(HERE, 'project.env')):
            if q.startswith(name + '='):
                return q.split('=', 1)[1].strip()
    except OSError:
        pass
    return default


def size(px, h=0, shape=''):
    """width, height in points; both even, films need that. h wins over shape, shape over SHAPE of the project"""
    a, b = (float(v) for v in (shape or setting('SHAPE', '9:16')).split(':'))
    w = (int(px) + 1) // 2 * 2
    return w, (int(h) + 1) // 2 * 2 if h else round(w * b / a / 2) * 2


def high(w, h):
    """height of the picture in units"""
    return U * h / w


def wide(box, w, h):
    """how wide the picture has to be (world units, at the place of the target) so that a box (width, height) fits into any shape"""
    return max(box[0], box[1] * w / h)


def clip(crop, w, h):
    """x0,y0,x1,y1 in units, cut at the rim of the picture and moved to whole points"""
    k = w / U
    return tuple(round(max(0.0, min(top, v)) * k) / k for v, top in zip(crop, (U, high(w, h), U, high(w, h))))


def border(crop, w, h):
    """crop in units -> min x, max x, min y, max y as Blender wants them (0..1, y from below)"""
    x0, y0, x1, y1 = crop
    t = high(w, h)
    a, b = .02 / w, .02 / h                                      # Blender cuts the fraction off: a hair more, else 478.9999 becomes 478
    return x0 / U + a, x1 / U + a, 1 - y1 / t + b, 1 - y0 / t + b


def in_crop(p, crop):
    """a place of the whole picture in units of the cut-out (which is 390 wide again)"""
    x0, y0, x1, _ = crop
    k = U / (x1 - x0)
    return [round((p[0] - x0) * k, 3), round((p[1] - y0) * k, 3)]
