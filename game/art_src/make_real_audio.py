"""Game sounds cut from real recordings (all CC0, see README): guns, reloads, grenade, explosions, boots on stone / soil / wood, falling bodies, knife.
usage: make_real_audio.py <folder with the original recordings as <freesound id>.wav>"""
import numpy as np, os, wave, sys
from scipy import signal
SR = 44100; RAW = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'sfx'); R = np.random.default_rng(5); _c = {}
def raw(k):
    if k not in _c:
        w = wave.open(f'{RAW}/{k}.wav', 'rb'); c = w.getnchannels(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768; x = x.reshape(-1, c).mean(1); sr = w.getframerate()
        if sr != SR: x = signal.resample_poly(x, SR, sr)
        _c[k] = x - x.mean()
    return _c[k]
def flt(x, lo=None, hi=None, o=2): return signal.sosfiltfilt(signal.butter(o, [lo, hi] if lo and hi else (lo or hi), 'band' if lo and hi else ('high' if lo else 'low'), fs=SR, output='sos'), x)
def cut(k, a, b, pitch=1.0, fi=.002, fo=.03, lo=None, hi=None, norm=True):
    """piece of a recording, faded, optionally resampled (pitch < 1 is deeper) and filtered"""
    x = raw(k)[int(a * SR):int(b * SR)].copy(); x = flt(x, lo, hi) if lo or hi else x
    if pitch != 1.0: n = int(len(x) / pitch); x = np.interp(np.arange(n) * pitch, np.arange(len(x)), x)
    n = min(len(x) // 2, max(1, int(fi * SR))); x[:n] *= np.linspace(0, 1, n) ** 2; n = min(len(x) // 2, max(1, int(fo * SR))); x[-n:] *= np.linspace(1, 0, n) ** 2; return x / (np.abs(x).max() + 1e-9) if norm else x
def hit(k, a, b, pitch=1.0, lead=.0012, th=.25, **q):
    """like cut, but starts exactly at the first strong moment after a"""
    x = np.abs(raw(k)[int(a * SR):int(b * SR)]); i = int(np.argmax(x > th * x.max())); a2 = a + i / SR - lead; return cut(k, max(0, a2), b, pitch, q.pop('fi', .0008), **q)
def decay(x, t0, k): t = np.arange(len(x)) / SR; return x * np.where(t < t0, 1, np.exp(-(t - t0) * k))
def mix(*l):
    n = max(int(o * SR) + len(x) for o, x, g in l); y = np.zeros(n)
    for o, x, g in l: i = int(o * SR); y[i:i + len(x)] += x * g
    return y
def sat(x, g): return np.tanh(x * g) / np.tanh(g)
def sub(f0, f1, d, k, a=.002): t = np.arange(int(SR * d)) / SR; f = f1 + (f0 - f1) * np.exp(-t * 14); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * k) * np.minimum(1, t / a)
def room(x, d, k, lo, hi, g, seed=1):
    """courtyard echo: a few wall reflections and a short diffuse tail"""
    r = np.random.default_rng(seed); ir = r.standard_normal(int(SR * d)) * np.exp(-np.arange(int(SR * d)) / SR * k); ir[:int(.012 * SR)] = 0; ir = flt(ir, lo, hi); ir /= np.sqrt((ir ** 2).sum()); [ir.__setitem__(int(q * SR), ir[int(q * SR)] + v) for q, v in ((.031, .30), (.047, .22), (.079, .16))]; w = signal.fftconvolve(x, ir); y = np.zeros(len(w)); y[:len(x)] = x; return y + w * g
def denoise(x, fl_db=-14, ref=None):
    """lower the steady background of a recording"""
    f, t, S = signal.stft(x, SR, nperseg=1024, noverlap=768); m = np.abs(S); n = np.percentile(m if ref is None else np.abs(signal.stft(ref, SR, nperseg=1024, noverlap=768)[2]), 25, axis=1, keepdims=True) * 1.9; g = np.clip((m - n) / (m + 1e-9), 10 ** (fl_db / 20), 1); g = signal.medfilt2d(g, (3, 3)); y = signal.istft(S * g, SR, nperseg=1024, noverlap=768)[1]; return y[:len(x)] if len(y) >= len(x) else np.pad(y, (0, len(x) - len(y)))
SEEN = []
def save(name, x, peak=.92, fade=.03, lead=True, rms=None):
    if lead: i = int(np.argmax(np.abs(x) > .02 * np.abs(x).max())); x = x[max(0, i - int(.0015 * SR)):]
    e = np.convolve(np.abs(x), np.ones(441) / 441, 'same'); on = np.where(e > 10 ** (-58 / 20) * np.abs(x).max())[0]; x = x[:min(len(x), on[-1] + int(.02 * SR))].copy(); n = min(len(x) // 3, int(fade * SR)); x[-n:] *= np.linspace(1, 0, n); x = x / (np.abs(x).max() + 1e-9) * peak
    if rms: h = int(.05 * SR); q = 20 * np.log10(max(np.sqrt((x[i:i + h] ** 2).mean()) for i in range(0, max(1, len(x) - h), h // 4))); x *= 10 ** ((rms - q) / 20); x = np.tanh(x * 1.05) / 1.05                    # equal loudness
    w = wave.open(f'{OUT}/{name}.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close(); h = int(.05 * SR); rm = max(np.sqrt((x[i:i + h] ** 2).mean()) for i in range(0, max(1, len(x) - h), h // 2)); SEEN.append((name, len(x) / SR, 20 * np.log10(rm)))
def guns():
    # rifle 7.62: Garand crack, M16 body, long courtyard tail
    save('shot_sher', room(sat(mix((0, decay(cut('386842', .004, 1.25, .93, .0004, .3), .06, 3.2), 1), (0, decay(cut('162397', .052, .42, .86, .0005, .1), .05, 9), .55), (0, sub(150, 52, .30, 13), .55)), 1.7), .7, 7, 200, 5200, .10), .95)
    # suppressed 5.56: soft thump, gas hiss, bolt travelling
    save('shot_barq', mix((0, sat(mix((0, decay(cut('381569', 0, .30, .86, .0004, .1), .03, 11), 1), (0, decay(cut('432366', .078, .30, .95, .0008, .1, 60, 1500), .02, 16), .60), (0, sub(170, 60, .16, 24), .45)), 1.4), 1), (.034, cut('145209', 4.84, 4.93, 1.35, .002, .03, 900, 9000), .13), (.066, cut('145209', 4.95, 5.03, 1.45, .002, .03, 900, 9000), .11)), .88)
    # suppressed 9 mm
    save('shot_mor', mix((0, sat(mix((0, decay(cut('381569', 0, .20, 1.10, .0004, .08), .02, 16), 1), (0, decay(cut('257875', .108, .26, 1.0, .0005, .08, 90, 2600), .015, 22), .55), (0, sub(190, 75, .10, 36), .35)), 1.35), 1), (.028, cut('145209', 4.84, 4.92, 1.7, .002, .03, 1100, 9000), .15)), .84)
    save('shot_palang', room(sat(mix((0, decay(cut('427592', .117, 1.05, 1.0, .0003, .3), .04, 4.0), 1), (0, decay(cut('427598', .034, .40, 1.08, .0004, .1), .03, 10), .5)), 1.5), .6, 8, 240, 5600, .08), .93)
    save('shot_tufon', room(sat(mix((0, decay(cut('159706', .218, 1.7, .97, .0004, .5), .09, 2.4), 1), (0, decay(cut('163455', .020, .60, .84, .0006, .2), .06, 5), .75), (0, sub(120, 42, .42, 9), .75)), 1.9), .8, 6, 160, 4200, .12), .97)
    save('shot_uqob', room(sat(mix((0, decay(cut('182051', .002, 1.9, .86, .0003, .6), .10, 1.7), 1), (0, decay(cut('386842', .004, .9, .74, .0004, .3), .06, 4), .85), (0, sub(140, 40, .45, 8), .70)), 2.0), .9, 5, 160, 5200, .14), .98)
    f = cut('431822', .285, 1.75, .90, .001, .5); save('shot_far', mix((0, decay(f, .10, 1.6), 1), (.09, flt(decay(f, .05, 2.4), None, 1100), .45), (.21, flt(decay(f, .05, 3.0), None, 700), .30)), .9)
    # handling: clicks and slides from a real pump gun and rifle
    save('mag_out', mix((0, cut('149177', 1.012, 1.165, 1.0, .004, .05, 250, 11000), 1), (.115, cut('387957', .60, .78, 1.0, .03, .06, 500, 7000), .10)), .80); save('mag_in', mix((0, cut('145209', 1.225, 1.36, .92, .004, .05, 180, 11000), .75), (.092, cut('149177', 1.335, 1.50, .95, .003, .06, 180, 11000), 1)), .85); save('bolt', cut('145209', 4.78, 5.16, 1.08, .004, .06, 200, 13000), .85); save('pump', cut('145209', 4.78, 5.16, .92, .004, .06, 140, 13000), .90)
    for i, a in enumerate((1.70, 2.23, 2.79)): save(f'shell_in{i}', cut('145209', a, a + .20, .96 + .03 * i, .004, .06, 160, 12000), .72)
    save('draw', mix((0, cut('145209', .12, .52, 1.05, .02, .10, 260, 9000), .85), (.21, cut('149177', .808, .90, 1.0, .003, .04, 500, 11000), .55)), .70); save('dry', cut('149177', .815, .87, 1.25, .001, .02, 700, 12000), .70)
def grenade():
    g = '156896'; save('pin', mix((0, cut(g, .10, .30, 1.0, .002, .05), .9), (.17, cut('259553', .145, .34, 1.25, .002, .07, 500), .55)), .80); save('lever', hit('259553', .36, 1.18, 1.0, fo=.2, lo=400), .75); save('throw', mix((0, cut(g, 1.00, 1.36, .92, .02, .10), .75), (.02, cut('395336', .06, .40, 1.05, .03, .15, 70, 7000), 1)), .80)
    for i, (a, b) in enumerate(((2.165, 2.56), (2.965, 3.36), (3.845, 4.22), (4.725, 4.93))): save(f'bounce{i}', mix((0, hit(g, a, b, .90 - .03 * i, fo=.12), .8), (0, sub(330, 170, .07, 60, .0006), .25)), .80 - .08 * i)
    # near explosion: pressure front, body, rolling tail, falling stones
    deb = lambda a, b, p: cut('367622', a, b, p, .10, .8, 500, 11000); tail = lambda p: decay(cut(g, 6.335, 9.62, p, .0006, 1.2), .30, .75)
    A = mix((0, tail(.90), 1), (0, decay(cut('67473', .004, .55, .80, .0004, .25, 60), .10, 5), .90), (.004, flt(cut('161342', .06, .84, .72, .004, .3), None, 420), .85), (0, sub(95, 27, .9, 4.2, .0015), 1.0), (.05, decay(cut('174281', .24, 1.95, .85, .02, .7), .3, 2.2), .35)); B = mix((0, tail(.80), 1), (0, decay(cut('67470', .004, 1.15, .82, .0004, .5, 60), .12, 3.5), .80), (.003, flt(cut('162265', .004, 1.60, .80, .002, .6), None, 900), .75), (0, sub(80, 25, 1.0, 3.8, .0015), 1.0), (.06, decay(cut('67474', .004, 1.45, .75, .01, .6), .3, 2.0), .40))
    save('boom0', mix((0, sat(A, 2.3), 1), (.55, deb(1.9, 4.95, 1.0), .085), (.30, deb(2.6, 4.9, 1.3), .05)), .98, .5); save('boom1', mix((0, sat(B, 2.3), 1), (.50, deb(2.2, 5.0, .92), .085), (.42, deb(1.9, 4.6, 1.25), .05)), .98, .5)
    # big charge at the end of a round
    save('boom_big', mix((0, sat(mix((0, tail(.62), 1), (0, decay(cut('174281', .24, 1.95, .62, .003, .8), .5, 1.3), .9), (.004, flt(cut('161342', .06, .84, .55, .004, .3), None, 420), 1.0), (0, sub(80, 22, 1.8, 2.0, .002), 1.2), (.11, decay(cut('67474', .004, 1.45, .55, .01, .8), .5, 1.4), .6)), 2.6), 1), (.7, deb(1.9, 5.0, .80), .12), (1.3, deb(1.9, 5.0, 1.05), .09)), .98, 1.0)
def onsets(k, a=0, b=None, gap=.22, n=99, lo=-20):
    x = raw(k); h = int(.004 * SR); m = len(x) // h; e = 20 * np.log10(np.sqrt((x[:m * h].reshape(m, h) ** 2).mean(1)) + 1e-9); on = []
    for i in np.argsort(-e):
        t = i * .004
        if e[i] < e.max() + lo: break
        if t < a or (b and t > b) or any(abs(t - q) < gap for q in on): continue
        on.append(t)
        if len(on) >= n: break
    r = []
    for t in sorted(on): j = int(t * SR); s = np.abs(x[max(0, j - 2600):j + 400]); r.append((max(0, j - 2600) + int(np.argmax(s > .22 * s.max()))) / SR)
    return r
def steps():
    """single boot steps, heel and toe kept together; quietest and loudest strikes are dropped so that the walk is even"""
    for nm, src, d, hi, lo, bod in (('stone', ('273116', '273117'), .27, 12000, 70, .30), ('soil', ('278930', '278931'), .30, 9500, 60, .30), ('wood', ('273399', '273409'), .30, 9000, 60, .18)):
        L = []
        for k in src:
            o = onsets(k, 1.5, None, .30); lv = [np.abs(raw(k)[int(t * SR):int((t + .05) * SR)]).max() for t in o]; md = np.median(lv); L += [(k, t) for t, v in zip(o, lv) if md * .62 < v < md * 1.9]
        ch = [L[i] for i in np.linspace(0, len(L) - 1, 8).astype(int)]; print(nm, len(L), [(k, round(t, 2)) for k, t in ch])
        for i, (k, t) in enumerate(ch):
            x = denoise(raw(k)[int(max(0, t - .5) * SR):int((t + .8) * SR)], -16); j = int(min(t, .5) * SR) - int(.012 * SR); x = x[j:j + int(d * SR)].copy(); x = flt(x, lo, hi); x[:200] *= np.linspace(0, 1, 200); n = int(.10 * SR); x[-n:] *= np.linspace(1, 0, n) ** 1.6; x /= np.abs(x).max(); pk = int(np.argmax(np.abs(x))) / SR
            y = mix((0, sat(x, 1.8), 1), (max(0, pk - .004), sub(120, 68, .09, 42, .003), bod), (.05 + .02 * (i % 3), flt(R.standard_normal(int(.12 * SR)), 1800, 6500) * np.hanning(int(.12 * SR)), .012)); save(f'{nm}{i}', y, .80, rms=-15.5 + .8 * ((i * 5) % 4 - 1.5))       # a trace of cloth and gear
    for i, (k, t) in enumerate(((s, q) for s in ('278931',) for q in onsets('278931', 1.5, None, .30, 6)[:4])): x = flt(raw(k)[int((t - .012) * SR):int((t + .26) * SR)], 60, 1500); x[:200] *= np.linspace(0, 1, 200); x[-4000:] *= np.linspace(1, 0, 4000); save(f'rug{i}', x, .55, rms=-19 + .8 * (i % 2))
def bodies():
    gear = lambda g: (.03, cut('259553', .15, .33, .62, .004, .08, 350, 5000), g)
    for i, (k, a, b, p) in enumerate((('346692', .40, 1.05, 1.0), ('346694', .42, 1.10, 1.0), ('187136', .33, .95, .82), ('346693', .52, 1.15, .95))): save(f'fall{i}', mix((0, sat(hit(k, a, b, p, .006, fi=.004, fo=.15), 1.8), 1), (.004, sub(95, 55, .16, 22, .004), .45), (.05, flt(cut('278930', 8.45, 8.75, .9, .01, .1), 300, 7000), .16), gear(.10)), .90)
    save('land', mix((0, sat(hit('346695', .58, .95, 1.1, fo=.10), 1.5), .8), (.0, cut('273117', onsets('273117', 1.5, None, .3, 3)[0] - .01, onsets('273117', 1.5, None, .3, 3)[0] + .25, .9, .003, .1), .8), gear(.10)), .85); save('jump', mix((0, cut('395342', .02, .34, 1.1, .03, .15, 150, 6000), .55), (.0, cut('278931', onsets('278931', 1.5, None, .3, 3)[1] - .01, onsets('278931', 1.5, None, .3, 3)[1] + .2, 1.1, .003, .1), .6)), .60)
    save('gun_drop', mix((0, cut('145209', .12, .52, .75, .004, .1, 140, 8000), 1), (.17, cut('145209', 4.80, 5.10, .70, .004, .1, 160, 7000), .5), (0, sub(210, 120, .06, 50, .001), .4)), .85)
    # hits on a body: dull slap, cloth
    for i, (k, a, b, p) in enumerate((('389665', .533, .74, 1.35), ('346695', .59, .78, 1.45), ('187136', .352, .52, 1.25))): save(f'hit_body{i}', sat(mix((0, hit(k, a - .02, b, p, fo=.07, lo=90, hi=5200), 1), (.004, cut('278930', 8.45, 8.60, 1.2, .002, .05, 400, 6000), .28)), 1.5), .85)
def knife():
    save('swing0', mix((0, cut('395341', .015, .30, 1.10, .02, .12, 120), .8), (.05, denoise(cut('389690', .36, .66, 1.0, .03, .10, 1500)), .28)), .80); save('swing1', mix((0, cut('395342', .02, .34, 1.12, .02, .14, 120), .8), (.05, denoise(cut('389690', .36, .66, .90, .03, .10, 1500)), .28)), .80)
    save('stab', mix((0, sat(cut('389665', .533, .80, 1.25, .001, .10, 80, 4200), 1.6), .9), (.012, cut('418527', 3.60, 3.86, .72, .01, .08, 500, 7000), .55), (.03, cut('278930', 8.45, 8.7, .8, .01, .1, 300, 3500), .35)), .90); save('knife_out', denoise(cut('387957', .50, 1.35, 1.0, .03, .35, 700)), .60); save('knife_wall', mix((0, hit('418527', 5.33, 5.75, .85, fo=.2, lo=500), 1), (0, sub(300, 160, .05, 60, .0006), .3)), .75)
def small():
    """empty cases on tiles, bullets in plaster and iron, smoke canister"""
    o = [t for t in onsets('164937', 3.7, 26.5, .55, 40, -26) if t > 3.7]; L = []
    for t in o:
        x = raw('164937')[int((t - .001) * SR):int((t + .5) * SR)]; X = np.abs(np.fft.rfft(x[:6000] * np.hanning(6000))); f = np.fft.rfftfreq(6000, 1 / SR); L.append(((X[(f > 2500)] ** 2).sum() / (X ** 2).sum(), t))
    L = sorted(L)[::-1][:3]; print('cases', [(round(a, 2), round(t, 2)) for a, t in L])
    for i, (_, t) in enumerate(L): x = flt(raw('164937')[int((t - .001) * SR):int((t + .5) * SR)], 1200); x[-9000:] *= np.linspace(1, 0, 9000) ** 2; save(f'shell{i}', x, .60)
    for i, (a, b, p) in enumerate(((3.55, 4.05, 1.55), (4.05, 4.40, 1.35), (4.44, 4.85, 1.75))): save(f'hit_wall{i}', mix((0, decay(cut('162397', .052, .16, 1.5, .0004, .06, 900, 12000), .004, 60), .85), (.003, hit('367622', a, b, p, fo=.18, lo=260, hi=11000), .85), (0, sub(260, 130, .05, 60, .0006), .35)), .85)
    save('hit_metal', decay(hit('267893', .20, .75, 1.35, fo=.2, lo=250), .05, 9), .80); save('smoke', mix((0, hit('259553', .10, .34, .9, fo=.08, lo=300), .5), (.05, cut('234782', .10, 1.46, .62, .12, .7, 350, 9000), 1)), .55, .5)
if __name__ == '__main__':
    small(); guns(); grenade(); steps(); bodies(); knife()
    for n in ('boom', 'bounce', 'step0', 'step1', 'step2', 'step3', 'hit_body', 'swing', 'shell'):
        for e in ('.wav', '.wav.import'):
            if os.path.exists(f'{OUT}/{n}{e}'): os.remove(f'{OUT}/{n}{e}')
    for n, d, r in SEEN: print(f'{n:14s} {d:5.2f} s  loudest 50 ms {r:6.1f} dB')
