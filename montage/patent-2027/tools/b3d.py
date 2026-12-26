# 3D assets for the reel, rendered with Cycles (transparent background)
# usage: python b3d.py asset[:a-b[:step]] [asset ...]   ->  ../assets/r/<asset>/<frame>.png
import bpy, bmesh, math, sys, os, time
from mathutils import Vector, Matrix, Euler

A = os.path.abspath("../assets"); TEX = A + "/tex/"; OUT = A + "/r/"
FONT = {}
THREADS = int(os.environ.get("BT", "2")); SPP = int(os.environ.get("SPP", "40"))


def srgb(h, a=1.):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (a,)


def ease(t): t = max(0., min(1., t)); return 1 - (1 - t) ** 3
def ease5(t): t = max(0., min(1., t)); return 1 - (1 - t) ** 5
def smooth(t): t = max(0., min(1., t)); return t * t * (3 - 2 * t)


def reset(w=640, h=640, lens=85, dist=9.0, look=(0, 0, 0), elev=0., bg=.55, key=900, rim=700, fill=260, cam_x=0., low=(.10, .11, .14)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = "CYCLES"; c = s.cycles; c.device = "CPU"; c.samples = SPP; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
    c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 6; c.caustics_reflective = False; c.caustics_refractive = False
    s.render.film_transparent = True; s.render.resolution_x = w; s.render.resolution_y = h; s.render.resolution_percentage = int(os.environ.get("RP", "100"))
    s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGBA"; s.render.image_settings.compression = 40
    s.render.threads_mode = "FIXED"; s.render.threads = THREADS; s.render.use_persistent_data = True
    try: s.view_settings.view_transform = "Khronos PBR Neutral"
    except Exception: s.view_settings.view_transform = "Standard"
    wd = bpy.data.worlds.new("w"); s.world = wd; nt = wd.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputWorld"); b = nt.nodes.new("ShaderNodeBackground"); g = nt.nodes.new("ShaderNodeTexGradient"); m = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord"); r = nt.nodes.new("ShaderNodeValToRGB")
    m.inputs["Rotation"].default_value = (0, math.radians(-90), 0); nt.links.new(tc.outputs["Generated"], m.inputs["Vector"]); nt.links.new(m.outputs["Vector"], g.inputs["Vector"]); nt.links.new(g.outputs["Color"], r.inputs["Fac"])
    r.color_ramp.elements[0].color = low + (1,); r.color_ramp.elements[1].color = (1, 1, 1, 1); nt.links.new(r.outputs["Color"], b.inputs["Color"]); b.inputs["Strength"].default_value = bg; nt.links.new(b.outputs["Background"], o.inputs["Surface"])
    cd = bpy.data.cameras.new("c"); cd.lens = lens; cam = bpy.data.objects.new("c", cd); s.collection.objects.link(cam); s.camera = cam
    e = math.radians(elev); cam.location = Vector((look[0] + cam_x, look[1] - dist * math.cos(e), look[2] + dist * math.sin(e)))
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    def area(loc, size, pw, col=(1, 1, 1), sy=None):
        l = bpy.data.lights.new("a", "AREA"); l.energy = pw; l.color = col; l.shape = "RECTANGLE"; l.size = size; l.size_y = sy or size
        ob = bpy.data.objects.new("a", l); ob.location = loc; ob.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(ob); return ob
    area((-4.2, -5.0, 5.4), 3.2, key); area((5.6, -1.2, 3.0), 1.2, rim, (.86, .93, 1), 4.5); area((-5.2, 1.6, 1.4), 1.0, rim * .7, (1, .93, .8), 4.5); area((0, -7.5, -2.8), 5, fill)
    return s


def link(o): bpy.context.scene.collection.objects.link(o); return o


def mat(col="#ffffff", rough=.35, metal=0., coat=0., trans=0., emis=0., img=None, metal_img=None, ior=1.45, rough2=None, alpha=1.):
    m = bpy.data.materials.new("m"); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED") if nt and nt.nodes else None
    if b is None: m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    I = b.inputs; I["Base Color"].default_value = srgb(col); I["Roughness"].default_value = rough; I["Metallic"].default_value = metal; I["IOR"].default_value = ior
    I["Coat Weight"].default_value = coat; I["Coat Roughness"].default_value = .06; I["Transmission Weight"].default_value = trans; I["Alpha"].default_value = alpha
    if emis: I["Emission Color"].default_value = srgb(col); I["Emission Strength"].default_value = emis
    if img:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(TEX + img, check_existing=True); t.interpolation = "Cubic"; nt.links.new(t.outputs["Color"], I["Base Color"])
        if emis: nt.links.new(t.outputs["Color"], I["Emission Color"])
    if metal_img:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(TEX + metal_img, check_existing=True); t.image.colorspace_settings.name = "Non-Color"; nt.links.new(t.outputs["Color"], I["Metallic"])
    return m


def rrect(w, h, r, n=10, cut=0.):
    """rounded rectangle outline (counter-clockwise); cut = chamfered top-right corner"""
    p = []
    for cx, cy, a0, k in ((w / 2 - r, h / 2 - r, 0, 0), (-w / 2 + r, h / 2 - r, 90, 1), (-w / 2 + r, -h / 2 + r, 180, 2), (w / 2 - r, -h / 2 + r, 270, 3)):
        if k == 0 and cut:
            q = r * .5
            p += [(w / 2, h / 2 - cut - q * .4), (w / 2 - q * .28, h / 2 - cut + q * .28), (w / 2 - cut - q * .28 + q * .28, h / 2 - q * .28 + 0), (w / 2 - cut - q * .4, h / 2)]; continue
        for i in range(n + 1): a = math.radians(a0 + 90 * i / n); p.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return p


def slab(pts, th, bev=.02, front=None, back=None, side=None, uvw=None, seg=4, name="slab"):
    """solid plate in the XZ plane facing -Y, with a rounded edge and planar UVs"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("uv"); W = uvw or (max(p[0] for p in pts) - min(p[0] for p in pts), max(p[1] for p in pts) - min(p[1] for p in pts)); n = len(pts)
    cx = sum(p[0] for p in pts) / n; cz = sum(p[1] for p in pts) / n
    def normal(i):
        a, b = pts[i - 1], pts[(i + 1) % n]; d = Vector((b[1] - a[1], -(b[0] - a[0]))); return d.normalized() if d.length else Vector((0, 0))
    N = [normal(i) for i in range(n)]; prof = [(-bev * (1 - math.sin(t * math.pi / 2 / seg)), -th / 2 + bev * (1 - math.cos(t * math.pi / 2 / seg))) for t in range(seg + 1)]
    prof = prof + [(a, -b) for a, b in reversed(prof)]
    rings = []
    for off, y in prof: rings.append([bm.verts.new((pts[i][0] + N[i].x * off, y, pts[i][1] + N[i].y * off)) for i in range(n)])
    f1 = bm.faces.new(rings[0]); f2 = bm.faces.new(list(reversed(rings[-1]))); f1.material_index = 0; f2.material_index = 1
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n): f = bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n])); f.material_index = 2; f.smooth = True
    bm.normal_update()
    if f1.normal.y > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    for f in bm.faces:
        for l in f.loops: u = l.vert.co.x / W[0] + .5; v = l.vert.co.z / W[1] + .5; l[uv].uv = ((1 - u) if f is f2 else u, v)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new(name, me))
    for m in (front, back or side or front, side or front): me.materials.append(m)
    return o


def box(sx, sy, sz, loc=(0, 0, 0), m=None, bev=.05, seg=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = (sx, sy, sz); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = seg; b.limit_method = "NONE"
    for p in o.data.polygons: p.use_smooth = True
    n = o.modifiers.new("w", "WEIGHTED_NORMAL"); o.data.materials.append(m); return o


def sphere(r, loc, m, sc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r, location=loc); o = bpy.context.object; o.scale = sc
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(m); return o


def cyl(r, d, loc, m, rot=(0, 0, 0), bev=.02, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=d, location=loc, rotation=rot)
    else: bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=r, radius2=r2, depth=d, location=loc, rotation=rot)
    o = bpy.context.object
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 4; b.limit_method = "ANGLE"
    for p in o.data.polygons: p.use_smooth = True
    o.modifiers.new("w", "WEIGHTED_NORMAL"); o.data.materials.append(m); return o


def spline(prof, k=7):
    P = [Vector((a, b)) for a, b in prof]; out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for j in range(k):
            t = j / k; q = .5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3); out.append((max(q.x, .001), q.y))
    return out + [tuple(P[-1])]


def capsule(p, q, r, m):
    p, q = Vector(p), Vector(q); d = q - p; o = cyl(r, d.length, (p + q) / 2, m, d.to_track_quat("Z", "Y").to_euler(), 0); return [o, sphere(r, p, m), sphere(r, q, m)]


def lathe(prof, m, loc=(0, 0, 0), n=96):
    prof = spline(prof); bm = bmesh.new(); rings = []
    for r, z in prof: rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n): f = bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])); f.smooth = True
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1]); me = bpy.data.meshes.new("l"); bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new("l", me)); o.location = loc; me.materials.append(m); return o


def text(s, size, m, ext=.06, bev=.012, loc=(0, 0, 0), w="Black", sp=1., m2=None):
    c = bpy.data.curves.new("t", "FONT"); c.body = s; p = f"{A}/fonts/NotoSans-{w}.ttf"; c.font = bpy.data.fonts.load(p, check_existing=True); c.size = size; c.extrude = ext; c.bevel_depth = bev; c.bevel_resolution = 4; c.align_x = "CENTER"; c.align_y = "CENTER"; c.space_character = sp; c.resolution_u = 16
    o = link(bpy.data.objects.new("t", c)); o.rotation_euler = (math.pi / 2, 0, 0); o.location = loc; c.materials.append(m); return o


def empty(ch=(), loc=(0, 0, 0)):
    e = link(bpy.data.objects.new("e", None)); e.location = loc
    for c in ch: c.parent = e
    return e


GOLD = lambda r=.16: mat("#ffc12a", r, 1.0, .5)
CHROME = lambda: mat("#e9ecf2", .12, 1.0)


# ------------------------------------------------------------------ assets
def calendar(front, yaw, flip_from=None, back_col="#ECEEF2"):
    s = reset(880, 1040, 85, 16.2, (0, 0, .92), 5) if flip_from else reset(640, 700, 85, 10.4, (0, 0, .08), 6)
    face = mat(img=front, rough=.42, coat=.25); body = mat("#f2f3f6", .35, 0, .3); dark = mat("#1a1d25", .3, 0, .4)
    base = slab(rrect(2.62, 2.62, .24), .40, .07, body, body, dark); base.location.y = .10
    page = slab(rrect(2.44, 2.44, .16), .03, .012, face, body, body, (2.44, 2.44)); page.location.y = -.125; parts = [base, page]; ch = CHROME()
    for i in range(6):
        bpy.ops.mesh.primitive_torus_add(major_radius=.155, minor_radius=.034, major_segments=48, minor_segments=16, location=(-1.0 + i * .4, -.02, 1.28), rotation=(0, math.pi / 2, 0)); o = bpy.context.object; o.data.materials.append(ch)
        for p in o.data.polygons: p.use_smooth = True
        parts.append(o)
        h = cyl(.055, .02, (-1.0 + i * .4, -.143, 1.16), dark, (math.pi / 2, 0, 0), 0); parts.append(h)
    e = empty(parts); e.rotation_euler = Euler((math.radians(-4), 0, math.radians(yaw)))
    fl = None
    if flip_from:
        L, W, n = 2.44, 2.44, 40; bm = bmesh.new(); uv = bm.loops.layers.uv.new("uv"); vs = [[bm.verts.new((x, 0, 0)) for x in (-W / 2, W / 2)] for _ in range(n + 1)]
        for i in range(n):
            f = bm.faces.new((vs[i][0], vs[i][1], vs[i + 1][1], vs[i + 1][0])); f.smooth = True
            for l, (u, v) in zip(f.loops, ((0, 1 - i / n), (1, 1 - i / n), (1, 1 - (i + 1) / n), (0, 1 - (i + 1) / n))): l[uv].uv = (u, v)
        me = bpy.data.meshes.new("fl"); bm.to_mesh(me); bm.free(); fl = link(bpy.data.objects.new("fl", me)); fm = mat(img=flip_from, rough=.45, coat=.2)
        nt = fm.node_tree; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"); im = next(x for x in nt.nodes if x.type == "TEX_IMAGE"); g = nt.nodes.new("ShaderNodeNewGeometry"); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        nt.links.new(g.outputs["Backfacing"], mx.inputs["Factor"]); nt.links.new(im.outputs["Color"], mx.inputs[7]); mx.inputs[6].default_value = srgb("#e8eaef"); nt.links.new(mx.outputs[2], b.inputs["Base Color"]); me.materials.append(fm); fl.parent = e
    def pose(p):
        if not fl: return
        fl.hide_render = p > .955                                # the turned sheet is behind the block now
        me = fl.data; n = 40; L = 2.44; ang = math.radians(300) * p; curl = math.radians(95) * math.sin(math.pi * min(p * 1.15, 1)); y, z = -.165 - .02 * (p < .02), 1.20; pts = []
        for i in range(n + 1):
            pts.append((y, z)); a = -math.pi / 2 - (ang - curl * (i / n) ** 1.2 * (1 if p < .87 else 1)); y += math.cos(a) * L / n; z += math.sin(a) * L / n
        for i in range(n + 1):
            for k in (0, 1): me.vertices[i * 2 + k].co = ((-1.22, 1.22)[k], pts[i][0], pts[i][1])
        me.update()
    return s, e, pose


def A_cal_dec(f, n):
    if f == 0: A_cal_dec.c = calendar("dec.png", 20)
    A_cal_dec.c[1].rotation_euler.z = math.radians(20 + 62 * (1 - ease(f / (n - 1))))
def A_cal_jan(f, n):
    if f == 0: A_cal_jan.c = calendar("jan.png", -20, "dec.png")
    t = f / (n - 1); A_cal_jan.c[1].rotation_euler.z = math.radians(-20 - 40 * (1 - ease(min(t * 1.6, 1)))); A_cal_jan.c[2](smooth(max(0, (t - .22) / .78)))
def A_cal_year(f, n):
    if f == 0: A_cal_year.c = calendar("y27.png", -9, "y26.png")
    t = f / (n - 1); A_cal_year.c[1].rotation_euler.z = math.radians(-9 + 16 * (1 - smooth(t))); A_cal_year.c[2](smooth(t))


def A_arrow(f, n):
    if f == 0:
        reset(760, 700, 85, 11.6, (.08, 0, .12), 9, key=1000)
        red = mat("#ff3b3b", .22, 0, .8); cols = [mat("#ffffff", .3, 0, .6), mat("#ffe9a8", .3, 0, .6), mat("#ffd45a", .28, 0, .7), mat("#ffc928", .25, .2, .8)]; B = []
        for i in range(4): B.append(box(.62, .62, 1, (-1.45 + i * .92, .25, 0), cols[i], .10))
        c = bpy.data.curves.new("a", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .135; c.bevel_resolution = 10; c.resolution_u = 40; sp = c.splines.new("BEZIER"); P = [(-2.05, -.55, -1.20), (-.80, -.55, -.62), (.55, -.55, .28), (1.72, -.55, 1.62)]; sp.bezier_points.add(3)
        for bp, p in zip(sp.bezier_points, P): bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
        c.use_fill_caps = True; o = link(bpy.data.objects.new("a", c)); c.materials.append(red); hd = cyl(.42, .72, (0, 0, 0), red, (0, 0, 0), .04, 0.0)
        A_arrow.c = (B, c, hd, P, empty(B + [o, hd])); A_arrow.c[4].rotation_euler.z = math.radians(-16)
    B, c, hd, P, e = A_arrow.c; t = f / (n - 1); H = [.75, 1.25, 1.85, 2.55]
    for i, b in enumerate(B): k = ease5((t - i * .10) / .55); b.scale.z = max(.02, H[i] * k); b.location.z = -1.75 + H[i] * k / 2
    k = .06 + .94 * ease((t - .12) / .78); c.bevel_factor_end = k; c.bevel_factor_mapping_end = "SPLINE"
    dg = bpy.context.evaluated_depsgraph_get(); q = A_arrow.c[4].children[4] if len(A_arrow.c[4].children) > 4 else None
    def bez(u):
        s = u * 3; i = min(int(s), 2); v = s - i; bp = c.splines[0].bezier_points; p0, p1, p2, p3 = bp[i].co, bp[i].handle_right, bp[i + 1].handle_left, bp[i + 1].co; return ((1 - v) ** 3) * p0 + 3 * (1 - v) ** 2 * v * p1 + 3 * (1 - v) * v * v * p2 + v ** 3 * p3
    L = [bez(i / 200) for i in range(201)]; d = [0]
    for a, b in zip(L[:-1], L[1:]): d.append(d[-1] + (b - a).length)
    tgt = d[-1] * k; i = next(j for j in range(201) if d[j] >= tgt - 1e-6); i = max(i, 3); dr = (L[i] - L[i - 3]).normalized(); hd.location = L[i] + dr * .26; hd.rotation_euler = dr.to_track_quat("Z", "Y").to_euler()


def person(h, m, m2, x, y=0.):
    r = .30 * h / 2.2 * 1.15; body = lathe([(.0, 0), (r * 1.55, 0), (r * 1.68, .05 * h), (r * 1.62, .18 * h), (r * 1.42, .36 * h), (r * 1.18, .50 * h), (r * .82, .585 * h), (r * .42, .625 * h), (.001, .635 * h)], m, (x, y, -1.25)); hd = sphere(.168 * h, (x, y, -1.25 + .80 * h), m2); return [body, hd]


def A_family(f, n):
    if f == 0:
        reset(760, 640, 85, 10.6, (0, 0, -.12), 7)
        w = mat("#ffffff", .28, 0, .7); g = mat("#ffc928", .26, 0, .8); e = mat("#22c782", .26, 0, .8); hw = mat("#fff3ea", .3, 0, .6)
        A_family.e = empty(person(2.55, w, hw, -1.02) + person(2.38, g, hw, .98) + person(1.55, e, hw, -.02, -.85))
    t = f / (n - 1); A_family.e.rotation_euler.z = math.radians(-46 * (1 - ease(t)) + 0)


def A_kid(f, n):
    reset(420, 520, 85, 10.6, (0, 0, -.42), 7); person(1.75, mat("#22c782", .26, 0, .8), mat("#fff3ea", .3, 0, .6), 0)


def A_plus50(f, n):
    if f == 0:
        s = reset(1180, 620, 85, 12.2, (0, 0, 0), 3, bg=1.45, key=1500, rim=1300, fill=1000, low=(.42, .36, .26)); t = text("+50%", 2.5, GOLD(.17), .34, .045); t.data.materials.append(mat("#8a5a06", .3, 1.)); A_plus50.o = t; A_plus50.l = [o for o in s.objects if o.type == "LIGHT"][0]
    t = f / (n - 1); A_plus50.o.rotation_euler = (math.pi / 2, 0, math.radians(-26 * (1 - ease5(min(t * 2.2, 1))) + 7 * math.sin(t * math.pi * 1.2))); A_plus50.l.location.x = -7 + 14 * smooth(t); A_plus50.l.rotation_euler = (-A_plus50.l.location).to_track_quat("-Z", "Y").to_euler()


def A_bepul(f, n):
    if f == 0:
        s = reset(1300, 520, 85, 14.2, (0, 0, 0), 3, bg=1.45, key=1700, rim=1500, fill=1200, low=(.42, .36, .26)); A_bepul.o = text("БЕПУЛ", 2.35, GOLD(.13), .36, .05, sp=1.02); A_bepul.l = [o for o in s.objects if o.type == "LIGHT"][0]
    t = f / (n - 1); A_bepul.o.rotation_euler = (math.pi / 2, 0, math.radians(18 * (1 - ease5(min(t * 2.4, 1))) - 5 * math.sin(t * math.pi * 1.3))); A_bepul.l.location.x = -8 + 16 * smooth(t); A_bepul.l.rotation_euler = (-A_bepul.l.location).to_track_quat("-Z", "Y").to_euler()


def card(w, h, tex, r=.16, th=.075, back=None, metal_img=None, metal=0., rough=.32, side="#dfe3ea", coat=.5, cut=0.):
    return slab(rrect(w, h, r, 10, cut), th, th * .35, mat(img=tex, rough=rough, coat=coat, metal=metal, metal_img=metal_img), mat(img=back, rough=.4, coat=.3) if back else mat("#f4f5f8", .4, 0, .3), mat(side, .3, .3, .4), (w, h))


def sim_obj(k=1.): return card(2.0 * k, 2.64 * k, "sim.png", .20 * k, .10 * k, "sim_back.png", "sim_m.png", rough=.24, side="#c98d10", cut=.52 * k)
def bank_obj(k=1.): return card(3.17 * k, 2.0 * k, "bank.png", .17 * k, .065 * k, "bank_back.png", "bank_m.png", rough=.26, side="#8d95a6", coat=.8)


def A_i_snils(f, n): reset(640, 560, 85, 10.2, elev=5); o = card(3.05, 1.96, "snils.png", .2, .13, side="#58b98a"); o.rotation_euler = (math.radians(-8), math.radians(-5), math.radians(24))
def A_i_gos(f, n):
    reset(520, 700, 85, 10.2, elev=4); sc = slab(rrect(1.30, 2.66, .17), .02, .006, mat(img="phone.png", rough=.18, coat=.8, emis=.25), None, mat("#111318", .3), (1.30, 2.66)); sc.location.y = -.125; b = slab(rrect(1.46, 2.86, .25), .23, .06, mat("#14171f", .22, .3, .8), mat("#14171f", .3), mat("#aeb6c6", .2, 1.)); e = empty([sc, b]); e.rotation_euler = (math.radians(-6), math.radians(4), math.radians(-24))
def A_i_bio(f, n):
    reset(600, 640, 85, 10.2, elev=5); em = mat("#0fae6c", .3, 0, .7); b = slab(rrect(2.5, 2.5, .56), .42, .12, em, em, em); lines = []; w = mat("#ffffff", .3, 0, .6, emis=.25)
    def arc(r, a0, a1, z=0., rx=1.):
        c = bpy.data.curves.new("a", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .050; c.bevel_resolution = 8; c.use_fill_caps = True; sp = c.splines.new("POLY"); N = 48; sp.points.add(N)
        for i in range(N + 1): a = math.radians(a0 + (a1 - a0) * i / N); sp.points[i].co = (r * rx * math.cos(a), -.235, z + r * math.sin(a), 1)
        o = link(bpy.data.objects.new("a", c)); c.materials.append(w); lines.append(o)
    arc(.16, -10, 190, .06); arc(.36, -32, 205, .04); arc(.56, -18, 160, .02); arc(.56, 176, 222, .02); arc(.76, 20, 188, 0); arc(.76, -30, 6, 0); arc(.94, 48, 135, 0)
    for x0, z0, z1 in ((-.16, .06, -.52), (.16, .04, -.62)):
        c = bpy.data.curves.new("l", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .05; c.bevel_resolution = 8; c.use_fill_caps = True; sp = c.splines.new("POLY"); sp.points.add(8)
        for i in range(9): t = i / 8; sp.points[i].co = (x0 * (1 + .5 * t * t), -.235, z0 + (z1 - z0) * t, 1)
        o = link(bpy.data.objects.new("l", c)); c.materials.append(w); lines.append(o)
    e = empty([b] + lines); e.rotation_euler = (math.radians(-6), 0, math.radians(22))
def A_i_sim(f, n): reset(560, 660, 85, 10.2, elev=5); o = sim_obj(1.0); o.rotation_euler = (math.radians(-6), math.radians(6), math.radians(-24))
def A_i_bank(f, n): reset(680, 560, 85, 10.6, elev=5); o = bank_obj(1.0); o.rotation_euler = (math.radians(-8), math.radians(-8), math.radians(24))


def A_sim_spin(f, n):
    if f == 0: reset(760, 860, 85, 9.6, elev=4, key=1100, rim=1000); A_sim_spin.o = sim_obj(1.0)
    t = f / (n - 1); a = 540 * (1 - ease5(t)) - 14 * smooth(t); A_sim_spin.o.rotation_euler = (math.radians(-6), math.radians(6 * smooth(t)), math.radians(a))
def A_bank_spin(f, n):
    if f == 0: reset(980, 760, 85, 10.0, elev=4, key=1200, rim=1200); A_bank_spin.o = bank_obj(1.08)
    t = f / (n - 1); a = -340 * (1 - ease5(t)) + 20; A_bank_spin.o.rotation_euler = (math.radians(-8), math.radians(-7), math.radians(a))


def A_pin(f, n):
    if f == 0:
        reset(560, 700, 85, 10.2, (0, 0, .1), 6); red = mat("#e8232b", .22, 0, .9); wh = mat("#ffffff", .3, 0, .5); b = lathe([(.001, -1.45), (.05, -1.40), (.30, -.92), (.66, -.28), (.90, .22), (1.0, .62), (.95, 1.0), (.75, 1.32), (.42, 1.53), (.001, 1.60)], red); b.scale.y = .62
        d = cyl(.70, .16, (0, -.56, .62), wh, (math.pi / 2, 0, 0), .04); t = text("М", 1.12, red, .035, .01, (0, -.67, .60)); A_pin.e = empty([b, d, t])
    t = f / (n - 1) if n > 1 else 1; A_pin.e.rotation_euler = (0, 0, math.radians(-14 - 300 * (1 - ease5(t))))


def A_mall(f, n):
    if f == 0:
        reset(760, 860, 85, 17.6, (0, 0, .78), 17, key=1700, rim=1200, cam_x=0)
        wall = mat("#eef1f6", .4, 0, .3); glass = mat("#7fb4ff", .08, .2, .9); dark = mat("#1b2030", .35); base = mat("#2a2f3c", .5); parts = []
        parts.append(box(4.7, 3.1, .22, (0, 0, -1.86), base, .06)); A_mall.g = []
        for k in range(3):
            z = -1.25 + k * 1.02; gm = mat("#7fb4ff", .10, .15, .9); gm2 = next(x for x in gm.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); A_mall.g.append(gm2); parts.append(box(3.92, 2.42, .78, (0, 0, z), gm, .03)); parts.append(box(4.16, 2.66, .20, (0, 0, z + .50), wall, .05))
            for i in range(6): parts.append(box(.07, .05, .80, (-1.75 + i * .70, -1.235, z), wall, .01))
        sail = slab([(-1.05, 0), (1.15, 0), (1.02, .55), (.72, 1.15), (.2, 1.75), (-.45, 2.2), (-1.05, 2.45)], .16, .04, mat("#ffc928", .25, .2, .8), None, mat("#e0a80a", .3, .2, .6)); sail.location = (.25, .1, 1.42); parts.append(sail)
        sg = slab(rrect(2.9, .62, .10), .12, .03, mat(img="sign.png", rough=.3, coat=.6, emis=.35), None, mat("#0b2c66", .3), (2.9, .62)); sg.location = (0, -1.40, 1.30); parts.append(sg); dr = box(.95, .10, .70, (0, -1.24, -1.29), dark, .03); parts.append(dr)
        ye = mat("#ffc928", .2, 0, .8, emis=1.4); A_mall.p = sphere(.20, (1.72, -1.62, -1.2), ye); parts.append(A_mall.p); A_mall.e = empty(parts); A_mall.e.rotation_euler.z = math.radians(-27)
    t = f / (n - 1); A_mall.e.rotation_euler.z = math.radians(-27 - 24 * (1 - ease(min(t * 2.2, 1)))); k = smooth((t - .42) / .30); A_mall.p.location.z = -1.2 + 1.02 * k
    for i, b in enumerate(A_mall.g):
        on = smooth((t - .60) / .22) if i == 1 else 0; c0 = srgb("#7fb4ff"); c1 = srgb("#ffd54a"); b.inputs["Base Color"].default_value = tuple(c0[j] + (c1[j] - c0[j]) * on for j in range(3)) + (1,); b.inputs["Emission Color"].default_value = srgb("#ffc21a"); b.inputs["Emission Strength"].default_value = 1.5 * on


def A_license(f, n):
    if f == 0: reset(900, 700, 85, 10.2, elev=5); A_license.o = card(3.17, 2.0, "license.png", .17, .09, side="#c98aa6")
    t = f / (n - 1); A_license.o.rotation_euler = (math.radians(-8), math.radians(-6), math.radians(18 + 210 * (1 - ease5(t))))
def A_passport(f, n):
    if f == 0:
        reset(700, 860, 85, 10.4, elev=5); c = slab(rrect(2.0, 2.8, .14), .035, .012, mat(img="passport.png", rough=.42, coat=.25, metal_img="passport_m.png"), None, mat("#5f0d20", .5), (2., 2.8)); c.location.y = -.12; pg = slab(rrect(1.92, 2.72, .11), .18, .01, mat("#f6f1e6", .6)); bk = slab(rrect(2.0, 2.8, .14), .035, .012, mat("#6a1024", .5)); bk.location.y = .12; A_passport.e = empty([c, pg, bk])
    t = f / (n - 1); A_passport.e.rotation_euler = (math.radians(-7), math.radians(5), math.radians(-22 - 220 * (1 - ease5(t))))
def A_docs(f, n):
    if f == 0:
        reset(860, 900, 85, 11.4, elev=6); P = []
        for i in range(4): p = slab(rrect(2.05, 2.87, .10), .035, .012, mat(img="page.png", rough=.5), mat("#ffffff", .5), mat("#d7dbe3", .5), (2.05, 2.87)); P.append(p)
        A_docs.p = P; A_docs.e = empty(P)
    t = f / (n - 1)
    for i, p in enumerate(A_docs.p): k = ease5((t - .06 * i) / .8); p.location = ((-.62 + .42 * i) * k, -.10 * i, (.10 * i - .15) * k - 2.4 * (1 - k)); p.rotation_euler = (0, math.radians((-13 + 8.5 * i) * k), 0)
    A_docs.e.rotation_euler = (math.radians(-7), 0, math.radians(16))


def A_stamp(f, n):
    reset(620, 760, 85, 11.0, (0, 0, .15), 9); wd = mat("#c07a2c", .28, 0, .9); br = GOLD(.18); dk = mat("#15181f", .4, 0, .4)
    lathe([(.001, 1.95), (.30, 1.92), (.50, 1.74), (.56, 1.48), (.47, 1.20), (.27, .98), (.21, .72), (.24, .38), (.42, .12), (.60, .0), (.001, .0)][::-1], wd); cyl(1.02, .26, (0, 0, -.12), br, bev=.05); cyl(1.12, .52, (0, 0, -.52), wd, bev=.08); cyl(1.06, .14, (0, 0, -.86), dk, bev=.02)
def A_check(f, n):
    reset(420, 420, 85, 9.0, elev=4); em = mat("#1fbf7b", .22, 0, .9); d = cyl(1.12, .42, (0, 0, 0), em, (math.pi / 2, 0, 0), .13); w = mat("#ffffff", .25, 0, .7); K_ = [(-.52, -.28, .00), (-.13, -.28, -.40), (.56, -.28, .40)]; e = empty([d] + capsule(K_[0], K_[1], .165, w) + capsule(K_[1], K_[2], .165, w)); e.rotation_euler = (math.radians(-5), 0, math.radians(16))
def A_warn(f, n):
    reset(520, 480, 85, 9.4, (0, 0, .02), 4); pts = []; R = 1.28; r = .26
    for k in range(3):
        a = math.radians(90 + 120 * k); cx, cz = (R - .52) * 1.25 * math.cos(a), (R - .52) * 1.25 * math.sin(a) - .12
        for i in range(11): b = a + math.radians(-60 + 12 * i); pts.append((cx + r * 1.3 * math.cos(b), cz + r * 1.3 * math.sin(b)))
    y = mat("#ffc928", .24, 0, .9); d = mat("#14171f", .3, 0, .6); o = slab(pts, .42, .11, y, y, y); b = slab(rrect(.22, .62, .10), .10, .03, d, d, d); b.location = (0, -.24, .08); s_ = sphere(.135, (0, -.24, -.42), d, (1, .5, 1)); e = empty([o, b, s_]); e.rotation_euler = (math.radians(-4), 0, math.radians(16))


FR = dict(cal_dec=12, cal_jan=26, cal_year=24, arrow=22, family=14, plus50=24, bepul=26, sim_spin=40, bank_spin=44, pin=14, mall=28, license=14, passport=14, docs=14)
if __name__ == "__main__":
    for a in sys.argv[1:]:
        p = a.split(":"); nm = p[0]; n = FR.get(nm, 1); fr = list(range(n))
        if len(p) > 1: x, y = p[1].split("-"); fr = fr[int(x): int(y) + 1: int(p[2]) if len(p) > 2 else 1]
        os.makedirs(OUT + nm, exist_ok=True); fn = globals()["A_" + nm]; t0 = time.time(); fn(0, n)
        for f in fr:
            fn(f, n) if (f or n > 1) and not (f == 0) else None
            bpy.context.scene.render.filepath = f"{OUT}{nm}/{f:03d}.png"; bpy.ops.render.render(write_still=True)
        print("ASSET", nm, len(fr), "frames", round((time.time() - t0) / len(fr), 2), "s/frame", flush=True)
