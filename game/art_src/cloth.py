"""Clothes: a loose copy of the body surface is dropped on the posed body with real cloth physics, the wrinkles are kept."""
import bpy, bmesh, math, time
import numpy as np
from mathutils import Vector, Matrix, noise
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def link(o): bpy.context.scene.collection.objects.link(o); return o
def active(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def lap(P, F, it, k=.5, keep=None):
    """Laplacian smoothing of points P over the edges of F"""
    E = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))]); E = np.unique(np.sort(E, 1), axis=0); n = len(P); d = np.bincount(E.ravel(), minlength=n).astype(float); d[d == 0] = 1
    for _ in range(it):
        s = np.zeros_like(P); np.add.at(s, E[:, 0], P[E[:, 1]]); np.add.at(s, E[:, 1], P[E[:, 0]]); q = P + k * (s / d[:, None] - P); P = q if keep is None else np.where(keep[:, None], P, q)
    return P
def normals(P, F):
    N = np.zeros_like(P)
    for f in F: a, b, c = P[f[0]], P[f[1]], P[f[2]]; n = np.cross(b - a, c - a); N[f] += n if len(f) == 3 else n + np.cross(P[f[2]] - a, P[f[3]] - a)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
def region(H, keepv):
    """faces of the body whose vertices are all in keepv -> (vertex ids, faces re-indexed)"""
    F = [f for f, g in zip(H['F'], H['G']) if g == 'body' and all(keepv[i] for i in f)]; ids = sorted({i for f in F for i in f}); m = {i: k for k, i in enumerate(ids)}; return np.array(ids), [[m[i] for i in f] for f in F]
def obj(name, P, F, groups=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P], [], [tuple(f) for f in F]); me.polygons.foreach_set('use_smooth', [smooth] * len(F)); me.update(); o = link(bpy.data.objects.new(name, me))
    for g, w in (groups or {}).items():
        vg = o.vertex_groups.new(name=g)
        for i in np.where(w > .004)[0]: vg.add([int(i)], float(w[i]), 'REPLACE')
    return o
def collider(name, P, F, thick=.003):
    o = obj(name, P, F); o.modifiers.new('c', 'COLLISION'); c = o.collision; c.thickness_outer = thick; c.thickness_inner = .02; c.cloth_friction = 12; c.damping = .4; return o
def simulate(o, frames=34, grow=.06, bend=.45, mass=.28, stiff=12, quality=6, gravity=1.0, pressure=0.0, self_col=False, pin='pin', loose=None, grow_max=None, cq=3):
    m = o.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.quality = quality; s.mass = mass; s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * .35; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = 5; s.shear_damping = 5; s.bending_damping = .5; s.air_damping = 2.5; s.shrink_min = -grow; s.shrink_max = -(grow_max if grow_max is not None else grow); s.effector_weights.gravity = gravity
    if pin in o.vertex_groups: s.vertex_group_mass = pin; s.pin_stiffness = 6
    if loose: s.vertex_group_shrink = loose
    if pressure: s.use_pressure = True; s.uniform_pressure_force = pressure
    c = m.collision_settings; c.use_collision = True; c.collision_quality = cq; c.distance_min = .003; c.use_self_collision = self_col; c.self_distance_min = .003
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames; sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames; t = time.time()
    for f in range(1, frames + 1): sc.frame_set(f)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old); sc.frame_set(1); print(f'  {o.name}: {len(me.vertices)} points, {time.time() - t:.0f} s', flush=True); return o
def subdivide(o, lv=1, simple=True):
    s = o.modifiers.new('s', 'SUBSURF'); s.subdivision_type = 'SIMPLE' if simple else 'CATMULL_CLARK'; s.levels = lv; active(o); bpy.ops.object.modifier_apply(modifier='s'); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); return o
def smooth(o, it=2, f=.5): s = o.modifiers.new('s', 'SMOOTH'); s.factor = f; s.iterations = it; active(o); bpy.ops.object.modifier_apply(modifier='s'); return o
def decimate(o, tris, name):
    n = len([1 for p in o.data.polygons for _ in range(len(p.vertices) - 2)]); c = o.copy(); c.data = o.data.copy(); c.name = name; link(c); d = c.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, tris / n); d.use_collapse_triangulate = True; active(c); bpy.ops.object.modifier_apply(modifier='d'); return c
