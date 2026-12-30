"""Makes every sound of the page from scratch: python tools/sound/make.py  (needs numpy, scipy, ffmpeg)
Nothing is sampled or borrowed. Loops wrap around exactly; each file carries PAD seconds
of its own end and beginning so the player can loop inside it without a click."""
import json, math, os, subprocess, sys
import numpy as np
from scipy.signal import butter, lfilter, sosfilt, fftconvolve
from scipy.io import wavfile
SR, PAD = 44100, .15
CALM = .30  # how loud wind and water are against the animals
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../sound/')
R = np.random.RandomState(7)
T = lambda d: np.arange(int(d * SR)) / SR
def filt(x, kind, f, order=2): return sosfilt(butter(order, np.array(f) / (SR / 2), kind, output='sos'), x)
def env(n, a=.005, d=.3, p=1.): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d) ** p
def noise(d): return R.randn(int(d * SR))
def fade(x, a=.004, b=.02): x = x.copy(); i, j = int(a * SR), int(b * SR); x[:i] *= np.linspace(0, 1, i); x[-j:] *= np.linspace(1, 0, j); return x
def norm(x, g=1.): return x / (np.abs(x).max() + 1e-9) * g


class Loop:
    """Stereo buffer whose end runs into its beginning"""
    def __init__(s, d): s.n = int(d * SR); s.d = d; s.b = np.zeros((2, s.n)); s.wet = np.zeros((2, s.n))
    def wash(s, shape, g, cyc=(1,), depth=.5, width=.6):
        f = np.fft.rfftfreq(s.n, 1 / SR); S = shape(np.maximum(f, 1.)); mk = lambda: norm(np.fft.irfft(S * np.exp(2j * np.pi * R.rand(len(f))), s.n))
        m, t = mk(), np.arange(s.n) / s.n; lfo = 1 - depth * (.5 + .5 * sum(np.sin(2 * np.pi * (c * t + R.rand())) for c in cyc) / len(cyc))
        for k in (0, 1): s.b[k] += (m * (1 - width) + mk() * width) * lfo * g * CALM
        return s
    def put(s, t, x, g=1., pan=0., wet=0.):
        i = (int(t * SR) + np.arange(len(x))) % s.n; a = (pan + 1) * math.pi / 4
        for k, q in ((0, math.cos(a)), (1, math.sin(a))): np.add.at(s.b[k], i, x * g * q); wet and np.add.at(s.wet[k], i, x * g * q * wet)
        return s
    def room(s, dur=1.4, bright=3800, g=.5):
        for k in (0, 1):
            ir = filt(noise(dur), 'low', bright) * np.exp(-T(dur) * 5.2 / dur); ir[:int(.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum()); p = np.zeros(s.n); m = min(len(ir), s.n); p[:m] = ir[:m]
            s.b[k] += np.fft.irfft(np.fft.rfft(s.wet[k]) * np.fft.rfft(p), s.n) * g
        return s


def write(name, st, rate, loop=True, peak=.8):
    st = np.atleast_2d(st); st = np.tanh(st / (np.abs(st).max() + 1e-9) * 1.15) / np.tanh(1.15) * peak
    if loop: p = int(PAD * SR); st = np.concatenate([st[:, -p:], st, st[:, :p]], 1)
    w = f'/tmp/{name}.wav'; wavfile.write(w, SR, (st.T * 32767).astype('i2')); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', w, '-codec:a', 'libmp3lame', '-b:a', rate, OUT + name + '.mp3'], check=True)
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', OUT + name + '.mp3', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return dict(d=round((st.shape[1] / SR) - (2 * PAD if loop else 0), 5), l=float(log.rsplit('I:', 1)[1].split()[0]))  # length and loudness


# ---------------------------------------------------------------- instruments
def pluck(f, d, bright=.5, damp=.996, body=True, pos=.2):
    P = SR / f - .5; N = int(P); q = P - N; n = int(d * SR); x = np.zeros(n); b = R.uniform(-1, 1, N); b = lfilter([bright], [1, bright - 1], b); k = max(1, int(N * pos)); b = b - np.roll(b, k); x[:N] = b
    a = np.zeros(N + 3); a[0] = 1; g = damp; a[N] = -g * .5 * (1 - q); a[N + 1] = -g * .5; a[N + 2] = -g * .5 * q
    y = lfilter([1.], a, x)
    if body: y = y + .6 * filt(y, 'band', [90, 260]) + .3 * filt(y, 'band', [380, 620])
    return fade(norm(y), .001, min(.05, d * .3))
def bass(f, d): t = T(d); return fade((np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) * np.exp(-t * 6) + .12 * np.sin(6 * np.pi * f * t) * np.exp(-t * 9)) * env(len(t), .006, d * .55), .002, .04)
def whistled(f0, f, d, last=False):
    t = T(d); g = np.minimum(1, t / .07); fr = f0 + (f - f0) * g ** .7; v = np.clip((t - .18) / .25, 0, 1); fr = fr * (1 + .0085 * v * np.sin(2 * np.pi * 5.6 * t)); ph = 2 * np.pi * np.cumsum(fr) / SR
    y = np.sin(ph) + .10 * np.sin(2 * ph) + .035 * np.sin(3 * ph); br = filt(noise(d), 'band', [f * .8, min(9000, f * 2.2)]) * .05
    return (y + br) * np.minimum(1, t / .045) * np.minimum(1, (d - t) / .07) * (.86 + .14 * np.sin(np.pi * t / d))
def wood(f=900, d=.07): t = T(d); return (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.71 * t) * np.exp(-t * 90)) * env(len(t), .001, .014)
def brush(d=.12, f=(3000, 11000), k=.035): return filt(noise(d), 'band', f) * env(int(d * SR), .008, k) * .4
def thump(d=.3): t = T(d); return np.sin(2 * np.pi * (48 * t + 28 * (1 - np.exp(-t * 28)) / 28 * 2.2)) * env(len(t), .003, .085)

M = lambda n: 440 * 2 ** ((n - 69) / 12)
NOTE = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def key(s): return 12 * (int(s[-1]) + 1) + NOTE[s[0]] + (1 if '#' in s else 0)

def music():
    B = 60 / 100; bars = 16; L = bars * 4 * B
    CH = dict(Em=('E2', 'B2', ['E3', 'G3', 'B3', 'E4']), G=('G2', 'D3', ['G3', 'B3', 'D4', 'G4']), D=('D2', 'A2', ['D3', 'F#3', 'A3', 'D4']), C=('C2', 'G2', ['C3', 'E3', 'G3', 'C4']), Am=('A2', 'E2', ['A3', 'C4', 'E4', 'A4']))
    prog = 'Em Em G D Em C D Em G D Am Em C G D Em'.split(); bed, lead = Loop(L), Loop(L)
    sw = lambda b: (math.floor(b * 2) / 2 + (.055 if int(round(b * 2)) % 2 else 0)) * B
    for i, c in enumerate(prog):
        lo, fi, ch = CH[c]; o = i * 4
        for b, n in ((0, lo), (2, fi)): bed.put(sw(o + b), bass(M(key(n) + (12 if key(n) < 40 else 0)), B * 1.7), .24, 0)
        if i % 4 == 3: bed.put(sw(o + 3.5), bass(M(key(fi)), B * .5), .22)
        for b in (1, 3):  # guitar answers the bass
            for k, n in enumerate(ch): bed.put(sw(o + b) + k * .011, pluck(M(key(n)), B * 1.3, .42, .990), .105 + R.rand() * .02, -.35, .5)
        for b in (1.5, 3.5):
            if (i + int(b)) % 2 == 0:
                for k, n in enumerate(ch[::-1][:3]): bed.put(sw(o + b) + k * .008, pluck(M(key(n)), B * .6, .5, .985), .055, -.35, .5)
        roll = [0, 2, 3, 1, 2, 3, 1, 3] if i % 2 else [1, 2, 3, 0, 2, 3, 1, 2]
        for k in range(8):  # banjo
            if i < 8: continue  # the banjo joins for the second half
            bed.put(sw(o + k * .5), pluck(M(key(ch[roll[k]]) + 12), B * .9, .85, .984, False, .1), (.060 if k % 2 else .082) * R.uniform(.85, 1.1), .42, .45)
        bed.put(sw(o), thump(), .34); bed.put(sw(o + 2), thump(), .26)
        for b in (1, 3): bed.put(sw(o + b), brush(.18, (1500, 8000), .06), .30, .1, .3)
        for k in range(1, 8, 2): bed.put(sw(o + k * .5), brush(.07, (6000, 14000), .018), .13 if k % 2 else .08, -.15)
        for b, f in ((0, 760), (.5, 640), (1.5, 700), (2, 760), (2.5, 640), (3.5, 700)): bed.put(sw(o + b), wood(f, .08), .075, .25 if f > 700 else .12, .6)  # hooves
    mel = 'E5:1.5 G5:.5 A5:1 B5:1|B5:3 -:1|D6:1 B5:1 G5:1 A5:1|A5:3 -:1|E5:1.5 G5:.5 A5:1 B5:1|C6:1.5 B5:.5 A5:1 G5:1|F#5:1.5 A5:.5 G5:1 F#5:1|E5:3 -:1|D6:2 B5:1 G5:1|A5:2 F#5:2|C6:1 B5:.5 A5:.5 E5:2|G5:3 -:1|E5:1 G5:1 C6:2|B5:1.5 A5:.5 G5:2|A5:1 G5:.5 F#5:.5 D5:1 F#5:1|E5:3 -:1'
    b, prev = 0, M(76)
    for tok in mel.replace('|', ' ').split():
        n, d = tok.split(':'); d = float(d)
        if n != '-': f = M(key(n)); lead.put(sw(b), whistled(prev, f, d * B * .97), .17, .06, .9); prev = f
        b += d
    for i in (3, 7, 11, 15):  # guitar fills where the tune breathes
        for k, n in enumerate(['B4', 'D5', 'E5', 'G5'] if i % 8 == 3 else ['G4', 'A4', 'B4', 'E5']): lead.put(sw(i * 4 + 3 + k * .25), pluck(M(key(n)), .9, .6, .994), .13, -.3, .7)
    bed.room(1.3, 4200, .32); lead.room(2.2, 5200, .5); return bed.b, lead.b


# ---------------------------------------------------------------- places
def chirp(f, n, rate, d=.018): return np.concatenate([np.concatenate([np.sin(2 * np.pi * f * T(d)) * np.hanning(int(d * SR)), np.zeros(int((1 / rate - d) * SR))]) for _ in range(n)])
def bird(kind):
    if kind == 0: t = T(.12); return np.concatenate([np.sin(2 * np.pi * np.cumsum(3200 + 1300 * np.sin(np.pi * t / .12)) / SR) * np.hanning(len(t))] * 3)
    if kind == 1: t = T(.5); return np.sin(2 * np.pi * np.cumsum(2500 - 900 * t + 260 * np.sin(2 * np.pi * 17 * t)) / SR) * np.hanning(len(t))
    t = T(.22); a = np.sin(2 * np.pi * np.cumsum(np.full(len(t), 2900.)) / SR) * np.hanning(len(t)); b = np.sin(2 * np.pi * 2200 * t) * np.hanning(len(t)); return np.concatenate([a, b])
def hawk(): t = T(1.3); f = 2700 - 1100 * (t / 1.3) ** .8 + 60 * np.sin(2 * np.pi * 23 * t); ph = 2 * np.pi * np.cumsum(f) / SR; return (np.sin(ph) + .5 * np.sin(2 * ph) + .25 * filt(noise(1.3), 'band', [2000, 5000])) * np.minimum(1, t / .06) * np.exp(-t * 1.6)
def frog(f=150, d=.34): t = T(d); p = (np.sin(2 * np.pi * 34 * t) > -.2) * 1.; y = np.sign(np.sin(2 * np.pi * f * (1 + .12 * t) * t)) * filt(p, 'low', 400); return fade(filt(y, 'band', [220, 1500]) * np.hanning(len(t)) ** .5, .01, .05)
def drop(f=1300): t = T(.16); return np.sin(2 * np.pi * np.cumsum(f * (1 + 1.1 * t / .16)) / SR) * env(len(t), .002, .035)
def howl(b=430, d=2.9): t = T(d); f = b * (1 + .55 * np.clip(t / .5, 0, 1) - .35 * np.clip((t - 1.7) / 1.2, 0, 1)) + 9 * np.sin(2 * np.pi * 5.2 * t); ph = 2 * np.pi * np.cumsum(f) / SR; return (np.sin(ph) + .3 * np.sin(2 * ph) + .1 * np.sin(3 * ph)) * np.minimum(1, t / .25) * np.minimum(1, (d - t) / .8)
def owl(): h = lambda d, f: np.sin(2 * np.pi * np.cumsum(f * (1 - .05 * T(d) / d)) / SR) * np.hanning(int(d * SR)); z = lambda d: np.zeros(int(d * SR)); return np.concatenate([h(.22, 380), z(.12), h(.16, 360), z(.08), h(.55, 350)])
def crack(): t = T(.5); return (filt(noise(.5), 'band', [900, 7000]) * env(len(t), .001, .02) + .7 * np.sin(2 * np.pi * np.cumsum(900 * np.exp(-t * 9) + 160) / SR) * env(len(t), .002, .10))
def chime(f): t = T(2.2); return sum(g * np.sin(2 * np.pi * f * r * t) * np.exp(-t * k) for r, g, k in ((1, 1, 2.2), (2.76, .5, 4), (5.4, .25, 7)))
def pick(): t = T(.6); return sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, g, k in ((2350, 1, 14), (3710, .6, 20), (5230, .4, 28))) + filt(noise(.6), 'high', 2500) * env(len(t), .001, .006) * .7
def ember(): return filt(noise(.02), 'band', [1200, 7000]) * env(int(.02 * SR), .0005, .003)
wind = lambda lo, hi, k=1.: (lambda f: 1 / (1 + (lo / f) ** 4) / (1 + (f / hi) ** (2.2 * k)))
peakish = lambda f0, q: (lambda f: 1 / (1 + ((f - f0) / (f0 / q)) ** 2))

def places():
    D = 20.; out = {}
    a = Loop(D).wash(wind(90, 420), .34, (1, 3), .65).wash(peakish(620, 5), .05, (2, 5), .9).wash(wind(2500, 5200), .022, (1, 4), .7)
    for k in range(9): a.put(k * 2.2 + R.rand(), chirp(4700 + R.rand() * 300, 14, 24, .012), .018, R.uniform(-.8, .8))
    a.put(4.2, hawk(), .055, -.5, 1.4).put(13.6, hawk(), .035, .6, 1.6)
    for t in (2., 9.5, 16.2): a.put(t, bird(2), .03, .4, .8)
    t = T(.7); cr = np.sin(2 * np.pi * np.cumsum(520 + 90 * np.sin(2 * np.pi * 1.5 * t) + 40 * np.sign(np.sin(2 * np.pi * 31 * t))) / SR) * np.hanning(len(t))
    for q in (6.4, 11.8, 18.): a.put(q, cr, .018, .7, .8)  # windmill
    out['desert'] = a.room(2.4, 3000, .6).b
    a = Loop(D).wash(wind(300, 900), .12, (1, 2), .5).wash(peakish(1100, 1.2), .05, (3, 7, 11), .7).wash(peakish(5600, 9), .035, (2, 5), .5).wash(peakish(2400, 2), .03, (5, 13), .8)
    for k in range(26): f = R.choice([120, 150, 185]); a.put(R.rand() * D, frog(f, .22 + R.rand() * .2), .06 + R.rand() * .05, R.uniform(-.9, .9), .4)
    for k in range(11): a.put(R.rand() * D, bird(R.randint(3)), .045, R.uniform(-.9, .9), .8)
    for k in range(18): a.put(R.rand() * D, drop(500 + R.rand() * 700), .035, R.uniform(-.7, .7), .5)
    out['swamp'] = a.room(1.8, 3800, .5).b
    a = Loop(D).wash(wind(140, 700), .32, (1, 2, 5), .7).wash(peakish(840, 11), .10, (1, 3), .95, .8).wash(peakish(1260, 14), .05, (2, 3), .95, .8).wash(wind(3500, 9000), .03, (1, 5), .8)
    for k in range(5): a.put(1.5 + k * 3.9 + R.rand(), crack(), .10, R.uniform(-.8, .8), 1.2)
    for k in range(9): a.put(R.rand() * D, chime(R.choice([1568, 1760, 2093, 2349, 2637])), .016, R.uniform(-.9, .9), 1.4)
    out['ice'] = a.room(3., 5200, .7).b
    a = Loop(D).wash(wind(35, 110, 1.4), .40, (1, 2), .5).wash(peakish(230, 6), .05, (1, 3), .8)
    for k in range(17): a.put(R.rand() * D, drop(900 + R.rand() * 1500), .075, R.uniform(-.9, .9), 1.6)
    for t0 in (3.1, 12.4):
        for k in range(4): a.put(t0 + k * .82, pick(), .03 + .006 * (k % 2), .55 if t0 < 9 else -.6, 2.)
    for k in range(4): a.put(R.rand() * D, chime(R.choice([740, 880, 1175])), .012, R.uniform(-.8, .8), 2.)
    out['mine'] = a.room(4.2, 2600, 1.).b
    a = Loop(D).wash(wind(80, 330), .22, (1, 2), .6)
    for f, g, p in ((4300, .034, -.6), (4750, .028, .55), (3900, .02, .1)):
        t = p + .7
        while t < D: a.put(t, chirp(f, 4, 30, .017), g, p); t += D / round(D / (.62 + abs(p) * .3))
    a.put(5., howl(), .034, -.7, 2.).put(6.9, howl(500, 2.3), .020, -.4, 2.2).put(12.5, owl(), .08, .6, 1.2).put(17.6, owl(), .05, .5, 1.4)
    for k in range(120): a.put(R.rand() * D, ember(), .05 * R.rand() ** 2 + .012, R.uniform(-.3, .3))
    out['night'] = a.room(3., 2600, .7).b
    return out


# ---------------------------------------------------------------- train and page
def chuff(i): t = T(.34); y = filt(noise(.34), 'band', [160 + i * 25, 1500 + i * 120]) * env(len(t), .012, .062) + filt(noise(.34), 'band', [1800, 6000]) * env(len(t), .02, .04) * .22; return y + .8 * np.sin(2 * np.pi * (66 + i * 5) * t) * env(len(t), .006, .06)
def hiss(d=1.5, up=.08): t = T(d); return filt(noise(d), 'high', 1700) * np.minimum(1, t / up) * np.exp(-t * 2.6) + .5 * filt(noise(d), 'band', [500, 1500]) * np.minimum(1, t / up) * np.exp(-t * 4)
def whistle():
    def toot(d):
        t = T(d); bend = 1 - .07 * np.exp(-t * 16) - .06 * np.clip((t - d + .22) / .22, 0, 1) ** 2; y = 0
        for f, g in ((392, .8), (466.2, 1), (587.3, .9), (698.5, .7)):
            ph = 2 * np.pi * np.cumsum(f * bend * (1 + .0025 * np.sin(2 * np.pi * 6.1 * t + f))) / SR; y = y + g * (np.sin(ph) + .28 * np.sin(2 * ph) + .16 * np.sin(3 * ph) + .06 * np.sin(5 * ph))
        return (y + .7 * filt(noise(d), 'band', [600, 5000])) * np.minimum(1, t / .05) * np.minimum(1, (d - t) / .16)
    return np.concatenate([toot(.36), np.zeros(int(.13 * SR)), toot(1.25)])
def bell(): t = T(1.6); return sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, g, k in ((880, 1, 2.6), (1766, .6, 3.6), (2390, .5, 5), (3520, .3, 7), (4710, .2, 10)))
def cannon(): t = T(1.9); return np.tanh(2.2 * (np.sin(2 * np.pi * (34 * t + 110 * (1 - np.exp(-t * 11)) / 11)) * env(len(t), .002, .32) + filt(noise(1.9), 'low', 900) * env(len(t), .002, .20) * 1.1 + filt(noise(1.9), 'high', 2500) * env(len(t), .001, .02) * .5)) + filt(noise(1.9), 'low', 240) * env(len(t), .05, .6) * .6
def brake(): t = T(2.2); f = 2350 - 260 * t; y = sum(g * np.sin(2 * np.pi * np.cumsum(f * r * (1 + .004 * filt(noise(2.2), 'low', 40) * 30)) / SR) for r, g in ((1, .5), (1.51, .35), (2.02, .2))); return y * np.minimum(1, t / .3) * np.clip((2.2 - t) / 1.1, 0, 1) * .4 + filt(noise(2.2), 'band', [700, 3000]) * np.minimum(1, t / .2) * np.clip((2.2 - t) / 1.6, 0, 1) * .22
def clack(): t = T(.2); return (np.sin(2 * np.pi * 210 * t) * env(len(t), .001, .03) + pick()[:len(t)] * .16 + filt(noise(.2), 'band', [300, 1800]) * env(len(t), .001, .018) * .8)
def step(f): return np.concatenate([wood(f, .09), np.zeros(int(.02 * SR))]) + 0
def stamp(): t = T(.22); return np.sin(2 * np.pi * (95 + 60 * np.exp(-t * 60)) * t) * env(len(t), .001, .04) + filt(noise(.22), 'band', [500, 2600]) * env(len(t), .001, .016) * .7 + np.pad(wood(520, .07), (0, len(t) - int(.07 * SR))) * .5
def hammer(): t = T(.7); return pick_long(t) + filt(noise(.7), 'band', [300, 2000]) * env(len(t), .001, .02) * .8
def pick_long(t): return sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t * k) for f, g, k in ((1230, .9, 9), (2010, .7, 12), (3330, .5, 17), (4890, .3, 24)))
def crate(): t = T(.55); f = 240 + 260 * t; sq = np.sin(2 * np.pi * np.cumsum(f * (1 + .3 * np.sign(np.sin(2 * np.pi * 27 * t)))) / SR) * np.hanning(len(t)) * .35; y = filt(sq, 'low', 2500); k = stamp(); y[int(.3 * SR):int(.3 * SR) + len(k)] += k; return y
def burst(): t = T(2.); return (filt(noise(2.), 'band', [250, 6500]) * np.minimum(1, t / .28) ** 1.6 * np.exp(-np.maximum(0, t - .28) * 2.4) + .5 * filt(noise(2.), 'low', 220) * np.minimum(1, t / .2) * np.exp(-t * 1.8))
def flap(): t = T(.24); return filt(noise(.24), 'band', [900, 5200]) * np.hanning(len(t)) ** 2 * .7
def twang(): return pluck(M(64), .9, .7, .993) + np.concatenate([np.zeros(int(.07 * SR)), pluck(M(71), .83, .7, .993)])[:int(.9 * SR)]


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); info = {'pad': PAD, 'loops': {}, 'sfx': {}}
    bed, lead = music(); k = max(np.abs(bed).max(), np.abs(lead).max())
    info['loops']['bed'] = write('bed', bed, '112k', peak=.8); info['loops']['lead'] = write('lead', lead, '80k', peak=.62)
    for n, b in places().items(): info['loops'][n] = write(n, b, '80k', peak=.7)
    r = Loop(4.).wash(wind(45, 170, 1.3), .5, (4, 8), .35).wash(wind(300, 1100), .12, (8,), .4)
    for i in range(8): r.put(i * .5, clack(), .16, -.15); r.put(i * .5 + .13, clack(), .12, .15)
    info['loops']['roll'] = write('roll', r.b, '64k', peak=.7)
    b = Loop(6.).wash(wind(60, 240), .25, (6,), .4).wash(peakish(2600, .8), .035, (6, 12), .75)
    for i in range(6): b.put(i, thump(.4), .10); b.put(i + .5, hiss(.6, .1), .03, .2)
    info['loops']['boiler'] = write('boiler', b.b, '64k', peak=.6)
    fx = dict(chuff0=(chuff(0), .8), chuff1=(chuff(1), .72), chuff2=(chuff(2), .76), hiss=(hiss(), .5), whistle=(whistle(), .8), bell=(bell(), .5), cannon=(cannon(), .95), brake=(brake(), .5), tick=(step(1150), .4), tap=(step(760), .5), stamp=(stamp(), .8), hammer=(hammer(), .6), crate=(crate(), .75), burst=(burst(), .85), flap=(flap(), .5), twang=(twang(), .6))
    line, at = [np.zeros(int(.1 * SR))], .1
    ir = filt(noise(.9), 'low', 4200) * np.exp(-T(.9) * 7); ir /= np.sqrt((ir ** 2).sum())
    for n, (x, g) in fx.items():
        x = norm(x); w = {'whistle': .30, 'cannon': .25, 'bell': .2, 'hammer': .2, 'burst': .15}.get(n, .06); x = np.concatenate([x, np.zeros(int(.35 * SR))]); x = x + fftconvolve(x, ir)[:len(x)] * w; x = fade(norm(x, .9), .001, .08)
        info['sfx'][n] = [round(at, 4), round(len(x) / SR, 4)]; line += [x, np.zeros(int(.12 * SR))]; at += len(x) / SR + .12 - (0 if 0 else 0)
        at = sum(len(q) for q in line) / SR
    write('sfx', np.concatenate(line), '96k', loop=False, peak=.95)
    json.dump(info, open(os.path.join(OUT, '../../src/lib/sounds.json'), 'w'), separators=(',', ':'))
    print({f: os.path.getsize(OUT + f) // 1024 for f in sorted(os.listdir(OUT))}); print(info['loops'])
