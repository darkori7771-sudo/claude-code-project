"""Stage 4 of a soldier: skeleton, weights, all animations, export. args: baked.blend a|b"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from mathutils import Matrix
import numpy as np
import rigkit as rk
from sold_cloth import Body
from gearkit import tris
MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'models')
src, k = sys.argv[1:3]; bpy.ops.wm.open_mainfile(filepath=src); o = bpy.data.objects['body']; B = Body(k); R = B.R; names = [b[0] for b in R.B]
W = np.zeros((len(o.data.vertices), len(names)), np.float32); gn = {g.index: g.name for g in o.vertex_groups}
for v in o.data.vertices:
    for g in v.groups:
        if gn[g.group] in names: W[v.index, names.index(gn[g.group])] += g.weight
lost = W.sum(1) < .05; P = np.array([v.co[:] for v in o.data.vertices])
if lost.any(): ok = np.where(~lost)[0]; print('unweighted', int(lost.sum())); W[lost] = [W[ok[np.argmin(((P[ok] - p) ** 2).sum(1))]] for p in P[lost]]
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
