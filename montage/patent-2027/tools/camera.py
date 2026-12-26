# Virtual camera: zoom z, source centre (cx, cy), roll (deg). Time in frames (float).
import numpy as np, os
HERE = os.path.dirname(os.path.abspath(__file__))
FACE = np.load(HERE + "/../work/face_raw.npy")
from scipy.ndimage import gaussian_filter1d
CUTS = [0, 211, 412, 502, 859, 1280, 1459, 1723, 1908, 2068, 2414]
_fx = FACE[:, 0] + FACE[:, 2] / 2
FX = np.empty_like(_fx)
for a, b in zip([0, 211, 412, 859, 1280, 2068], [211, 412, 859, 1280, 2068, 2336]): FX[a:b] = gaussian_filter1d(_fx[a:b], 14, mode="nearest")


def lerp(a, b, t): return a + (b - a) * t
def cl(t): return np.clip(t, 0., 1.)
def eo(t): return 1 - (1 - cl(t)) ** 3
def eo5(t): return 1 - (1 - cl(t)) ** 5
def ei(t): return cl(t) ** 3
def sm(t): t = cl(t); return t * t * (3 - 2 * t)


def seg(f):
    for i in range(len(CUTS) - 1):
        if CUTS[i] <= f < CUTS[i + 1]: return i
    return len(CUTS) - 2


# (z start, z end, u = source y at the top of the frame) for each segment
PLAN = [(1.085, 1.105, 0), (1.03, 1.08, 0), (1.03, 1.09, 0), (1.22, 1.36, 60), (1.02, 1.07, 0), (1.00, 1.03, 0), (1.05, 1.085, 26), (1.00, 1.035, 26), (1.05, 1.08, 22), (1.00, 1.05, 48)]
SH = np.random.default_rng(5).uniform(-1, 1, (64, 3))


def shake(f, f0, amp, dur=14):
    k = f - f0
    if k < 0 or k > dur: return 0., 0., 0.
    i = int(k * 1.6); t = k * 1.6 - i; v = SH[i % 64] * (1 - t) + SH[(i + 1) % 64] * t; e = amp * (1 - k / dur) ** 2; return v[0] * e, v[1] * e, v[2] * e * .035


def cam(f):
    s = seg(f); a, b = CUTS[s], CUTS[s + 1]; z0, z1, u = PLAN[s]; k = (f - a) / (b - a); z = lerp(z0, z1, k); fx = FX[int(np.clip(f, 0, 2335))]; cx = 540 + .55 * (fx - 540); dx = dy = rot = 0.
    if s == 0:
        t = f / 12.; z = lerp(.84, z, eo(t)) + .022 * np.sin(np.pi * cl((f - 8) / 9)); z -= .025 * sm((f - 190) / 8)
    if s == 2: z *= 1 + .55 * ei((f - 492) / 10)
    if s == 4:
        p = f - 1178
        if p < 0: z += .05 * ei((f - 1156) / 22)
        else: z = 1.145 + .11 * np.exp(-p / 3.2) + .030 * p / 102
        q = shake(f, 1178, 17, 16); dx += q[0]; dy += q[1]; rot += q[2]
    if s == 7:
        p = f - 1870
        if p >= 0: z = 1.045 + .050 * np.exp(-p / 3.5) + .012 * p / 38
        q = shake(f, 1870, 9, 12); dx += q[0]; dy += q[1]; rot += q[2]
    if s == 9:
        q = shake(f, 2267, 8, 10); dx += q[0]; dy += q[1]; rot += q[2]; z += .07 * sm((f - 2318) / 90)
    if s in (6, 7, 8): z *= 1 + .05 * (1 - eo((f - a) / 7))        # soft settle after the in-shot punch
    # travelling transitions: (cut, axis, distance, frames out, frames in)
    for c, ax, d, no, ni in ((211, "x", 980, 5, 8), (859, "y", -1200, 5, 8), (1280, "x", -980, 5, 8), (2068, "x", 760, 4, 7)):
        if c - no <= f < c: v = d * ei((f - (c - no)) / no)
        elif c <= f < c + ni: v = -d * (1 - eo5((f - c) / ni))
        else: continue
        if ax == "x": dx += v
        else: dy += v
    if 407 <= f < 412: z *= 1 + .45 * ei((f - 407) / 5)
    if 412 <= f < 420: z *= 1 - .20 * (1 - eo5((f - 412) / 8))
    cy = u + 960 / z
    if z >= 1:                                                    # stay inside the picture
        cx = np.clip(cx, 540 / z, 1080 - 540 / z); cy = np.clip(cy, 960 / z, 1920 - 960 / z)
    else: cx = 540.; cy = 960.
    return z, cx + dx / z, cy + dy / z, rot


def matrix(f):
    z, cx, cy, r = cam(f); a = np.radians(r); c, s = np.cos(a) * z, np.sin(a) * z
    return np.array([[c, -s, 540 - c * cx + s * cy], [s, c, 960 - s * cx - c * cy]], np.float64)


def speed(f):
    """largest pixel travel of the picture during one frame"""
    A, B = matrix(f - .5), matrix(f + .5); P = np.array([[0, 0, 1], [1080, 0, 1], [0, 1920, 1], [1080, 1920, 1.]]); return np.abs(P @ A.T - P @ B.T).max()


if __name__ == "__main__":
    import json
    T = [[round(float(v), 3) for v in matrix(f).ravel()] for f in range(2414)]
    json.dump(T, open(HERE + "/../work/cam.json", "w")); H = np.load(HERE + "/../work/hairtop.npy"); F = FACE
    for s in range(10):
        a, b = CUTS[s], min(CUTS[s + 1], 2336); r = []
        for f in range(a + 9, b - 6, 6): M = matrix(f); r.append(((M @ [540, H[f], 1])[1], (M @ [540, F[f, 1] + F[f, 3], 1])[1], (M @ [F[f, 0] + F[f, 2] / 2, 900, 1])[0]))
        r = np.array(r); print("seg", s, a, "hair top min %.0f max %.0f | chin max %.0f | face x %.0f..%.0f" % (r[:, 0].min(), r[:, 0].max(), r[:, 1].max(), r[:, 2].min(), r[:, 2].max()))
