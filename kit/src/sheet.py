"""sheet.py out.jpg a.png b.png ... : pictures side by side"""
import sys

from PIL import Image

ims = [Image.open(f).convert('RGB') for f in sys.argv[2:]]
h = max(i.height for i in ims)
w = sum(i.width for i in ims) + 6 * (len(ims) - 1)
s = Image.new('RGB', (w, h), (60, 60, 60))
x = 0
for i in ims:
    s.paste(i, (x, 0))
    x += i.width + 6
s.save(sys.argv[1], quality=93)
