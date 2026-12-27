"""Interface sounds, wind, passing bullets and the doira + rubab style theme are synthesised here. Guns, steps, explosions and bodies are real recordings: make_real_audio.py"""
import numpy as np, os, wave, sys
from scipy import signal
SR = 44100; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'sfx'); os.makedirs(OUT, exist_ok=True); R = np.random.default_rng(3)
t_ = lambda d: np.arange(int(SR * d)) / SR
def nz(d): return R.standard_normal(int(SR * d))
def flt(x, lo=None, hi=None, o=2):
    if lo and hi: s = signal.butter(o, [lo, hi], 'band', fs=SR, output='sos')
    elif lo: s = signal.butter(o, lo, 'high', fs=SR, output='sos')
    else: s = signal.butter(o, hi, 'low', fs=SR, output='sos')
    return signal.sosfilt(s, x)
def env(d, a, k): t = t_(d); return np.minimum(1, t / max(a, 1e-5)) * np.exp(-t * k)
def mix(*l):
    n = max(int(o * SR) + len(x) for o, x, g in l); y = np.zeros(n)
    for o, x, g in l: i = int(o * SR); y[i:i + len(x)] += x * g
    return y
def rev(d, k, lo, hi, seed=1): r = np.random.default_rng(seed); x = r.standard_normal(int(SR * d)) * np.exp(-t_(d) * k); x[:int(.004 * SR)] = 0; x = flt(x, lo, hi); return x / np.sqrt((x ** 2).sum())
ROOM = rev(1.3, 5.2, 180, 5200); YARD = rev(.7, 10, 250, 6500, 2)
def wet(x, ir, g): w = signal.fftconvolve(x, ir); return mix((0, x, 1), (0, w, g))
REAL = ('shot_', 'step', 'land', 'jump', 'hit_', 'boom', 'bounce', 'pin', 'smoke', 'swing', 'stab', 'mag_', 'bolt', 'dry', 'draw', 'shell')
def save(name, x, peak=.92, fade=.02):
    if name.startswith(REAL): return
    n = int(fade * SR); x = x.copy(); x[-n:] *= np.linspace(1, 0, n); x = x / (np.abs(x).max() + 1e-9) * peak; w = wave.open(f'{OUT}/{name}.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()
def sat(x, g): return np.tanh(x * g) / np.tanh(g)
def shot(crack, body, sub, k_body, bright, tail, sup=False, d=.55):
    t = t_(d); c = flt(nz(d), 1800, 9500 if not sup else 5200) * env(d, .0003, 260) * crack; b = flt(nz(d), 220, bright) * env(d, .0008, k_body) * body; f = 150 * np.exp(-t * 26) + 46; s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(d, .001, 17) * sub; m = flt(nz(d), 900, 3200) * env(d, .0005, 70) * body * .5
    x = sat(c + b + s + m, 1.9 if not sup else 1.3); mech = mix((.028, flt(nz(.03), 2500, 7000) * env(.03, .0005, 190), .20), (.062, flt(nz(.03), 1800, 5200) * env(.03, .0005, 210), .15)); return wet(mix((0, x, 1), (0, mech, .55 if sup else .3)), ROOM, tail)
def click(f0, f1, d, k, g=1): return flt(nz(d), f0, f1) * env(d, .0004, k) * g
def tone(f, d, a=.004, k=6, h=(1,), det=0): t = t_(d); return sum(g * np.sin(2 * np.pi * f * (i + 1) * (1 + det * i) * t) for i, g in enumerate(h)) * env(d, a, k)
def pluck(f, d=1.4, br=.5, dec=.996, seed=0):
    """Karplus-Strong string (rubab / dutar)"""
    n = int(SR / f); r = np.random.default_rng(seed + int(f)); b = r.uniform(-1, 1, n); k = .5 + .5 * br; b = k * b + (1 - k) * np.roll(b, 1); N = int(SR * d); m = N // n + 2; rows = np.empty((m, n)); rows[0] = b
    for i in range(1, m): rows[i] = dec * .5 * (rows[i - 1] + np.roll(rows[i - 1], 1))
    return flt(rows.ravel()[:N], 90, 7000) * np.minimum(1, t_(d) / .001)
def doum(g=1): t = t_(.5); f = 62 + 70 * np.exp(-t * 38); return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) + flt(nz(.5), 200, 900) * np.exp(-t * 60) * .35) * g
def tak(g=1): return (flt(nz(.16), 1500, 6500) * env(.16, .0004, 48) + tone(410, .16, .0005, 40, (1, .5, .3)) * .8) * g
def jing(g=1): return sum(tone(f, .28, .001, 16) for f in (4210, 5230, 6120, 7350)) * .25 * g + flt(nz(.28), 5000, 11000) * env(.28, .001, 26) * .35 * g
def hump(d, p=2): return np.sin(np.pi * t_(d) / d) ** p
def guns():
    save('shot_barq', shot(.75, .95, .85, 34, 2600, .16, True)); save('shot_mor', shot(.55, .85, .55, 46, 2300, .12, True, .42)); save('shot_sher', shot(1.2, 1.35, 1.25, 23, 3600, .34)); save('shot_tufon', shot(1.0, 1.7, 1.7, 14, 2700, .46, d=.8)); save('shot_uqob', shot(1.7, 1.5, 1.6, 12, 4200, .70, d=.9)); save('shot_palang', shot(1.0, .95, .75, 42, 3400, .22, d=.4))
    save('shot_far', flt(shot(.5, 1.2, 1.2, 18, 1500, .8), None, 1700))
    save('swing', flt(nz(.26), 500, 2600) * hump(.26, 3)); save('stab', mix((0, flt(nz(.12), 200, 1200) * env(.12, .001, 34), 1), (.01, tone(95, .15, .001, 24), .9)))
    save('mag_out', mix((0, click(1200, 4200, .05, 95), .8), (.04, flt(nz(.16), 700, 2600) * hump(.16), .28), (.0, tone(620, .05, .0005, 80, (1, .6, .4)), .25)))
    save('mag_in', mix((0, flt(nz(.09), 700, 2400) * env(.09, .02, 30), .35), (.085, click(700, 3600, .07, 75), 1.1), (.088, tone(280, .08, .0005, 50, (1, .7, .4)), .6)))
    save('bolt', mix((0, click(1500, 6000, .05, 85), .8), (.03, flt(nz(.08), 1200, 4200) * env(.08, .01, 26), .3), (.105, click(1100, 5200, .07, 70), 1.1), (.107, tone(420, .07, .0005, 60, (1, .6, .5)), .45)))
    save('dry', click(1800, 6000, .05, 120)); save('draw', mix((0, flt(nz(.16), 600, 3000) * hump(.16), .5), (.12, click(1300, 4800, .05, 90), .6))); save('shell', mix((0, tone(3900, .09, .0004, 55, (1, .6)), 1), (.10, tone(4300, .07, .0004, 70, (1, .5)), .5), (.17, tone(4700, .05, .0004, 90), .25)), .5)
def world():
    for i in range(4): f = 1 + .12 * i; save(f'step{i}', wet(mix((0, flt(nz(.09), 90 * f, 620) * env(.09, .002, 55), 1.0), (.012, flt(nz(.10), 1400, 5200) * env(.10, .004, 52), .28 + .05 * i), (.055, flt(nz(.07), 260, 1500) * env(.07, .003, 70), .35)), YARD, .10), .8)
    save('land', mix((0, tone(70, .2, .001, 18), 1), (0, flt(nz(.16), 120, 900) * env(.16, .001, 30), .9))); save('jump', flt(nz(.16), 300, 1800) * hump(.16), .6)
    for i in range(3): save(f'hit_wall{i}', wet(mix((0, flt(nz(.12), 500 + 200 * i, 5200) * env(.12, .0004, 60), 1), (.004, flt(nz(.25), 1500, 7000) * env(.25, .004, 22), .30), (0, tone(190 + 40 * i, .06, .0004, 60), .5)), YARD, .12), .85)
    save('hit_body', mix((0, flt(nz(.10), 160, 1300) * env(.10, .0008, 46), 1), (0, tone(120, .10, .0008, 34), .7))); save('whiz', flt(nz(.22), 1400, 4200) * hump(.22, 4) * (1 + .5 * np.sin(2 * np.pi * 42 * t_(.22))))
    t = t_(2.2); b = sat(flt(nz(2.2), None, 900) * np.exp(-t * 3.6) * 2.2 + np.sin(2 * np.pi * np.cumsum(28 + 90 * np.exp(-t * 9)) / SR) * np.exp(-t * 3.2) * 1.5 + flt(nz(2.2), 700, 5200) * np.exp(-t * 11) * 1.1, 1.7); save('boom', wet(b, ROOM, .5), .97)
    save('smoke', flt(nz(1.8), 1600, 7800) * np.minimum(1, t_(1.8) / .06) * np.exp(-t_(1.8) * 1.7), .5); save('bounce', mix((0, tone(1500, .08, .0004, 60, (1, .6, .5), .013), 1), (0, click(800, 4200, .05, 90), .6)), .6); save('pin', mix((0, tone(3300, .06, .0004, 70, (1, .5)), .8), (.05, click(2200, 7000, .05, 90), .8)), .55)
    save('beep', tone(1890, .11, .002, 9, (1, .25, .12)), .7); save('key', mix((0, tone(1240, .07, .001, 26, (1, .3)), 1), (0, click(1500, 5000, .02, 200), .4)), .6); save('defuse', mix(*[(i * .09, tone(880 * 1.2 ** i, .16, .002, 14, (1, .3)), 1) for i in range(4)]), .7); save('heal', mix((0, flt(nz(.4), 2200, 7000) * np.exp(-t_(.4) * 9), .5), (.12, tone(520, .5, .02, 6, (1, .4)), .6), (.22, tone(780, .5, .02, 6, (1, .3)), .6)), .6)
    n = 9; w = flt(nz(n), 90, 520) * .7 + flt(nz(n), 500, 1600) * .12; w *= .6 + .4 * np.sin(2 * np.pi * t_(n) / n * 2) * np.sin(2 * np.pi * t_(n) / n * 3 + 1); k = SR; w[:k] = w[:k] * np.linspace(0, 1, k) ** .5 + w[-k:] * np.linspace(1, 0, k) ** .5; save('wind', w[:-k], .5, .0005)
def ui():
    save('hit', mix((0, tone(2350, .05, .0004, 75, (1, .4)), 1), (0, click(3000, 9000, .02, 220), .4)), .55); save('head', mix((0, tone(2900, .16, .0004, 26, (1, .5, .25), .004), 1), (.004, tone(4350, .12, .0004, 34), .5), (0, click(3000, 9000, .02, 200), .5)), .7)
    save('kill', mix((0, doum(.9), 1), (.0, tone(1180, .2, .001, 20, (1, .5)), .5), (.07, tone(1770, .3, .001, 14, (1, .4)), .55)), .8); save('tap', mix((0, tone(980, .05, .0008, 60, (1, .3)), 1), (0, click(1800, 6000, .02, 220), .35)), .5); save('open', mix((0, tone(660, .1, .002, 26, (1, .3)), 1), (.05, tone(990, .14, .002, 20, (1, .3)), .9)), .5)
    save('deny', mix((0, tone(240, .12, .002, 18, (1, .6, .4)), 1), (.10, tone(190, .16, .002, 16, (1, .6, .4)), 1)), .55); save('buy', mix(*[(i * .055, tone(f, .3, .001, 11, (1, .35, .15)), 1) for i, f in enumerate((784, 988, 1175, 1568))]), .65); save('coin', mix((0, tone(1975, .1, .001, 26, (1, .4)), 1), (.06, tone(2637, .3, .001, 11, (1, .4)), 1)), .5); save('tick', click(1500, 5200, .03, 150), .4)
    sc = {'win': [(0, 220), (.16, 277), (.32, 330), (.48, 440), (.62, 554), (.76, 659)], 'lose': [(0, 330), (.22, 311), (.44, 262), (.66, 220)], 'start': [(0, 220), (.13, 220), (.26, 330)]}
    for k, l in sc.items(): save(k, wet(mix(*([(o, pluck(f, 1.6, .75, .9975, 5), .9) for o, f in l] + [(o, pluck(f * 2, 1.2, .7, .996, 9), .35) for o, f in l] + [(o, doum(), .9) for o, _ in l[::2]] + [(o, tak(), .5) for o, _ in l[1::2]])), ROOM, .30), .85, .2)
def music():
    bpm = 104; q = 60 / bpm; bars = 16; L = bars * 4 * q; N = int(L * SR); y = np.zeros(N + SR * 4)
    def a(o, x, g): i = int(o * SR); y[i:i + len(x)] += x * g
    A = 110.0; sc = [0, 1, 4, 5, 7, 8, 11, 12, 13, 16, 17, 19, 20]; f = lambda d, oc=1: A * 2 ** (sc[d] / 12) * 2 ** oc
    mel = [[(0, 4), (.75, 5), (1, 4), (1.5, 3), (2, 2), (3, 1), (3.5, 2)], [(0, 0), (1, 2), (1.5, 3), (2, 4), (3, 3), (3.5, 2)], [(0, 5), (.75, 6), (1, 7), (2, 6), (2.5, 5), (3, 4), (3.5, 5)], [(0, 4), (1, 3), (1.5, 2), (2, 1), (2.5, 0), (3, 0)]]; pc = {}
    P = lambda fr, d, b, dc: pc.setdefault((round(fr, 1), d), pluck(fr, d, b, dc, 2))
    for b in range(bars):
        o = b * 4 * q; root = [0, 0, 3, 1][(b // 2) % 4]; bf = A / 2 * 2 ** (sc[root] / 12)
        for k in (0, 1.5, 2, 3.5): t = t_(.42); bs = sat(np.sin(2 * np.pi * bf * t) + .4 * signal.sawtooth(2 * np.pi * bf * t), 1.4) * np.exp(-t * 5); a(o + k * q, flt(bs, None, 420), .52)
        for k in (0, 1.75, 2.5): a(o + k * q, doum(), .62 if b >= 2 else .4)
        for k in (.75, 1, 2, 3, 3.5): a(o + k * q, tak(), .20 if b >= 2 else .10)
        if b >= 4:
            for k in np.arange(0, 4, .5): a(o + k * q, jing(), .10 if k % 1 else .15)
            for k in (0, 2): t = t_(.35); a(o + k * q, np.sin(2 * np.pi * np.cumsum(44 + 110 * np.exp(-t * 34)) / SR) * np.exp(-t * 9), .85)
        for k in np.arange(0, 4, .5): a(o + k * q, P(f(root + [0, 2, 4, 2][int(k * 2) % 4], 0), .7, .55, .994), .16)
        for k, d in mel[b % 4]: fr = f(d, 1 if b % 8 < 4 else 2); a(o + k * q, P(fr, 1.3, .8, .9965), .34); a(o + (k + .02) * q, P(fr * 1.003, 1.3, .7, .9965), .14)
        pf = [A * 2 ** (sc[root + d] / 12) * 2 for d in (0, 2, 4)]; t = t_(4 * q + .6); pd = sum(signal.sawtooth(2 * np.pi * x * (1 + e) * t) for x in pf for e in (-.003, .003)); a(o, flt(pd, 200, 1100) * np.minimum(1, t / .5) * np.minimum(1, (t[-1] - t) / .6), .018)
    y[:len(y) - N] += y[N:]; y = y[:N]; w = signal.fftconvolve(np.concatenate([y, y]), ROOM)[N:2 * N]; y = sat((y + .16 * w) / np.abs(y).max() * 1.5, 1.2); save('music', y, .85, .0002)
if __name__ == '__main__':
    guns(); world(); ui(); music()
    for n, k in (('music', 4), ('wind', 2)): os.system(f'ffmpeg -v error -y -i {OUT}/{n}.wav -c:a libvorbis -q:a {k} {OUT}/{n}.ogg'); os.remove(f'{OUT}/{n}.wav')
    print(len(os.listdir(OUT)), 'sounds', round(sum(os.path.getsize(f'{OUT}/{f}') for f in os.listdir(OUT)) / 1e6, 2), 'MB')
