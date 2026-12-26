# Graded, relit and re-framed footage. python base.py <from> <to> [step]
import subprocess, numpy as np, cv2, sys, os, time
from camera import matrix, speed, FACE, CUTS, seg, sm
cv2.setNumThreads(1)
W, H = 1080, 1920
A, B = int(sys.argv[1]), int(sys.argv[2]); STEP = int(sys.argv[3]) if len(sys.argv) > 3 else 1
OUT = os.environ.get("OUT", "../work/base"); os.makedirs(OUT, exist_ok=True); os.makedirs("../work/fg", exist_ok=True)
rng = np.random.default_rng(A)

# per-scene measurements (Lab after the HDR conversion) -> correction
SC = {  # neutral a,b ; skin L ; exposure of the surroundings ; background blur (px at half size) ; top shade
    "s1": dict(n=(.5, 7.0), skin=72.5, bg=.90, blur=1.6, shade=.72), "s2": dict(n=(1.3, 6.6), skin=54., bg=.88, blur=2.2, shade=.74),
    "s3": dict(n=(1.7, 6.5), skin=55.4, bg=.62, blur=4.2, shade=.62), "ins": dict(n=(1.7, 6.5), skin=55.4, bg=.30, blur=26, shade=.55),
    "s4": dict(n=(-1.6, 5.4), pn=(-.3, -3.2), skin=52.9, bg=.78, blur=5.2, shade=.74), "s5": dict(n=(.9, 6.5), skin=78.6, bg=.64, blur=2.0, shade=.80), "s9": dict(n=(1., 4.9), skin=78.1, bg=.64, blur=2.0, shade=.80)}
SEG = ["s1", "s2", "s3", "ins", "s4", "s5", "s5", "s5", "s5", "s9"]
CURVE = np.interp(np.arange(0, 100.5, .5), [0, 6, 14, 30, 50, 68, 82, 92, 100], [0, 2.6, 9.2, 28.0, 50.5, 70.0, 83.0, 90.5, 96.0]).astype(np.float32)
GR = np.array([0x18, 0x13, 0x11], np.float32) / 255          # graphite, BGR
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def shade_map(s):
    """darkening of the zone that carries the graphics (screen space, never on the presenter)"""
    y0, y1 = {"s1": (300, 860), "s2": (380, 900), "s3": (380, 940), "ins": (0, 1), "s4": (420, 1010), "s5": (560, 1240), "s9": (600, 1290)}[s]
    m = 1 - np.clip((yy - y0) / (y1 - y0), 0, 1); m = m * m * (3 - 2 * m); return m * SC[s]["shade"]


SHADE = {}
VIG = np.clip(1 - .30 * np.clip((np.hypot((xx - 540) / 760, (yy - 1000) / 1250) - .62) / .8, 0, 1) ** 1.5, 0, 1)
LOW = .34 * np.exp(-((yy - 1400) / 170) ** 2) * np.exp(-((xx - 540) / 520) ** 4)      # soft bed for the subtitles


def box(x, r): return cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1), borderType=cv2.BORDER_REFLECT)


def chroma_clean(L, ab, skin=None):
    l = cv2.resize(L, (W // 2, H // 2), interpolation=cv2.INTER_AREA); ml = box(l, 13); vl = box(l * l, 13) - ml * ml; out = []
    c = cv2.resize(ab, (W // 2, H // 2), interpolation=cv2.INTER_AREA); C = cv2.GaussianBlur(np.hypot(c[..., 0], c[..., 1]), (0, 0), 5); w = 1 - np.clip((C - 12) / 12, 0, 1)
    if skin is not None: w = np.maximum(w, .30 * cv2.resize(skin, (W // 2, H // 2), interpolation=cv2.INTER_AREA))
    for k in (0, 1):
        p = c[..., k]; mp = box(p, 13); a = (box(l * p, 13) - ml * mp) / (vl + 30.); b = mp - a * ml; q = box(a, 13) * l + box(b, 13); out.append(q)
    q = np.stack(out, -1); d = cv2.resize((q - c) * w[..., None], (W, H), interpolation=cv2.INTER_LINEAR); return ab + d


def lens_ghost(im):
    """two small teal lens reflections on the dark clothes (scene 1): paint them out"""
    y0, y1, x0, x1 = 1165, 1262, 372, 494; c = im[y0:y1, x0:x1]; d = np.maximum(c[..., 1], c[..., 2]) - c[..., 0]; m = ((d > .022) & (c.max(-1) < .42)).astype(np.uint8)
    if m.sum() < 8: return im
    m = cv2.dilate(m, np.ones((7, 7), np.uint8)); q = cv2.inpaint((c * 255).astype(np.uint8), m, 7, cv2.INPAINT_TELEA).astype(np.float32) / 255; w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.6)[..., None]; w = np.minimum(w * 1.4, 1)
    im = im.copy(); im[y0:y1, x0:x1] = c * (1 - w) + q * w; return im


def process(im, n, s):
    if s == "s1": im = lens_ghost(im)
    p = SC[s]; lab = cv2.cvtColor(im, cv2.COLOR_RGB2Lab); L, ab = lab[..., 0], lab[..., 1:]
    mp = f"../work/matte/{n:05d}.png"; al = cv2.imread(mp, 0) if os.path.exists(mp) else None
    al = np.zeros((H, W), np.float32) if al is None else al.astype(np.float32) / 255
    x, y, w, h = (float(q) for q in FACE[n])
    if al.any():                                                  # only the presenter, not passers-by
        k = np.clip(1.35 - np.abs(xx - (x + w / 2)) / (w * (2.35 if s != "s5" and s != "s9" else 3.4)), 0, 1); al = al * np.clip(k * 3, 0, 1)
    e0 = np.exp(-((((xx - (x + w * .5)) / (w * .62)) ** 2 + ((yy - (y + h * .42)) / (h * .62)) ** 2) ** 2)) * al
    ab = chroma_clean(L, ab, e0)
    nb = np.array(p["n"], np.float32); npn = np.array(p.get("pn", nb * .38), np.float32)          # surroundings / presenter
    ab = ab - (L / 85)[..., None] * ((1 - al)[..., None] * .80 * nb + al[..., None] * npn)
    # skin: hue towards natural, chroma slightly down
    a_, b_ = ab[..., 0], ab[..., 1]; C = np.hypot(a_, b_); hu = np.arctan2(b_, a_); sk = np.exp(-((hu - .78) / .42) ** 2) * np.clip((C - 9) / 8, 0, 1) * al
    hu2 = hu + sk * .55 * (.90 - hu); C = C * (1 + .07 * sk); ab = np.stack([C * np.cos(hu2), C * np.sin(hu2)], -1)
    # yellow-green cast of the tiles and walls; louder posters behind the desk
    bgm = 1 - al; C = np.hypot(ab[..., 0], ab[..., 1]); hu = np.arctan2(ab[..., 1], ab[..., 0]); yb = np.exp(-((hu - 1.72) / .60) ** 2) * np.clip((36 - C) / 14, 0, 1) * np.clip((L - 38) / 16, 0, 1) * bgm
    k = 1 - .68 * yb
    if s in ("s5", "s9"): k = k * (1 - .30 * bgm * np.clip((1420 - yy) / 60, 0, 1))
    ab = ab * k[..., None]
    # face light
    e = ((xx - (x + w * .5)) / (w * 1.02)) ** 2 + ((yy - (y + h * .50)) / (h * .98)) ** 2; fm = np.exp(-(e ** 1.6) * 1.1) * al
    g = np.clip(71.0 / p["skin"], .93, 1.27) - 1; L = L * (1 + g * fm); L = np.where(L > 86, 86 + (L - 86) * .55, L)
    body = al * (1 - fm)
    if s in ("s2", "s3", "s4"): L = L + body * 1.6 * np.clip(L / 12, 0, 1) * np.clip((30 - L) / 30, 0, 1)
    # surroundings
    dim = (1 - p["bg"]) * (1 - al)
    if s in ("s5", "s9"): dim = dim * np.clip((1560 - yy) / 160, .25, 1)
    L = L * (1 - dim); L = np.interp(L.ravel(), np.arange(0, 100.5, .5), CURVE).reshape(H, W).astype(np.float32)
    dk = np.clip(L / 22, 0, 1)[..., None]; ab = ab * (.35 + .65 * dk) * 1.04
    if s == "s4":                                                 # the bright blue sign: less colour, less light
        hb = np.arctan2(ab[..., 1], ab[..., 0]); bl = np.exp(-((np.abs(hb) - 1.35) / .5) ** 2) * (hb < 0) * (1 - al) * np.clip((1120 - yy) / 80, 0, 1); ab = ab * (1 - .62 * bl)[..., None]; L = L * (1 - .30 * bl)
        L = L * (1 - .22 * (1 - al) * np.clip((L - 70) / 25, 0, 1) * np.clip((1080 - yy) / 80, 0, 1))
    out = cv2.cvtColor(np.dstack([L, ab]).astype(np.float32), cv2.COLOR_Lab2BGR)
    if p["blur"]:
        q = cv2.resize(out, (W // 2, H // 2), interpolation=cv2.INTER_AREA); m = 1 - cv2.dilate(cv2.resize(al, (W // 2, H // 2), interpolation=cv2.INTER_AREA), np.ones((3, 3))); sg = p["blur"]
        bb = cv2.GaussianBlur(q * m[..., None], (0, 0), sg); mm = cv2.GaussianBlur(m, (0, 0), sg)[..., None]; bb = bb / np.maximum(mm, 1e-3); bb = cv2.resize(bb, (W, H), interpolation=cv2.INTER_LINEAR)
        z = 1 - al
        if s == "s4": z = z * np.clip((1085 - yy) / 60, 0, 1)
        if s == "s3": z = z * np.clip((1500 - yy) / 500, .25, 1)
        if s in ("s5", "s9"): z = z * np.clip((1400 - yy) / 60, 0, 1)
        out = out * (1 - z[..., None]) + bb * z[..., None]
    if s == "ins": out = cv2.GaussianBlur(cv2.resize(out, (270, 480), interpolation=cv2.INTER_AREA), (0, 0), 9); out = cv2.resize(out, (W, H), interpolation=cv2.INTER_CUBIC); out = out * .62 + GR * .30
    return out, al


def shutter(f):
    """the exposure never crosses a cut: at a cut the window is shifted into the shot instead of being clamped"""
    lo, hi = CUTS[seg(f)], CUTS[seg(f) + 1] - .001; return f + max(0., lo - (f - .46)) - max(0., (f + .46) - hi)


def travel(f):
    g = shutter(f); A_, B_ = matrix(g - .46), matrix(g + .46); P = np.array([[0, 0, 1], [1080, 0, 1], [0, 1920, 1], [1080, 1920, 1.]]); return np.abs(P @ A_.T - P @ B_.T).max()


def warp(img, f, inter=cv2.INTER_LANCZOS4, border=cv2.BORDER_REFLECT_101):
    v = travel(f); n = 1 if v < 9 else int(min(80, 5 + v / 6))
    if n == 1: return cv2.warpAffine(img, matrix(f), (W, H), flags=inter, borderMode=border)
    acc = 0; c = shutter(f)
    for i in range(n): acc = acc + cv2.warpAffine(img, matrix(c + ((i + .5) / n - .5) * .92), (W, H), flags=cv2.INTER_LINEAR, borderMode=border)
    return acc / n


def edge(f):
    """first frames start wider than the picture: fade the mirrored border into darkness"""
    m = warp(np.ones((H, W), np.float32), f, cv2.INTER_LINEAR, cv2.BORDER_CONSTANT); m = cv2.GaussianBlur(cv2.erode(m, np.ones((41, 41))), (0, 0), 26); return np.clip(m, 0, 1)


def finish(img, al, f, s):
    if f < 7: m = edge(f)[..., None]; img = img * m + (cv2.GaussianBlur(img, (0, 0), 30) * .35 + GR * .5) * (1 - m)
    if travel(f) < 9: img = img + {"ins": 0, "s1": .36, "s2": .26, "s3": .26, "s4": .24}.get(s, .36) * (img - cv2.GaussianBlur(img, (0, 0), 1.15))
    if s not in SHADE: SHADE[s] = shade_map(s)
    m = (SHADE[s] * (1 - al))[..., None]; img = img * (1 - m) + GR * m
    img = img * (VIG * (1 - LOW * {"ins": 0, "s1": 1.45, "s2": 1.35}.get(s, 1)))[..., None]
    return img


if __name__ == "__main__":
    t0 = time.time(); lim = min(B, 2336); done = 0
    fr = list(range(A, lim, STEP))
    if fr:
        vf = "scale=in_color_matrix=bt2020nc:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+lanczos,format=gbrp16le,lut3d=../work/hlg709.cube:interp=tetrahedral,format=rgb48le"
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-threads", "1", "-ss", f"{max(A / 30 - .10, 0):.4f}", "-copyts", "-i", "../src/inter.mkv", "-vf", f"select='between(t,{A / 30 - .005},{(lim - 1) / 30 + .005})'," + vf, "-fps_mode", "passthrough", "-frames:v", str(lim - A), "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
        n = A; last = None
        while n < lim:
            buf = p.stdout.read(W * H * 6)
            if len(buf) < W * H * 6: break
            if (n - A) % STEP == 0:
                im = np.frombuffer(buf, np.uint16).reshape(H, W, 3).astype(np.float32) / 65535; s = SEG[seg(n)]; g, al = process(im, n, s); last = (g, al)
                o = warp(g, n); a = np.clip(warp(al, n, cv2.INTER_LINEAR), 0, 1); o = finish(o, a, n, s)
                o8 = np.clip(o * 255 + rng.normal(0, .55, (H, W, 1)).astype(np.float32) + .5, 0, 255).astype(np.uint8)
                cv2.imwrite(f"{OUT}/{n:05d}.jpg", o8, [cv2.IMWRITE_JPEG_QUALITY, 95, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
                if n < 211: cv2.imwrite(f"../work/fg/{n:05d}.webp", np.dstack([o8, (a * 255 + .5).astype(np.uint8)]), [cv2.IMWRITE_WEBP_QUALITY, 92])
                done += 1
                if done % 40 == 0: print(n, round((time.time() - t0) / done, 2), "s/frame", flush=True)
            n += 1
        p.stdout.close(); p.terminate()
    if B > 2336:                                                  # tail for the final card: hold on the last picture
        if not fr:
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{2335 / 30 - .1:.4f}", "-copyts", "-i", "../src/inter.mkv", "-vf", f"select='between(t,{2335 / 30 - .005},{2335 / 30 + .005})',scale=in_color_matrix=bt2020nc:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+lanczos,format=gbrp16le,lut3d=../work/hlg709.cube:interp=tetrahedral,format=rgb48le", "-frames:v", "1", "-f", "rawvideo", "-"], stdout=subprocess.PIPE).stdout
            last = process(np.frombuffer(r, np.uint16).reshape(H, W, 3).astype(np.float32) / 65535, 2335, "s9")
        g, al = last
        for n in range(max(A, 2336), B, STEP):
            o = finish(warp(g, n), np.clip(warp(al, n, cv2.INTER_LINEAR), 0, 1), n, "s9"); cv2.imwrite(f"{OUT}/{n:05d}.jpg", np.clip(o * 255 + rng.normal(0, .55, (H, W, 1)) + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    print("DONE", A, B, round(time.time() - t0, 1), flush=True)
