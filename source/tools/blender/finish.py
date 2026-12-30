"""Turns the renders in tools/blender/out into the WebP files the page uses."""
import os; from PIL import Image, ImageDraw, ImageEnhance
H = os.path.dirname(os.path.abspath(__file__)); S = H + '/out/'; D = H + '/../../../visual/pictures/'; os.makedirs(D, exist_ok=True)
def save(n, im, q=84): im.save(D + n + '.webp', quality=q, method=6)
a, b = (Image.open(S + f'online_{k}.png').convert('RGB') for k in 'ab')
W, HH = 1000, 720; out = Image.new('RGB', (W, HH)); a = a.crop((0, 20, 640, 740)); b = b.crop((0, 20, 640, 740))
out.paste(a, (-60, 0)); k = 3; m = Image.new('L', (W * k, HH * k)); ImageDraw.Draw(m).polygon([(550 * k, 0), (W * k, 0), (W * k, HH * k), (450 * k, HH * k)], fill=255); full = Image.new('RGB', (W, HH)); full.paste(b, (400, 0)); out.paste(full, mask=m.resize((W, HH), Image.LANCZOS))
g = Image.new('RGBA', (W * k, HH * k)); d = ImageDraw.Draw(g)
for w, c in ((26, '#2d1033'), (14, '#ffc129'), (4, '#ffe59a')): d.line([(551 * k, -9), (449 * k, HH * k + 9)], fill=c, width=w * k)
out.paste(g.resize((W, HH), Image.LANCZOS), mask=g.resize((W, HH), Image.LANCZOS).split()[3]); save('online', out)
for n in ('protect', 'craft', 'deliver', 'medals', 'solo', 'local', 'wanted', 'works', 'strip'): save(n, Image.open(S + n + '.png').convert('RGB'))
for n in ('lay_train', 'lay_track', 'e_key', 'e_camera', 'e_reel', 'e_house', 'e_talk', 'e_mail'): save(n, Image.open(S + n + '.png'), 90)
for n, w in (('nav_body', 456), ('nav_wheel_big', 72), ('nav_wheel_small', 48), ('nav_track', 400), ('nav_go', 48), ('nav_stop', 48)):
    if os.path.exists(S + n + '.png'):
        i = Image.open(S + n + '.png'); i = i.resize((w, round(i.height * w / i.width)), Image.LANCZOS); i = ImageEnhance.Contrast(i.convert('RGB')).enhance(1.06).convert('RGBA') if 0 else i; save(n, i, 92)
print({f: os.path.getsize(D + f) // 1024 for f in sorted(os.listdir(D))})
