"""reel.py : everything made from finished pictures; python3, no Blender. <pass> = name in out/, <out> = name in out/. The words of act.words(i) are laid on the empty signs; BARE=1 = without them.
reel.py sheet <pass> <out.jpg> <columns> <width of one> [step | frames 0-29 | 0-29:3]   : contact sheet with number and time
reel.py video <pass> <out.mp4> [crf 16] [px]                                            : film, H.264, colours tagged as bt709
reel.py words <pass> <out folder> [frames]                                              : every finished picture with its words as NNNN.png, only missing ones and those older than picture, mask or act.py
reel.py sprites <pass> <out prefix> <width> [quality 86]                                : sheets of GRID=11x3 pictures for a page that cannot play films"""
import json
import math
import multiprocessing as mp
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import act  # noqa: E402
import post  # noqa: E402
from framelist import frames_of  # noqa: E402

O = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/out/'
NP = int(os.environ.get('NP', 4))
ENC = ['-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-threads', '6',
       '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-movflags', '+faststart']          # without matrix and tags every player guesses the colours


def before(folder, i, n, size):
    """what stands before sign n in this picture (mask.py): white = nothing; None = the sign is free"""
    f = f'{folder.rstrip("/")}-mask/{i:04d}'
    if not os.path.exists(f + '.png') or not os.path.exists(f + '.json'):
        return None
    k = json.load(open(f + '.json')).get(n)
    if k is None:
        return None
    m = Image.open(f + '.png').convert('RGB').split()[k]
    return m if m.size == size else m.resize(size, Image.LANCZOS)


def finish(folder, i):
    """the picture with its words"""
    im = Image.open(f'{folder}/{i:04d}.png').convert('RGB')
    f = f'{folder}/{i:04d}.json'
    S = json.load(open(f)) if os.path.exists(f) and os.environ.get('BARE') != '1' else {}
    if '_ratio' not in S:                                           # no signs: a pass that has its words already, a mask
        return im
    for n, w in act.words(i).items():
        if n in S:
            new = post.lay(im, S[n], post.fit(w['text'], S['_ratio'][n], like=w.get('like')), **{k: v for k, v in w.items() if k not in ('text', 'like')})
            m = before(folder, i, n, im.size)
            im = new if m is None else Image.composite(new, im, m)
    return im


def frames(folder):
    return sorted(int(f[:4]) for f in os.listdir(folder) if f.endswith('.png') and f[:4].isdigit())


def small(folder, i, w):
    im = finish(folder, i)
    return im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)


def tag(im, i):
    """number and time in the corner"""
    d, ft, t = ImageDraw.Draw(im), ImageFont.truetype(post.FONT, 12), f'{i}  {act.time(i):.2f}'
    d.rectangle([0, 0, d.textlength(t, font=ft) + 8, 17], fill=(0, 0, 0))
    d.text((4, 1), t, font=ft, fill=(255, 255, 255))
    return im


_job = None


def _do(i):
    return _job(i)


def row(f, items, n=NP):
    """f of all items in their order, n at the same time"""
    global _job
    _job = f
    with mp.get_context('fork').Pool(n) as p:
        yield from p.imap(_do, items, chunksize=2)


def main(mode, name, out, *a):
    folder, out = O + name, O + out
    fr = frames(folder)
    if not fr:
        raise SystemExit(f'STOP: no pictures in out/{name}')
    if mode == 'sheet':
        cols, w = int(a[0]), int(a[1])
        if len(a) > 2:
            want = set(frames_of(a[2])) if '-' in a[2] or ',' in a[2] else set(fr[::int(a[2])])
            fr = [i for i in fr if i in want]
        g = None
        for k, im in enumerate(row(lambda i: tag(small(folder, i, w), i), fr)):
            if g is None:
                h = im.height
                g = Image.new('RGB', (cols * (w + 4), math.ceil(len(fr) / cols) * (h + 4)), (56, 60, 62))
            g.paste(im, ((k % cols) * (w + 4), (k // cols) * (h + 4)))
        g.save(out, quality=90)
        print(out, g.size, len(fr), 'pictures')
    elif mode == 'words':
        os.makedirs(out, exist_ok=True)
        fr = [i for i in fr if i in set(frames_of(a[0]))] if a else fr

        mt = lambda f: os.path.getmtime(f) if os.path.exists(f) else 0
        text = mt(act.__file__)                                     # a changed word makes them old too

        def old(i):
            return mt(f'{out}/{i:04d}.png') < max(text, mt(f'{folder}/{i:04d}.png'), mt(f'{folder}-mask/{i:04d}.png'))

        def one(i):
            try:
                finish(folder, i).save(f'{out}/{i:04d}.part', format='PNG', compress_level=3)
            except (OSError, SyntaxError, ValueError):               # it is being written just now: next time
                return 0
            os.replace(f'{out}/{i:04d}.part', f'{out}/{i:04d}.png')
            return 1
        print('words', sum(row(one, [i for i in fr if old(i)])), 'new,', len(frames(out)), 'pictures')
    elif mode == 'sprites':
        w, q = int(a[0]), int(a[1]) if len(a) > 1 else 86
        gc, gr = (int(v) for v in os.environ.get('GRID', '11x3').split('x'))
        it = row(lambda i: small(folder, i, w), fr)
        for k in range(math.ceil(len(fr) / (gc * gr))):
            s = None
            for j in range(len(fr[k * gc * gr:(k + 1) * gc * gr])):
                im = next(it)
                s = s or Image.new('RGB', (gc * w, gr * im.height))
                s.paste(im, ((j % gc) * w, (j // gc) * im.height))
            s.save(f'{out}{k}.jpg', quality=q, subsampling=0, optimize=True)
            print(f'{out}{k}.jpg', s.size, os.path.getsize(f'{out}{k}.jpg'))
    elif mode == 'video':
        gaps = sorted(set(range(fr[0], fr[-1] + 1)) - set(fr))
        if gaps:
            print('ATTENTION: pictures are missing, the film jumps there:', gaps)
        b = finish(folder, fr[0])
        px = int(a[1]) if len(a) > 1 else b.width
        W, H = px // 2 * 2, round(px * b.height / b.width / 2) * 2        # the coder wants even sizes
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(act.FPS), '-i', '-', *ENC, '-crf', a[0] if a else '16', out], stdin=subprocess.PIPE)
        for im in row(lambda i: finish(folder, i), fr):
            p.stdin.write((im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)).tobytes())
        p.stdin.close()
        if p.wait():
            raise SystemExit('STOP: ffmpeg failed')
        print(out, f'{W} x {H}, {len(fr)} pictures, {os.path.getsize(out) / 1e6:.2f} MB')
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
