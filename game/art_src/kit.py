"""Hard-surface + soft modelling helpers and texture baking for weapons and people (Blender)."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from imgio import save_img
HERE = os.path.dirname(os.path.abspath(__file__)); MODELS = os.path.join(HERE, '..', 'assets', 'models'); os.makedirs(MODELS, exist_ok=True)
PAL = dict(poly=((.030, .031, .034), .62, 0), polyg=((.075, .080, .078), .66, 0), tan=((.33, .225, .135), .52, 0), dtan=((.20, .135, .080), .60, 0), metal=((.060, .062, .068), .36, 1), steel=((.34, .34, .35), .28, 1), dark=((.012, .012, .014), .50, 0), rubber=((.018, .018, .018), .85, 0), wood=((.20, .085, .035), .42, 0), brass=((.62, .40, .14), .26, 1), glass=((.03, .06, .09), .05, 0), red=((.45, .035, .02), .45, 0), olive=((.095, .105, .055), .68, 0), white=((.62, .62, .58), .5, 0), gold=((.75, .50, .16), .24, 1), turq=((.02, .28, .30), .30, 0), screen=((.25, .02, .015), .3, 0), ivory=((.62, .52, .36), .38, 0),
           glove=((.115, .098, .076), .82, 0), palm=((.060, .046, .034), .70, 0), camo=((.16, .14, .09), .88, 0), camo2=((.055, .070, .085), .88, 0), skin=((.42, .24, .16), .55, 0), vest=((.10, .092, .062), .85, 0), vest2=((.035, .042, .052), .85, 0), boot=((.055, .038, .026), .62, 0), scarf=((.23, .030, .026), .92, 0), lens=((.02, .03, .035), .06, 0), orange=((.55, .16, .02), .6, 0), blue=((.02, .12, .40), .6, 0))
MET = {k: v[2] for k, v in PAL.items()}
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True); M.clear()
M = {}
def mat(name):
    if name in M: return M[name]
    c, r, me = PAL[name]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); L.new(em.outputs[0], out.inputs[0]); em.name = 'EM'
    geo = N.new('ShaderNodeNewGeometry'); tc = N.new('ShaderNodeTexCoord'); bev = N.new('ShaderNodeBevel'); bev.samples = 6; bev.inputs['Radius'].default_value = BEV[0]; bev.name = 'BEV'
    def op(o, a, b=0.0, cl=False):
        k = N.new('ShaderNodeMath'); k.operation = o; k.use_clamp = cl
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): k.inputs[i].default_value = v
            else: L.new(v, k.inputs[i])
        return k.outputs[0]
    def noise(sc, det=4, st=None):
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; src = tc.outputs['Object']
        if st: mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; L.new(src, mp.inputs[0]); src = mp.outputs[0]
        L.new(src, n.inputs['Vector']); return n.outputs[0]
    dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L.new(bev.outputs[0], dt.inputs[0]); L.new(geo.outputs['Normal'], dt.inputs[1])
    S = SCALE[0]; n1 = noise(38 / S, 5); n2 = noise(260 / S, 3); soft = name in SOFT
    edge = op('MULTIPLY', op('SUBTRACT', op('MULTIPLY', op('SUBTRACT', 1.0, dt.outputs['Value']), 7.0), op('MULTIPLY', n1, .85)), 3.0, True) if not soft else op('MULTIPLY', 0.0, 0.0)
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = .030 * S; aof = op('POWER', ao.outputs['AO'], 1.2)
    col = N.new('ShaderNodeRGB'); col.outputs[0].default_value = (*c, 1); base = col.outputs[0]
    def mix(f, a, b, bt='MIX'):
        k = N.new('ShaderNodeMix'); k.data_type = 'RGBA'; k.blend_type = bt; (L.new(f, k.inputs[0]) if not isinstance(f, (int, float)) else setattr(k.inputs[0], 'default_value', f))
        for i, v in ((6, a), (7, b)): (L.new(v, k.inputs[i]) if not isinstance(v, tuple) else setattr(k.inputs[i], 'default_value', (*v, 1)))
        return k.outputs[2]
    if name in ('camo', 'camo2', 'vest', 'vest2'):
        a, b = op('GREATER_THAN', noise(9 / S, 3), .545), op('GREATER_THAN', noise(13 / S, 3, (1, 1.6, .8)), .575); pal = {'camo': ((.085, .070, .042), (.29, .24, .155)), 'camo2': ((.024, .032, .042), (.125, .145, .165)), 'vest': ((.10, .092, .062), (.115, .105, .070)), 'vest2': ((.035, .042, .052), (.042, .050, .062))}[name]; base = mix(a, base, pal[0]); base = mix(b, base, pal[1])
    if name == 'scarf':
        ck = N.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 95; L.new(tc.outputs['Object'], ck.inputs[0]); base = mix(op('MULTIPLY', ck.outputs[1], .55), base, (.50, .42, .33))
    if name == 'wood': g = noise(30 / S, 6, (.25, 3, 3)); base = mix(op('MULTIPLY', g, .9, True), base, (.045, .018, .008))
    if name == 'ivory': g = noise(60 / S, 3, (.3, 2, 2)); base = mix(op('MULTIPLY', g, .5, True), base, (.30, .20, .10))
    var = op('ADD', .74, op('ADD', op('MULTIPLY', n1, .34), op('MULTIPLY', n2, .20))); base = mix(1.0, base, _gray(N, L, var), 'MULTIPLY')
    worn = {'metal': (.36, .36, .37), 'steel': (.55, .55, .56), 'tan': (.52, .40, .27), 'dtan': (.36, .27, .18), 'wood': (.36, .19, .09), 'olive': (.26, .27, .18)}.get(name, tuple(min(1, x * 2.4 + .035) for x in c)); base = mix(op('MULTIPLY', edge, .80 if me or name in ('tan', 'olive', 'dtan') else .45), base, worn)
    base = mix(op('SUBTRACT', 1.0, aof, True), base, tuple(x * .22 for x in c)); 
    rg = op('ADD', r - .10, op('MULTIPLY', n1, .22)); rg = op('SUBTRACT', rg, op('MULTIPLY', edge, .16), True)
    b1 = N.new('ShaderNodeBump'); b1.inputs['Strength'].default_value = {True: .35, False: .10}[soft]; b1.inputs['Distance'].default_value = .0016 * S; L.new(bev.outputs[0], b1.inputs['Normal'])
    if soft:                                                                    # woven cloth and folds
        w = noise(900 / S, 1); fo = noise(16 / S, 3, (1, 1, 2.2)); L.new(op('ADD', op('MULTIPLY', w, .12 if name not in ('skin',) else .05), op('MULTIPLY', fo, 5.0 if name in ('camo', 'camo2', 'scarf') else 1.2)), b1.inputs['Height'])
    else: L.new(n2, b1.inputs['Height'])
    df = N.new('ShaderNodeBsdfDiffuse'); L.new(b1.outputs[0], df.inputs['Normal']); df.name = 'DF'
    cb = N.new('ShaderNodeCombineColor'); L.new(rg, cb.inputs[0]); L.new(aof, cb.inputs[1]); cb.inputs[2].default_value = me; m['out'] = out.name; nt['sock'] = 0
    N['EM'].inputs[1].default_value = 1; m['alb'] = base.node.name; m['orm'] = cb.name; base.node.label = str(list(base.node.outputs).index(base)); M[name] = m; return m
def _gray(N, L, v): k = N.new('ShaderNodeCombineColor'); [L.new(v, k.inputs[i]) for i in range(3)]; return k.outputs[0]
BEV = [.0016]; SCALE = [1.0]; SOFT = {'glove', 'palm', 'camo', 'camo2', 'skin', 'vest', 'vest2', 'scarf', 'orange', 'blue'}
def link(o): bpy.context.scene.collection.objects.link(o); return o
def mesh(name, V, F, m, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.materials.append(mat(m)); me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons)); me.update(); return link(bpy.data.objects.new(name, me))
def active(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply(o):
    active(o)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    return o
def bevel(o, w=.0012, seg=2, ang=32): b = o.modifiers.new('b', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(ang); b.harden_normals = False; return apply(o)
def prof(pts, y0, y1, m, bv=.0012, seg=2, name='p', cuts=()):
    """extrude an XZ profile from y0 to y1; cuts = [(pts, y0, y1)] boolean pockets"""
    n = len(pts); ar = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)); pts = pts if ar > 0 else pts[::-1]
    V = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]; F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [((i + 1) % n, i, i + n, (i + 1) % n + n) for i in range(n)]; o = mesh(name, V, F, m); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    for (cp, c0, c1) in cuts: boolean(o, prof(cp, c0, c1, m, 0, name='cut'))
    return bevel(o, bv, seg) if bv else o
def boolean(o, c, op='DIFFERENCE'):
    b = o.modifiers.new('x', 'BOOLEAN'); b.object = c; b.operation = op; b.solver = 'EXACT'; apply(o); bpy.data.objects.remove(c); return o
def box(x0, y0, z0, x1, y1, z1, m, bv=.0012, seg=2, name='b'): return prof([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, m, bv, seg, name)
def turn(pr, m, seg=24, axis='x', at=(0, 0, 0), smooth=True, ang=35, name='t', sy=1.0):
    """lathe: pr = [(pos, radius)...] along axis"""
    V, F = [], []
    for p, r in pr:
        for i in range(seg): a = 2 * math.pi * i / seg; c, s = r * math.cos(a) * sy, r * math.sin(a); V.append(Vector(at) + Vector({'x': (p, c, s), 'z': (c, s, p), 'y': (s, p, c)}[axis]))
    for j in range(len(pr) - 1):
        for i in range(seg): a, b = j * seg + i, j * seg + (i + 1) % seg; F.append((a, b, b + seg, a + seg))
    F += [tuple(range(seg))[::-1], tuple(range((len(pr) - 1) * seg, len(pr) * seg))]; o = mesh(name, V, F, m, smooth); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.set_sharp_from_angle(angle=math.radians(ang)); return o
def capsule(a, b, r0, r1, seg=14, rings=5):
    a, b = Vector(a), Vector(b); d = b - a; L = d.length; q = (d.normalized() if L > 1e-6 else Vector((0, 0, 1))).to_track_quat('Z', 'Y').to_matrix(); V, F = [], []; pr = [(-r0 * math.cos(math.pi / 2 * i / rings), r0 * math.sin(math.pi / 2 * i / rings)) for i in range(rings + 1)] + [(L + r1 * math.sin(math.pi / 2 * i / rings), r1 * math.cos(math.pi / 2 * i / rings)) for i in range(rings + 1)]
    for z, r in pr:
        for i in range(seg): t = 2 * math.pi * i / seg; V.append(a + q @ Vector((max(r, 1e-5) * math.cos(t), max(r, 1e-5) * math.sin(t), z)))
    for j in range(len(pr) - 1):
        for i in range(seg): p, n = j * seg + i, j * seg + (i + 1) % seg; F.append((p, n, n + seg, p + seg))
    return V, F
def blob(caps, vox, m, name='blob', smooth=6, target=None, ell=()):
    """union of capsules [(a,b,r0,r1)] and ellipsoids [(centre, radii, rot_euler)] -> voxel remesh -> smooth -> decimate"""
    V, F = [], []
    for a, b, r0, r1 in caps: v, f = capsule(a, b, r0, r1); k = len(V); V += v; F += [tuple(k + i for i in q) for q in f]
    for c, rad, rot in ell:
        v, f = capsule((0, 0, 0), (0, 0, 1e-7), 1, 1, 18, 8); R = Matrix.LocRotScale(Vector(c), __import__('mathutils').Euler([math.radians(x) for x in rot]), Vector(rad)); k = len(V); V += [R @ Vector(x) for x in v]; F += [tuple(k + i for i in q) for q in f]
    o = mesh(name, V, F, m, True); r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = vox; r.use_smooth_shade = True; apply(o)
    if smooth: s = o.modifiers.new('s', 'SMOOTH'); s.factor = .5; s.iterations = smooth; apply(o)
    if target and len(o.data.polygons) * 2 > target: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = target / (len(o.data.polygons) * 2); apply(o)
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); return o
def join(obs, name): obs = [o for o in obs if o]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join() if len(obs) > 1 else None; o = bpy.context.view_layer.objects.active; o.name = name; o.data.name = name; return o
def move(o, d=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1)): o.data.transform(Matrix.LocRotScale(Vector(d), __import__('mathutils').Euler([math.radians(x) for x in rot]), Vector(sc))); return o
def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
def bake(obs, name, size=1024, spp=12, margin=.004, spread=False):
    """shared atlas for several objects -> <name>_a (albedo, roughness in A) and <name>_n (normal xy, AO in B); metallic goes to vertex colour R"""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = spp; sc.cycles.use_denoising = False
    if sc.world is None: sc.world = bpy.data.worlds.new('w')
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name='UVMap'); o.select_set(True)
        w = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60
    for o in obs: apply(o)
    [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0, correct_aspect=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='ADD', margin=margin * .5, shape_method='CONCAVE' if sum(len(o.data.polygons) for o in obs) < 6000 else 'AABB'); bpy.ops.object.mode_set(mode='OBJECT')
    if spread:                                                                  # separate things must not shade each other
        for k, o in enumerate(obs): move(o, (0, k * 1.5, 0))
    res = {}
    for ps in ('alb', 'orm', 'nrm'):
        im = bpy.data.images.new(ps, size, size, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'
        for m in {s.material for o in obs for s in o.material_slots if s.material}:
            nt = m.node_tree; N, L = nt.nodes, nt.links; k = N.get('BK') or N.new('ShaderNodeTexImage'); k.name = 'BK'; k.image = im; nt.nodes.active = k; out = N[m['out']]
            if ps == 'nrm': L.new(N['DF'].outputs[0], out.inputs[0])
            else:
                nd = N[m['alb']] if ps == 'alb' else N[m['orm']]; L.new(nd.outputs[int(nd.label)] if ps == 'alb' else nd.outputs[0], N['EM'].inputs[0]); L.new(N['EM'].outputs[0], out.inputs[0])
        sc.cycles.samples = spp if ps != 'nrm' else spp * 2; bpy.ops.object.bake(type='NORMAL' if ps == 'nrm' else 'EMIT', margin=5, use_clear=True); a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); res[ps] = a.reshape(size, size, 4)[::-1, :, :3]; bpy.data.images.remove(im)
    if spread:
        for k, o in enumerate(obs): move(o, (0, -k * 1.5, 0))
    from PIL import Image
    srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); A = np.dstack([srgb(np.clip(res['alb'], 0, 1)), np.clip(res['orm'][..., 0], .04, 1)]); n = res['nrm']; B = np.dstack([n[..., 0], n[..., 1], np.clip(res['orm'][..., 1], 0, 1)])
    save_img(Image.fromarray((A * 255 + .5).astype(np.uint8), 'RGBA'), f'{MODELS}/{name}_a'); save_img(Image.fromarray((np.clip(B, 0, 1) * 255 + .5).astype(np.uint8), 'RGB'), f'{MODELS}/{name}_n')
    for o in obs:
        me = o.data; [me.color_attributes.remove(a) for a in list(me.color_attributes)]; ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); cc = np.ones((len(me.loops), 4), np.float32); mt = [MET.get(s.material.name.split('.')[0], 0) for s in o.material_slots]; sn = [s.material.name.split('.')[0] for s in o.material_slots]
        for p in me.polygons: nm = sn[p.material_index]; v = (mt[p.material_index], 1.0 if nm in ('screen',) else 0.0, 1.0 if nm in ('glass', 'lens') else 0.0, 1); cc[p.loop_start:p.loop_start + p.loop_total] = v
        ca.data.foreach_set('color', cc.ravel()); me.color_attributes.active_color = ca; one = bpy.data.materials.get('B_' + name) or bpy.data.materials.new('B_' + name); me.materials.clear(); me.materials.append(one); me.polygons.foreach_set('material_index', [0] * len(me.polygons))
    return sum(tris(o) for o in obs)
def export(objs, path, anim=False, skins=False):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, path), use_selection=True, export_format='GLB', export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_yup=True, export_animations=anim, export_skins=skins, export_apply=False, export_force_sampling=False, export_optimize_animation_size=True)
    return round(os.path.getsize(os.path.join(MODELS, path)) / 1e6, 2)
