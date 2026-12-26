# Small synth/DSP toolbox shared by the music and the sound design
import numpy as np, subprocess, os, tempfile
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
import numba as nb

SR = 48000
rng = np.random.default_rng(7)


def S(sec): return int(round(sec * SR))
def tax(d): return np.arange(S(d)) / SR
def db(x): return 10 ** (x / 20)


def filt(x, kind, f, order=2, zero=False):
    s = butter(order, np.clip(np.array(f, float), 10, SR / 2 - 200) / (SR / 2), kind, output="sos")
    return (sosfiltfilt if zero else sosfilt)(s, x, axis=0)


def env(d, a=.002, r=None, curve=5.0):
    """fast attack, exponential decay over d seconds"""
    t = tax(d); e = np.exp(-curve * t / d)
    n = max(S(a), 1); e[:n] *= np.linspace(0, 1, n)
    k = min(S(.004), len(e)); e[-k:] *= np.linspace(1, 0, k)
    return e


def adsr(d, a, dec, s, r):
    n = S(d + r); e = np.zeros(n); na, nd, nr = S(a), S(dec), S(r)
    e[:na] = np.linspace(0, 1, na, endpoint=False) ** .7
    e1 = min(na + nd, S(d)); e[na:e1] = np.linspace(1, s, max(nd, 1))[: e1 - na]
    e[e1:S(d)] = s
    lv = e[S(d) - 1] if S(d) > 0 else 1
    e[S(d):] = lv * (np.linspace(1, 0, n - S(d)) ** 2)
    return e


@nb.njit(cache=True)
def svf(x, fc, q, sr):
    """time-varying state variable low-pass (TPT)"""
    ic1 = 0.0; ic2 = 0.0; o = np.empty_like(x); k = 1.0 / q
    for i in range(len(x)):
        g = np.tan(np.pi * min(fc[i], sr * .45) / sr)
        a1 = 1.0 / (1.0 + g * (g + k)); a2 = g * a1; a3 = g * a2
        v3 = x[i] - ic2
        v1 = a1 * ic1 + a2 * v3; v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2 * v1 - ic1; ic2 = 2 * v2 - ic2
        o[i] = v2
    return o


@nb.njit(cache=True)
def svf_bp(x, fc, q, sr):
    ic1 = 0.0; ic2 = 0.0; o = np.empty_like(x); k = 1.0 / q
    for i in range(len(x)):
        g = np.tan(np.pi * min(fc[i], sr * .45) / sr)
        a1 = 1.0 / (1.0 + g * (g + k)); a2 = g * a1; a3 = g * a2
        v3 = x[i] - ic2
        v1 = a1 * ic1 + a2 * v3; v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2 * v1 - ic1; ic2 = 2 * v2 - ic2
        o[i] = v1 * k
    return o


@nb.njit(cache=True)
def saw(freq, sr, ph=0.0):
    """polyBLEP saw with per-sample frequency"""
    o = np.empty_like(freq); p = ph
    for i in range(len(freq)):
        dt = freq[i] / sr; p += dt
        if p >= 1.0: p -= 1.0
        v = 2 * p - 1
        if p < dt: t = p / dt; v -= t + t - t * t - 1
        elif p > 1 - dt: t = (p - 1) / dt; v -= t * t + t + t + 1
        o[i] = v
    return o


@nb.njit(cache=True)
def follow(d, atk, rel):
    o = np.empty_like(d); e = 0.0
    for i in range(len(d)):
        c = atk if d[i] > e else rel
        e = c * e + (1 - c) * d[i]; o[i] = e
    return o


def tc(ms): return np.exp(-1 / (SR * ms / 1000))


def comp(x, thr, ratio, atk=10, rel=120, makeup=0., side=None, knee=6.):
    s = side if side is not None else (np.abs(x).max(1) if x.ndim > 1 else np.abs(x))
    e = 20 * np.log10(follow(np.asarray(s, float).copy(), tc(atk), tc(rel)) + 1e-9); o = e - thr
    gr = np.where(o <= -knee / 2, 0, np.where(o >= knee / 2, o * (1 - 1 / ratio), (1 - 1 / ratio) * (o + knee / 2) ** 2 / (2 * knee)))
    g = db(makeup - gr)
    return x * (g[:, None] if x.ndim > 1 else g)


def midi(n):
    names = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    if isinstance(n, (int, float)): return n
    p = names[n[0]]; i = 1
    while n[i] in "#b": p += 1 if n[i] == "#" else -1; i += 1
    return p + 12 * (int(n[i:]) + 1)


def hz(n): return 440 * 2 ** ((midi(n) - 69) / 12)


def st(x, pan=0.):
    a = (pan + 1) * np.pi / 4
    return np.stack([x * np.cos(a) * 1.4142, x * np.sin(a) * 1.4142], 1)


def add(buf, x, t, g=1.0):
    i = S(t); j = 0
    if i < 0: j = -i; i = 0
    n = min(len(x) - j, len(buf) - i)
    if n > 0: buf[i:i + n] += x[j:j + n] * g


def make_ir(t60=2.0, pre=.018, bright=1.0, dur=None, seed=3):
    r = np.random.default_rng(seed); d = dur or t60 * 1.15; n = S(d); t = np.arange(n) / SR
    out = np.zeros((n, 2))
    bands = [(90, 250, 1.10), (250, 700, 1.0), (700, 2000, .92), (2000, 5000, .70 * bright), (5000, 11000, .42 * bright)]
    for lo, hi, k in bands:
        w = r.standard_normal((n, 2)); w = filt(w, "bandpass", [lo, hi], 2)
        out += w * np.exp(-6.91 * t / (t60 * k))[:, None] * (1 if lo < 2000 else .8)
    for _ in range(14):                                   # early reflections
        k = S(r.uniform(.006, .055)); c = r.integers(0, 2); out[k, c] += r.uniform(.6, 1.6) * r.choice([-1, 1]) * np.exp(-k / S(.05)) * 3
    fade = S(.004); out[:fade] *= np.linspace(0, 1, fade)[:, None]
    out = np.concatenate([np.zeros((S(pre), 2)), out]); return out / np.sqrt((out ** 2).sum(0)).mean()


def reverb(x, ir):
    return np.stack([fftconvolve(x[:, 0], ir[:, 0]), fftconvolve(x[:, 1], ir[:, 1])], 1)[: len(x)]


def true_peak(x):
    m = 0.
    for i in range(0, len(x), SR * 10):
        seg = x[max(i - 64, 0): i + SR * 10 + 64]; m = max(m, np.abs(resample_poly(seg, 4, 1, axis=0)).max())
    return 20 * np.log10(m + 1e-12)


def limiter(x, ceil_db=-1.2, look=4.0, rel=80):
    """look-ahead limiter working on the 4x oversampled peak envelope"""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    up = np.abs(resample_poly(x, 4, 1, axis=0)).max(1) if x.ndim > 1 else np.abs(resample_poly(x, 4, 1))
    pk = up[: len(up) // 4 * 4].reshape(-1, 4).max(1); pk = np.pad(pk, (0, len(x) - len(pk)))
    c = db(ceil_db); g = np.minimum(1, c / np.maximum(pk, 1e-9)); L = S(look / 1000)
    g = minimum_filter1d(g, 2 * L + 1)
    inv = 1 - g; inv = follow(inv.copy(), 0.0, tc(rel)); g = 1 - inv
    g = uniform_filter1d(g, L)
    return x * (g[:, None] if x.ndim > 1 else g), g


# ------------------------------------------------ drums
def kick(punch=1.0, f0=47, d=.42, click=.35):
    t = tax(d); f = f0 + 118 * np.exp(-t / .021) + 26 * np.exp(-t / .085)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (d * .34))
    c = filt(rng.standard_normal(S(.012)), "bandpass", [1800, 6500]) * np.linspace(1, 0, S(.012)) ** 2
    x[: len(c)] += c * click * 1.6
    x = np.tanh(x * 2.1 * punch) * .82; x[-S(.01):] *= np.linspace(1, 0, S(.01)); return x


def snare(d=.24, tone=.55, bright=1.0):
    t = tax(d)
    b = np.sin(2 * np.pi * np.cumsum(182 + 70 * np.exp(-t / .012)) / SR) * np.exp(-t / .055) + .55 * np.sin(2 * np.pi * 331 * t) * np.exp(-t / .038)
    n = filt(rng.standard_normal(len(t)), "highpass", 1400) * np.exp(-t / (.062 * bright))
    n = filt(n, "lowpass", 11000); x = tone * b + .62 * n
    return np.tanh(x * 1.7) * .7


def clap(d=.26):
    t = tax(d); n = filt(rng.standard_normal((len(t), 2)), "bandpass", [950, 5200]); e = np.zeros(len(t))
    for k, a in ((0, .7), (.0105, .8), (.021, .75), (.0315, 1.)):
        i = S(k); e[i:] = np.maximum(e[i:], a * np.exp(-(t[: len(t) - i]) / (.0065 if k < .03 else .062)))
    return n * e[:, None] * .85


def hat(d=.05, bright=1.0, open_=False):
    d = .28 if open_ else d; t = tax(max(d, .03) * 1.6); x = np.zeros(len(t))
    for f in (205.3, 304.4, 369.6, 522.7, 800, 540): x += np.sign(np.sin(2 * np.pi * f * 1.9 * t + rng.uniform(0, 6)))
    x = filt(x / 6, "highpass", 7600, 4) * .9 + filt(rng.standard_normal(len(t)), "highpass", 8200, 2) * .5
    return filt(x, "lowpass", 14500) * np.exp(-t / (d * .42)) * .5 * bright


def shaker(d=.075):
    t = tax(d); e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.6
    return filt(rng.standard_normal(len(t)), "bandpass", [5200, 11500]) * e * .5


def crash(d=2.6):
    t = tax(d); x = rng.standard_normal((len(t), 2)); x = filt(x, "highpass", 3200); m = np.zeros(len(t))
    for f in rng.uniform(2400, 9800, 28): m += np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / rng.uniform(.25, 1.1))
    x = x * np.exp(-t / (d * .22))[:, None] * .5 + (m / 14 * .5)[:, None]
    x[: S(.002)] *= np.linspace(0, 1, S(.002))[:, None]; return x * .5


def bass808(note, d, vel=1., glide=None, drive=2.2, decay=1.0):
    n = S(d + .06); t = np.arange(n) / SR; f = np.full(n, hz(note)); f = f * (1 + 1.1 * np.exp(-t / .016))
    if glide: k = S(max(d - .16, .05)); g = np.clip((np.arange(n) - k) / S(.12), 0, 1); f = f * 2 ** ((midi(glide) - midi(note)) / 12 * (g * g * (3 - 2 * g)))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR); e = np.exp(-t / (decay * max(d, .25) * 1.1)); r = S(.055); e[-r:] *= np.linspace(1, 0, r); e[:S(.003)] *= np.linspace(0, 1, S(.003))
    x = x * e; dr = np.tanh(x * drive + .18) - np.tanh(.18)
    up = filt(np.tanh(x * 5) * e, "bandpass", [140, 900]) * .30        # harmonics that a phone speaker can play
    return (dr * .62 + up) * vel


def pad(notes, d, fc=900, a=.25, r=.6, det=.0045, vel=1., mod=.25, width=1.):
    n = S(d + r); t = np.arange(n) / SR; out = np.zeros((n, 2)); e = adsr(d, a, .3, .85, r)
    for nt in notes:
        f0 = hz(nt)
        for k in range(5):
            dt = 1 + det * (k - 2) * .5 + rng.uniform(-.0006, .0006); lf = 1 + .0012 * np.sin(2 * np.pi * rng.uniform(.1, .4) * t + rng.uniform(0, 6))
            p = width * (k - 2) / 2; s = saw(f0 * dt * lf, SR, rng.uniform()); a_ = (p + 1) * np.pi / 4
            out[:, 0] += s * np.cos(a_); out[:, 1] += s * np.sin(a_)
    c = fc * (1 + mod * np.sin(2 * np.pi * .13 * t + 1)) * (.55 + .45 * np.clip(t / max(a * 3, .01), 0, 1))
    out = np.stack([svf(out[:, 0].copy(), c, .75, SR), svf(out[:, 1].copy(), c, .75, SR)], 1)
    return out * e[:, None] / (5 * np.sqrt(len(notes))) * vel


def noise_sweep(d, f0, f1, q=1.4, shape=2.2, peak=.86, tail=.14, curve=1.0):
    """whoosh: band-passed stereo noise with a moving centre and an asymmetric bell"""
    n = S(d); t = np.arange(n) / n; k = np.clip(t / peak, 0, 1) ** curve; fc = f0 * (f1 / f0) ** k
    fc = np.where(t > peak, f1 * (1 - .55 * (t - peak) / (1 - peak + 1e-9)), fc)
    e = np.where(t < peak, (t / peak) ** shape, np.exp(-(t - peak) / tail * 3.2)); e[-S(.008):] *= np.linspace(1, 0, S(.008))
    x = rng.standard_normal((n, 2)); return np.stack([svf_bp(x[:, 0].copy(), fc, q, SR), svf_bp(x[:, 1].copy(), fc * 1.05, q, SR)], 1) * e[:, None]


def fluid(notes, prog, sf, gain=.7, dur=None, sustain=None):
    """notes: (t, note, dur, vel) in seconds -> stereo float via fluidsynth"""
    import mido
    mid = mido.MidiFile(ticks_per_beat=960); tr = mido.MidiTrack(); mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000)); tr.append(mido.Message("program_change", program=prog, time=0))
    ev = []
    for t, n, d, v in notes:
        ev.append((t, 1, "note_on", int(midi(n)), int(np.clip(v, 1, 127)))); ev.append((t + d, 0, "note_off", int(midi(n)), 0))
    for a, b in (sustain or []): ev.append((a, 2, "ped", 127, 0)); ev.append((b, 0, "ped", 0, 0))
    ev.sort(key=lambda z: (z[0], z[1])); last = 0
    for t, _, k, a, b in ev:
        tick = int(round(t * 1920)); dt = max(tick - last, 0); last = max(tick, last)
        if k == "ped": tr.append(mido.Message("control_change", control=64, value=a, time=dt))
        else: tr.append(mido.Message(k, note=a, velocity=b, time=dt))
    tr.append(mido.MetaMessage("end_of_track", time=1920 * 3))
    with tempfile.TemporaryDirectory() as td:
        mid.save(td + "/a.mid")
        subprocess.run(["fluidsynth", "-ni", "-q", "-R", "0", "-C", "0", "-g", str(gain), "-r", str(SR), "-O", "float", "-F", td + "/a.wav", sf, td + "/a.mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        import soundfile as sfm
        x, _ = sfm.read(td + "/a.wav")
    if dur:
        n = S(dur); x = x[:n] if len(x) >= n else np.pad(x, ((0, n - len(x)), (0, 0)))
    return x
