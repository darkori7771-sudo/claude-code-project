# Original score for the reel. Every section has its own beat grid anchored to the picture.
import numpy as np, soundfile as sf, json, sys, time
from synth import *

SF = "/usr/share/sounds/sf3/MuseScore_General_Lite.sf3"
DUR = 81.0
N = S(DUR)
T0 = time.time()
drums = np.zeros((N, 2)); bass = np.zeros((N, 2)); keys = np.zeros((N, 2)); pads = np.zeros((N, 2)); lead = np.zeros((N, 2)); fx = np.zeros((N, 2)); rev = np.zeros((N, 2))
kicks = []

G = {  # section: (start, beat length)
    "s1": (0.40, .6030), "s2": (7.0333, .6000), "s3": (28.6333, .6245), "drop": (39.25, .6212),
    "s4": (42.6667, .61416), "s4d": (62.32, .6012), "s5": (68.9333, .6369)}
def at(sec, b): return G[sec][0] + b * G[sec][1]
def bl(sec): return G[sec][1]

K1, K2 = kick(1.0), kick(.8, 50, .34, .5)
SN = snare(); SN2 = snare(.2, .35, .8)
SNAPS = []
import librosa
for i in ("364721", "364725", "364728"):
    try:
        x, sr = sf.read(f"../downloads/fsd/clips/{i}.wav"); x = x if x.ndim > 1 else np.stack([x, x], 1)
        x = librosa.resample(x.T, orig_sr=sr, target_sr=SR).T; p = np.abs(x).max(1); k = np.argmax(p > p.max() * .2); x = x[max(k - S(.002), 0): k + S(.3)]
        x = x / np.abs(x).max(); x[-S(.05):] *= np.linspace(1, 0, S(.05))[:, None]; SNAPS.append(x)
    except Exception as ex: print("snap", i, ex)


def K(t, v=1., b=K1): add(drums, st(b), t, .95 * v); kicks.append((t, v))
def SNR(t, v=1., cl=.8):
    add(drums, st(SN), t, .62 * v); c = clap(); add(drums, c, t + .004, .5 * v * cl); add(rev, st(SN), t, .10 * v); add(rev, c, t, .16 * v * cl)
def H(t, v=1., o=False, pan=.18): h = st(hat(.045 + rng.uniform(-.008, .012), rng.uniform(.88, 1.08), o), pan + rng.uniform(-.05, .05)); add(drums, h, t + rng.uniform(-.0025, .0035), .34 * v)
def SH(t, v=1.): add(drums, st(shaker(), -.35), t + rng.uniform(-.002, .004), .30 * v)
def SP(t, v=1.):
    x = SNAPS[rng.integers(len(SNAPS))] if SNAPS else clap(); add(drums, x, t - .002, .34 * v); add(rev, x, t, .13 * v)
def B(t, n, d, v=1., gl=None, dr=2.2, dec=1.): add(bass, st(bass808(n, d, v, gl, dr, dec)), t, .62)

# ================= S1  intrigue 0.00-7.03 =================
P = []     # piano notes (t, note, dur, vel)
PS = []    # sustain pedal regions
g = "s1"; b = bl(g)
add(pads, pad(["A2", "E3", "B3", "C4"], 2.75, 620, a=.10, r=.5, vel=1.0, mod=.35), 0.0, .95)
add(pads, pad(["F2", "C3", "A3", "E4"], 4 * b, 700, a=.3, r=.5, vel=1.0, mod=.35), at(g, 4), .95)
add(pads, pad(["E2", "B2", "G#3", "D4", "F4"], 2.62 * b, 900, a=.25, r=.10, vel=1.0, mod=.35), at(g, 8), 1.05)
for bb, n, v in [(0, "A2", 74), (0, "E3", 60), (1.5, "C5", 48), (2, "B4", 46), (3, "E4", 44), (4, "F2", 70), (4, "C3", 56), (5.5, "A4", 48), (6, "G4", 46), (7, "E5", 50), (8, "E2", 76), (8, "B2", 60), (9, "G#4", 54), (9.5, "F4", 56), (10, "D5", 60)]:
    P.append((at(g, bb), n, 1.6, v))
PS += [(at(g, 0) + .02, at(g, 3.9)), (at(g, 4) + .02, at(g, 7.9)), (at(g, 8) + .02, 6.84)]
for bb, n, d in [(0, "A1", 1.3), (1.5, "A1", .7), (4, "F1", 1.3), (5.5, "F1", .7), (8, "E1", 1.0), (9, "E1", .7)]: B(at(g, bb), n, d * b, .85, dr=1.6)
for bb in (0, 1.5, 4, 5.5, 8, 9): K(at(g, bb), .55, K2)
tickn = filt(rng.standard_normal(S(.018)), "bandpass", [3200, 7800]) * np.exp(-tax(.018) / .0035)
tock = np.sin(2 * np.pi * 1850 * tax(.03)) * np.exp(-tax(.03) / .006) * .5
bb = 0.
while at(g, bb) < 6.80:
    v = .55 + .45 * bb / 11; k = int(round(bb * 2)) % 2
    add(drums, st(tickn, .3 if k else -.3), at(g, bb), .55 * v); add(drums, st(tock, .3 if k else -.3), at(g, bb), .22 * v); add(rev, st(tickn), at(g, bb), .12 * v)
    bb += .5 if bb < 6 else .25
for bb in (8.5, 9.0, 9.5, 9.75, 10, 10.25, 10.5): H(at(g, bb), .45 + (bb - 8) * .14)

# ================= S2  confident expert 7.03-28.63 =================
g = "s2"; b = bl(g)
CH = [(["A2", "G3", "B3", "C4", "E4"], "A1"), (["F2", "A3", "C4", "E4", "G4"], "F1"), (["C3", "G3", "B3", "D4", "E4"], "C2"), (["G2", "B3", "D4", "E4", "A4"], "G1"),
      (["A2", "G3", "B3", "C4", "E4"], "A1"), (["F2", "A3", "C4", "E4", "G4"], "F1"), (["D3", "F3", "A3", "C4", "E4"], "D2"), (["E2", "A3", "B3", "D4", "E4"], "E1")]
for i, (ch, root) in enumerate(CH):
    q = i * 4; ins = i >= 4
    if i < 7: add(pads, pad(ch[1:], 4 * b - .03, 1000 if ins else 780, a=.12, r=.35, vel=1.), at(g, q), .95 if ins else .72)
    else: add(pads, pad(ch[1:], 2 * b - .03, 1000, a=.12, r=.2, vel=1.), at(g, q), .95); add(pads, pad(["G#3", "B3", "D4", "E4"], 2 * b - .03, 1000, a=.05, r=.35, vel=1.), at(g, q + 2), .95)
    for bb, vv, ln in ((0, 1., 1.3), (1.5, .72, .8), (2.5, .85, 1.2)):
        for j, n in enumerate(["G#3" if (i == 7 and bb == 2.5 and n == "A3") else n for n in ch[1:]]): P.append((at(g, q + bb) + j * .006, n, ln * b, (50 if ins else 46) * vv + (3 if j == len(ch) - 2 else 0)))
    P.append((at(g, q), ch[0], 1.4 * b, 54))
    PS += [(at(g, q) + .03, at(g, q + 3.85))]
    # drums
    pat = [(0, 1.), (1.75, .75), (2.5, .92)] if i % 2 == 0 else [(0, 1.), (.75, .7), (2.5, .95), (3.75, .6)]
    for bb, v in pat: K(at(g, q + bb), v)
    for bb in (1, 3): SNR(at(g, q + bb), .92 if not ins else 1.)
    for h in range(8): H(at(g, q + h * .5), (.95 if h % 2 == 0 else .58) * (1 if ins else .85))
    for h in (.25, 1.25, 2.75, 3.25): H(at(g, q + h), .32 if rng.uniform() < .8 else .0)
    if i in (1, 3, 5, 7):
        for h in range(6): H(at(g, q + 3.5 + h / 12), .35 + h * .09, pan=-.1 + h * .05)
    if ins and i % 2 == 1: H(at(g, q + 3.5), .5, True)
    # 808
    if i % 2 == 0:
        B(at(g, q), root, 1.55 * b, 1.); B(at(g, q + 1.75), root, .6 * b, .85); B(at(g, q + 2.5), root, 1.35 * b, .95, gl=CH[(i + 1) % 8][1] if i % 4 == 2 else None)
    else:
        B(at(g, q), root, .65 * b, 1.); B(at(g, q + .75), root, 1.5 * b, .9); B(at(g, q + 2.5), root, 1.1 * b, .95); B(at(g, q + 3.75), CH[(i + 1) % 8][1], .25 * b, .7)
# sparse motif under the voice, full motif in the voiceless insert
MO = [(4 * 4, [(0, "E5", 1.5), (1.5, "D5", .5), (2, "C5", 1), (3, "B4", .5), (3.5, "C5", .5)]), (4 * 5, [(0, "A4", 1.5), (1.5, "C5", .5), (2, "E5", 1), (3, "G5", .5), (3.5, "E5", .5)]),
      (4 * 6, [(0, "F5", 1.5), (1.5, "E5", .5), (2, "D5", 1), (3, "A4", .5), (3.5, "C5", .5)]), (4 * 7, [(0, "B4", 1.5), (1.5, "D5", .5), (2, "E5", 1.2), (3.25, "G#4", .7)])]
BELL = []
for q, ns in MO:
    for bb, n, d in ns: P.append((at(g, q + bb), n, d * b * 1.1, 74)); P.append((at(g, q + bb), midi(n) + 12, d * b, 50)); BELL.append((at(g, q + bb), midi(n) + 12, d * b, 58))
for q, ns in [(3, [(0, "E5", .5), (.5, "G5", .5)]), (7, [(0, "C5", .5), (.5, "D5", .5)]), (11, [(0, "B4", .5), (.5, "D5", .5)]), (14, [(0, "E5", .5), (1, "D5", .5), (1.5, "B4", .5)])]:
    for bb, n, d in ns: P.append((at(g, q + bb), n, d * b, 44))
for n, v in (("E3", 40), ("G#3", 42), ("D4", 44)): P.append((at(g, 30), n, 1.7 * b, v))
# bar 9: attention card, beat drops out, suspense
q = 32
add(pads, pad(["F2", "C3", "E3", "A3", "B3"], 4 * b - .1, 820, a=.08, r=.25, vel=1., mod=.4), at(g, q), 1.1)
B(at(g, q), "F1", 3.2 * b, 1., dec=1.4); K(at(g, q), 1.); add(drums, crash(2.2), at(g, q), .34)
for bb, n, v in [(0, "F2", 72), (0, "C5", 60), (0, "E5", 64), (1, "B4", 52), (2, "A4", 50), (3, "E4", 48)]: P.append((at(g, q + bb), n, 1.6, v))
PS += [(at(g, q) + .02, at(g, q + 3.8))]
for h in range(8): add(drums, st(tickn, .3 if h % 2 else -.3), at(g, q + h * .5), .5); add(drums, st(tock, .3 if h % 2 else -.3), at(g, q + h * .5), .2)
for h in range(8): add(drums, st(SN2), at(g, q + 3 + h / 8), .10 + .045 * h)

# ================= S3  tension 28.63-39.25 =================
g = "s3"; b = bl(g); STR = []
SC = [(["A3", "C4", "E4"], "A1"), (["G3", "B3", "E4"], "G1"), (["F3", "A3", "C4"], "F1"), (["E3", "A3", "B3"], "E1")]
for i, (ch, root) in enumerate(SC):
    q = 4 * i
    if i < 3: add(pads, pad([midi(root) + 12] + ch, 4 * b, 650 + 320 * i, a=.2, r=.2, vel=1., mod=.2), at(g, q), .78 + .08 * i)
    else: add(pads, pad([midi(root) + 12] + ch, 2 * b, 1600, a=.2, r=.12, vel=1., mod=.2), at(g, q), 1.); add(pads, pad(["E2", "G#3", "B3", "E4"], 2 * b, 1900, a=.03, r=.2, vel=1., mod=.2), at(g, q + 2), 1.05)
    if i == 3:
        for n in ("E3", "G#3", "B3"): STR.append((at(g, q + 2), n, 2 * b, 92)); STR.append((at(g, q + 2), midi(n) + 12, 2 * b, 98))
    for n in ch if i < 3 else []: STR.append((at(g, q), midi(n) + (12 if i > 1 else 0), 4 * b, 48 + 13 * i)); STR.append((at(g, q), n, 4 * b, 44 + 12 * i))
    if i == 3:
        for n in ch: STR.append((at(g, q), n, 2 * b, 84)); STR.append((at(g, q), midi(n) + 12, 2 * b, 88))
    K(at(g, q), .9); B(at(g, q), root, 1.7 * b, .85)
    # pulsing synth bass, filter opens towards the drop
    for h in range(16):
        t = at(g, q + h / 4); k = (q + h / 4) / 16; d = .16; tt = tax(d); f = np.full(len(tt), hz(root) * 2)
        x = svf(saw(f, SR) + .5 * saw(f * 1.006, SR), 220 + (380 + 2400 * k ** 2) * np.exp(-tt / .07), 1.6, SR) * np.exp(-tt / .085); x[:S(.002)] *= np.linspace(0, 1, S(.002)); x[-S(.01):] *= np.linspace(1, 0, S(.01))
        add(bass, st(x, .0), t, (.17 + .13 * k) * (1. if h % 4 == 0 else .72 if h % 2 == 0 else .5))
    if i == 1: [H(at(g, q + h * .5), .35 + .05 * h) for h in range(8)]
    if i >= 2: [H(at(g, q + h * .25), (.62 if h % 2 == 0 else .36) + .1 * (i - 2)) for h in range(16)]
    if i == 2: K(at(g, q + 2), .8); SP(at(g, q + 1), .8); SP(at(g, q + 3), .9)
    if i == 3: [K(at(g, q + h), .85) for h in range(4)]
for t, n, v in [(0, "A4", 44), (.5, "E5", 42), (1.5, "C5", 40), (2.5, "B4", 40), (4, "G4", 44), (4.5, "E5", 44), (5.5, "B4", 42), (6.5, "D5", 44), (8, "F4", 50), (8.5, "C5", 50), (9.5, "A4", 48), (10.5, "E5", 52), (12, "E4", 56), (12.5, "B4", 56), (13, "E5", 58), (13.5, "A5", 60), (14, "G#5", 64), (15, "B5", 66)]:
    P.append((at(g, t), n, 1.3 * b, v))
PS += [(at(g, 4 * i) + .02, at(g, 4 * i + 3.85)) for i in range(4)]
for h in range(28):      # snare roll accelerating into the drop
    q = 12 + 4 * (1 - (1 - h / 28) ** 1.6); add(drums, st(SN2, rng.uniform(-.15, .15)), at(g, q), .07 + .36 * (h / 28) ** 1.7)
r = noise_sweep(at(g, 16) - at(g, 8.5), 280, 7600, 1.3, 2.4, .985, .02); add(fx, r, at(g, 8.5), .30)
d = at(g, 16) - at(g, 10); tt = tax(d); f = 220 * 2 ** (2.0 * (tt / d) ** 1.6)
x = (saw(f, SR) + saw(f * 1.008, SR) + saw(f * .5, SR)) / 3; x = svf(x, 500 + 5200 * (tt / d) ** 2, 1.2, SR) * (tt / d) ** 2.2; add(fx, st(x), at(g, 10), .22); add(rev, st(x), at(g, 10), .10)

# ================= +50% drop 39.25-42.67 =================
g = "drop"; b = bl(g)
add(drums, crash(3.0), at(g, 0), .62)
for bb, v in [(0, 1.15), (.75, .7), (1.5, .85), (2.5, 1.), (3.25, .7), (4, 1.05), (4.75, .7)]: K(at(g, bb), v)
for bb in (1, 3, 5): SNR(at(g, bb), 1.1)
for h in range(22): H(at(g, h * .25), .95 if h % 4 == 0 else .62 if h % 2 == 0 else .42)
for h in range(6): H(at(g, 1.5 + h / 12), .5 + .07 * h, pan=.3 - h * .1)
B(at(g, 0), "A1", 1.4 * b, 1.25, dr=3.); B(at(g, 1.5), "A1", .9 * b, 1.); B(at(g, 2.5), "F1", 1.4 * b, 1.1, dr=2.8); B(at(g, 4), "G1", 1.4 * b, 1.1, gl="C2", dr=2.8)
for q, ch, ln in [(0, ["A3", "C4", "E4", "A4", "E5"], 2.4), (2.5, ["F3", "A3", "C4", "F4", "C5"], 1.4), (4, ["G3", "B3", "D4", "G4", "D5"], 1.45)]:
    add(pads, pad(ch[:4], ln * b, 2300, a=.01, r=.15, vel=1., mod=.1), at(g, q), 1.05)
    for n in ch: STR.append((at(g, q), midi(n), ln * b, 104)); P.append((at(g, q), n, ln * b, 84))
    P.append((at(g, q), midi(ch[0]) - 12, ln * b, 90))
for bb, n in [(.5, "E5"), (1, "C5"), (1.5, "D5"), (2, "E5"), (3, "A5"), (3.5, "G5"), (4.5, "D5"), (5, "B4")]: P.append((at(g, bb), n, .5 * b, 74)); BELL.append((at(g, bb), midi(n) + 12, .5 * b, 60))

# ================= S4  positive commerce 42.67-62.32 =================
g = "s4"; b = bl(g); MAR = []
C4 = [(["F3", "A3", "C4", "E4"], "F1"), (["G3", "B3", "D4", "E4"], "G1"), (["A3", "C4", "E4", "G4"], "A1"), (["E3", "G3", "B3", "C4"], "C2"),
      (["F3", "A3", "C4", "E4"], "F1"), (["G3", "B3", "D4", "E4"], "G1"), (["A3", "C4", "E4", "G4"], "A1"), (["F3", "A3", "D4", "G4"], "F1")]
ARP = [0, 2, 1, 3, 2, 1, 3, 2]
for i, (ch, root) in enumerate(C4):
    q = 4 * i; lift = i >= 6; mp = 2 <= i <= 5
    add(pads, pad(ch, 4 * b - .02, 1250 if not lift else 1700, a=.06, r=.25, vel=1., mod=.15), at(g, q), .60 if not lift else .8)
    for h in range(16 if lift else 8):
        stp = .25 if lift else .5; n = midi(ch[ARP[h % 8]]) + 12 + (12 if h % 8 in (3, 6) else 0)
        MAR.append((at(g, q + h * stp), n, .4, (66 if h % 4 == 0 else 52) + (6 if lift else 0)))
    for bb, v in ((.5, 1.), (1.5, .8), (2.75, .9), (3.5, .7)):
        for j, n in enumerate(ch): P.append((at(g, q + bb) + j * .004, n, .28 * b, 50 * v))
    if not (i == 7):
        pat = [(0, 1.), (.75, .6), (2, .9), (2.75, .65)] if i % 2 == 0 else [(0, 1.), (1.5, .7), (2, .85), (3.5, .7)]
        for bb, v in pat: K(at(g, q + bb), v * (.92 if mp else 1.), K2)
        for bb in (1, 3): (SP(at(g, q + bb), 1.05), SNR(at(g, q + bb), .5 if mp else .72, .9))
        for h in range(16): SH(at(g, q + h * .25), (1. if h % 4 == 2 else .62 if h % 2 == 0 else .45))
        for h in range(4): H(at(g, q + h + .5), .7, False)
        bp = [(0, .7, 0), (.75, .5, 0), (1.5, .45, 12), (2, .7, 0), (2.75, .5, 7), (3.5, .4, 12)] if i % 2 == 0 else [(0, .7, 0), (1, .4, 0), (1.5, .5, 7), (2, .8, 0), (3, .4, 12), (3.5, .45, 7)]
        for bb, d, sh in bp: B(at(g, q + bb), midi(root) + sh, d * b, .85 if sh == 0 else .62, dr=1.7, dec=.7)
    else:                 # last bar: build into the short silence before BEPUL
        for bb in (0, 1, 2): K(at(g, q + bb), .8, K2)
        for h in range(24): add(drums, st(SN2, rng.uniform(-.2, .2)), at(g, q + 3.62 * (1 - (1 - h / 24) ** 1.5)), .08 + .30 * (h / 24) ** 1.6)
        B(at(g, q), "F1", 1.8 * b, .9, dr=1.7); B(at(g, q + 2), "G1", 1.5 * b, .95, dr=1.8)
        r = noise_sweep(3.6 * b, 500, 8800, 1.3, 2., .985, .02); add(fx, r, at(g, q), .24)
for q, ns in [(4, [(0, "G4", .5), (.5, "B4", .5), (1.5, "D5", .5), (2, "E5", 1.5)]), (12, [(0, "E5", .5), (.5, "D5", .5), (1.5, "C5", .5), (2, "G4", 1.5)]), (20, [(0, "D5", .5), (.5, "E5", .5), (1.5, "G5", .5), (2, "E5", 1.5)]), (24, [(0, "C5", .5), (.5, "E5", .5), (1.5, "G5", .5), (2, "A5", 1.5)])]:
    for bb, n, d in ns: BELL.append((at(g, q + bb), midi(n) + 12, d * b, 52)); P.append((at(g, q + bb), n, d * b, 56))
# ================= BEPUL + bank card 62.32-68.93 =================
g = "s4d"; b = bl(g)
add(drums, crash(2.8), at(g, 0), .5)
for i, (q, ln, ch, root) in enumerate([(0, 4, ["C4", "E4", "G4", "B4"], "C2"), (4, 2, ["A3", "C4", "E4", "G4"], "A1"), (6, 2, ["F3", "A3", "C4", "E4"], "F1"), (8, 3, ["G3", "B3", "D4", "F4"], "G1")]):
    add(pads, pad(ch, ln * b - .02, 1900 if i == 0 else 1350, a=.01 if i == 0 else .06, r=.25, vel=1., mod=.15), at(g, q), .95 if i == 0 else .66)
    for h in range(int(ln * 2)):
        n = midi(ch[ARP[h % 8]]) + 12 + (12 if h % 8 in (3, 6) else 0); MAR.append((at(g, q + h * .5), n, .4, 64 if h % 2 == 0 else 52))
    B(at(g, q), root, .8 * b, 1., dr=1.9, dec=.9); B(at(g, q + .75), root, .5 * b, .7, dr=1.7)
    if ln > 2: B(at(g, q + 2), midi(root) + 7 if i else root, .7 * b, .85, dr=1.7); B(at(g, q + 2.75), root, .45 * b, .7)
    for n in ch: P.append((at(g, q), n, ln * b * .9, 78 if i == 0 else 56))
for bb in np.arange(0, 11, 1.):
    if bb % 2 == 1: SP(at(g, bb), 1.05); SNR(at(g, bb), .72, .9)
    else: K(at(g, bb), 1. if bb else 1.15, K1 if bb == 0 else K2)
    H(at(g, bb + .5), .7)
for h in range(42): SH(at(g, h * .25), (1. if h % 4 == 2 else .62 if h % 2 == 0 else .45))
for bb, n in [(0, "G5"), (.5, "C6"), (1, "E6"), (1.5, "G6"), (2.5, "E6"), (3, "D6")]: BELL.append((at(g, bb), n, .6, 66))
for h in range(5): add(drums, st(SN2), at(g, 10 + h / 5), .12 + .06 * h)

# ================= S5  resolve 68.93-80.5 =================
g = "s5"; b = bl(g)
S5 = [(0, 4, ["F3", "A3", "C4", "E4", "G4"], "F1"), (4, 4, ["G3", "B3", "D4", "E4"], "G1"), (8, 2, ["A3", "C4", "E4", "G4"], "A1"), (10, 2, ["E3", "G3", "B3", "D4"], "E1"), (12, 1, ["F3", "A3", "C4", "E4"], "F1"), (13, 1, ["G3", "B3", "D4", "F4"], "G1")]
for q, ln, ch, root in S5:
    add(pads, pad(ch, ln * b, 1500, a=.05, r=.3, vel=1., mod=.15), at(g, q), .74)
    for n in ch: STR.append((at(g, q), midi(n) + 12, ln * b, 70 + q)); P.append((at(g, q), n, ln * b * .95, 58))
    P.append((at(g, q), midi(ch[0]) - 12, ln * b, 62)); B(at(g, q), root, min(ln, 1.6) * b, .95, dr=1.9)
    if ln >= 4: B(at(g, q + 1.75), root, .5 * b, .7); B(at(g, q + 2.5), root, 1.2 * b, .85)
    if ln == 2: B(at(g, q + 1.25), root, .5 * b, .75)
for i in range(3):
    q = 4 * i; pat = [(0, 1.), (1.75, .7), (2.5, .9)] if i % 2 == 0 else [(0, 1.), (.75, .65), (2.5, .9), (3.5, .7)]
    for bb, v in pat: K(at(g, q + bb), v)
    for bb in (1, 3): SNR(at(g, q + bb), .9); SP(at(g, q + bb), .8)
    for h in range(8): H(at(g, q + h * .5), .85 if h % 2 == 0 else .55); SH(at(g, q + h * .5 + .25), .6)
for h in range(12): add(drums, st(SN2, rng.uniform(-.15, .15)), at(g, 12 + 2 * h / 12), .10 + .30 * (h / 12) ** 1.5)
K(at(g, 12), .9); K(at(g, 13), .9)
for bb, n, d, v in [(0, "E5", 1.5, 70), (1.5, "G5", .5, 62), (2, "A5", 1, 70), (3, "G5", .5, 64), (3.5, "E5", .5, 62), (4, "D5", 1.5, 70), (5.5, "E5", .5, 62), (6, "G5", 1, 70), (7, "D5", 1, 64), (8, "C5", 1, 70), (9, "E5", 1, 68), (10, "G5", 1, 72), (11, "B4", 1, 68), (12, "C5", 1, 74), (13, "D5", 1, 76)]:
    P.append((at(g, bb), n, d * b, v)); P.append((at(g, bb), midi(n) + 12, d * b, v - 20)); BELL.append((at(g, bb), midi(n) + 12, d * b, v - 16))
F = at(g, 14)            # final chord = final card
K(F, 1.2); B(F, "C2", 2.0, 1.1, dr=2.2, dec=1.5); add(bass, st(np.sin(2 * np.pi * 32.7 * tax(1.8)) * np.exp(-tax(1.8) / .7)), F, .34); add(drums, crash(3.2), F, .55)
add(pads, pad(["C3", "G3", "C4", "D4", "E4", "G4"], 1.5, 1900, a=.01, r=1.5, vel=1., mod=.1), F, .95)
for n, v in [("C2", 92), ("C3", 84), ("G3", 76), ("C4", 80), ("E4", 80), ("G4", 80), ("D5", 78), ("C5", 84), ("G5", 82), ("C6", 70)]: P.append((F, n, 2.6, v))
PS += [(F + .02, F + 3.0)]
for k, n in enumerate(["C5", "E5", "G5", "C6", "E6", "G6"]): BELL.append((F + .05 + k * .07, n, 1.4, 66 - 4 * k))
for n in ["C4", "G4", "C5", "E5", "G5"]: STR.append((F, midi(n), 1.7, 92))

print("events", round(time.time() - T0, 1), "s; piano", len(P), "bell", len(BELL), "mar", len(MAR), "str", len(STR), flush=True)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(3) as ex:
    fp = ex.submit(fluid, P, 0, SF, .9, DUR, PS); fb = ex.submit(fluid, BELL, 8, SF, .8, DUR); fm = ex.submit(fluid, MAR, 12, SF, .9, DUR); fs = ex.submit(fluid, STR, 48, SF, .7, DUR)
    pn, bell, mar, strg = fp.result(), fb.result(), fm.result(), fs.result()
print("fluid", round(time.time() - T0, 1), [round(float(np.abs(z).max()), 3) for z in (pn, bell, mar, strg)], flush=True)

def norm(x, r):
    e = np.sqrt(np.mean(x[np.abs(x).max(1) > np.abs(x).max() * .02] ** 2)); return x / e * db(r)
pn = norm(pn, -21.5); pn = filt(pn, "highpass", 90); pn = pn + .25 * filt(np.tanh(pn * 6) / 6, "bandpass", [500, 4000]); pn = filt(pn, "lowpass", 8800, 1)
bell = filt(norm(bell, -27), "highpass", 500); mar = filt(norm(mar, -22.5), "highpass", 170); strg = filt(filt(norm(strg, -23), "highpass", 180), "lowpass", 7800, 1)
t = np.arange(N) / SR
# light tape wobble on the piano for a warmer, less "MIDI" tone
wob = (.00042 * np.sin(2 * np.pi * .55 * t) + .00012 * np.sin(2 * np.pi * 3.1 * t)) * SR; idx = np.clip(np.arange(N) + wob - 30, 0, N - 2); i0 = idx.astype(int); fr = (idx - i0)[:, None]; pn = pn[i0] * (1 - fr) + pn[i0 + 1] * fr
# ping-pong delay for bells and marimba (dotted eighth)
def pp(x, d, fb=.38, n=4):
    o = np.zeros_like(x); m = x.mean(1)
    for k in range(1, n + 1):
        s_ = S(d * k); w = m[: N - s_] * fb ** k; o[s_:, k % 2] += w; o[s_:, 1 - k % 2] += w * .25
    return filt(o, "bandpass", [400, 5200])
bell = bell + pp(bell, .46, .45) * .9; mar = mar + pp(mar, .4606, .33) * .6
rev += pn * .34 + bell * .6 + mar * .26 + strg * .42 + pads * .10
wet = reverb(rev, make_ir(1.9, .022, .9)); wet = filt(wet, "highpass", 220)
# mono-safe low end, side-chain from the kick
sc = np.zeros(N)
for tk, v in kicks: i = S(tk); L = min(S(.24), N - i); sc[i:i + L] = np.maximum(sc[i:i + L], v * np.exp(-np.arange(L) / S(.085)))
sc = np.clip(sc, 0, 1)
bass = filt(bass, "highpass", 28); bm = bass.mean(1, keepdims=True); bass = np.repeat(bm, 2, 1) * (1 - .55 * sc[:, None])
pads = filt(pads, "highpass", 150) * (1 - .42 * sc[:, None]); pn *= (1 - .16 * sc[:, None]); strg *= (1 - .25 * sc[:, None])
drums = comp(drums, -14, 2.5, 8, 90, 1.5); drums = np.tanh(drums * 1.15) / 1.12
mix = drums * .80 + bass * .74 + pads * .78 + pn * 1.0 + bell * .85 + mar * .72 + strg * .70 + fx * .8 + wet * .62

# hard silences: before the scene change, before +50 %, before BEPUL
def hole(a, b_, floor=0.):
    g = np.ones(N); i, j = S(a), S(b_); f1, f2 = S(.022), S(.004)
    g[i:i + f1] = np.linspace(1, floor, f1); g[i + f1:j - f2] = floor; g[j - f2:j] = np.linspace(floor, 1, f2); return g[:, None]
mix = mix * hole(6.855, 7.0300) * hole(38.66, 39.246) * hole(62.105, 62.316)
mix = comp(mix, -13, 1.8, 25, 180, 0, knee=8); mix = filt(mix, "highpass", 26)
mix = np.tanh(mix * 1.05) / 1.05
fo = np.ones(N); a, z = S(79.2), S(80.6); fo[a:z] = np.linspace(1, 0, z - a) ** 1.5; fo[z:] = 0; mix *= fo[:, None]
import pyloudnorm as pyln
m = pyln.Meter(SR); L = m.integrated_loudness(mix); mix *= db(-16 - L)
sf.write("../work/music.wav", mix.astype(np.float32), SR, subtype="FLOAT")
print("music", round(time.time() - T0, 1), "s  LUFS", round(L, 1), "-> -16, peak", round(20 * np.log10(np.abs(mix).max()), 1))
for n, a, b_ in [("s1", 0, 7.03), ("s2", 7.03, 16.63), ("insert", 16.63, 26.23), ("attention", 26.23, 28.63), ("build", 28.63, 38.6), ("drop", 39.25, 42.67), ("s4", 42.67, 57.4), ("lift", 57.4, 62.1), ("bepul", 62.32, 68.93), ("s5", 68.93, 77.8), ("final", 77.85, 80.5)]:
    print(f"  {n:9s} {m.integrated_loudness(mix[S(a):S(b_)]):6.1f} LUFS")
