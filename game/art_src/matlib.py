"""Procedural materials for the detailed (high polygon) models. Every material can be shown (Principled) or baked pass by pass.
Coordinates come from the attribute `rest` (position on the unposed body), so patterns follow the cloth."""
import bpy, math
IMG = {}; AO_S = [5]; AO_D = [.13]
class G:
    """tiny node-graph helper"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.nt = s.m.node_tree; s.nt.nodes.clear(); s.N, s.L = s.nt.nodes, s.nt.links
    def new(s, t, **kw): n = s.N.new(t); [setattr(n, k, v) for k, v in kw.items()]; return n
    def put(s, v, sock):
        if isinstance(v, bpy.types.NodeSocket): s.L.new(v, sock)
        elif isinstance(v, (tuple, list)): sock.default_value = (*v, 1) if len(sock.default_value) == 4 and len(v) == 3 else tuple(v)
        else: sock.default_value = v
    def op(s, o, a, b=0.0, cl=False, c=0.0): n = s.new('ShaderNodeMath', operation=o, use_clamp=cl); s.put(a, n.inputs[0]); s.put(b, n.inputs[1]); s.put(c, n.inputs[2]); return n.outputs[0]
    def add(s, *a):
        r = a[0]
        for x in a[1:]: r = s.op('ADD', r, x)
        return r
    def mul(s, *a):
        r = a[0]
        for x in a[1:]: r = s.op('MULTIPLY', r, x)
        return r
    def attr(s, name, out='Vector'): return s.new('ShaderNodeAttribute', attribute_name=name).outputs[out]
    def vec(s, v, sc=(1, 1, 1), at=(0, 0, 0), rot=(0, 0, 0)): n = s.new('ShaderNodeMapping'); s.put(v, n.inputs[0]); n.inputs['Location'].default_value = at; n.inputs['Rotation'].default_value = rot; n.inputs['Scale'].default_value = sc; return n.outputs[0]
    def noise(s, v, sc, det=3.0, rough=.5, dist=0.0): n = s.new('ShaderNodeTexNoise'); s.put(v, n.inputs['Vector']); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist; return n.outputs[0]
    def voro(s, v, sc, feat='F1', out='Distance'): n = s.new('ShaderNodeTexVoronoi', feature=feat); s.put(v, n.inputs['Vector']); n.inputs['Scale'].default_value = sc; return n.outputs[out]
    def ramp(s, f, a, b, lo=0.0, hi=1.0): n = s.new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP', clamp=True); s.put(f, n.inputs[0]); [setattr(n.inputs[i], 'default_value', q) for i, q in ((1, a), (2, b), (3, lo), (4, hi))]; return n.outputs[0]
    def mix(s, f, a, b, mode='MIX'): n = s.new('ShaderNodeMix', data_type='RGBA', blend_type=mode); s.put(f, n.inputs[0]); s.put(a, n.inputs[6]); s.put(b, n.inputs[7]); return n.outputs[2]
    def gray(s, v): n = s.new('ShaderNodeCombineColor'); [s.put(v, n.inputs[i]) for i in range(3)]; return n.outputs[0]
    def sep(s, v): n = s.new('ShaderNodeSeparateXYZ'); s.put(v, n.inputs[0]); return n.outputs
    def image(s, path, uv, cs='sRGB'):
        if path not in IMG: IMG[path] = bpy.data.images.load(path); IMG[path].colorspace_settings.name = cs
        n = s.new('ShaderNodeTexImage', interpolation='Cubic'); n.image = IMG[path]; u = s.new('ShaderNodeUVMap', uv_map=uv); s.L.new(u.outputs[0], n.inputs[0]); return n.outputs[0]
    def point(s): return s.new('ShaderNodeNewGeometry').outputs['Pointiness']
    def edge(s, r=.0011):
        """0 on flat faces, up to 1 on outer edges; works on big flat polygons where pointiness does not"""
        b = s.new('ShaderNodeBevel', samples=4); b.inputs['Radius'].default_value = r; d = s.new('ShaderNodeVectorMath', operation='DOT_PRODUCT'); s.L.new(b.outputs[0], d.inputs[0]); s.L.new(s.new('ShaderNodeNewGeometry').outputs['Normal'], d.inputs[1]); return s.mul(s.ramp(s.op('SUBTRACT', 1.0, d.outputs['Value']), .004, .16), s.ramp(s.occ(), .45, .80))
    def occ(s):
        if not hasattr(s, '_ao'): an = s.new('ShaderNodeAmbientOcclusion', samples=AO_S[0]); an.inputs['Distance'].default_value = AO_D[0]; s._ao = s.op('POWER', an.outputs['AO'], 1.15)
        return s._ao
    def finish(s, alb, rough, metal=0.0, height=None, bump=1.0, kind=0.0, dist=.001):
        """height in millimetres; kind: 0 plain, .5 skin, .75 cloth, 1 glass (goes to vertex colour)"""
        ao = s.occ(); bm = s.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = bump; bm.inputs['Distance'].default_value = dist
        if height is not None: s.put(height, bm.inputs['Height'])
        alb = s.mix(1.0, alb, s.gray(s.ramp(ao, .05, .75, .52, 1.0)), 'MULTIPLY'); df = s.new('ShaderNodeBsdfDiffuse', name='DF'); s.L.new(bm.outputs[0], df.inputs['Normal']); em = s.new('ShaderNodeEmission', name='EM'); s.new('ShaderNodeOutputMaterial', name='OUT')
        cb = s.new('ShaderNodeCombineColor', name='ORM'); s.put(rough, cb.inputs[0]); s.put(ao, cb.inputs[1]); cb.inputs[2].default_value = metal
        rr = s.new('NodeReroute', name='ALB'); s.L.new(alb, rr.inputs[0]); pb = s.new('ShaderNodeBsdfPrincipled', name='PB'); s.L.new(alb, pb.inputs['Base Color']); s.put(rough, pb.inputs['Roughness']); pb.inputs['Metallic'].default_value = metal; s.L.new(bm.outputs[0], pb.inputs['Normal'])
        if kind == .5: pb.inputs['Subsurface Weight'].default_value = .10; pb.inputs['Subsurface Radius'].default_value = (.010, .004, .002)
        if kind == .75: pb.inputs['Sheen Weight'].default_value = .25
        s.m['metal'] = metal; s.m['kind'] = kind; show(s.m, 'view'); return s.m
def show(m, ps):
    """what the material outputs: view | alb | orm | nrm"""
    N, L = m.node_tree.nodes, m.node_tree.links; o = N['OUT'].inputs[0]
    if ps == 'view': L.new(N['PB'].outputs[0], o)
    elif ps == 'nrm': L.new(N['DF'].outputs[0], o)
    else: L.new(N['ALB' if ps == 'alb' else 'ORM'].outputs[0], N['EM'].inputs[0]); L.new(N['EM'].outputs[0], o)
def dust(g, col, z, top, amount, tone=(.27, .215, .15)):
    r = g.attr('rest'); f = g.mul(g.ramp(z, top, .02), g.ramp(g.noise(r, 9, 5, .65), .25, .75), amount); return g.mix(f, col, tone)
CAMO = dict(a=dict(b0=(.265, .205, .130), b1=(.190, .148, .086), g=(.098, .098, .050), br=(.092, .058, .034), hi=(.36, .30, .21), dk=(.040, .029, .019)), b=dict(b0=(.058, .068, .082), b1=(.040, .049, .061), g=(.020, .025, .034), br=(.082, .094, .110), hi=(.135, .150, .168), dk=(.009, .011, .015)))
def camo(k, name=None, wear=1.0, dirt=.55):
    g = G(name or 'camo_' + k); c = CAMO[k]; r = g.attr('rest'); z = g.sep(r)[2]; h = g.vec(r, (1, 1, 1.9)); col = g.mix(g.ramp(g.noise(h, 5.5, 2), .38, .62), c['b0'], c['b1'])
    soft = lambda f, a, w=.030: g.ramp(f, a, a + w)
    col = g.mix(soft(g.noise(g.vec(h, at=(3, 1, 7)), 9.5, 3, .52, .9), .535, .07), col, c['g']); col = g.mix(soft(g.noise(g.vec(h, at=(9, 4, 2)), 12, 3.5, .55, 1.1), .575), col, c['br'])
    col = g.mix(soft(g.noise(g.vec(r, (1, 1, 2.6), (5, 8, 1)), 26, 2, .5, .8), .665), col, c['hi']); col = g.mix(soft(g.noise(g.vec(r, (1, 1, 3.4), (2, 6, 4)), 21, 3, .6, 1.6), .655), col, c['dk']); return cloth(g, col, z, k, wear, dirt)
def cloth(g, col, z, k, wear=1.0, dirt=.5, weave=1.0, rough=.86, fold=1.0):
    r = g.attr('rest'); x, y, zz = g.sep(r); p = g.point(); grid = g.op('MAXIMUM', g.ramp(g.op('ABSOLUTE', g.op('SUBTRACT', g.op('FRACT', g.mul(zz, 190.0)), .5)), .42, .50), g.ramp(g.op('ABSOLUTE', g.op('SUBTRACT', g.op('FRACT', g.mul(g.add(x, y), 190.0)), .5)), .42, .50)); fine = g.noise(r, 1500, 2, .7); mid = g.noise(r, 55, 5, .62); big = g.noise(r, 6, 4, .6)
    col = g.mix(1.0, col, g.gray(g.add(.72, g.mul(fine, .22), g.mul(mid, .20), g.mul(big, .16))), 'MULTIPLY'); col = g.mix(g.mul(g.ramp(p, .505, .60), .30 * wear), col, (.42, .39, .34) if k == 'a' else (.20, .215, .235)); col = g.mix(g.mul(g.ramp(p, .495, .42), .55), col, (.012, .011, .010)); col = g.mix(g.mul(grid, .16 * weave), col, g.mix(1.0, col, (1.45, 1.45, 1.45), 'MULTIPLY'))
    if dirt: col = dust(g, col, z, .62, dirt if k == 'a' else dirt * .55)
    cr = g.noise(g.vec(r, (1, 1, 1.7)), 34, 4, .55, 1.4); hgt = g.add(g.mul(grid, .10 * weave), g.mul(fine, .16 * weave), g.mul(g.op('POWER', g.op('ABSOLUTE', g.op('SUBTRACT', cr, .5)), .6), 1.9 * fold), g.mul(mid, .5)); return g.finish(col, g.add(rough, g.mul(fine, .10), -.05), 0, hgt, .55, .75)
def nylon(k, col, web, name, wear=1.0, rough=.80):
    """vest and pouches; attribute `mask` = 1 on webbing, stitches darker"""
    g = G(name); r = g.attr('rest'); z = g.sep(r)[2]; mk = g.attr('mask', 'Fac'); fine = g.noise(r, 1300, 2, .7); mid = g.noise(r, 42, 5, .62); rib = g.op('SINE', g.mul(g.add(z, g.mul(mid, .0006)), 2600.0)); c = g.mix(mk, col, web); c = g.mix(1.0, c, g.gray(g.add(.70, g.mul(fine, .24), g.mul(mid, .34))), 'MULTIPLY'); p = g.point()
    c = g.mix(g.mul(g.ramp(p, .51, .62), .42 * wear), c, tuple(min(1, q * 2.3 + .03) for q in col)); c = g.mix(g.mul(g.ramp(p, .49, .40), .6), c, tuple(q * .22 for q in col)); c = dust(g, c, z, 1.5, .16 if k == 'a' else .06); return g.finish(c, g.add(rough, g.mul(fine, .12), -.06), 0, g.add(g.mul(fine, .22), g.mul(rib, mk, .10), g.mul(mid, .5)), .6, .75)
def hard(name, col, rough=.45, metal=0.0, edge=None, scratch=.35, grain=.12, kind=0.0):
    g = G(name); r = g.attr('rest'); fine = g.noise(r, 900, 2, .6); mid = g.noise(r, 38, 6, .65); p = g.point(); c = g.mix(1.0, col, g.gray(g.add(.78, g.mul(mid, .36), g.mul(fine, .08))), 'MULTIPLY'); e = g.mul(g.ramp(g.add(p, g.mul(g.add(mid, -.5), .06)), .525, .60), scratch); c = g.mix(e, c, edge or tuple(min(1, q * 3 + .05) for q in col)); sc = g.ramp(g.noise(g.vec(r, (1, 7, 1.3)), 60, 4, .7), .66, .74); c = g.mix(g.mul(sc, scratch * .35), c, edge or tuple(min(1, q * 2.4 + .04) for q in col)); return g.finish(c, g.add(rough, g.mul(mid, .22), -.10), metal, g.add(g.mul(fine, grain), g.mul(mid, .15)), .5, kind)
def leather(name, col, suede=True, dirt=.75):
    g = G(name); r = g.attr('rest'); z = g.sep(r)[2]; fine = g.noise(r, 700, 3, .7); mid = g.noise(r, 34, 5, .62); cell = g.voro(r, 420, 'DISTANCE_TO_EDGE'); p = g.point(); c = g.mix(1.0, col, g.gray(g.add(.62, g.mul(mid, .52), g.mul(fine, .22))), 'MULTIPLY'); c = g.mix(g.mul(g.ramp(p, .515, .61), .45), c, tuple(min(1, q * 2.0 + .04) for q in col)); c = g.mix(g.mul(g.ramp(p, .49, .41), .6), c, tuple(q * .25 for q in col)); c = dust(g, c, z, .16, dirt); return g.finish(c, g.add(.80 if suede else .55, g.mul(fine, .14), -.07), 0, g.add(g.mul(fine, .20), g.mul(g.ramp(cell, 0, .12), .16), g.mul(mid, .6)), .6, .75 if suede else 0.0)
def glove_fp(name, back, palm):
    """first-person glove: woven back, worn goat leather on the palm, pale thread in the seams"""
    g = G(name); r = g.attr('rest'); mk = g.attr('mask', 'Fac'); sm_ = g.attr('seam', 'Fac'); fine = g.noise(r, 1500, 2, .7); mid = g.noise(r, 90, 4, .6); big = g.noise(r, 26, 5, .65); x, y, z = g.sep(r); wv = g.mul(g.add(g.mul(g.op('SINE', g.mul(g.add(x, g.mul(z, .6)), 5200.0)), .5), .5), g.add(g.mul(g.op('SINE', g.mul(g.add(y, g.mul(z, .6)), 5200.0)), .5), .5)); cell = g.voro(r, 620, 'DISTANCE_TO_EDGE'); gr = g.ramp(cell, .0, .16)
    a = g.mix(1.0, back, g.gray(g.add(.72, g.mul(wv, .34), g.mul(mid, .22))), 'MULTIPLY'); b = g.mix(1.0, palm, g.gray(g.add(.70, g.mul(gr, .30), g.mul(mid, .30))), 'MULTIPLY'); c = g.mix(mk, a, b); rub = g.ramp(big, .50, .74); c = g.mix(g.mul(rub, .30), c, tuple(min(1, q * 1.7 + .02) for q in back)); c = g.mix(g.mul(sm_, .62), c, tuple(q * .22 for q in back)); c = g.mix(g.mul(g.ramp(g.point(), .515, .60), .35), c, tuple(min(1, q * 1.8 + .03) for q in back)); c = g.mix(g.mul(g.ramp(g.occ(), .60, .15), .45), c, tuple(q * .25 for q in back))
    return g.finish(c, g.add(.80, g.mul(mk, -.24), g.mul(fine, .08), g.mul(rub, -.08)), 0, g.add(g.mul(wv, g.op('SUBTRACT', 1.0, mk), .30), g.mul(gr, mk, .45), g.mul(g.noise(g.vec(r, (1, 1, 1)), 130, 3, .6, 1.5), .5)), .6, .5)
def glove(name, back, palm):
    """attribute `mask` = 1 on the palm side"""
    g = G(name); r = g.attr('rest'); mk = g.attr('mask', 'Fac'); fine = g.noise(r, 1500, 2, .7); mid = g.noise(r, 90, 4, .6); p = g.point(); c = g.mix(mk, back, palm); c = g.mix(1.0, c, g.gray(g.add(.68, g.mul(fine, .26), g.mul(mid, .32))), 'MULTIPLY'); c = g.mix(g.mul(g.attr('seam', 'Fac'), .55), c, tuple(q * .28 for q in back)); rub = g.ramp(g.noise(r, 30, 5, .7), .50, .72); c = g.mix(g.mul(rub, .22), c, tuple(min(1, q * 1.8 + .02) for q in back)); c = g.mix(g.mul(g.ramp(p, .51, .60), .35), c, tuple(min(1, q * 1.9 + .03) for q in back)); c = g.mix(g.mul(g.ramp(p, .49, .42), .7), c, tuple(q * .2 for q in back)); return g.finish(c, g.add(.74, g.mul(mk, -.10), g.mul(fine, .12)), 0, g.add(g.mul(fine, .18), g.mul(g.noise(g.vec(r, (1, 1, 1)), 130, 3, .6, 1.5), .55)), .6, .75)
def skin(name, tex, tint=(.96, .84, .74), beard=(.040, .028, .021), full=.0):
    """photo-based colour of the public-domain skin map, painted beard, brows and short hair (attributes beard, brow, hair)"""
    g = G(name); r = g.attr('rest'); c = g.image(tex, 'MH'); c = g.mix(1.0, c, tint, 'MULTIPLY'); n1 = g.noise(r, 60, 5, .6); n2 = g.noise(r, 520, 3, .65); pore = g.voro(r, 900); c = g.mix(1.0, c, g.gray(g.add(.80, g.mul(n1, .24), g.mul(n2, .14))), 'MULTIPLY'); red = g.attr('red', 'Fac'); c = g.mix(g.mul(red, .14), c, (.42, .15, .11)); c = g.mix(g.mul(g.ramp(n2, .60, .76), .10), c, (.22, .11, .07))
    hair = g.noise(g.vec(r, (1.0, .60, .28)), 2300, 2, .75); b = g.attr('beard', 'Fac'); dens = g.ramp(g.add(b, g.mul(g.add(hair, -.5), 1.1), g.mul(g.add(n1, -.5), .5)), .38, .86); c = g.mix(g.mul(dens, .34 + .52 * full), c, beard); c = g.mix(g.mul(b, .38 + .22 * full), c, tuple(q * 1.9 for q in beard))
    bw = g.attr('brow', 'Fac'); bh = g.noise(g.vec(r, (.6, 1, 1.4)), 1300, 2, .8); c = g.mix(g.mul(g.ramp(g.add(bw, g.mul(g.add(bh, -.5), 1.2)), .35, .70), .90), c, (.018, .012, .009)); hr = g.attr('hair', 'Fac'); c = g.mix(g.mul(g.ramp(g.add(hr, g.mul(g.add(hair, -.5), 1.0)), .3, .7), .88), c, (.020, .014, .011)); lip = g.attr('lip', 'Fac'); c = g.mix(g.mul(lip, .35), c, (.30, .115, .095))
    rough = g.add(.47, g.mul(n1, .16), g.mul(b, .12), g.mul(lip, -.10), g.mul(g.attr('oily', 'Fac'), -.10)); return g.finish(c, rough, 0, g.add(g.mul(g.ramp(pore, 0, .5), .20), g.mul(n2, .18), g.mul(dens, .55 + .5 * full), g.mul(n1, .25), g.mul(bw, bh, .8)), .55, .5)
def gunmetal(name, col, rough=.42, metal=0.0, bare=(.42, .42, .43), wear=.8, tone=(0, 0, 0), grain=.10, oil=.10):
    """coated steel or aluminium: polished edges, handling marks, fine scratches, dust in the corners"""
    g = G(name); r = g.attr('rest'); p = g.edge(); fine = g.noise(r, 1900, 2, .6); mid = g.noise(r, 120, 5, .66); big = g.noise(r, 28, 4, .6); c = g.mix(1.0, col, g.gray(g.add(.76, g.mul(mid, .22), g.mul(big, .22), g.mul(fine, .06))), 'MULTIPLY'); c = g.mix(g.mul(big, .5), c, tuple(q + t for q, t in zip(col, tone)))
    e = g.ramp(g.add(p, g.mul(g.add(mid, -.5), .95), g.mul(g.add(big, -.5), .75)), .42, .78); sc = g.op('MAXIMUM', g.ramp(g.noise(g.vec(r, (5, 60, 90), rot=(.2, .3, .1)), 9, 4, .7), .70, .76), g.ramp(g.noise(g.vec(r, (70, 9, 60), rot=(.5, .1, .4)), 9, 4, .7), .72, .77)); rub = g.mul(g.ramp(big, .55, .72), .5); c = g.mix(g.mul(e, wear), c, bare); c = g.mix(g.mul(sc, .22 * wear), c, bare); c = g.mix(g.mul(rub, .16 * wear), c, tuple(min(1, q * 2.2 + .02) for q in col)); c = g.mix(g.mul(g.ramp(g.occ(), .62, .18), .55), c, (.030, .024, .018))
    smear = g.ramp(g.noise(g.vec(r, (1, 1, 1)), 60, 3, .6, 1.2), .50, .70); return g.finish(c, g.add(rough, g.mul(mid, .16), g.mul(e, -.12 * wear), g.mul(smear, -oil), -.06), metal, g.add(g.mul(fine, grain), g.mul(sc, -.25), g.mul(mid, .10)), .5, 0)
def gunpoly(name, col, rough=.58, stipple=0.0, wear=.5):
    """moulded polymer; stipple = height of the pressed texture where attribute mask is 1"""
    g = G(name); r = g.attr('rest'); p = g.edge(.0014); mk = g.attr('mask', 'Fac'); fine = g.noise(r, 2300, 2, .7); mid = g.noise(r, 90, 5, .65); big = g.noise(r, 24, 4, .6); cell = g.voro(r, 620, 'DISTANCE_TO_EDGE'); c = g.mix(1.0, col, g.gray(g.add(.74, g.mul(mid, .28), g.mul(fine, .10), g.mul(big, .14))), 'MULTIPLY'); e = g.ramp(g.add(p, g.mul(g.add(mid, -.5), .9)), .40, .90); c = g.mix(g.mul(e, wear), c, tuple(min(1, q * 2.6 + .035) for q in col)); c = g.mix(g.mul(g.ramp(g.occ(), .62, .18), .6), c, tuple(q * .3 + .006 for q in col)); sc = g.ramp(g.noise(g.vec(r, (6, 50, 80), rot=(.3, .2, .1)), 8, 4, .7), .70, .77); c = g.mix(g.mul(sc, .25 * wear), c, tuple(min(1, q * 2.2 + .03) for q in col)); c = g.mix(g.mul(g.ramp(big, .52, .74), .20), c, (.075, .060, .045))
    return g.finish(c, g.add(rough, g.mul(mid, .16), g.mul(e, -.10), g.mul(mk, .10), -.07), 0, g.add(g.mul(fine, .16), g.mul(g.ramp(cell, .0, .16), mk, stipple), g.mul(sc, -.2)), .55, 0)
def gunwood(name, a=(.235, .095, .034), b=(.075, .026, .010), rough=.34):
    """oiled and varnished walnut, grain along x"""
    g = G(name); r = g.attr('rest'); p = g.edge(.0025); w = g.add(g.mul(g.sep(r)[2], 95.0), g.mul(g.sep(r)[1], 40.0), g.mul(g.noise(g.vec(r, (3.2, 22, 22)), 1.0, 4, .55, .8), 9.0)); ring = g.ramp(g.op('ABSOLUTE', g.op('SUBTRACT', g.op('FRACT', w), .5)), .06, .46); fib = g.noise(g.vec(r, (26, 420, 420)), 1.0, 4, .7); pore = g.ramp(g.noise(g.vec(r, (45, 900, 900)), 1.0, 2, .6), .62, .70); big = g.noise(r, 14, 4, .6); mid = g.noise(r, 110, 4, .6); c = g.mix(ring, a, b); c = g.mix(g.mul(fib, .55), c, tuple(q * 1.35 for q in a)); c = g.mix(g.mul(pore, .65), c, (.022, .009, .004)); c = g.mix(1.0, c, g.gray(g.add(.66, g.mul(big, .62))), 'MULTIPLY'); e = g.ramp(g.add(p, g.mul(g.add(mid, -.5), .9)), .35, .85); c = g.mix(g.mul(e, .55), c, (.36, .185, .080)); c = g.mix(g.mul(g.ramp(g.occ(), .62, .18), .65), c, (.018, .008, .004)); dent = g.ramp(g.noise(r, 75, 3, .6), .70, .78); c = g.mix(g.mul(dent, .35), c, (.040, .016, .008))
    return g.finish(c, g.add(rough, g.mul(mid, .16), g.mul(pore, .12), g.mul(e, .16), -.05), 0, g.add(g.mul(pore, -.30), g.mul(fib, .10), g.mul(dent, -.9), g.mul(mid, .10)), .45, 0)
def brushed(name, col=(.46, .455, .45), rough=.30, sc=(8, 900, 900), etch=0.0):
    """bare machined steel"""
    g = G(name); r = g.attr('rest'); l = g.noise(g.vec(r, sc), 1.0, 3, .7); big = g.noise(r, 40, 4, .6); spot = g.ramp(g.noise(r, 150, 5, .75), .66, .78); c = g.mix(1.0, col, g.gray(g.add(.70, g.mul(l, .34), g.mul(big, .26))), 'MULTIPLY'); c = g.mix(g.mul(spot, .45), c, (.10, .065, .040)); c = g.mix(g.mul(g.ramp(g.occ(), .62, .18), .7), c, (.03, .022, .016)); h = g.mul(l, .16)
    if etch: v = g.noise(g.vec(r, (1, 1, 1)), 95, 3, .5, 3.5); f = g.ramp(g.op('ABSOLUTE', g.op('SUBTRACT', g.op('FRACT', g.mul(v, 9.0)), .5)), .12, .30); c = g.mix(g.mul(f, etch), c, tuple(q * .34 for q in col)); h = g.add(h, g.mul(f, .12))
    return g.finish(c, g.add(rough, g.mul(l, .16), g.mul(spot, .3), -.05), 1.0, h, .4, 0)
def bone(name='bone'):
    """polished bone and horn with fine pores"""
    g = G(name); r = g.attr('rest'); p = g.edge(.002); fib = g.noise(g.vec(r, (30, 260, 260)), 1.0, 4, .7); big = g.noise(r, 32, 5, .6); pore = g.ramp(g.noise(g.vec(r, (90, 900, 900)), 1.0, 2, .6), .64, .72); c = g.mix(g.ramp(big, .35, .70), (.62, .52, .37), (.44, .31, .17)); c = g.mix(g.mul(fib, .40), c, (.70, .62, .47)); c = g.mix(g.mul(pore, .7), c, (.16, .085, .035)); c = g.mix(g.mul(g.ramp(g.occ(), .65, .20), .75), c, (.085, .045, .020)); return g.finish(c, g.add(.26, g.mul(big, .16), g.mul(pore, .2)), 0, g.add(g.mul(pore, -.35), g.mul(fib, .08)), .45, 0)
def lcd(name='lcd'): g = G(name); r = g.attr('rest'); return g.finish(g.mix(g.noise(r, 40, 2), (.50, .030, .018), (.62, .045, .025)), .16, 0, None, 0, 0)
def ink(name, col): g = G(name); r = g.attr('rest'); w = g.ramp(g.noise(r, 260, 4, .7), .30, .52); return g.finish(g.mix(w, tuple(q * .35 for q in col), col), .55, 0, None, 0, 0)
def handskin(name, tex, tint):
    """attributes red, crease, nail"""
    g = G(name); r = g.attr('rest'); c = g.image(tex, 'MH'); c = g.mix(1.0, c, tint, 'MULTIPLY'); n1 = g.noise(r, 70, 5, .6); n2 = g.noise(r, 620, 3, .65); pore = g.voro(r, 1500, 'DISTANCE_TO_EDGE'); c = g.mix(1.0, c, g.gray(g.add(.80, g.mul(n1, .26), g.mul(n2, .14))), 'MULTIPLY'); red = g.attr('red', 'Fac'); cr = g.attr('crease', 'Fac'); nl = g.attr('nail', 'Fac'); c = g.mix(g.mul(red, .30), c, (.40, .135, .10)); c = g.mix(g.mul(cr, .55), c, (.17, .065, .045)); vein = g.ramp(g.op('ABSOLUTE', g.op('SUBTRACT', g.noise(r, 26, 2, .5, .6), .5)), .05, .0); c = g.mix(g.mul(vein, .10), c, (.16, .17, .20)); c = g.mix(g.mul(nl, .42), c, (.52, .33, .27)); dirt = g.ramp(g.noise(r, 45, 5, .7), .52, .72); c = g.mix(g.mul(dirt, .16), c, (.12, .085, .06))
    return g.finish(c, g.add(.50, g.mul(n1, .14), g.mul(nl, -.26), g.mul(red, -.04)), 0, g.add(g.mul(g.ramp(pore, 0, .18), g.op('SUBTRACT', 1.0, nl), .22), g.mul(n2, g.op('SUBTRACT', 1.0, nl), .16)), .55, .5)
def eye(name='eye', iris=(.075, .035, .014)):
    """attribute `gz` = distance from the gaze axis in millimetres"""
    g = G(name); r = g.attr('rest'); d = g.attr('gz', 'Fac'); n = g.noise(r, 900, 3, .6); c = g.mix(g.ramp(d, 6.6, 11.0), (.60, .55, .51), (.50, .30, .25)); ir = g.mix(g.ramp(d, 2.2, 5.6), tuple(q * 1.9 for q in iris), iris); ir = g.mix(1.0, ir, g.gray(g.add(.45, g.mul(n, 1.1))), 'MULTIPLY'); c = g.mix(g.ramp(d, 6.35, 5.75), c, ir); c = g.mix(g.mul(g.ramp(d, 5.2, 6.0), g.ramp(d, 6.5, 6.0), .85), c, (.012, .008, .006)); c = g.mix(g.ramp(d, 2.55, 2.25), c, (.002, .002, .002)); return g.finish(c, .10, 0, None, 0, 1.0)
def scarf(name, a, b):
    """checked keffiyeh weave from the cloth's own coordinates (attribute `wv`: metres along and across)"""
    g = G(name); w = g.attr('wv'); x, y, _ = g.sep(w); r = g.attr('rest'); fine = g.noise(r, 1300, 2, .7); mid = g.noise(r, 40, 4, .6); cell = lambda q, f: g.op('SUBTRACT', g.op('FRACT', g.mul(q, f)), .5); u, v = cell(x, 62.0), cell(y, 62.0); dia = g.add(g.op('ABSOLUTE', u), g.op('ABSOLUTE', v)); f = g.ramp(dia, .30, .40); ln = g.op('MAXIMUM', g.ramp(g.op('ABSOLUTE', u), .40, .46), g.ramp(g.op('ABSOLUTE', v), .40, .46)); f = g.op('MAXIMUM', g.mul(f, g.ramp(dia, .80, .62)), g.mul(ln, .85)); c = g.mix(f, a, b); p = g.point()
    c = g.mix(1.0, c, g.gray(g.add(.66, g.mul(fine, .34), g.mul(mid, .28))), 'MULTIPLY'); c = g.mix(g.mul(g.ramp(p, .49, .41), .6), c, (.016, .013, .011)); return g.finish(c, .90, 0, g.add(g.mul(fine, .30), g.mul(f, .35), g.mul(g.noise(g.vec(w, (1, 3, 1)), 40, 3, .6, 1.0), .9)), .7, .75)
def glass(name, col=(.012, .013, .015), rough=.07): g = G(name); return g.finish(g.mix(1.0, col, (1, 1, 1), 'MULTIPLY'), rough, 0, None, 0, 1.0)
