"""Alpha textures: plane-tree leaf clusters, site letters, banners, mountains sky is separate"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from texlib import *
def leaves(n=1024, ss=2):
    r = random.Random(5); N = n * ss; im = Image.new('RGBA', (N, N), (70, 88, 34, 0)); c = N // 2
    def leaf(cx, cy, a, s, colr):
        pts = []                                        # five-lobed chinar leaf
        for i in range(61):
            t = i / 60 * 2 * math.pi; lob = .55 + .45 * abs(math.cos(2.5 * (t - math.pi / 2))) ** .8; lob *= (.62 + .38 * (.5 + .5 * math.sin(t))); lob *= 1 + .06 * math.sin(t * 17)
            pts.append((lob * math.cos(t), lob * math.sin(t)))
        T = lambda x, y: (cx + s * (x * math.cos(a) - y * math.sin(a)), cy - s * (x * math.sin(a) + y * math.cos(a)))
        lay = Image.new('RGBA', (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); sh = tuple(int(v * .42) for v in colr); d.polygon([T(x * 1.04, y * 1.04) for x, y in pts], fill=(*sh, 255)); d.polygon([T(x, y) for x, y in pts], fill=(*colr, 255))
        d.polygon([T(x, y) for x, y in pts if x >= 0], fill=(*[min(255, int(v * 1.13)) for v in colr], 255)); v = tuple(min(255, int(q * 1.38)) for q in colr)
        for k in (-1.0, -.5, 0, .5, 1.0): b = math.pi / 2 + k; d.line([T(0, -.45), T(.82 * math.cos(b), .82 * math.sin(b))], fill=(*v, 255), width=max(2, int(s * .035)))
        d.line([T(0, -.45), T(0, -1.05)], fill=(118, 96, 48, 255), width=max(2, int(s * .05))); im.alpha_composite(lay)
    for q in range(4):
        ox, oy = (q % 2) * c, (1 - q // 2) * c; dr = ImageDraw.Draw(im); cx, cy = ox + c / 2, oy + c / 2
        for k in range(5): a = k * 1.256 + r.uniform(-.3, .3); dr.line([(cx, cy), (cx + c * .33 * math.cos(a), cy + c * .33 * math.sin(a))], fill=(84, 62, 38, 255), width=int(N * .004))
        for i in range(24):
            t = i / 24; rad = c * .37 * math.sqrt(1 - t) * r.uniform(.8, 1.05); a = r.uniform(0, 6.283); s = c * r.uniform(.085, .125); x = min(max(cx + rad * math.cos(a), ox + s * 1.15), ox + c - s * 1.15); y = min(max(cy + rad * math.sin(a), oy + s * 1.15), oy + c - s * 1.15)
            g = .52 + .55 * t + r.uniform(-.08, .08); base = r.choice([(104, 132, 44), (118, 140, 48), (92, 122, 42), (140, 146, 52), (168, 142, 48)] if q == 3 else [(96, 128, 42), (110, 138, 46), (86, 116, 40), (124, 144, 52)]); leaf(x, y, r.uniform(0, 6.283), s, tuple(int(min(255, v * g)) for v in base))
    im = im.resize((n, n), Image.LANCZOS); a = np.asarray(im).astype(np.float32); al = a[..., 3:] / 255; rgb = a[..., :3]
    bl = np.asarray(Image.fromarray((np.dstack([rgb * al, al * 255])).astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(14))).astype(np.float32); fill = np.where(bl[..., 3:] > 2, bl[..., :3] / np.maximum(bl[..., 3:] / 255, 1e-3), 70); out = np.where(al > .5, rgb, np.clip(fill, 0, 255) * (1 - al) + rgb * al)
    save_img(Image.fromarray(np.dstack([out, al * 255]).astype(np.uint8), 'RGBA'), f'{OUT}/leaves_a'); print('leaves')
def font(sz):
    import glob
    for p in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'] + glob.glob('/usr/share/fonts/**/*Bold*.ttf', recursive=True):
        try: return ImageFont.truetype(p, sz)
        except Exception: pass
def marks(n=512):
    f = font(int(n * .56)); gr = fbm(n, 1.7, 201, 4, 200) * .6 + fbm(n, 2.2, 202, 1, 20) * .4
    for L in 'AB':
        im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im); m = n * .03; d.ellipse([m, m, n - m, n - m], fill=255); d.ellipse([m + n * .055, m + n * .055, n - m - n * .055, n - m - n * .055], fill=0); d.text((n / 2, n / 2), L, 255, font=f, anchor='mm')
        for k in range(4): a = k * math.pi / 2 + math.pi / 4; d.line([(n / 2 + n * .33 * math.cos(a), n / 2 + n * .33 * math.sin(a)), (n / 2 + n * .43 * math.cos(a), n / 2 + n * .43 * math.sin(a))], 255, int(n * .05))
        a = np.asarray(im) / 255. * smooth(.40, .50, gr) * .92; c = np.ones((n, n, 3)) * np.array([.86, .20, .08]) * (.8 + .4 * gr[..., None]); save_img(Image.fromarray((np.dstack([np.clip(c, 0, 1), a]) * 255).astype(np.uint8), 'RGBA'), f'{OUT}/decal{L}_a')
        # banner: turquoise cloth with gold border, letter in ivory
        W, H = 512, 1024; b = Image.new('RGB', (W, H), (16, 92, 104)); d = ImageDraw.Draw(b)
        for i, cc in [(14, (212, 162, 60)), (26, (12, 58, 74)), (38, (212, 162, 60)), (44, (16, 92, 104))]: d.rectangle([i, i, W - i, H - i], fill=cc)
        cx, cy = W / 2, H * .40
        for rad, cc in [(168, (212, 162, 60)), (156, (12, 48, 66))]:
            p = []
            for k in range(16): a = math.pi / 8 * k + math.pi / 16; rr = rad if k % 2 == 0 else rad * .80; p.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
            d.polygon(p, fill=cc)
        d.text((cx, cy), L, (244, 234, 208), font=font(210), anchor='mm')
        for k in range(5): y = H * .68 + k * 50; d.polygon([(cx, y - 20), (cx + 44, y), (cx, y + 20), (cx - 44, y)], fill=(212, 162, 60) if k % 2 == 0 else (190, 48, 40))
        a = np.asarray(b) / 255.; x = np.arange(W)[None, :] / W; fold = .86 + .16 * np.sin(x * 6.283 * 2.5 + np.arange(H)[:, None] / H * 2) ; w = .94 + .06 * np.sin(np.arange(W)[None, :] * 1.6) * np.sin(np.arange(H)[:, None] * 1.6); a = a * (fold * w)[..., None]
        save_img(Image.fromarray((np.clip(np.dstack([a, np.ones((H, W)) * .85]), 0, 1) * 255).astype(np.uint8), 'RGBA'), f'{OUT}/ban{L}_a')
    print('marks')
leaves(); marks()
