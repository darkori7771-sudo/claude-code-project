"""Stage 4 of a soldier: skeleton, weights, all animations, export. args: baked.blend a|b"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, math
from mathutils import Matrix
import numpy as np
import rigkit as rk
from sold_cloth import Body
from gearkit import tris
MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'models')
src, k = sys.argv[1:3]; bpy.ops.wm.open_mainfile(filepath=src); o = bpy.data.objects['body']; B = Body(k); R = B.R; names = [b[0] for b in R.B]
def tuck_gaiter():
    """lets the neck gaiter go on for 6 cm below the collar: a straightened neck would open a gap there"""
    bm = bmesh.new(); bm.from_mesh(o.data); dl = bm.verts.layers.deform.verify(); ul = bm.loops.layers.uv['UVMap']; cl = bm.loops.layers.float_color['Col']; gi = {g.name: g.index for g in o.vertex_groups}; down = (R.W['chest'][1] - R.W['neck'][1]).normalized(); nk = R.W['neck'][1]
    left = {e for e in bm.edges if e.is_boundary and all((v.co - nk).length < .16 for v in e.verts)}; best = None
    while left:
        e = left.pop(); L = [e]; st = list(e.verts)
        while st:
            for q in st.pop().link_edges:
                if q in left: left.discard(q); L.append(q); st += list(q.verts)
        V = {v for q in L for v in q.verts}; m = lambda n: sum(v[dl].get(gi[n], 0) for v in V) / len(V)
        if len(L) > 35 and m('pin') < .01 and m('head') < .25 and m('chest') > .25 and m('neck') > .2: best = L, V
    if not best: print('no gaiter edge'); return
    L, V = best; ring = {}
    for v in V:
        n1, n2 = bm.verts.new(v.co + down * .015), bm.verts.new(v.co + down * .060); n1[dl][gi['chest']] = .75; n1[dl][gi['neck']] = .25; n2[dl][gi['chest']] = 1.0; ring[v] = (v, n1, n2)
    for e in L:
        l = e.link_loops[0]; a, b, c = l, l.link_loop_next, l.link_loop_prev; va, vb = ring[a.vert], ring[b.vert]; ua, ub, uc = a[ul].uv.copy(), b[ul].uv.copy(), c[ul].uv.copy()
        for i in (0, 1):
            f = bm.faces.new((vb[i], va[i], va[i + 1], vb[i + 1])); f.smooth = True
            for q, u in zip(f.loops, (ub.lerp(uc, .35 * i), ua.lerp(uc, .35 * i), ua.lerp(uc, .35 * i + .35), ub.lerp(uc, .35 * i + .35))): q[ul].uv = u; q[cl] = a[cl]
    bm.to_mesh(o.data); bm.free(); o.data.update(); print('gaiter tucked in', len(L), 'edges')
def fit_bands():
    """the armband was wrapped around the arm in the aiming pose, where the right arm rests against the ribs: there the ring went around the ribs as well"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    V = o.data.vertices; Q = np.array([v.co[:] for v in V]); N = np.array([v.normal[:] for v in V]); n = len(Q); E = np.array([e.vertices[:] for e in o.data.edges]); c = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)), directed=False)[1]; cnt = np.bincount(c)
    for S in 'rl':
        gi = o.vertex_groups['uarm_' + S].index; ua = np.array([sum(g.weight for g in v.groups if g.group == gi) for v in V]); shirt = np.argmax(np.bincount(c, ua)); band = [i for i in range(len(cnt)) if 30 <= cnt[i] <= 40 and ua[c == i].min() > .95]; assert len(band) == 1, band
        sh, el = (np.array(R.W[b + '_' + S][1]) for b in ('uarm', 'farm')); L = np.linalg.norm(el - sh); ax = (el - sh) / L; e1 = np.cross(ax, (0, 0, 1)); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, ax); q = Q - sh; t = q @ ax / L; rad = q - np.outer(q @ ax, ax); r = np.linalg.norm(rad, axis=1); an = np.degrees(np.arctan2(rad @ e2, rad @ e1)); out = (rad * N).sum(1) / np.maximum(r, 1e-6); moved = 0
        for v in np.where(c == band[0])[0]:
            nb = (c == shirt) & (np.abs(t - t[v]) < .13) & (np.abs((an - an[v] + 180) % 360 - 180) < 26) & (out > .2) & (r < .10)
            if nb.sum() < 2: continue
            lim = np.percentile(r[nb], 90) + .005
            if r[v] > lim + .004: V[v].co = Q[v] - rad[v] * (1 - lim / r[v]); moved += 1
        print('armband', S, 'points pulled to the sleeve', moved)
    o.data.update()
if k == 'b': tuck_gaiter()
fit_bands()
W = np.zeros((len(o.data.vertices), len(names)), np.float32); gn = {g.index: g.name for g in o.vertex_groups}
for v in o.data.vertices:
    for g in v.groups:
        if gn[g.group] in names: W[v.index, names.index(gn[g.group])] += g.weight
lost = W.sum(1) < .05; P = np.array([v.co[:] for v in o.data.vertices])
if lost.any(): ok = np.where(~lost)[0]; print('unweighted', int(lost.sum())); W[lost] = [W[ok[np.argmin(((P[ok] - p) ** 2).sum(1))]] for p in P[lost]]
def sleeves():
    """in the aiming pose the sleeves touch the ribs and some of their points were tied to the chest: they would hang there when the arm moves away"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    n = len(P); E = np.array([e.vertices[:] for e in o.data.edges]); c = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)), directed=False)[1]; arm = W[:, names.index('uarm_r')] + W[:, names.index('uarm_l')]; shirt = c == np.argmax(np.bincount(c, arm)); N = np.array([v.normal[:] for v in o.data.vertices]); near = np.zeros(n, bool); fixed = 0
    for S in 'rl':
        sh, el, wr = (np.array(R.W[b + '_' + S][1]) for b in ('uarm', 'farm', 'hand')); ax = (el - sh) / np.linalg.norm(el - sh); L = np.linalg.norm(el - sh); q = P - sh; t = q @ ax / L; rad = q - np.outer(q @ ax, ax); r = np.linalg.norm(rad, axis=1); out = (rad * N).sum(1) / np.maximum(r, 1e-6)
        u = np.clip((t - .22) / .16, 0, 1); i = shirt & (r < .088) & (t > .22) & (t < 1.05) & (out > .15); ju, jf = names.index('uarm_' + S), names.index('farm_' + S); other = W[i].sum(1) - W[i, ju] - W[i, jf]; keep = np.zeros((int(i.sum()), W.shape[1]), W.dtype); keep[:] = W[i] * (1 - u[i])[:, None]; keep[:, ju] = W[i, ju] + other * u[i]; keep[:, jf] = W[i, jf]; fixed += int((other * u[i] > .1).sum()); W[i] = keep; near |= shirt & (r < .15) & (t > -.05) & (t < 1.35)
    ln = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); w = 1 / (ln + .006); A = coo_matrix((np.r_[w, w], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr(); d = np.asarray(A.sum(1)).ravel(); d[d == 0] = 1
    for _ in range(5): M = A @ W / d[:, None]; W[near] = .45 * W[near] + .55 * M[near]
    print('sleeve points freed from the chest', fixed)
W /= W.sum(1, keepdims=True); sleeves()
for S in 'rl':                                                                 # knee pads: the lower half follows the shin, the upper strap the thigh
    js, jt = names.index('shin_' + S), names.index('thigh_' + S); q = (np.c_[P, np.ones(len(P))] @ np.array(B.D['shin_' + S].inverted()).T)[:, :3]; z = q[:, 2] - R.J['calf_' + S][0][2]; i = (W[:, js] > .9985 * W.sum(1)) & (z > -.10); t = np.clip((z + .005) / .055, 0, 1); t = t * t * (3 - 2 * t); W[i, jt], W[i, js] = t[i], 1 - t[i]; print('knee', S, int(i.sum()))
s = np.sort(W, 1)[:, -4][:, None]; W = np.where(W >= s, W, 0); W /= W.sum(1, keepdims=True); o.vertex_groups.clear()
for j, n in enumerate(names):
    g = o.vertex_groups.new(name=n)
    for i in np.where(W[:, j] > .004)[0]: g.add([int(i)], float(W[i, j]), 'REPLACE')
ao = R.armature(); o.parent = ao; md = o.modifiers.new('Armature', 'ARMATURE'); md.object = ao; sc = bpy.context.scene; sc.render.fps = 30; ao.animation_data_create(); acts = []
IB = np.array([np.array(R.bind[n].inverted()) for n in names]); PH = np.c_[P, np.ones(len(P))]
def grounded(PMs):
    """the simulated body rests on its real surface: lifts or lowers every frame so that cloth and gear touch the floor"""
    lo = []
    for PM in PMs: M = np.array([np.array(PM[n])[2] for n in names]); MM = np.einsum('bj,bjk->bk', M, IB); lo.append(((PH @ MM.T) * W).sum(1).min())
    lo = np.array(lo); c = np.clip(-lo - .012, -.07, 1); c[:4] = np.maximum(c[:4], 0); from scipy.ndimage import gaussian_filter1d as gf; s = np.maximum(gf(c, 1.6, mode='nearest'), -lo - .016); print('   floor', np.round(lo[::11], 3).tolist()); return [{b: Matrix.Translation((0, 0, float(d))) @ m for b, m in PM.items()} for PM, d in zip(PMs, s)]
for nm, fr in rk.anims().items():
    ac = bpy.data.actions.new(nm); ao.animation_data.action = ac; prev = {}; PMs = [R.solve(p) for p in fr]
    if nm.startswith('death'): PMs = grounded(PMs)
    for f, PM in enumerate(PMs):
        for b, m in R.local(PM).items():
            pb = ao.pose.bones[b]; pb.rotation_mode = 'QUATERNION'; l, q, _ = m.decompose()
            if b in prev and prev[b].dot(q) < 0: q.negate()
            prev[b] = q.copy(); pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f)
            if b in ('hips', 'weapon'): pb.location = l; pb.keyframe_insert('location', frame=f)
    acts.append(ac)
ao.animation_data.action = None
for ac in acts: t = ao.animation_data.nla_tracks.new(); t.name = ac.name; s = t.strips.new(ac.name, 0, ac); s.name = ac.name
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active = ao; f = os.path.join(MODELS, f'soldier_{k}.glb')
bpy.ops.export_scene.gltf(filepath=f, use_selection=True, export_format='GLB', export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_yup=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_force_sampling=True, export_def_bones=False, export_optimize_animation_size=True)
bpy.ops.wm.save_as_mainfile(filepath=src.replace('k_', 'r_')); print('SOLDIER', k, tris(o), 'tris', round(os.path.getsize(f) / 1e6, 2), 'MB', len(acts), 'anims', 'natural speed m/s', {n: round(v * R.leg, 2) for n, v in rk.SPEED.items()})
