"""Removes armband colour that the bake left on the sleeve and the vest where the band touched them in the aiming pose.
args: rigged.blend soldier_a|soldier_b. Run it once after sold_bake.py and sold_rig.py"""
import bpy, sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw
from sold_bake import islands, nearest, MODELS
from imgio import save_img
src, name = sys.argv[1:3]; bpy.ops.wm.open_mainfile(filepath=src); o = bpy.data.objects['body']; me = o.data; G = [g.name for g in o.vertex_groups]; arm = [i for i, n in enumerate(G) if n.startswith('uarm')]; w = np.zeros((len(me.vertices), len(G)))
for v in me.vertices:
    for g in v.groups: w[v.index, g.group] = g.weight
A = np.array(Image.open(f'{MODELS}/{name}_a.webp').convert('RGBA')); B = np.array(Image.open(f'{MODELS}/{name}_n.jpg').convert('RGB')); S = A.shape[0]; c = A[..., :3].astype(float) / 255; mx, mn = c.max(-1), c.min(-1); d = np.maximum(mx - mn, 1e-6); r, g, b = c[..., 0], c[..., 1], c[..., 2]
hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60; sat = d / np.maximum(mx, 1e-3); band = (np.abs(hue - 212) < 24) & (sat > .45) & (mx > .16) if name.endswith('_b') else (np.abs(hue - 20) < 20) & (sat > .62) & (mx > .26)
lab = islands([o], S); im = Image.new('I', (S, S), 0); dr = ImageDraw.Draw(im); uv = me.uv_layers.active.data
for f in me.polygons:                                                           # the bands sit on the upper arms, everywhere else their colour is a mistake
    if w[list(f.vertices)][:, arm].sum(1).mean() > .55: dr.polygon([(uv[l].uv[0] * S, (1 - uv[l].uv[1]) * S) for l in f.loop_indices], fill=1, outline=1)
own = nd.binary_dilation(np.array(im) > 0, iterations=2) & band
bl, nb = nd.label(band & ~own & (lab > 0)); pos = np.full((nb + 1, 3), 9.); face = Image.new('I', (S, S), 0); dr = ImageDraw.Draw(face)
for f in me.polygons: dr.polygon([(uv[l].uv[0] * S, (1 - uv[l].uv[1]) * S) for l in f.loop_indices], fill=f.index + 1)
face = np.array(face); size = np.bincount(bl.ravel())
for i in np.where(size > 60)[0]:
    if i: fi = np.unique(face[bl == i]); fi = fi[fi > 0] - 1; pos[i] = np.mean([tuple(me.polygons[int(j)].center) for j in fi], 0); print('   trace', i, 'texels', size[i], 'at', np.round(pos[i], 2)) if '-v' in sys.argv else None
bones = bpy.data.objects['Armature'].data.bones; seg = [(np.array(bones[n].head_local), np.array(bones[n].tail_local)) for n in ('uarm_r', 'uarm_l')]
def away(q): return min(np.linalg.norm(q - a - np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1) * (b - a)) for a, b in seg)
touch = np.array([size[i] <= 60 or away(pos[i]) < .17 for i in range(nb + 1)])                       # only near an upper arm: the emblem on the chest has the same colour
bad = band & ~own & (lab > 0) & touch[bl]; core = nd.binary_opening(bad, iterations=1); faint = ((np.abs(hue - 212) < 26) & (sat > .30) if name.endswith('_b') else (np.abs(hue - 21) < 13) & (sat > .47)) & ~own & (lab > 0); core = nd.binary_dilation(core, iterations=16, mask=faint | core); bad = nd.binary_dilation(core, iterations=5) & ~own; iy, ix = nearest(~bad, lab); print(name, 'texels mended', int(bad.sum())); A[bad] = A[iy[bad], ix[bad]]; B[bad] = B[iy[bad], ix[bad]]
# the bands themselves: anything that is not the band's colour came from the ribs
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
E = np.array([tuple(e.vertices) for e in me.edges]); cc = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(w), len(w))), directed=False)[1]; cnt = np.bincount(cc); ring = [i for i in range(len(cnt)) if 30 <= cnt[i] <= 40 and w[cc == i][:, arm].sum(1).min() > .95]; im = Image.new('I', (S, S), 0); dr = ImageDraw.Draw(im)
for f in me.polygons:
    if cc[f.vertices[0]] in ring: dr.polygon([(uv[l].uv[0] * S, (1 - uv[l].uv[1]) * S) for l in f.loop_indices], fill=1, outline=1)
on = np.array(im) > 0; good = nd.binary_erosion(band & on, iterations=1); wrong = nd.binary_dilation(on & ~nd.binary_opening(band, iterations=1), iterations=3) & nd.binary_dilation(on, iterations=2); j = nd.distance_transform_edt(~(good & ~wrong), return_distances=False, return_indices=True); A[wrong] = A[j[0][wrong], j[1][wrong]]; B[wrong] = B[j[0][wrong], j[1][wrong]]; print(name, 'bands', len(ring), 'texels repainted', int(wrong.sum())); bad |= wrong
if bad.any(): save_img(Image.fromarray(A, 'RGBA'), f'{MODELS}/{name}_a'); save_img(Image.fromarray(B, 'RGB'), f'{MODELS}/{name}_n')
