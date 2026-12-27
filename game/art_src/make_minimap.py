"""top-down plan drawn from the collision pieces"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import map_qala as m
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull
import numpy as np
S = 24; N = 68 * S; P = lambda x, y: ((x + 32) * S, (34 - y) * S)
im = Image.new('RGBA', (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rectangle([*P(-30.9, 29.4), *P(29.4, -32.9)], fill=(58, 82, 99, 255))
for q in m.g.parts['paving']['f'] if 0 else []: pass
low, high = [], []
for V, F in m.g.cols:
    z = [v[2] for v in V]; a, b = min(z), max(z)
    if a > 1.25 or b < .30 or b - a > 30: continue
    p = np.array([(v[0], v[1]) for v in V]); 
    if np.ptp(p[:, 0]) > 55 and np.ptp(p[:, 1]) > 55: continue
    h = p[ConvexHull(p).vertices]; (high if b > 1.75 else low).append(h)
for l, c in ((low, (104, 137, 155, 255)), (high, (22, 34, 45, 255))):
    for h in l: d.polygon([P(*q) for q in h], fill=c)
for (x0, y0, x1, y1) in [(-23.6, -17.6, -9.8, -7.0), (-23.6, -4.0, -9.8, 3.6), (9.8, -17.6, 15.6, -6.0), (9.8, -3.0, 15.6, 3.5)]: d.rectangle([*P(x0, y1), *P(x1, y0)], fill=(22, 34, 45, 255))
for sx in (-1, 1):
    x0, x1 = sorted((sx * 3.2, sx * 9.4)); d.rectangle([*P(x0, -10.0), *P(x1, -16.8)], fill=(22, 34, 45, 255)); x0, x1 = sorted((sx * 2.8, sx * 4.4)); d.rectangle([*P(x0, -12.8), *P(x1, -15.0)], fill=(58, 82, 99, 255))
im = im.resize((544, 544), Image.LANCZOS); im.save(os.path.join(m.g.__class__.__module__ and os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'ui', 'minimap.png')); bg = Image.new('RGB', (544, 544), (12, 18, 26)); bg.paste(im, (0, 0), im); bg.save('/tmp/claude-0/s/327318189982/scratchpad/work/pv/mm.png'); print('minimap', len(low), len(high))
