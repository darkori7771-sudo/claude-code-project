"""cast rays from standing height all over the playable area; report directions that see the void or a back face"""
import bpy, sys, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); V, F, M = [], [], []
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name not in ('world-colonly', 'leaves', 'ikat1', 'ikat2', 'occ', 'probe'): b = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [tuple(b + i for i in p.vertices) for p in o.data.polygons]; M += [o.name] * len(o.data.polygons)
t = BVHTree.FromPolygons(V, F); c = bpy.data.objects['world-colonly'].data; tc = BVHTree.FromPolygons([v.co.copy() for v in c.vertices], [tuple(p.vertices) for p in c.polygons]); bad = {}
areas = [(-30, -32, 28.5, -19), (-29.8, -17, -24.6, 3), (-8.4, -9.4, 8.4, 11.6), (17, -17, 28, 2.5), (-29.5, 5.5, -11.6, 28), (12, 6, 28.5, 28.5), (-8.8, 14.5, 8.8, 28), (-23, -6.4, -10, -4.6), (10, -5.4, 15.4, -3.6), (-2, -17, 2, -10.4)]; n = 0
for x0, y0, x1, y1 in areas:
    for x in np.arange(x0, x1, 1.9):
        for y in np.arange(y0, y1, 1.9):
            p = Vector((x, y, 1.6)); h = tc.ray_cast(Vector((x, y, 2.05)), Vector((0, 0, -1)))
            if h[0] is None or h[0].z > .3: continue
            if tc.find_nearest(p, .3)[0] is not None: continue
            up = tc.ray_cast(p, Vector((.013, .017, 1)).normalized())
            if up[0] is not None and up[1].z > 0: continue
            sd = tc.ray_cast(p, Vector((1, .013, .01)).normalized())
            if sd[0] is not None and sd[1].x > 0: continue
            for el in (-25, -8, 0, 6):
                for a in range(0, 360, 4):
                    d = Vector((math.cos(math.radians(a)) * math.cos(math.radians(el)), math.sin(math.radians(a)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); r = t.ray_cast(p, d); n += 1
                    if r[0] is None: k = ('VOID', el, round(x), round(y), a); bad.setdefault('VOID', []).append(((round(x, 1), round(y, 1)), a, el))
                    elif r[1].dot(d) > 0: bad.setdefault('BACK ' + M[r[2]], []).append((tuple(round(v, 1) for v in r[0]), (round(float(x), 1), round(float(y), 1)), el))
print('rays', n)
for k, v in bad.items():
    print(k, len(v)); seen = set()
    for q in v:
        key = (round(q[0][0] / 2), round(q[0][1] / 2))
        if key in seen: continue
        seen.add(key); print('   ', q)
        if len(seen) > 9: break
