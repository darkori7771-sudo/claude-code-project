"""Original late-afternoon panorama: haze, clouds, three mountain ranges with snow (4096x2048 equirect, Godot orientation)."""
import sys, numpy as np
from texlib import *
W, H = 4096, 2048
SUN = np.array([-0.47, 0.643, 0.60]); SUN /= np.linalg.norm(SUN)               # direction to the sun, Godot axes
def periodic(n, seed, lo, hi, beta):                                           # 1D periodic noise
    r = rng(seed); f = np.arange(n // 2 + 1); a = np.where((f >= lo) & (f <= hi), np.maximum(f, 1) ** (-beta / 2.), 0); s = np.fft.irfft(a * np.exp(2j * np.pi * r.random(len(f))), n); return s / (s.std() + 1e-9)
v = (np.arange(H) + .5) / H; u = (np.arange(W) + .5) / W
el = (np.pi / 2 - v * np.pi)[:, None]; az = (u * 2 * np.pi)[None, :]
# Godot panorama: direction x = sin(az')... EYEDIR -> uv = (atan(x, -z)/2pi , acos(y)/pi)
D = np.stack([np.cos(el) * np.sin(az), np.sin(el) * np.ones_like(az), -np.cos(el) * np.cos(az)], -1); mu = np.clip((D * SUN).sum(-1), -1, 1); h = np.clip(np.sin(el), 0, 1)
zen, mid, hor = np.array([.105, .255, .56]), np.array([.30, .50, .78]), np.array([.93, .80, .66])
t = h[..., None] * np.ones((1, W, 1)); sky = lerp(hor, mid, smooth(0, .20, t)); sky = lerp(sky, zen, smooth(.12, .95, t))
glow = np.exp(-(1 - mu) * 7)[..., None]; sky = sky + glow * np.array([.55, .36, .18]) * (.5 + .5 * (1 - t)); sky += (np.exp(-(1 - mu) * 90) * .9)[..., None] * np.array([1, .86, .62])
# soft clouds on a plane (periodic noise in a dome projection, no seam)
n = 2048; base = fbm(n, 3.5, 301, 2, 60); det = fbm(n, 2.3, 304, 8, 500); wsp = fbm(n, 2.7, 302, 2, 260, aniso=(1.0, .28)); k = 1 / (np.sin(np.maximum(el, .0)) + .16); px = (np.cos(el) * np.sin(az) * k * 250); py = (np.cos(el) * np.cos(az) * k * 250)
sm = lambda a, ox=0, oy=0: ndi.map_coordinates(a, [(py + oy) % n, (px + ox) % n], order=1, mode='wrap')
sx, sz = SUN[0], -SUN[2]; dens = lambda ox, oy: smooth(.56, .74, sm(base, ox, oy) * .80 + sm(det, ox, oy) * .20)
d = dens(0, 0); sh = sum(dens(sx * q, sz * q) for q in (10, 22, 40)) / 3; cov = d * smooth(.03, .22, np.sin(el)); lit = np.exp(-sh * 1.5) * (1 - .35 * d)
cc = lerp(np.array([.56, .60, .72]), np.array([1.10, 1.0, .88]), np.clip(lit * 1.15, 0, 1)[..., None]) + (np.exp(-(1 - mu) * 9) * (1 - d * .6))[..., None] * np.array([.35, .24, .10])
ci = (smooth(.50, .82, sm(wsp)) * .34 * smooth(.08, .40, np.sin(el)))[..., None]; sky = lerp(sky, np.array([1.0, .96, .92]), ci); sky = lerp(sky, cc, np.clip(cov * .92, 0, 1)[..., None])
# rendered snow range
M = np.load(sys.argv[1]).astype(np.float64); M = np.roll(M, 0, 1); al = M[..., 3:]; sky = np.where(al > 0, sky * (1 - al) + (M[..., :3] * .94) + 0, sky); warm = np.exp(-(1 - mu) * 2.6)[..., None] * al * .16; img = sky * (1 - warm) + warm * np.array([1.0, .80, .58])
gnd = np.array([.50, .42, .33]); img = np.where(el[..., None] < 0, lerp(np.array([.80, .70, .58]), gnd, smooth(0, .25, -np.sin(el))[..., None]) * np.ones_like(img), img)
img = np.where((el[..., None] < 0) & (al > .5), M[..., :3] * .94, img); out = np.clip(img, 0, 1.0)[:H // 2] ** (1 / 2.2); save_img(Image.fromarray((out * 255 + rng(1).random(out.shape)).clip(0, 255).astype(np.uint8)), f'{OUT}/sky'); Image.fromarray((out * 255).astype(np.uint8)).resize((1600, 800)).save('/tmp/claude-0/s/327318189982/scratchpad/work/sky.jpg')
