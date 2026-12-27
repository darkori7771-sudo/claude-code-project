"""baked light + geometry -> glb and lightmap textures. args: qala_uv.blend bake_dir"""
import bpy, sys, os, math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
here = os.path.dirname(os.path.abspath(__file__)); AS = os.path.join(here, '..', 'assets', 'map'); os.makedirs(AS, exist_ok=True); bk = sys.argv[2]; RANGE = 2.5; SUNV = 4.2 / math.pi
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); sc = bpy.context.scene
def denoise(rgb, name):
    """OIDN through the compositor-free cycles denoiser is not exposed for bakes: edge-aware median + bilateral on the lightmap"""
    a = rgb.copy(); 
    for i in range(3): m = ndi.median_filter(a[..., i], 3); d = np.abs(a[..., i] - m); a[..., i] = np.where(d > .25 * m + .02, m, a[..., i])
    lum = a.mean(-1); out = np.zeros_like(a); w = np.zeros(lum.shape)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            s = np.roll(np.roll(a, dy, 0), dx, 1); sl = np.roll(np.roll(lum, dy, 0), dx, 1); g = np.exp(-(dx * dx + dy * dy) / 3.2 - ((sl - lum) / (.10 * lum + .03)) ** 2); out += s * g[..., None]; w += g
    return out / w[..., None]
for n in ('lmW', 'lmE'):
    ind = sum(np.load(f'{bk}/{n}_{p}.npy')[..., :3] for p in ('sky', 'sunind', 'xlamp')); d = np.load(f'{bk}/{n}_sundir.npy')[..., 1] / (SUNV * .86); ind = denoise(np.nan_to_num(ind), n)
    im = np.dstack([np.sqrt(np.clip(ind / RANGE, 0, 1)), np.clip(d, 0, 1)])[::-1]; Image.fromarray((im * 255 + .5).astype(np.uint8), 'RGBA').save(f'{AS}/{n}.webp', quality=96, method=5, exact=True); print(n, im.shape, 'indirect mean', ind.mean().round(3), 'p99', np.percentile(ind, 99).round(2))
pr = sum(np.load(f'{bk}/probe_{p}.npy')[..., :3] for p in ('sky', 'sunind', 'xlamp')); pd = np.load(f'{bk}/probe_sundir.npy')[..., 1] / (SUNV * .86 * .643); ok = (pr.mean(-1) > .012).astype(np.float64)
g1 = lambda a: ndi.gaussian_filter(a, 1.6); fl = np.stack([g1(pr[..., i] * ok) / np.maximum(g1(ok), 1e-3) for i in range(3)], -1); fd = g1(pd * ok) / np.maximum(g1(ok), 1e-3); pr = np.where(ok[..., None] > 0, pr, fl); pd = np.where(ok > 0, pd, fd); pr = np.stack([ndi.gaussian_filter(pr[..., i], .7) for i in range(3)], -1)
Image.fromarray((np.dstack([np.sqrt(np.clip(pr / RANGE, 0, 1)), np.clip(pd, 0, 1)])[::-1] * 255 + .5).astype(np.uint8), 'RGBA').save(f'{AS}/probe.png'); print('probe', pr.mean().round(3), 'solid cells', int((ok == 0).sum()))
def setcol(o, C):
    me = o.data
    for a in list(me.color_attributes): me.color_attributes.remove(a)
    a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); C = np.clip(np.concatenate([C, np.ones((len(C), 1))], 1), 0, 1).astype(np.float32); a.data.foreach_set('color', C.ravel()); me.color_attributes.active_color = a; me.color_attributes.render_color_index = 0
def getcol(o): a = o.data.color_attributes['Col']; r = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', r); return r.reshape(-1, 4)[:, :3]
for n in ('lmW', 'lmE', 'water'): o = bpy.data.objects[n]; setcol(o, getcol(o) * .5)
for n in ('plain', 'burlap', 'metal'):
    o = bpy.data.objects[n]; L = sum(np.nan_to_num(np.load(f'{bk}/{n}_{p}.npy')) for p in ('sky', 'sunind', 'sundir', 'xlamp')); setcol(o, np.sqrt(np.clip(getcol(o) * L / RANGE, 0, 1)))
o = bpy.data.objects['leaves']; setcol(o, np.sqrt(np.clip(getcol(o) / RANGE, 0, 1))); o = bpy.data.objects['emit']; setcol(o, getcol(o))
# split by material and by 16 m cells
def sel(l): bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in l]; bpy.context.view_layer.objects.active = l[0]
out = []
for n in ('lmW', 'lmE'):
    o = bpy.data.objects[n]; sel([o]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
    for x in list(bpy.context.selected_objects):
        mi = x.data.polygons[0].material_index; mt = x.data.materials[mi]; x.data.materials.clear(); x.data.materials.append(mt); x.data.polygons.foreach_set('material_index', [0] * len(x.data.polygons)); x.name = f'{n}__{mt.name.split(".")[0]}'; out.append(x)
out += [bpy.data.objects[n] for n in ('plain', 'burlap', 'metal', 'leaves', 'emit', 'water')]
fin = []
for o in out:
    base = o.name; mats = o.data.materials[0].name.split('.')[0]; C = np.empty(len(o.data.polygons) * 3, np.float32); o.data.polygons.foreach_get('center', C); C = C.reshape(-1, 3); cell = (np.floor((C[:, 0] + 32) / 16.1).astype(int) * 10 + np.floor((C[:, 1] + 34) / 16.1).astype(int)); u, cnt = np.unique(cell, return_counts=True)
    if len(o.data.polygons) < 500 or len(u) == 1: o.name = f'{base}__c'; fin.append(o); continue
    for k in u[:-1]:
        C = np.empty(len(o.data.polygons) * 3, np.float32); o.data.polygons.foreach_get('center', C); C = C.reshape(-1, 3); cl = np.floor((C[:, 0] + 32) / 16.1).astype(int) * 10 + np.floor((C[:, 1] + 34) / 16.1).astype(int); sel([o]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT'); o.data.polygons.foreach_set('select', cl == k); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT'); x = [q for q in bpy.context.selected_objects if q != o][0]; x.name = f'{base}__{k}'; fin.append(x)
    o.name = f'{base}__{u[-1]}'; fin.append(o)
for m in bpy.data.materials:                                                    # names only, textures are assigned in the engine
    nt = m.node_tree
    if nt: [nt.nodes.remove(x) for x in list(nt.nodes) if x.type in ('TEX_IMAGE',)]
col = bpy.data.objects['world-colonly']; occ = bpy.data.objects['occ']; sel(fin + [col, occ]); bpy.ops.export_scene.gltf(filepath=f'{AS}/qala.glb', use_selection=True, export_format='GLB', export_normals=True, export_tangents=False, export_texcoords=True, export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_yup=True, export_apply=False, export_lights=False, export_cameras=False)
print('meshes', len(fin), 'glb', round(os.path.getsize(f'{AS}/qala.glb') / 1e6, 2), 'MB')
