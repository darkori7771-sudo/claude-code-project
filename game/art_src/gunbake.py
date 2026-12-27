"""Transfers the detailed weapon onto the light one and exports it for the engine."""
import bpy, os, time
import numpy as np
from mathutils import Matrix
import sold_bake as SB, matlib as M, cloth as cl
from gunkit import join, tris, xf, co
METAL = {'steel': 1, 'bright': 1, 'brass': 1, 'copper': 1, 'blade': 1, 'forged': .8}; GLOW = {'lcd': 1.0}; KIND = {'glass': 1.0, 'tape': .75}
def bake(nm, g, sock, size, spp):
    t0 = time.time(); name = ('w_' if nm != 'items' else '') + nm; parts, G = [], {}; sh = {}
    for i, k in enumerate(g.lo):
        for o in g.lo[k]:                                                       # remember what every light face is made of before the parts are joined
            me = o.data; [me.color_attributes.remove(a) for a in list(me.color_attributes)]; ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); n = [s.material.name.split('.')[0] if s.material else '' for s in o.material_slots]; c = np.zeros((len(me.loops), 4), np.float32); c[:, 3] = 1
            for p in me.polygons: q = n[p.material_index] if n else ''; c[p.loop_start:p.loop_start + p.loop_total, :3] = (METAL.get(q, 0), GLOW.get(q, 0), KIND.get(q, 0))
            ca.data.foreach_set('color', c.ravel())
        for o in g.hi[k]:
            if 'mask' not in o.data.attributes: a = o.data.attributes.new('mask', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.zeros(len(o.data.vertices), np.float32))
            a = o.data.attributes.get('rest') or o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', co(o).astype(np.float32).ravel())
        hi, lo = join(g.hi[k], 'hi_' + k), join(g.lo[k], k); sh[k] = Matrix.Translation((0, i * .8, 0)); [xf(o, sh[k]) for o in (hi, lo)]; parts.append(dict(name=k, hi=[hi], lo=lo, uv=1.0)); G[k] = ([k], .0030)      # moving parts must not shade each other
    for o in list(bpy.data.objects):
        if o not in [x for p in parts for x in (p['hi'][0], p['lo'])]: bpy.data.objects.remove(o)
    SB.unwrap(parts, size, 5); SB.run(parts, G, size, spp, name); out = []
    for p in parts:
        o = p['lo']; xf(o, sh[p['name']].inverted()); xf(o, Matrix.Rotation(np.pi / 2, 4, 'Z')); o.hide_render = False; o.data.materials.clear(); o.data.materials.append(bpy.data.materials.get('B_' + name) or bpy.data.materials.new('B_' + name)); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons)); o.data.color_attributes.active_color = o.data.color_attributes['Col']; [o.data.attributes.remove(o.data.attributes[a]) for a in ('rest', 'mask') if a in o.data.attributes]; o.name = o.data.name = p['name']; out.append(o)
    for k, v in sock.items(): e = bpy.data.objects.new('s_' + k, None); e.location = (-v[1], v[0], v[2]); cl.link(e); out.append(e)
    from kit import export
    print('WEAPON', nm, {o.name: tris(o) for o in out if o.type == 'MESH'}, export(out, name + '.glb'), 'MB', round(time.time() - t0), 's')
