"""Tileable procedural texture helpers (numpy only)."""
import numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
from PIL import Image
from imgio import save_img
import os
OUT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'tex')

def rng(seed): return np.random.default_rng(seed)

def fbm(n, beta=2.0, seed=0, lo=1, hi=None, aniso=(1.0, 1.0)):
    """periodic noise, spectrum 1/f^beta, frequencies lo..hi cycles per tile, normalised to 0..1"""
    r = rng(seed); hi = hi or n // 2
    fy = np.fft.fftfreq(n)[:, None] * n * aniso[1]; fx = np.fft.rfftfreq(n)[None, :] * n * aniso[0]
    f = np.sqrt(fx * fx + fy * fy); f[0, 0] = 1
    amp = f ** (-beta / 2.0); amp[(f < lo) | (f > hi)] = 0; amp[0, 0] = 0
    ph = np.exp(2j * np.pi * r.random(amp.shape))
    a = np.fft.irfft2(amp * ph, s=(n, n)); a -= a.mean(); a /= a.std() + 1e-9
    return np.clip(a / 6 + 0.5, 0, 1)

def grid(n):
    y, x = np.mgrid[0:n, 0:n]; return (x + .5) / n, (y + .5) / n

def worley(n, cells, seed=0, k=2, jitter=1.0):
    """periodic Voronoi: returns (d1, d2, id)"""
    r = rng(seed); g = np.arange(cells)
    gx, gy = np.meshgrid(g, g); p = np.stack([gx.ravel(), gy.ravel()], 1) + .5 + (r.random((cells * cells, 2)) - .5) * jitter
    p = (p / cells) % 1.0
    x, y = grid(n); t = cKDTree(p, boxsize=1.0)
    d, i = t.query(np.stack([x.ravel(), y.ravel()], 1), k=k, workers=1)
    return d[:, 0].reshape(n, n) * cells, d[:, 1].reshape(n, n) * cells, i[:, 0].reshape(n, n)

def smooth(a, b, x): t = np.clip((x - a) / (b - a + 1e-9), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def blur(a, s): return ndi.gaussian_filter(a, s, mode='wrap')
def warp(a, dx, dy):
    n = a.shape[0]; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    return ndi.map_coordinates(a, [yy + dy, xx + dx], order=1, mode='wrap')
def col(*c): return np.array(c, dtype=np.float64) / 255.0
def ramp(t, stops):
    """t 0..1 -> colour through stops [(pos, rgb)]"""
    p = [s[0] for s in stops]; c = np.array([s[1] for s in stops])
    return np.stack([np.interp(t, p, c[:, i]) for i in range(3)], -1)

def normal_from_height(h, strength, metres=1.0):
    """h in metres, tile size in metres; OpenGL convention"""
    n = h.shape[0]; px = metres / n
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px); dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px)
    nx, ny, nz = -dx * strength, dy * strength, np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz); return nx / l, ny / l, nz / l

def cavity(h, sig, gain):
    return np.clip(1.0 + (h - blur(h, sig)) * gain, 0, 1)

def save(name, albedo, rough, h, metres, nstr=1.0, ao=None, size=None):
    os.makedirs(OUT, exist_ok=True)
    nx, ny, nz = normal_from_height(h, nstr, metres)
    if ao is None: ao = np.ones_like(h)
    a = np.dstack([np.clip(albedo, 0, 1), np.clip(rough, 0.03, 1)])
    b = np.dstack([nx * .5 + .5, ny * .5 + .5, np.clip(ao, 0, 1)])
    A = Image.fromarray((a * 255 + .5).astype(np.uint8), 'RGBA'); B = Image.fromarray((b * 255 + .5).astype(np.uint8), 'RGB')
    if size: A = A.resize((size, size), Image.LANCZOS); B = B.resize((size, size), Image.LANCZOS)
    save_img(A, f'{OUT}/{name}_a'); save_img(B, f'{OUT}/{name}_n'); print(name, flush=True)
