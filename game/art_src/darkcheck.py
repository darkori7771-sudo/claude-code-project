"""find surfaces a player can see that were baked black. args: qala_uv.blend bake_dir"""
import bpy, sys, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bk = sys.argv[2]; V, F, O = [], [], []; img = {}; uv = {}
for n in ('lmW', 'lmE', 'metal', 'plain', 'burlap'):
    o = bpy.data.objects[n]; b = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [tuple(b + i for i in p.vertices) for p in o.data.polygons]; O += [(n, p.index) for p in o.data.polygons]
    if n.startswith('lm'): img[n] = (np.load(f'{bk}/{n}_sky.npy')[..., :3] + np.load(f'{bk}/{n}_sunind.npy')[..., :3] + np.load(f'{bk}/{n}_sundir.npy')[..., :3]).mean(-1)
t = BVHTree.FromPolygons(V, F); c = bpy.data.objects['world-colonly'].data; tc = BVHTree.FromPolygons([v.co.copy() for v in c.vertices], [tuple(p.vertices) for p in c.polygons]); bad = {}; info = {}; n = 0
for x0, y0, x1, y1 in [(-30, -32, 28.5, -19), (-29.8, -17, -24.6, 3), (-8.4, -9.4, 8.4, 11.6), (17, -17, 28, 2.5), (-29.5, 5.5, -11.6, 28), (12, 6, 28.5, 28.5), (-8.8, 14.5, 8.8, 28), (-23, -6.4, -10, -4.6), (10, -5.4, 15.4, -3.6), (-2, -17, 2, -10.4)]:
    for x in np.arange(x0, x1, 2.3):
        for y in np.arange(y0, y1, 2.3):
            p = Vector((x, y, 1.6)); 
            if tc.find_nearest(p, .3)[0] is not None: continue
            up = tc.ray_cast(p, Vector((.013, .017, 1)).normalized())
            if up[0] is not None and up[1].z > 0: continue
            for el in range(-50, 45, 6):
                for a in range(0, 360, 5):
                    d = Vector((math.cos(math.radians(a)) * math.cos(math.radians(el)), math.sin(math.radians(a)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); r = t.ray_cast(p, d); n += 1
                    if r[0] is None or r[1].dot(d) > 0: continue
                    ob, pi = O[r[2]]
                    if ob not in img: continue
                    if bpy.data.objects[ob].data.materials[bpy.data.objects[ob].data.polygons[pi].material_index].name.startswith('decal') or (r[0].xy - Vector((0, 1.6))).length < 2.6: continue
                    me = bpy.data.objects[ob].data; po = me.polygons[pi]; L = me.uv_layers['LM'].data; li = list(po.loop_indices); best = None
                    for k in range(1, len(li) - 1):
                        q = [me.vertices[me.loops[li[j]].vertex_index].co for j in (0, k, k + 1)]; u = [Vector((*L[li[j]].uv, 0)) for j in (0, k, k + 1)]
                        try: w = barycentric_transform(r[0], *q, *u)
                        except Exception: continue
                        ar = (q[1] - q[0]).cross(q[2] - q[0]).length; s = sum(((q[(m + 1) % 3] - r[0]).cross(q[(m + 2) % 3] - r[0])).length for m in range(3))
                        if best is None or s - ar < best[0]: best = (s - ar, w)
                    if best is None: continue
                    S = img[ob].shape[0]; v = img[ob][min(S - 1, max(0, int(best[1].y * S))), min(S - 1, max(0, int(best[1].x * S)))]
                    if v < float(sys.argv[3]): k = (me.materials[po.material_index].name, round(r[0].x), round(r[0].y), round(r[0].z)); bad[k] = bad.get(k, 0) + 1; h = t.ray_cast(r[0] + r[1] * .0005, r[1]); info[k] = (tuple(round(q, 2) for q in r[0]), tuple(round(q, 1) for q in r[1]), None if h[0] is None else (O[h[2]][0], round(h[3], 3)))
print('rays', n, 'dark spots', len(bad))
for k, v in sorted(bad.items(), key=lambda q: -q[1])[:34]: print('  ', k, v, info[k])
