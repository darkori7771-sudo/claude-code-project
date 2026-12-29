"""Procedural twin-engine airliner (787/A350 proportions) with a clean Avia Muhojir livery, no lettering.
Axes: nose +X, left wing +Y, up +Z. Units: metres (length about 57 m)."""
import bpy, math, numpy as np
from mathutils import Vector

L = 57.0          # fuselage length
R = 2.95          # fuselage radius


def lerp(a, b, t): return a + (b - a) * t


def smooth(o, angle=35):
    for p in o.data.polygons: p.use_smooth = True
    m = o.modifiers.new('ws', 'WEIGHTED_NORMAL') if False else None
    return o


def mesh(name, verts, faces, mat=None, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if mat: me.materials.append(mat)
    if uv is not None:
        ul = me.uv_layers.new(name='UV')
        for l in me.loops: ul.data[l.index].uv = uv[l.vertex_index]
    for p in me.polygons: p.use_smooth = True
    return o


# ---------------------------------------------------------------- materials
def principled(name, base, metallic=0., rough=.35, coat=0., coat_rough=.05, emit=None, emit_s=0., spec=.5, alpha=1., trans=0., ior=1.45):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = coat_rough
    b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Alpha'].default_value = alpha
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['IOR'].default_value = ior
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_s
    return m


def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


NAVY = srgb('#0A2A66'); NAVY_D = srgb('#061B45'); SKY = srgb('#2FA8F5'); GOLD = srgb('#F7B52C'); WHITE = srgb('#F6F8FB')


# ---------------------------------------------------------------- fuselage profile
def fus_section(u):
    """u 0..1 nose->tail : returns (half width, half height, z centre)"""
    x = u * L
    nose = 7.6; tail0 = 0.66 * L
    if x < nose:
        t = x / nose
        r = R * (1 - (1 - t) ** 1.95) ** 0.60
        zc = -0.62 * (1 - t) ** 1.7          # drooped nose
        return r, r * (1 - .05 * (1 - t)), zc
    if x > tail0:
        t = (x - tail0) / (L - tail0)
        r = R * (1 - t ** 1.75) * 0.97 + R * .055
        r = min(r, R)
        zc = (R - r) * 0.80                  # tail sweeps up
        return r * (1 - .10 * t), r, zc
    return R, R, 0.


def fuselage_tex(path):
    """2:1 livery texture drawn with numpy: windows, doors, cockpit, belly, cheat line. No text."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 8192, 2048
    im = Image.new('RGB', (W, H), (246, 248, 251)); d = ImageDraw.Draw(im)
    # v: 0 top, .5 bottom ... mapped twice (left/right mirrored): v in 0..1 = angle 0..180deg from top
    def X(m): return m / L * W
    def Y(a): return a / 180 * H
    # belly: light grey blue
    ov = Image.new('L', (W, H), 0); dd = ImageDraw.Draw(ov); dd.rectangle([0, Y(128), W, H], fill=255)
    im.paste((203, 213, 226), (0, 0), ov)
    # tail colour sweep: navy, then sky, then gold thin
    def sweep(x_top, x_bot, col, w=None):
        pts = []
        for i in range(41):
            t = i / 40; a = 180 * t; xx = x_top + (x_bot - x_top) * (t ** 1.35)
            pts.append((X(xx), Y(a)))
        if w is None: poly = pts + [(W, H), (W, 0)]
        else: poly = pts + [(p[0] + X(w), p[1]) for p in pts[::-1]]
        d.polygon(poly, fill=col)
    sweep(36.6, 51.0, (247, 181, 44), 0.42)
    sweep(37.4, 51.8, (47, 168, 245), 1.7)
    sweep(39.3, 53.6, (10, 42, 102))
    # windows
    z = 81
    for i in range(0, 86):
        xm = 9.2 + i * .45
        if any(abs(xm - k) < .62 for k in (13.2, 23.6, 36.0)): continue
        cx, cy = X(xm), Y(z); d.rounded_rectangle([cx - 17, cy - 26, cx + 17, cy + 26], 15, fill=(196, 206, 220)); d.rounded_rectangle([cx - 13, cy - 22, cx + 13, cy + 22], 12, fill=(16, 24, 40))
    # doors
    for xm in (8.0, 13.2, 23.6, 36.0, 44.6):
        cx = X(xm); d.rounded_rectangle([cx - 62, Y(68), cx + 62, Y(103)], 22, outline=(150, 162, 182), width=6)
        d.rounded_rectangle([cx - 14, Y(77), cx + 14, Y(84)], 10, fill=(20, 28, 44))
    # panel lines
    for xm in np.arange(6, 52, 3.05): d.line([(X(xm), 0), (X(xm), H)], fill=(226, 231, 238), width=3)
    d.line([(X(5), Y(62)), (X(50), Y(62))], fill=(228, 233, 240), width=3)
    d.line([(X(5), Y(116)), (X(50), Y(116))], fill=(214, 221, 231), width=3)
    im = im.filter(ImageFilter.GaussianBlur(.8)); im.save(path)
    return path


def make_fuselage(tex):
    ns, na = 220, 96
    V = []; UV = []; F = []
    for i in range(ns):
        # denser in nose
        t = i / (ns - 1); u = t ** 1.35 if t < .5 else None
        u = (t * 1.0) if u is None else u
        u = .5 * (2 * t) ** 1.6 if t < .5 else 1 - .5 * (2 * (1 - t)) ** 1.15
        w, h, zc = fus_section(min(max(u, 1e-5), 1))
        for j in range(na + 1):
            a = 2 * math.pi * j / na           # 0 at top, clockwise
            V.append((L / 2 - u * L, w * math.sin(a), zc + h * math.cos(a)))
            v = a / math.pi; v = v if v <= 1 else 2 - v
            UV.append((u, 1 - v))
    for i in range(ns - 1):
        for j in range(na):
            a = i * (na + 1) + j; F.append((a, a + 1, a + na + 2, a + na + 1))
    m = principled('fus', WHITE, rough=.22, coat=.6, coat_rough=.04)
    nt = m.node_tree; img = nt.nodes.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(tex); img.interpolation = 'Cubic'
    nt.links.new(img.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color'])
    o = mesh('fuselage', V, F, m, UV)
    # cockpit glazing: patch slightly above the skin
    glass = principled('glass', (.004, .006, .012), rough=.05, coat=1., spec=.9)
    def skin(u, a, off=.03):
        w, h, zc = fus_section(u); return (L / 2 - u * L, (w + off) * math.sin(a), zc + (h + off) * math.cos(a))
    for sgn in (1, -1):
        panes = [((.0395, .0530), (4, 28), (6, 29)), ((.0425, .0590), (30, 50), (31, 48)), ((.0505, .0690), (51.5, 66), (50, 62))]
        for (u0, u1), (a00, a01), (a10, a11) in panes:
            n = 8; vv = []; ff = []
            for i in range(n + 1):
                t = i / n
                for j in range(n + 1):
                    s = j / n; u = lerp(u0 + .006 * s, u1 + .004 * s, t); a = math.radians(lerp(lerp(a00, a10, t), lerp(a01, a11, t), s)) * sgn
                    vv.append(skin(u, a, .012))
            for i in range(n):
                for j in range(n):
                    q = i * (n + 1) + j; ff.append((q, q + 1, q + n + 2, q + n + 1))
            mesh('cockpit', vv, ff, glass)
    return o


# ---------------------------------------------------------------- lifting surfaces
def airfoil(n=22, t=.12, camber=.02):
    xs = [.5 * (1 - math.cos(math.pi * i / n)) for i in range(n + 1)]
    def th(x): return 5 * t * (.2969 * math.sqrt(x) - .126 * x - .3516 * x * x + .2843 * x ** 3 - .1036 * x ** 4)
    def cm(x): return camber * 4 * x * (1 - x)
    up = [(x, cm(x) + th(x)) for x in xs]; lo = [(x, cm(x) - th(x)) for x in xs]
    return up[::-1] + lo[1:-1]              # closed loop, TE -> LE -> TE


def surface(name, stations, mat, mirror=True, vertical=False, thick=.12, camber=.018):
    """stations: list (span, x_le, z, chord, twist_deg, t/c, cant_deg)"""
    obs = []
    for s in ((1, -1) if mirror else (1,)):
        V = []; F = []; n = None
        for sp, xle, z, c, tw, tc, cant in stations:
            pf = airfoil(t=tc, camber=camber if not vertical else 0.); n = len(pf)
            ct = math.radians(cant)
            for px, pz in pf:
                a = math.radians(tw); qx = (px - .25) * math.cos(a) + pz * math.sin(a) + .25; qz = -(px - .25) * math.sin(a) + pz * math.cos(a)
                x = xle - qx * c; h = qz * c
                if vertical: V.append((x, h * 1., z))
                else: V.append((x, s * (sp - h * math.sin(ct)), z + h * math.cos(ct)))
        k = len(stations)
        for i in range(k - 1):
            for j in range(n):
                a = i * n + j; b = i * n + (j + 1) % n; q = (a, b, b + n, a + n)
                F.append(q if s > 0 else q[::-1])
        F.append(tuple(range((k - 1) * n, k * n)) if s < 0 else tuple(reversed(range((k - 1) * n, k * n))))
        obs.append(mesh(name, V, F, mat))
    return obs


def bez(p0, p1, p2, t): return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2


def make_wings():
    grey = principled('wing', srgb('#C9D3E0'), metallic=.15, rough=.30, coat=.35)
    st = []
    root_x = 6.0; half = 29.0
    for i in range(34):
        t = i / 33; sp = lerp(1.6, half, t)
        # leading edge sweep 32deg, raked tip
        rake = max(0, (t - .86) / .14); xle = root_x - (sp - 1.6) * math.tan(math.radians(33.5)) - 2.4 * rake ** 1.8
        yk = .36
        ch = lerp(12.4, 7.2, t / yk) if t < yk else lerp(7.2, 2.35, (t - yk) / (1 - yk))
        ch *= (1 - .62 * rake ** 1.6)
        z = -1.75 + (sp - 1.6) * math.tan(math.radians(6.0)) + 1.75 * t ** 2.6   # dihedral + flex
        st.append((sp, xle, z, ch, lerp(3.2, -1.2, t), lerp(.135, .09, t), 6 + 14 * t ** 2))
    surface('wing', st, grey)
    # flap track fairings
    fm = principled('fair', srgb('#DDE4EE'), rough=.3, coat=.3)
    for s in (1, -1):
        for sp in (7.6, 12.6, 17.8, 22.4):
            t = (sp - 1.6) / (half - 1.6); xle = root_x - (sp - 1.6) * math.tan(math.radians(33.5)); ch = lerp(12.4, 7.2, t / .36) if t < .36 else lerp(7.2, 2.35, (t - .36) / .64)
            z = -1.75 + (sp - 1.6) * math.tan(math.radians(6.0)) + 1.75 * t ** 2.6
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=(xle - ch * .92, s * sp, z - .36)); o = bpy.context.object
            o.scale = (2.1 * (1 - .35 * t), .26, .34); o.rotation_euler = (0, math.radians(4), 0); o.data.materials.append(fm)
            for p in o.data.polygons: p.use_smooth = True
    # stabilisers
    st = [(.8, -20.6, 1.35, 6.3, -1, .10, 6), (10.4, -28.0, 2.45, 2.15, -1, .09, 6), (10.75, -28.7, 2.50, 1.2, -1, .08, 6)]
    surface('hstab', st, grey, camber=0.)
    # fin (two tone: navy with sky + gold sweep)
    fin = principled('fin', NAVY, rough=.22, coat=.7)
    nt = fin.node_tree; g = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Position'], sep.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    # f = z*0.80 + x*0.62  -> diagonal bands
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; mx.inputs[1].default_value = .55; nt.links.new(sep.outputs['X'], mx.inputs[0])
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'; nt.links.new(sep.outputs['Z'], ad.inputs[0]); nt.links.new(mx.outputs[0], ad.inputs[1])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -12; mr.inputs['From Max'].default_value = 0; nt.links.new(ad.outputs[0], mr.inputs['Value'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
    e = cr.color_ramp.elements; e[0].position = 0; e[0].color = (*NAVY, 1); e[1].position = .345; e[1].color = (*GOLD, 1)
    for pos, c in ((.385, NAVY), (.44, SKY), (.60, NAVY)):
        q = e.new(pos); q.color = (*c, 1)
    nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    st = []
    for i in range(16):
        t = i / 15; z = lerp(1.9, 12.6, t); xle = -17.4 - (z - 1.9) * math.tan(math.radians(41)) + 2.6 * max(0, 1 - t * 5) ** 2 * 1.2
        xte = -26.7 - (z - 1.9) * math.tan(math.radians(17)); c = xle - xte
        if t > .93: c *= 1 - .28 * ((t - .93) / .07) ** 2; xle -= .9 * ((t - .93) / .07) ** 2
        st.append((0, xle, z, c, 0, .10, 0))
    surface('fin', st, fin, mirror=False, vertical=True)
    # wing-body fairing
    bf = principled('belly', srgb('#CBD5E2'), rough=.3, coat=.4)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=(-.6, 0, -1.9)); o = bpy.context.object
    o.scale = (9.6, 3.15, 1.75); o.data.materials.append(bf)
    for p in o.data.polygons: p.use_smooth = True


# ---------------------------------------------------------------- engines
def revolve(name, prof, mat, n=72, loc=(0, 0, 0)):
    V = []; F = []; k = len(prof)
    for x, r in prof:
        for j in range(n):
            a = 2 * math.pi * j / n; V.append((x + loc[0], r * math.sin(a) + loc[1], r * math.cos(a) + loc[2]))
    for i in range(k - 1):
        for j in range(n):
            a = i * n + j; b = i * n + (j + 1) % n; F.append((a, a + n, b + n, b))
    return mesh(name, V, F, mat)


def make_engines():
    cowl = principled('cowl', NAVY, rough=.18, coat=.9)
    lip = principled('lip', (.86, .88, .92), metallic=1., rough=.14)
    dark = principled('duct', (.05, .055, .065), rough=.5)
    metal = principled('noz', (.42, .43, .46), metallic=1., rough=.32)
    blade = principled('blade', (.30, .32, .36), metallic=.9, rough=.30)
    spin = principled('spin', (.72, .75, .80), metallic=.6, rough=.25)
    fans = []
    for s in (1, -1):
        ey = 9.75 * s; loc = (6.0, ey, -3.55)
        # outer cowl
        revolve('cowl', [(1.72, 1.83), (1.2, 1.95), (.4, 2.05), (-.8, 2.07), (-2., 1.96), (-3.1, 1.74), (-3.12, 1.62), (-2.2, 1.70)], cowl, loc=loc)
        revolve('lip', [(1.70, 1.835), (2.02, 1.74), (2.14, 1.64), (2.12, 1.55), (1.9, 1.47), (1.6, 1.44)], lip, loc=loc)
        revolve('duct', [(1.62, 1.44), (1.0, 1.47), (.3, 1.50), (.28, .02)], dark, loc=loc)
        revolve('core', [(-1.6, 1.25), (-2.9, 1.12), (-4.2, .80), (-4.22, .70), (-3.2, .74)], metal, loc=loc)
        revolve('plug', [(-3.2, .60), (-4.4, .42), (-5.2, .03)], metal, loc=loc)
        # fan
        V = []; F = []; nb = 20
        for b in range(nb):
            a0 = 2 * math.pi * b / nb; base = len(V)
            for i in range(9):
                t = i / 8; r = lerp(.42, 1.455, t); tw = math.radians(lerp(28, 62, t)); ch = lerp(.42, .62, math.sin(t * math.pi * .8)); lean = .22 * t * t
                for q in (-.5, .5):
                    ax = q * ch * math.cos(tw); an = a0 + lean + q * ch * math.sin(tw) / r
                    V.append((ax, r * math.sin(an), r * math.cos(an)))
            for i in range(8):
                k = base + 2 * i; F.append((k, k + 1, k + 3, k + 2))
        fan = mesh('fan', V, F, blade); fan.location = (loc[0] + .72, loc[1], loc[2]); fans.append(fan)
        o = revolve('spinner', [(1.28, .01), (1.18, .16), (.98, .30), (.74, .40), (.5, .44)], spin, loc=loc)
        # pylon
        V = []; F = []
        for i in range(12):
            t = i / 11; x = lerp(1.0, -5.4, t); zt = lerp(-1.42, -.62, min(1, t * 1.6)); zb = lerp(-1.62, -2.35, min(1, t * 1.3)); w = .30 * math.sin(math.pi * min(1, .12 + t * .86))
            V += [(loc[0] + x, ey - w, loc[2] + zt + 1.55 + 1.5), (loc[0] + x, ey + w, loc[2] + zt + 1.55 + 1.5), (loc[0] + x, ey + w, loc[2] + zb + 3.2), (loc[0] + x, ey - w, loc[2] + zb + 3.2)]
        for i in range(11):
            for j in range(4):
                a = 4 * i + j; b = 4 * i + (j + 1) % 4; F.append((a, b, b + 4, a + 4))
        F += [(0, 1, 2, 3), (47, 46, 45, 44)]
        mesh('pylon', V, F, principled('pyl', srgb('#D5DDE8'), rough=.3, coat=.3))
    return fans


def make_lights():
    out = []
    for nm, loc, col, st, r in (('navL', (-13.6, 29.0, 2.9), (1, .03, .02), 60, .16), ('navR', (-13.6, -29.0, 2.9), (.02, 1, .15), 60, .16), ('beacon', (3, 0, 3.05), (1, .05, .03), 80, .14), ('landL', (4.6, 3.6, -1.35), (1, .95, .85), 220, .22), ('landR', (4.6, -3.6, -1.35), (1, .95, .85), 220, .22)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=r, location=loc); o = bpy.context.object; o.name = nm
        o.data.materials.append(principled(nm, col, emit=col, emit_s=st)); out.append(o)
    return out


def build(tex='/work/avia/work/3d/livery.png', lights=True):
    import os
    os.makedirs(os.path.dirname(tex), exist_ok=True)
    if not os.path.exists(tex): fuselage_tex(tex)
    before = set(bpy.data.objects)
    make_fuselage(tex); make_wings(); fans = make_engines()
    if lights: make_lights()
    root = bpy.data.objects.new('PLANE', None); bpy.context.collection.objects.link(root)
    for o in set(bpy.data.objects) - before - {root}: o.parent = root
    return root, fans
