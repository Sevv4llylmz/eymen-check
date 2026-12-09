"""Cut Eymen's pose sheet (4 x 2) and copy the backgrounds into img/.   python prep_images.py"""
import pathlib, sys
from PIL import Image
import numpy as np
SRC = pathlib.Path(__file__).parent.parent / "eymen_gorselleri"
OUT = pathlib.Path(__file__).parent / "img"; OUT.mkdir(exist_ok=True)
POSES = ["wave", "happy", "jump", "think", "oops", "point", "listen", "read"]

def find(name):
    for ext in (".png", ".webp", ".jpg", ".jpeg"):
        p = SRC / (name + ext)
        if p.exists(): return p

def alpha(im):
    im = im.convert("RGBA"); a = np.array(im)
    if a[..., 3].min() < 250: return im  # already transparent
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    corner = a[3, 3, :3].astype(int)
    if corner[1] > 180 and corner[0] < 120 and corner[2] < 120:   # green screen
        key = (g > 150) & (g - r > 60) & (g - b > 60)
    else:                                                       # white / flat background
        d = np.abs(r - corner[0]) + np.abs(g - corner[1]) + np.abs(b - corner[2])
        key = d < 30
        # only remove background connected to the border
        from scipy import ndimage
        lab, _ = ndimage.label(key)
        border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        key = np.isin(lab, list(border))
    a[key, 3] = 0
    if corner[1] > 180 and corner[0] < 120:
        spill = (a[..., 3] > 0) & (g > r + 20) & (g > b + 20)
        a[spill, 1] = ((r[spill] + b[spill]) // 2).astype(np.uint8)
    return Image.fromarray(a)

def crop(im):
    bb = im.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    return im.crop(bb) if bb else im

sheet = find("eymen-poz")
if sheet:
    im = alpha(Image.open(sheet)); W, H = im.size
    al = np.array(im.getchannel("A")) > 20
    # split into 8 parts by the empty columns/rows nearest to the grid lines
    def cut(axis_sum, n, size):
        cuts = [0]
        for k in range(1, n):
            c = size * k // n; lo, hi = c - size // (n * 3), c + size // (n * 3)
            cuts.append(lo + int(np.argmin(axis_sum[lo:hi])))
        return cuts + [size]
    rows = cut(al.sum(1), 2, H)
    for r in range(2):
        band = al[rows[r]:rows[r + 1]]
        cols = cut(band.sum(0), 4, W)
        for c in range(4):
            part = crop(im.crop((cols[c], rows[r], cols[c + 1], rows[r + 1])))
            part.thumbnail((600, 600)); part.save(OUT / f"eymen-{POSES[r * 4 + c]}.webp", quality=88)
    print("poses ok")
for name, out in (("arka-plan-yatay", "bg-yatay"), ("arka-plan-dikey", "bg-dikey")):
    p = find(name)
    if p:
        im = Image.open(p).convert("RGB"); im.thumbnail((1920, 1920)); im.save(OUT / f"{out}.webp", quality=82); print(out, "ok")
