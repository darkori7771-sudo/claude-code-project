"""Stage 3 of a soldier: transfers the detailed model onto the light one (colour, roughness, normals, occlusion).
args: gear.blend out.blend name [size] [samples]. Results: assets/models/<name>_a.webp, <name>_n.jpg and out.blend with one mesh `body`"""
import bpy, bmesh, sys, os, math, pickle, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as nd
from PIL import Image
import matlib as M, cloth as cl
from gearkit import co, setco, tris, join
from imgio import save_img
MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'models')
SOFT = ('head', 'hand_r', 'hand_l', 'shirt', 'pants', 'gaiter', 'scarf', 'sleeve_r', 'sleeve_l'); KIND = dict(head=.5, eye_r=1, eye_l=1, glasses=1, helmet=0, boot_r=0, boot_l=0, knee_r=0, holster=0)
def unwrap(parts, size, margin=5):
    for p in parts:
        o = p['lo']; me = o.data; [me.uv_layers.remove(u) for u in list(me.uv_layers)]; me.uv_layers.new(name='UVMap'); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges); bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); P = co(o); soft = p['name'] in SOFT
        if soft: setco(o, cl.lap(P.copy(), [tuple(f.vertices) for f in me.polygons], 10))                                     # islands follow the big shapes, not the creases
        cl.active(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(70 if soft else 62), island_margin=0, correct_aspect=False); bpy.ops.object.mode_set(mode='OBJECT')
        if soft: setco(o, P)
        else: me.set_sharp_from_angle(angle=math.radians(48))
    L = [p['lo'] for p in parts]; edit(L); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    for p in parts: u = p['lo'].data.uv_layers['UVMap'].data; a = np.empty(len(u) * 2, np.float32); u.foreach_get('uv', a); a *= p['uv']; u.foreach_set('uv', a)
    edit(L); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='ADD', margin=margin / size, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT'); used = 0
    for o in L:
        u = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers['UVMap'].data.foreach_get('uv', u); u = u.reshape(-1, 3, 2); used += np.abs(np.cross(np.c_[u[:, 1] - u[:, 0], np.zeros(len(u))], np.c_[u[:, 2] - u[:, 0], np.zeros(len(u))])[:, 2]).sum() / 2
    print('atlas use %.0f%%' % (used * 100), flush=True)
def edit(L): bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
def srgb(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
def islands(objs, size):
    """texel -> number of the UV island it belongs to (0 outside)"""
    lab = np.zeros((size, size), np.int32); base = 0
    for o in objs:
        me = o.data; n = len(me.loops); uv = np.empty(n * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); vi = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', vi); key = np.c_[vi, np.round(uv * 65536)].astype(np.int64); _, k = np.unique(key, axis=0, return_inverse=True); k = k.ravel(); F = [tuple(p.loop_indices) for p in me.polygons]
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; a = np.concatenate([[k[f[i]] for i in range(len(f))] for f in F]); b = np.concatenate([[k[f[(i + 1) % len(f)]] for i in range(len(f))] for f in F]); m = k.max() + 1; nc, c = connected_components(coo_matrix((np.ones(len(a), np.int8), (a, b)), shape=(m, m)), directed=False); P = uv * size
        for f in F:
            id_ = base + 1 + c[k[f[0]]]
            for j in range(1, len(f) - 1):
                A, B, C = P[f[0]], P[f[j]], P[f[j + 1]]; d = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
                if abs(d) < 1e-9: continue
                x0, x1 = max(0, int(min(A[0], B[0], C[0]) - 1)), min(size - 1, int(max(A[0], B[0], C[0]) + 1)); y0, y1 = max(0, int(min(A[1], B[1], C[1]) - 1)), min(size - 1, int(max(A[1], B[1], C[1]) + 1)); X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); u = ((X - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (Y - A[1])) / d; v = ((B[0] - A[0]) * (Y - A[1]) - (X - A[0]) * (B[1] - A[1])) / d; e = .75 / max(abs(d) ** .5, 1); q = (u > -e) & (v > -e) & (u + v < 1 + e); sub = lab[y0:y1 + 1, x0:x1 + 1]; sub[q & (sub == 0)] = id_
        base += nc
    return lab[::-1]
def nearest(ok, lab):
    """for every texel the baked texel to copy: inside an island never across its border, in the gutter the closest island"""
    size = ok.shape[0]; iy, ix = np.mgrid[0:size, 0:size]; bad = ~ok & (lab > 0); done = ok & (lab > 0)
    for l, sl in enumerate(nd.find_objects(lab), 1):
        if sl is None or not bad[sl][lab[sl] == l].any(): continue
        g = ok[sl] & (lab[sl] == l)
        if g.sum() < 3: continue
        w = bad[sl] & (lab[sl] == l); j = nd.distance_transform_edt(~g, return_distances=False, return_indices=True); iy[sl][w] = (j[0] + sl[0].start)[w]; ix[sl][w] = (j[1] + sl[1].start)[w]; done[sl] |= w
    j = nd.distance_transform_edt(~done, return_distances=False, return_indices=True); return iy[j[0], j[1]], ix[j[0], j[1]]
def grade(c, name):
    """lifts the darkest cloth and metal: phone screens in daylight swallow anything below 3 percent"""
    k, p = (.93, .90) if name == 'soldier_a' else (.843, .785); L = np.maximum(c @ np.array([.2126, .7152, .0722]), 1e-4); o = c * (k * L ** p / L)[..., None]; L2 = k * L ** p; g, w = (1.35, .075) if name == 'vm_arms' else ((.75, .06) if name.startswith('w_') else (0, 1))      # hands and weapons fill the screen: their shadows need more light
    return np.clip(o * (1 + g * np.exp(-L2 / w))[..., None], 0, 1)
def run(parts, groups, size, spp, name):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.render.use_persistent_data = True; sc.world = sc.world or bpy.data.worlds.new('w'); bk = bpy.data.materials.new('BK'); bk.use_nodes = True; tn = bk.node_tree.nodes.new('ShaderNodeTexImage'); bk.node_tree.nodes.active = tn; tn.select = True; tmp = {}; high = {}; by = {p['name']: p for p in parts}
    for g, (names, cage) in groups.items():
        L = []
        for n in names: o = by[n]['lo'].copy(); o.data = by[n]['lo'].data.copy(); cl.link(o); o.vertex_groups.clear(); L.append(o)
        t = join(L, 'tmp_' + g); t.data.materials.clear(); t.data.materials.append(bk); t.data.polygons.foreach_set('material_index', [0] * len(t.data.polygons)); tmp[g] = t; t.hide_render = True; high[g] = join([h for n in names for h in by[n]['hi']], 'high_' + g)                 # one object: Blender searches every selected object for every texel
    for p in parts: p['lo'].hide_render = True
    mats = {s.material for h in high.values() for s in h.material_slots if s.material}; res = {}
    for ps, n in (('alb', spp), ('orm', spp * 2), ('nrm', max(4, spp // 2))):
        t0 = time.time(); im = bpy.data.images.new(ps, size, size, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'; px = np.zeros(size * size * 4, np.float32); px[0::4] = -9; im.pixels.foreach_set(px); im.update(); tn.image = im; [M.show(m, ps) for m in mats]; sc.cycles.samples = n
        for g, (names, cage) in groups.items():
            bpy.ops.object.select_all(action='DESELECT'); a = tmp[g]; a.hide_render = False; high[g].select_set(True); a.select_set(True); bpy.context.view_layer.objects.active = a
            bpy.ops.object.bake(type='NORMAL' if ps == 'nrm' else 'EMIT', use_selected_to_active=True, cage_extrusion=cage, max_ray_distance=cage * 2.4, margin=0, use_clear=False); a.hide_render = True
        px = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(px); res[ps] = px.reshape(size, size, 4)[::-1, :, :3].copy(); bpy.data.images.remove(im); print(ps, round(time.time() - t0, 1), 's', flush=True)
    [M.show(m, 'view') for m in mats]; n = res['nrm']; ok = (res['alb'][..., 0] > -1) & (n[..., 0] > -1) & (res['orm'][..., 0] > -1) & (n[..., 2] > .30) & (res['orm'][..., 0] > .005); miss = 1 - ok.mean(); ix = nearest(ok, islands(list(tmp.values()), size))
    for k in res: res[k] = res[k][ix[0], ix[1]]                                 # gaps and gutters take the nearest baked texel
    ao = nd.gaussian_filter(res['orm'][..., 1], .9); n = res['nrm'] * 2 - 1; n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6); n = n * .5 + .5
    A = np.dstack([srgb(grade(np.clip(res['alb'], 0, 1), name)), np.clip(res['orm'][..., 0], .04, 1)]); B = np.dstack([n[..., 0], n[..., 1], np.clip(ao, 0, 1)]); save_img(Image.fromarray((A * 255 + .5).astype(np.uint8), 'RGBA'), f'{MODELS}/{name}_a'); save_img(Image.fromarray((np.clip(B, 0, 1) * 255 + .5).astype(np.uint8), 'RGB'), f'{MODELS}/{name}_n'); print('empty texels %.0f%%' % (miss * 100)); [bpy.data.objects.remove(t) for t in tmp.values()]
def colours(parts):
    """vertex colour: R metal, G glow, B kind of surface (.5 skin, .75 cloth, 1 glass)"""
    for p in parts: me = p['lo'].data; [me.color_attributes.remove(a) for a in list(me.color_attributes)]; ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); c = np.zeros((len(me.loops), 4), np.float32); c[:, 2] = KIND.get(p['name'], .75); c[:, 3] = 1; ca.data.foreach_set('color', c.ravel()); me.color_attributes.active_color = ca; [me.attributes.remove(me.attributes[n]) for n in ('rest', 'mask', 'beard', 'brow', 'hair', 'lip', 'red', 'oily', 'wv', 'gz') if n in me.attributes]
def cull(o, f):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); lay = bm.verts.layers.float_vector.get('rest'); d = [q for q in bm.faces if all(f(v[lay]) for v in q.verts)]; bmesh.ops.delete(bm, geom=d, context='FACES'); bm.to_mesh(o.data); bm.free(); return len(d)
if __name__ == '__main__':
    src, out, name = sys.argv[1:4]; size = int(sys.argv[4]) if len(sys.argv) > 4 else 2048; spp = int(sys.argv[5]) if len(sys.argv) > 5 else 8; t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=src); O = bpy.data.objects; parts = [dict(name=a, hi=[O[h] for h in b], lo=O[c], uv=u, cage=g) for a, b, c, u, g in pickle.load(open(src.replace('.blend', '.pkl'), 'rb'))]; L = pickle.load(open(src.replace('.blend', '.lm'), 'rb'))
    if name.endswith('_b'): parts = [p for p in parts if not p['name'].startswith('eye')]
    hd = next(p for p in parts if p['name'] == 'head'); print('hidden skin removed:', cull(hd['lo'], lambda r: r[2] > L['ez'] + .058 or r[2] < L['mz'] - .100 or (r[2] < L['mz'] - .072 and r[1] < .095)))
    unwrap(parts, size); N = [p['name'] for p in parts]; hn = [n for n in N if n in ('hand_r', 'hand_l')]; near = [n for n in N if n in ('chin', 'glasses')]; ey = [n for n in N if n.startswith('eye')]; G = dict(main=([n for n in N if n not in near + ey + hn + ['head']], .012), hand_r=(['hand_r'], .0042), hand_l=(['hand_l'], .0042), head=(['head'], .007)); G.update({'near': (near, .006)} if near else {}); G.update({'eye': (ey, .003)} if ey else {})
    run(parts, G, size, spp, name); colours(parts); lo = join([p['lo'] for p in parts], 'body'); lo.data.materials.clear(); lo.data.materials.append(bpy.data.materials.new('B_' + name)); lo.data.polygons.foreach_set('material_index', [0] * len(lo.data.polygons)); lo.hide_render = False
    for o in list(bpy.data.objects):
        if o is not lo: bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=out); print('BAKED', name, tris(lo), 'tris', round(time.time() - t0), 's')
