"""Prepares the game logo for the page: python tools/logo.py path/to/logo.png
The artwork is not redrawn. It loses the blue fringe, gains a clean outline and a shadow."""
import os, sys; import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../visual/logo/')
im = Image.open(sys.argv[1]).convert('RGBA'); a = np.array(im).astype('f4')
blue = (a[..., 2] > a[..., 0] - 4) & (a[..., 3] > 0); blue[:, :1040] = False; blue[367:] = False; blue[:36] = False  # fringe on the right edge of the board
blue = np.array(Image.fromarray((blue * 255).astype('u1')).filter(ImageFilter.MaxFilter(3))) > 0
a[..., 3] *= 1 - np.array(Image.fromarray((blue * 255).astype('u1')).filter(ImageFilter.GaussianBlur(.8))) / 255.; a[..., 3] = np.clip((a[..., 3] - 60) / 170, 0, 1) * 255  # drops the old faint halo
art = Image.fromarray(a.astype('u1')); P = 40; W, H = art.size
big = Image.new('RGBA', (W + P * 2, H + P * 2)); big.paste(art, (P, P)); art = big
rgb = ImageEnhance.Contrast(ImageEnhance.Color(art.convert('RGB')).enhance(1.08)).enhance(1.04); rgb.putalpha(art.getchannel('A')); art = rgb
def grow(r): return art.getchannel('A').filter(ImageFilter.GaussianBlur(r / 2)).point(lambda v: min(255, int(v * 6))).filter(ImageFilter.MaxFilter(r | 1)).filter(ImageFilter.GaussianBlur(1))
def layer(mask, col, dy=0): l = Image.new('RGBA', art.size, col); m = Image.new('L', art.size); m.paste(mask, (0, dy)); l.putalpha(m); return l
def make(name, rings, shadow, w):
    out = Image.new('RGBA', art.size)
    if shadow: out = Image.alpha_composite(out, layer(grow(9).filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .5)), '#2d1033', 16))
    for r, c, dy in rings: out = Image.alpha_composite(out, layer(grow(r), c, dy))
    out = Image.alpha_composite(out, art); box = out.getbbox(); out = out.crop(box); out = out.resize((w, round(out.height * w / out.width)), Image.LANCZOS)
    out.save(D + name + '.webp', quality=90, method=6); print(name, out.size, os.path.getsize(D + name + '.webp') // 1024, 'KB')
make('logo', [(9, '#2d1033', 7), (9, '#2d1033', 0)], True, 1040)
make('logo-light', [(13, '#fff3da', 0), (5, '#2d1033', 0)], False, 900)
make('logo-small', [(9, '#2d1033', 0)], False, 260)
