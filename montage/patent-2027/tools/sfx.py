# Sound design: synthesized low end + real CC0 foley. Every effect is placed by its PEAK on a video frame.
import numpy as np, soundfile as sf, librosa, json, sys
from synth import *

DUR = 81.0; N = S(DUR); out = np.zeros((N, 2)); rv = np.zeros((N, 2)); LOG = []
CL = "../downloads/fsd/clips/"
_c = {}


def smp(i, a, b, hp=60, lp=None, fade=.012, gain=1., pitch=0., rev=False):
    """one event cut from a CC0 recording, normalised to 0 dBFS peak"""
    k = (i, a, b, hp, lp, fade, pitch, rev)
    if k not in _c:
        x, sr = sf.read(CL + f"{i}.wav"); x = x if x.ndim > 1 else np.stack([x, x], 1); x = x[int(max(a - .004, 0) * sr):int(b * sr)]
        x = librosa.resample(x.T, orig_sr=sr * 2 ** (pitch / 12), target_sr=SR).T; x = filt(x, "highpass", hp)
        if lp: x = filt(x, "lowpass", lp)
        n = min(S(fade), len(x) // 2); x[:S(.0015)] *= np.linspace(0, 1, S(.0015))[:, None]; x[-n:] *= np.linspace(1, 0, n)[:, None] ** 1.5
        if rev: x = x[::-1]
        _c[k] = x / np.abs(x).max()
    return _c[k] * gain


def peak(x): m = np.abs(x).max(1) if x.ndim > 1 else np.abs(x); m = follow(m.copy(), tc(.3), tc(12)); return int(np.argmax(m)) / SR


def put(name, x, f, g=-12., pan=0., wet=0., at=None):
    """f: video frame of the visual peak; the sound's own peak lands exactly there"""
    x = x if x.ndim > 1 else st(x); x = x / np.abs(x).max() * db(g)
    if pan: x = x * np.array([min(1, 1 - pan), min(1, 1 + pan)])
    t = f / 30 - (peak(x) if at is None else at); add(out, x, t)
    if wet: add(rv, x, t, wet)
    LOG.append((round(f / 30, 2), name, g))


# ---------------------------------------------------------------- building blocks
def whoosh(d=.5, f0=250, f1=4200, q=1.1, body=.5, peak_=.72, tail=.2):
    x = noise_sweep(d, f0, f1, q, 2.2, peak_, tail); y = noise_sweep(d, 90, 420, .9, 2.0, peak_, tail) * body
    n = len(x); p = np.linspace(-.6, .6, n)[:, None]; return (x + y) * np.concatenate([1 - np.clip(p, 0, 1) * .6, 1 + np.clip(p, -1, 0) * .6], 1)
def impact(d=1.5, f0=46, punch=1., metal=.25):
    t = tax(d); f = f0 + 130 * np.exp(-t / .028); b = np.tanh(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (d * .26)) * 2.4)
    m = np.tanh(np.sin(2 * np.pi * np.cumsum(118 + 180 * np.exp(-t / .02)) / SR) * np.exp(-t / .16) * 2.) * .55      # audible on a phone
    n = filt(rng.standard_normal(len(t)), "bandpass", [700, 5200]) * np.exp(-t / .045) * .5; r = filt(rng.standard_normal(len(t)), "bandpass", [120, 900]) * np.exp(-t / .30) * .30
    x = st(b * .9 + m + n * punch + r); ir = np.zeros_like(x)
    for k in range(7): fq = rng.uniform(320, 2600); ir += st(np.sin(2 * np.pi * fq * t + rng.uniform(0, 6)) * np.exp(-t / rng.uniform(.12, .5)), rng.uniform(-.7, .7)) * .05
    x = x + ir * metal * 4; x[-S(.1):] *= np.linspace(1, 0, S(.1))[:, None]; return x
def subdrop(d=1.1, a=110, b=30): t = tax(d); f = a * (b / a) ** (t / d) ; x = np.sin(2 * np.pi * np.cumsum(f) / SR); e = np.minimum(t / .02, 1) * np.exp(-t / (d * .55)); e[-S(.1):] *= np.linspace(1, 0, S(.1)); return st(np.tanh(x * e * 2.2) + .22 * filt(np.tanh(x * 6) * e, "bandpass", [140, 700]))
def rev_riser(d=.8, bright=1.): t = tax(d); k = t / d; x = filt(rng.standard_normal((len(t), 2)), "bandpass", [900, 9000 * bright]) * (k ** 3)[:, None]; c = crash(d)[::-1][-len(t):]; x = x * .5 + c * 1.6 * (k ** 1.5)[:, None]; f = 180 * 2 ** (1.6 * k ** 2); x += st(np.sin(2 * np.pi * np.cumsum(f) / SR) * k ** 2.5 * .35); x[-S(.004):] *= np.linspace(1, 0, S(.004))[:, None]; return x
def blip(f0=900, f1=1400, d=.09, h=.25): t = tax(d); f = f1 + (f0 - f1) * np.exp(-t / .012); p = 2 * np.pi * np.cumsum(f) / SR; x = (np.sin(p) + h * np.sin(2 * p) + h * .4 * np.sin(3 * p)) * np.exp(-t / (d * .28)); x[:S(.0015)] *= np.linspace(0, 1, S(.0015)); return x
def bubble(f=520, d=.12): t = tax(d); fr = f * (1 + 1.5 * (t / d) ** 1.4); x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / .032); x[:S(.002)] *= np.linspace(0, 1, S(.002)); c = filt(rng.standard_normal(S(.004)), "highpass", 2500) * .25; x[:len(c)] += c; return x
def tick(f=2600, d=.03): t = tax(d); x = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 1.51 * t)) * np.exp(-t / .0045) + filt(rng.standard_normal(len(t)), "highpass", 4000) * np.exp(-t / .0022) * .6; return x
def thud(d=.22, f=92): t = tax(d); x = np.sin(2 * np.pi * np.cumsum(f + 70 * np.exp(-t / .012)) / SR) * np.exp(-t / .05) + filt(rng.standard_normal(len(t)), "bandpass", [200, 1800]) * np.exp(-t / .018) * .5; return np.tanh(x * 1.6)
def chime(notes, d=1.3, gap=.055, br=1.):
    x = np.zeros((S(d + gap * len(notes)), 2))
    for i, n in enumerate(notes):
        t = tax(d); f = hz(n); y = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (d * q)) for r, a, q in ((1, 1, .24), (2.01, .42 * br, .15), (3.02, .22 * br, .09), (5.4, .12 * br, .04))); y[:S(.002)] *= np.linspace(0, 1, S(.002)); add(x, st(y, -.35 + .7 * i / max(1, len(notes) - 1)), i * gap, .8)
    return x
def sparkle(d=1.2, n=26, seed=1):
    r = np.random.default_rng(seed); x = np.zeros((S(d + .5), 2))
    for i in range(n): t0 = d * r.uniform() ** .8; f = hz(r.choice(["C7", "E7", "G7", "B7", "C8", "D8", "E8"])) * r.uniform(.998, 1.002); t = tax(.35); add(x, st(np.sin(2 * np.pi * f * t) * np.exp(-t / r.uniform(.04, .11)), r.uniform(-.8, .8)), t0, r.uniform(.25, .8))
    return x
def shine(d=.9): t = tax(d); x = np.zeros((len(t), 2)); k = np.exp(-((t / d - .38) / .20) ** 2)
def glass(d=1.0, f0=2100):
    t = tax(d); x = np.zeros((len(t), 2))
    for i, (r, a) in enumerate(((1, .8), (1.48, .6), (2.02, .5), (2.74, .4), (3.6, .28), (4.6, .18))): x += st(np.sin(2 * np.pi * f0 * r * t * (1 + .002 * t)) * np.exp(-t / (.34 / (1 + i * .35))) * a, -.5 + i * .2)
    s = noise_sweep(d * .7, 3200, 10500, 1.6, 1.6, .5, .4); x[: len(s)] += s * .55; e = np.minimum(t / .03, 1); return x * e[:, None]
def scan(d=1.05): t = tax(d); k = t / d; f = 520 + 520 * np.sin(np.pi * k); am = .55 + .45 * np.sign(np.sin(2 * np.pi * 26 * t)); am = filt(am, "lowpass", 220); x = (np.sin(2 * np.pi * np.cumsum(f) / SR) * .5 + saw(f * 2, SR) * .12) * am; x = filt(x, "bandpass", [400, 5200]) * np.sin(np.pi * k) ** .6; y = noise_sweep(d, 1500, 5200, 2.2, 1.2, .55, .5) * .35; return st(x, -.1) + y[: len(x)]
def draw(d=.7): t = tax(d); k = t / d; f = 420 * 2 ** (1.5 * k); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * .5 + .25 * np.sin(4 * np.pi * np.cumsum(f) / SR); x *= np.sin(np.pi * np.clip(k * 1.02, 0, 1)) ** .7 * (.6 + .4 * np.sin(2 * np.pi * 14 * t)); return st(filt(x, "lowpass", 5000), .1) + noise_sweep(d, 900, 6000, 1.5, 1.4, .8, .2) * .4


KEYS = [(331428, .36, .52), (331428, 1.32, 1.50), (331428, 5.07, 5.22), (331428, 6.12, 6.28), (331428, 7.15, 7.32), (331428, 8.88, 9.0), (331428, 9.38, 9.55), (331428, 11.02, 11.12)]
def typing(f0, f1, n, g=-17, seed=0):
    r = np.random.default_rng(seed)
    for k in range(n): i, a, b = KEYS[r.integers(len(KEYS))]; put("typing", smp(i, a, b, 180, pitch=float(r.uniform(-1.5, 1.5))), f0 + (f1 - f0) * (k + r.uniform(0, .35)) / n, g + r.uniform(-3, 1), r.uniform(-.25, .25), .06, at=.006)
def flip(f, g=-9, k=0): put("paper flip", smp(382654, *[(15.76, 16.05), (16.22, 16.44), (15.2, 15.42)][k], 220), f, g, .1, .10)
def slide(f, g=-13): put("paper slide", smp(332112, .50, .92, 260), f, g, -.1, .08)
def shutter(f, g=-8): put("camera shutter", smp(271010, .70, 1.26, 120), f, g, 0, .10, at=.012)
def conf(f, k=0, g=-13): put("confirm", chime([["E6", "B6"], ["G6", "D7"], ["B6", "E7"], ["C6", "G6"]][k], .45, .05, .5), f, g, 0, .22, at=.05); put("click", smp(414763, .14, .20, 200, pitch=k), f, g - 3, 0, .05)


# ================================================================ S1  hook
put("cinematic whoosh", whoosh(.42, 220, 5200, 1., .7, .80, .16), 8, -9, 0, .15)
put("deep bass impact", impact(1.7, 45, 1.1, .3), 8.4, -4.5, 0, .16, at=.004)
put("metal hit 2027", smp(209772, .25, .98, 70, 5200), 12, -13, 0, .20, at=.01)
put("ui pop", bubble(430), 11, -13, -.45, .12); put("ui pop", bubble(560), 15, -13, .45, .12)
flip(27, -8, 0); put("calendar flip air", whoosh(.34, 500, 3800, 1.2, .2, .6, .3), 27, -17, .4, .1)
put("ui riser", draw(.62), 56, -14, .3, .16); put("price hit", blip(620, 1240, .16, .35), 58, -13, .35, .2)
put("title move", whoosh(.4, 300, 2600, 1., .3), 70, -17, 0, .08); put("ui tick", tick(2400), 75, -17); put("ui tick", tick(2700), 82, -18)
put("ui tick", tick(2100), 146, -18); put("DOPLATA hit", thud(.3, 84), 169, -9, 0, .10); put("glass shine", glass(.9, 1800), 171, -15, .1, .25, at=.05); put("ui tick", tick(2500), 182, -18)
put("ui pop HA", bubble(620, .13), 186, -9, -.45, .16); put("ui pop NE", bubble(330, .14), 191, -9, .45, .16)
put("reverse riser", rev_riser(.72), 205.4, -9, 0, .05); put("sub bass drop", subdrop(1.0, 120, 30), 205.8, -6, 0, .0, at=.03)
# ================================================================ S2  115-FZ
put("whip whoosh", whoosh(.46, 380, 6200, 1.0, .5, .62, .22), 211, -8, 0, .12)
slide(228, -10); put("doc whoosh", whoosh(.5, 260, 2800, 1., .35), 231, -16, .2, .1); put("doc lands", thud(.18, 110), 239, -15)
typing(236, 250, 8, -16, 1); typing(276, 287, 5, -16, 2)
for k in range(8): put("digits", tick(1900 + 130 * k, .02), 295 + k * 1.75, -20 + k * .5, .1)
put("number lock", smp(414763, .14, .20, 150, pitch=-3), 309, -10, 0, .12); put("number lock low", thud(.16, 120), 309, -14)
put("highlighter", smp(46629, .20, .58, 500), 321, -13, -.2, .05); put("highlighter", smp(428338, 1.38, 1.76, 500), 331, -13, .2, .05)
put("ui element", blip(700, 980, .10, .2), 322, -18, 0, .12)
flip(356, -11, 1); put("text rise", whoosh(.4, 240, 2200, 1., .4), 362, -16, 0, .1)
put("statement", thud(.26, 78), 392, -11, 0, .1); conf(396, 1, -10)
put("zoom whoosh", whoosh(.4, 300, 4600, 1., .8, .78, .18), 412, -10, 0, .12)
# ================================================================ S3  letter of the tax service
put("cinematic reveal", whoosh(.85, 110, 1500, .9, 1., .7, .3), 430, -11, 0, .25); slide(424, -16); put("ui opening", draw(.45), 428, -18, .1, .2)
put("low hit", impact(1.2, 42, .5, .15), 434, -12, 0, .2, at=.004); put("ui tick", tick(2300), 443, -17)
typing(466, 486, 9, -17, 3); put("digital scanning", scan(1.05), 472, -18, 0, .16)
put("dive", whoosh(.6, 160, 5200, .9, 1.1, .84, .12), 505, -8, 0, .15); put("low frequency impact", impact(2.0, 40, .8, .22), 506, -6, 0, .22, at=.004)
put("tag", bubble(480), 511, -15, 0, .14); put("digital scanning", scan(1.35), 541, -14, 0, .18)
put("highlighter", smp(46629, .20, .58, 500), 571, -11, -.2, .06); put("highlighter", smp(428338, .24, .46, 500), 580, -13, .1, .06); put("highlighter", smp(46629, 1.02, 1.36, 500), 595, -11, .2, .06)
flip(630, -8, 0); put("air", whoosh(.45, 300, 2600), 634, -15, 0, .1)
for k in range(17): put("receipt printer", smp(319996, .07 + .045 * (k % 12), .115 + .045 * (k % 12), 400, 7000), 634 + k * 1.55, -21 + 2 * (k % 2), -.35, .05)
for k in range(3): put("tick", blip(900 + 180 * k, 1300 + 220 * k, .08, .2), 656 + 7 * k, -15, -.3, .14)
put("calendar pop", bubble(420), 678, -13, .35, .12); flip(699, -8, 1); put("calendar air", whoosh(.4, 420, 3000, 1.1, .2), 699, -17, .3, .08)
put("mechanical click", smp(328768, 2.17, 2.27, 250, 8000), 714, -13, .35, .1)
put("stamp", thud(.34, 72), 757, -6, -.2, .12); put("success notification", chime(["C6", "E6", "G6", "C7"], .9, .06, .7), 759, -10, -.1, .32, at=.12)
put("card whoosh", whoosh(.5, 220, 2600, 1., .6), 806, -11, 0, .12); put("attention", chime(["E5", "E5"], .5, .16, .4), 806, -11, 0, .25, at=.005); put("attention low", thud(.3, 70), 806, -12)
put("ui element", blip(620, 860, .1), 813, -16, -.25, .12); put("ui element", blip(740, 1020, .1), 821, -16, .25, .12); put("button", smp(414763, .14, .20, 180, pitch=-2), 829, -11, 0, .12); put("button low", thud(.16, 105), 829, -14)
# ================================================================ S4  2027, +50 %
put("whip up", whoosh(.46, 320, 5600, 1., .5, .62, .22), 859, -9, 0, .12)
put("date hit", thud(.3, 80), 909, -10, 0, .12); put("date air", whoosh(.35, 260, 2400), 908, -17)
t_ = 917.
while t_ < 950: put("mechanical counter", smp(319996, .10, .135, 500, 9000, pitch=float(rng.uniform(-1, 1))), t_, -17, .1 * np.sin(t_), .04, at=.004); t_ += .9 + 2.4 * ((t_ - 916) / 36) ** 2
for f, k in ((932, 0), (937, 1), (943, 2), (951, 3)): put("counter lock", smp(328768, 2.17, 2.27, 200, 7000, pitch=-5 + k), f, -13 + k * 1.3, -.3 + .2 * k, .10); put("counter lock low", thud(.16, 100), f, -15 + k)
put("card in", whoosh(.5, 240, 3000, 1., .4), 1009, -12, -.1, .1); put("glass touch", smp(404477, .13, .40, 500), 1014, -20, 0, .25)
put("18", bubble(700, .13), 1049, -11, .1, .15); put("18 low", thud(.2, 95), 1049, -14)
put("tick", blip(980, 1420, .08), 1088, -15, -.1, .15); put("tick", blip(1100, 1580, .08), 1100, -15, .1, .15); typing(1120, 1130, 5, -20, 5)
put("card out", whoosh(.45, 300, 2200), 1160, -16, 0, .1); put("cinematic riser", rev_riser(1.25, 1.1), 1176.4, -7, 0, .04)
put("deep bass hit", impact(2.3, 41, 1.3, .35), 1178, -2.5, 0, .22, at=.003); put("big impact layer", smp(430977, 0, 2.3, 45, 3800, .5), 1178, -8, 0, .1, at=.02); put("gold shine", glass(1.3, 1500), 1181, -13, 0, .35, at=.06)
put("caption hit", thud(.22, 100), 1210, -12, 0, .1)
put("number animation", chime(["E6", "B6"], .5, .05, .4), 1229, -12, 0, .2, at=.05); put("child pop", bubble(520, .13), 1228, -11, 0, .14); put("child air", whoosh(.32, 500, 3200, 1.2, .15), 1227, -19, 0, .08)
# ================================================================ S5  services
put("whip", whoosh(.46, 360, 5800, 1., .5, .62, .22), 1280, -9, 0, .12)
for k, (f, fr) in enumerate(((1308, 440), (1318, 520), (1335, 600), (1357, 680), (1409, 780))):
    put("soft bubble pop", bubble(fr, .12), f, -8.5, -.4 + .2 * k, .16)
    if k % 2 == 0: put("ui element reveal", whoosh(.3, 500, 3600, 1.3, .15), f, -19, -.3 + .2 * k, .08)
    else: put("glass touch", smp(404477, .13, .36, 600, pitch=2 * k), f + 2, -19, -.3 + .2 * k, .25)
for k, f in enumerate((1377, 1380, 1383, 1386, 1442)): put("soft no", blip(420 - 18 * k, 270 - 10 * k, .11, .5), f, -15 if k < 4 else -12, -.3 + .2 * k, .10)
put("smooth whoosh", whoosh(.6, 200, 2200, .9, .4, .6, .35), 1428, -14, 0, .15); put("glass shine", glass(.8, 1900), 1432, -18, 0, .3, at=.05); put("tiles out", whoosh(.36, 400, 4200, 1.1, .3, .7, .2), 1458, -12, 0, .1)
# ================================================================ S6  route
put("map opens", draw(.5), 1470, -15, 0, .2); put("pin pop", bubble(500), 1472, -11, 0, .14); put("route drawing", draw(.85), 1556, -13, .1, .2)
put("gps pin drop", thud(.26, 88), 1556, -8, 0, .1); put("gps ping", chime(["G6"], .8, .05, .6), 1557, -11, 0, .35, at=.003)
put("smooth transition", whoosh(.42, 320, 3600, 1., .35, .6, .3), 1587, -12, .2, .1); put("exit one", impact(.7, 60, .7, .1), 1594, -9, .1, .08, at=.004); put("exit click", smp(414763, .14, .20, 200), 1594, -14)
put("smooth transition", whoosh(.42, 260, 3000, 1.1, .4, .6, .3), 1616, -13, -.2, .1); put("parus", bubble(560, .13), 1633, -11, .2, .15)
put("lift", draw(.62), 1672, -14, 0, .18); put("lift ding", smp(264152, .055, .9, 500, 9000, .3), 1674, -13, .1, .22, at=.01)
shutter(1698, -6); put("premium logo reveal", chime(["C5", "G5", "C6", "E6", "G6"], 1.4, .045, .8), 1704, -10, 0, .4, at=.12); put("logo low", impact(1.2, 48, .4, .2), 1703, -10, 0, .2, at=.004); put("glass shine", glass(1.0, 2300), 1722, -17, .2, .3, at=.12)
# ================================================================ S7  offer
put("transition", whoosh(.44, 300, 3800, 1., .4, .65, .25), 1766, -12, 0, .1); put("3d object whoosh", whoosh(.7, 180, 2800, .9, .9, .45, .5), 1772, -10, 0, .16); put("3d settle", thud(.2, 105), 1786, -14); put("slide", whoosh(.35, 380, 2600, 1.2, .2), 1791, -17, .2)
conf(1817, 0, -11); conf(1827, 1, -11); conf(1844, 2, -10)
put("reverse riser", rev_riser(.62, 1.1), 1862.6, -9, 0, .02)
put("premium impact", impact(2.0, 43, 1.2, .4), 1870, -3.5, 0, .22, at=.003); put("glass shine", glass(1.4, 1700), 1873, -10, 0, .38, at=.06); put("sparkle", sparkle(1.3), 1872, -15, 0, .35, at=0.)
put("chips", tick(2600), 1876, -17, -.3); put("chips", tick(2900), 1878, -17); put("chips", tick(3200), 1880, -17, .3); put("offer out", whoosh(.4, 320, 4200, 1., .4, .7, .2), 1909, -11, 0, .1)
# ================================================================ S8  bank card
put("card swipe", smp(262812, 1.40, 1.92, 250), 1920, -11, -.1, .08); put("card spin", whoosh(.75, 220, 3200, 1., .5, .5, .45), 1922, -13, 0, .14); put("card title", thud(.2, 98), 1935, -12, 0, .1)
put("glass reflection", glass(1.0, 2000), 1972, -16, .2, .3, at=.12); put("nfc touch", blip(1180, 1180, .11, .12), 1989, -11, .3, .14); put("nfc touch", blip(1570, 1570, .16, .12), 1993, -11, .3, .16); put("button", smp(414763, .14, .20, 180), 1992, -15)
put("glass reflection", glass(.9, 2450), 2033, -18, -.1, .3, at=.12)
# ================================================================ S9  documents and the notary
put("whip", whoosh(.44, 380, 5200, 1., .5, .62, .22), 2068, -9.5, 0, .12)
slide(2103, -9); put("licence air", whoosh(.4, 300, 3000), 2105, -15, 0, .1); flip(2128, -8, 1); put("passport thump", thud(.2, 92), 2136, -13)
put("paper fan", smp(382654, 15.2, 16.42, 240), 2162, -9, .2, .10, at=.62); put("ui tick", tick(2300), 2158, -18)
put("gather", whoosh(.45, 260, 2800, 1., .5, .7, .2), 2246, -12, 0, .1); slide(2252, -11)
put("stamp impact", impact(.9, 56, 1.1, .12), 2267, -4, .1, .10, at=.003); put("stamp wood", smp(54850, 1.495, 1.62, 90, 5200), 2267, -8, .1, .08, at=.004); put("stamp lift", smp(328768, 2.17, 2.27, 300, 6000), 2275, -17, .1)
conf(2270, 3, -13)
put("to the final card", whoosh(.8, 150, 4200, .9, 1., .84, .14), 2334, -9, 0, .18); put("cinematic resolve", impact(2.4, 44, .6, .4), 2335.5, -6, 0, .28, at=.004)
put("logo shimmer", chime(["C6", "E6", "G6", "C7", "E7"], 1.6, .06, .7), 2338, -14, 0, .4, at=.1); put("glass shine", glass(1.1, 2100), 2358, -18, 0, .3, at=.15)
for k, f in enumerate((2333, 2338)): put("row", tick(2300 + 300 * k), f, -20)
put("save button", bubble(640, .14), 2346, -11, 0, .16); put("save click", smp(242866, .125, .18, 250, 8000), 2347, -16)

wet = reverb(rv, make_ir(1.5, .012, 1.1, seed=11)); wet = filt(wet, "highpass", 180); x = out + wet * .9
x = filt(x, "highpass", 28); g = np.ones(N); g[S(80.0):S(80.7)] = np.linspace(1, 0, S(80.7) - S(80.0)); g[S(80.7):] = 0; x *= g[:, None]
sf.write("../work/sfx.wav", x.astype(np.float32), SR, subtype="FLOAT"); LOG.sort()
json.dump(LOG, open("../work/sfx_log.json", "w")); print(len(LOG), "effects,", len(set(n for _, n, _ in LOG)), "different; peak", round(20 * np.log10(np.abs(x).max()), 1))
