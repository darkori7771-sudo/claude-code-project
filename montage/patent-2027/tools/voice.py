# Voice chain: high-pass, log-MMSE denoise + late-reverb suppression, match EQ, exciter,
# de-esser, two-stage compression, phrase leveling. Output: 48 kHz mono float WAV.
import numpy as np, soundfile as sf, json, sys
from scipy.signal import butter, sosfilt, sosfiltfilt, resample_poly, stft, istft, fftconvolve
from scipy.special import exp1
from scipy.ndimage import maximum_filter1d, gaussian_filter1d, uniform_filter1d
import numba as nb, pyloudnorm as pyln

SR = 48000
x, sr = sf.read("../work/audio_full.wav")
x = x.mean(1)
x = resample_poly(x, 160, 147)
SCENES = [(0, 7.03), (7.03, 13.73), (13.73, 28.63), (28.63, 42.67), (42.67, 68.93), (68.93, len(x) / SR)]


def sos(kind, f, order=2):
    return butter(order, np.array(f) / (SR / 2), kind, output="sos")


x = sosfiltfilt(sos("highpass", 68, 2), x)

# ---------- denoise (decision-directed log-MMSE, noise per scene) + late reverb ----------
N, H = 2048, 512
f, t, Z = stft(x, SR, nperseg=N, noverlap=N - H, window="hann")
P = np.abs(Z) ** 2
fr = SR / H
G = np.ones_like(P)
eps = 1e-12
for a, b in SCENES:
    i0, i1 = int(a * fr), min(int(b * fr) + 1, P.shape[1])
    p = P[:, i0:i1]
    e = 10 * np.log10(p[4:200].sum(0) + eps)
    q = p[:, e <= np.percentile(e, 7)]
    noise = q.mean(1, keepdims=True) * 1.25
    noise = gaussian_filter1d(noise[:, 0], 1.5)[:, None]
    # late reverberation PSD: delayed, decayed copy of the smoothed spectrum (T60 ~ 0.45 s at the lavalier)
    T60 = 0.45
    delay = int(0.055 * fr)
    dec = np.exp(-2 * 3 * np.log(10) / T60 * (delay / fr))
    sm = np.zeros_like(p)
    sm[:, 0] = p[:, 0]
    al = np.exp(-1 / (0.02 * fr))
    for k in range(1, p.shape[1]):
        sm[:, k] = al * sm[:, k - 1] + (1 - al) * p[:, k]
    rev = np.zeros_like(p)
    rev[:, delay:] = 0.38 * dec * sm[:, :-delay]
    tot = noise + rev
    gam = np.minimum(p / tot, 1e3)
    xi = np.ones(p.shape[0])
    g = np.zeros_like(p)
    prev = np.ones(p.shape[0])
    for k in range(p.shape[1]):
        xi = 0.96 * prev + 0.04 * np.maximum(gam[:, k] - 1, 0)
        xi = np.maximum(xi, 10 ** (-20 / 10))
        v = xi * gam[:, k] / (1 + xi)
        gk = xi / (1 + xi) * np.exp(0.5 * exp1(np.maximum(v, 1e-8)))
        gk = np.clip(gk, 0, 1)
        g[:, k] = gk
        prev = gk ** 2 * gam[:, k]
    g = np.maximum(g, 10 ** (-15 / 20))
    g = gaussian_filter1d(g, 0.8, axis=0)
    G[:, i0:i1] = g
_, y = istft(Z * G, SR, nperseg=N, noverlap=N - H, window="hann")
y = y[: len(x)]

# ---------- match EQ towards a broadcast male voice ----------
f, t, Z = stft(y, SR, nperseg=4096, noverlap=3072)
P = np.abs(Z) ** 2
e = 10 * np.log10(P.sum(0) + eps)
sp = e > e.max() - 26
LT = 10 * np.log10(P[:, sp].mean(1) + eps)
ref_f = np.array([63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000])
ref = np.array([38.6, 43.5, 54.4, 57.7, 56.8, 60.2, 60.3, 59.0, 62.1, 62.1, 60.5, 56.8, 53.7, 53.0, 52.0, 48.7, 48.1, 46.8, 45.6, 44.5, 44.3, 43.7, 43.4, 41.3, 40.7])
bright = np.interp(np.log2(ref_f), np.log2([63, 1500, 3000, 6000, 10000, 16000]), [0, 0, 2.2, 2.0, 1.0, 0])
ref = ref + bright
band = []
for fc in ref_f:
    m = (f >= fc * 2 ** (-1 / 6)) & (f < fc * 2 ** (1 / 6))
    band.append(10 * np.log10(np.sum(10 ** (LT[m] / 10)) + eps))
band = np.array(band)
mid = (ref_f >= 250) & (ref_f <= 2000)
d = (ref - ref[mid].mean()) - (band - band[mid].mean())
g = np.clip(0.80 * d, -5.0, 12.5)
g[ref_f > 9000] = np.minimum(g[ref_f > 9000], 3.0)      # nothing useful was recorded up there
g[ref_f < 90] = np.minimum(g[ref_f < 90], 0.0)
g = gaussian_filter1d(g, 0.7)
print("match EQ, dB:", {int(a): round(float(b), 1) for a, b in zip(ref_f, g)})
fq = np.fft.rfftfreq(8192, 1 / SR)
gi = np.interp(np.log2(np.maximum(fq, 20)), np.log2(ref_f), g)
Hq = 10 ** (gi / 20)
# minimum-phase FIR from the magnitude curve
lg = np.log(np.concatenate([Hq, Hq[-2:0:-1]]))
c = np.fft.ifft(lg).real
w = np.zeros_like(c); w[0] = 1; w[1:len(c) // 2] = 2; w[len(c) // 2] = 1
h = np.fft.ifft(np.exp(np.fft.fft(c * w))).real[:2048] * np.hanning(4096)[2048:]
y = fftconvolve(y, h)[: len(y)]

# ---------- harmonic exciter: rebuild the missing air from the presence band ----------
b1 = sosfiltfilt(sos("bandpass", [2600, 6500], 2), y)
up = resample_poly(b1, 4, 1)
k = np.sqrt(np.mean(up ** 2)) * 5
hx = np.tanh(up / k * 2.0) - 0.35 * (np.tanh(up / k * 2.0) ** 2)
hx = resample_poly(hx, 1, 4)[: len(y)] * k / 2
hx = sosfiltfilt(sos("highpass", 7000, 4), hx)
hx = sosfiltfilt(sos("lowpass", 15000, 2), hx)
y = y + 0.9 * hx


@nb.njit(cache=True)
def env_follow(d, atk, rel):
    o = np.empty_like(d); e = 0.0
    for i in range(len(d)):
        v = d[i]
        c = atk if v > e else rel
        e = c * e + (1 - c) * v
        o[i] = e
    return o


def tc(ms): return np.exp(-1 / (SR * ms / 1000))


def compress(s, side, thr, ratio, atk, rel, knee=6.0, maxgr=20):
    e = 20 * np.log10(env_follow(np.abs(side), tc(atk), tc(rel)) + 1e-9)
    o = e - thr
    gr = np.where(o <= -knee / 2, 0, np.where(o >= knee / 2, o * (1 - 1 / ratio), (1 - 1 / ratio) * (o + knee / 2) ** 2 / (2 * knee)))
    gr = np.minimum(gr, maxgr)
    return s * 10 ** (-gr / 20), gr


# ---------- phrase leveling: every phrase to the same loudness ----------
rms = np.sqrt(uniform_filter1d(y ** 2, int(.4 * SR)) + 1e-12)
act = 20 * np.log10(rms) > 20 * np.log10(rms.max()) - 22
tgt = np.median(20 * np.log10(rms[act]))
lv = np.where(act, tgt - 20 * np.log10(rms), np.nan)
idx = np.arange(len(lv)); ok = ~np.isnan(lv)
lv = np.interp(idx[::480], idx[ok][::50], lv[ok][::50])
lv = np.clip(gaussian_filter1d(lv, 60), -4, 4)
y = y * 10 ** (np.interp(idx, idx[::480], lv) / 20)

# ---------- compression ----------
y /= np.sqrt(np.mean(y[act] ** 2)) * 10 ** (20 / 20)     # speech RMS at -20 dBFS
y, g1 = compress(y, y, -21, 2.6, 12, 140)
y, g2 = compress(y, y, -12, 5.0, 1.5, 60, knee=4)
# de-esser: split band 5-10 kHz
hi = sosfilt(sos("highpass", 5200, 2), y); lo = y - hi
hi2, g3 = compress(hi, hi, -31, 4.0, 0.8, 45, knee=4, maxgr=9)
y = lo + hi2
# downward expander: breaths and room between phrases
e = 20 * np.log10(np.sqrt(np.maximum(uniform_filter1d(y ** 2, 960), 0)) + 1e-9)
ge = np.clip((e + 40) * 0.8, -12, 0)
ge = -env_follow(np.maximum(-ge, 0)[::-1].copy(), tc(60), tc(25))[::-1]
y = y * 10 ** (ge / 20)
y = np.nan_to_num(y)
meter = pyln.Meter(SR)
L = meter.integrated_loudness(y); y *= 10 ** ((-16.5 - L) / 20)
print("GR mean/max: slow %.1f/%.1f fast %.1f/%.1f deess %.1f/%.1f" % (g1[act].mean(), g1.max(), g2[act].mean(), g2.max(), g3[act].mean(), g3.max()))
print("loudness before", round(L, 1), "-> -16.5 LUFS; peak", round(20 * np.log10(np.abs(y).max()), 1))
for a, b in SCENES:
    s = y[int(a * SR):int(b * SR)]
    e = 20 * np.log10(np.sqrt(np.mean(s[: len(s) // 480 * 480].reshape(-1, 480) ** 2, 1)) + 1e-9)
    print(f"{a:6.2f}-{b:6.2f}  LUFS {meter.integrated_loudness(s):6.1f}  floor p5 {np.percentile(e,5):6.1f}")
sf.write("../work/voice_clean.wav", y.astype(np.float32), SR, subtype="FLOAT")
f, p = f, None
f, t, Z = stft(y, SR, nperseg=4096); P = np.abs(Z) ** 2; e = 10 * np.log10(P.sum(0) + eps); LT = 10 * np.log10(P[:, e > e.max() - 26].mean(1) + eps)
print("result LTAS vs ref:", {int(fc): round(float(10 * np.log10(np.sum(10 ** (LT[(f >= fc * 2 ** (-1 / 6)) & (f < fc * 2 ** (1 / 6))] / 10)) + eps)), 1) for fc in ref_f})
