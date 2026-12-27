"""Weapon modelling: every piece is made detailed and light at once. Design space: x forward, y left, z up, metres."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix, Euler
import matlib as M, cloth as cl
from gearkit import mesh, co, setco, nors, nz, join, tris, xf, mat4
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts', 'body.ttf')
class Gun:
    def __init__(s, mats): s.m = mats; s.hi = {}; s.lo = {}; s.part = 'gun'
    def put(s, hi, lo):
        for d, o in ((s.hi, hi), (s.lo, lo)):
            for q in (o if isinstance(o, list) else [o]):
                if q: d.setdefault(s.part, []).append(q)
        return hi
    # ---- solids
    def ext(s, pts, y0, y1, m, b=.0010, cuts=(), lo=True, lcuts=False, seg=3, ax='y', at=(0, 0, 0), rot=(0, 0, 0), lb=None, ang=30):
        """extruded outline (x, z) between y0 and y1 with rounded edges; cuts: [(pts, y0, y1)]"""
        T = mat4(at, rot); h = solid(pts, y0, y1, s.m[m]); [boolean(h, solid(c, a, d, s.m[c_m[0]] if c_m else s.m[m])) for c, a, d, *c_m in cuts]; bev(h, b, seg, ang); xf(h, T); l = None
        if lo:
            l = solid(pts, y0, y1, s.m[m])
            if lcuts: [boolean(l, solid(c, a, d, s.m[m])) for c, a, d, *_ in cuts]
            bev(l, b if lb is None else lb, 1, 32 if ang < 32 else ang); xf(l, T)
        s.put(h, l); return h
    def box(s, x0, x1, y0, y1, z0, z1, m, b=.0008, lo=True, **k): return s.ext([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], y0, y1, m, b, lo=lo, **k)
    def lathe(s, pr, m, at=(0, 0, 0), axis='x', lo=True, seg=56, ls=16, sy=1.0, ang=32, lpr=None, rot=(0, 0, 0)):
        """turned part, pr = [(position, radius)]"""
        T = mat4(at, rot); h = turn(rnd(pr), s.m[m], seg, axis, sy, ang); xf(h, T); l = None
        if lo: l = turn(lpr or pr, s.m[m], ls, axis, sy, 48); xf(l, T)
        s.put(h, l); return h
    def loft(s, st, m, n=64, k=90, ln=12, lk=9, lo=True, cap=True, det=None, at=(0, 0, 0), rot=(0, 0, 0), ts=None):
        """soft shape through stations (x, yc, zc, ry, rz, p); p = superellipse power. det(x, a, P) -> height"""
        st = np.array(st, float); X = st[:, 0]; f = lambda x: [np.interp(x, X, st[:, i]) if len(X) < 3 else _pch(X, st[:, i], x) for i in range(1, 6)]
        def b(nm, xs, nn, d):
            V, F = [], []; a = np.linspace(0, 2 * math.pi, nn, endpoint=False) + math.pi / nn
            for x in xs: yc, zc, ry, rz, p = f(x); q = 2 / p; V.append(np.stack([np.full(nn, x), yc + ry * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** q, zc + rz * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** q], 1))
            V = np.concatenate(V)
            if d and det: nn_ = nz(V - np.concatenate([np.tile([x, *f(x)[:2]], (nn, 1)) for x in xs])); V = V + nn_ * det(V[:, 0], np.tile(a, len(xs)), V)[:, None]
            for j in range(len(xs) - 1): F += [(j * nn + i, j * nn + (i + 1) % nn, (j + 1) * nn + (i + 1) % nn, (j + 1) * nn + i) for i in range(nn)]
            if cap: F += [tuple(range(nn))[::-1], tuple(range((len(xs) - 1) * nn, len(xs) * nn))]
            o = mesh(nm, V, F, s.m[m], np.zeros(len(V)), sharp=42); recalc(o); return o
        T = mat4(at, rot); e = (X[-1] - X[0]); xs = np.r_[X[0], np.linspace(X[0] + e * .004, X[-1] - e * .004, k), X[-1]]; h = b('lh', xs, n, True); xf(h, T); l = None
        if lo: l = b('ll', ts if ts is not None else np.linspace(X[0], X[-1], lk), ln, False); xf(l, T)
        s.put(h, l); return h
    def sweep(s, path, sec, m, det=None, n=70, ln=7, lo=True, lsec=None):
        """section sec (u along the bend, y across) carried along a path of (x, z); for curved magazines"""
        P = np.array(path, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t /= t[-1]; F_ = lambda u: np.stack([_pch(t, P[:, 0], u), _pch(t, P[:, 1], u)], -1)
        def b(nm, us, sc, d):
            C = F_(us); T = nz(np.gradient(F_(np.linspace(0, 1, 400)), axis=0)); T = np.stack([np.interp(us, np.linspace(0, 1, 400), T[:, i]) for i in (0, 1)], -1); V, F = [], []; k = len(sc)
            for c, tt, u in zip(C, T, us):
                N = np.array((-tt[1], tt[0])); N = -N if N[0] < 0 else N
                for (a, y) in sc: e = det(u, a, y) if (d and det) else (0, 0); aa, yy = a + e[0], y + e[1]; V.append((c[0] + N[0] * aa, yy, c[1] + N[1] * aa))
            for j in range(len(us) - 1): F += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for i in range(k)]
            F += [tuple(range(k))[::-1], tuple(range((len(us) - 1) * k, len(us) * k))]; o = mesh(nm, V, F, s.m[m], sharp=38); recalc(o); return o
        h = b('sh', np.linspace(0, 1, n), dens(sec, .0012), True); l = b('sl', np.linspace(0, 1, ln), lsec or sec, False) if lo else None; s.put(h, l); return h
    def tube(s, P, r, m, seg=12, ls=6, step=3, lo=True):
        from gearkit import tube
        h, l = tube('tb', P, r, s.m[m], seg, ls, step, (0, 0, 1) if abs(nz(np.array(P[-1], float) - np.array(P[0], float))[2]) < .9 else (0, 1, 0)); 
        if not lo: bpy.data.objects.remove(l); l = None
        s.put(h, l); return h
    # ---- small parts, only on the detailed model
    def pin(s, x, z, y, r=.0030, m='steel', slot=None, h=.0006, both=True):
        for q in ((1, -1) if both else (1 if y > 0 else -1,)):
            Y = abs(y) * q; o = turn(rnd([(0, r * 1.18), (h * .4, r * 1.18), (h * .45, r), (h, r), (h, r * .82), (h * .8, r * .78)], .0002), s.m[m], 32, 'z', 1, 30); xf(o, Matrix.Translation((x, Y, z)) @ Matrix.Rotation(-q * math.pi / 2, 4, 'X'))
            if slot == 'hex': boolean(o, xf(turn([(-.003, r * .50), (.003, r * .50)], s.m['dark'], 6, 'z', 1, 30), Matrix.Translation((x, Y, z)) @ Matrix.Rotation(-q * math.pi / 2, 4, 'X')))
            if slot == 'flat': c = solid([(-r * 1.2, -r * .13), (r * 1.2, -r * .13), (r * 1.2, r * .13), (-r * 1.2, r * .13)], -.0022, .0022, s.m['dark']); xf(c, mat4((x, Y, z), (0, 37 * q, 0))); boolean(o, c)
            s.put(o, None)
    def rivet(s, x, z, y, r=.0026, m='metal', both=True):
        for q in ((1, -1) if both else (1 if y > 0 else -1,)): o = turn([(0, r * 1.05), (.0004, r * 1.05), (.0009, r * .86), (.0013, r * .5), (.00145, 1e-5)], s.m[m], 28, 'z', 1, 70); xf(o, Matrix.Translation((x, abs(y) * q, z)) @ Matrix.Rotation(-q * math.pi / 2, 4, 'X')); s.put(o, None)
    def text(s, t, x, z, y, size, m='ink', h=.00018, rot=0, flip=False):
        """marking on the left (y > 0) or right side"""
        c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = size; c.extrude = h; c.resolution_u = 3
        try: c.font = bpy.data.fonts.load(FONT, check_existing=True)
        except Exception: pass
        o = cl.link(bpy.data.objects.new('t', c)); cl.active(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.view_layer.objects.active; o.data.materials.clear(); o.data.materials.append(s.m[m]); sg = 1 if y > 0 else -1; R = Matrix(((-sg, 0, 0), (0, 0, sg), (0, 1, 0))).to_4x4(); xf(o, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot) * sg, 4, 'Y') @ R); s.put(o, None); return o
    def groove(s, x0, x1, z0, z1, y, d, m, n, vert=True, w=.5, tilt=0.0):
        """row of raised ribs on a side face"""
        for i in range(n):
            if vert: a = x0 + (x1 - x0) * (i + .5) / n; ww = (x1 - x0) / n * w; pts = [(a - ww / 2 - tilt, z0), (a + ww / 2 - tilt, z0), (a + ww / 2 + tilt, z1), (a - ww / 2 + tilt, z1)]
            else: a = z0 + (z1 - z0) * (i + .5) / n; ww = (z1 - z0) / n * w; pts = [(x0, a - ww / 2 - tilt), (x1, a - ww / 2 + tilt), (x1, a + ww / 2 + tilt), (x0, a + ww / 2 - tilt)]
            for q in (1, -1): s.ext(pts, *sorted((q * (y - .0006), q * (y + d))), m, min(d * .6, .0006), lo=False, seg=2)
    def rail(s, x0, x1, z, m='alu', w=.0212, num=True):
        """toothed accessory rail with the true dovetail section"""
        h = .0094; sec = [(-w / 2 + .0026, 0), (w / 2 - .0026, 0), (w / 2 - .0026, .0032), (w / 2, .0058), (w / 2, .0068), (w / 2 - .0024, h), (-w / 2 + .0024, h), (-w / 2, .0068), (-w / 2, .0058), (-w / 2 + .0026, .0032)]; n = int((x1 - x0 - .005) / .010); p0 = x0 + (x1 - x0 - (n - 1) * .010 - .0050) / 2; base = [(-w / 2 + .0026, 0), (w / 2 - .0026, 0), (w / 2 - .0026, .0032), (w / 2 - .0008, .0050), (w / 2 - .0008, .0058), (-w / 2 + .0008, .0058), (-w / 2 + .0008, .0050), (-w / 2 + .0026, .0032)]; hh = [xsec(base, x0, x1, z, s.m[m], .0003)]; ll = [xsec(base, x0, x1, z, s.m[m], 0)]
        for i in range(n):
            a = p0 + i * .010; hh.append(xsec(sec, a, a + .0050, z, s.m[m], .00035)); ll.append(xsec([sec[j] for j in (3, 4, 5, 6, 7, 8)] , a, a + .0050, z, s.m[m], 0, True))
            if num and i % 2 == 0: o = s.text(str(i + 1), a + .0004, z + h, 0, .0040, 'ink'); s.hi[s.part].pop(); xf(o, Matrix.Translation((-(a + .0004), 0, -(z + h)))); xf(o, Matrix.Translation((a + .0038, .0030, z + h + .00005)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Rotation(-math.pi / 2, 4, 'X')); hh.append(o)
        s.put(hh, ll)
    def cartridge(s, x, z, y=0, L=.045, r=.0048, rot=0, bullet=True): s.lathe([(0, r), (.0012, r), (.0016, r * .86), (.0026, r * .86), (.0032, r), (L * .66, r * .97), (L * .74, r * .62), (L * .82, r * .60)], 'brass', (x, y, z), lo=True, seg=36, ls=8, rot=(0, rot, 0)); (s.lathe([(L * .80, r * .56), (L * .90, r * .50), (L * 1.10, r * .28), (L * 1.24, r * .06)], 'copper', (x, y, z), lo=True, seg=32, ls=8, rot=(0, rot, 0)) if bullet else None)
_pc = {}
def _pch(X, Y, x):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(X, Y)(x)
def recalc(o): bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
def solid(pts, y0, y1, m):
    n = len(pts); ar = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)); pts = list(pts) if ar > 0 else list(pts)[::-1]; V = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]; o = mesh('s', V, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [((i + 1) % n, i, i + n, (i + 1) % n + n) for i in range(n)], m, smooth=False); return recalc(o)
def boolean(o, c, op='DIFFERENCE'): b = o.modifiers.new('x', 'BOOLEAN'); b.object = c; b.operation = op; b.solver = 'EXACT'; b.material_mode = 'TRANSFER' if hasattr(b, 'material_mode') else b.material_mode; cl.active(o); bpy.ops.object.modifier_apply(modifier='x'); bpy.data.objects.remove(c); return o
def bev(o, w, seg, ang=30):
    if w: b = o.modifiers.new('b', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(ang); b.miter_outer = 'MITER_ARC'; cl.active(o); bpy.ops.object.modifier_apply(modifier='b')
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); o.data.set_sharp_from_angle(angle=math.radians(38 if seg > 1 else 50)); wn = o.modifiers.new('w', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 70; cl.active(o); bpy.ops.object.modifier_apply(modifier='w'); return o
def rnd(pr, r=.0007):
    """rounds the corners of a lathe profile"""
    P = [np.array(p, float) for p in pr]; out = [tuple(P[0])]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if lu < 1e-7 or lv < 1e-7: out.append(tuple(b)); continue
        if (u @ v) / (lu * lv) < -.97: out.append(tuple(b)); continue
        d = min(r, lu * .42, lv * .42); p0, p1 = b + u / lu * d, b + v / lv * d; out += [tuple(p0), tuple(.25 * p0 + .5 * b + .25 * p1), tuple(p1)]
    return out + [tuple(P[-1])]
def turn(pr, m, seg, axis, sy=1.0, ang=32):
    V, F = [], []
    for p, r in pr:
        for i in range(seg): a = 2 * math.pi * i / seg; c, s = r * math.cos(a) * sy, r * math.sin(a); V.append({'x': (p, c, s), 'z': (c, s, p), 'y': (s, p, c)}[axis])
    k = len(pr)
    for j in range(k - 1): F += [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for i in range(seg)]
    F += [tuple(range(seg))[::-1], tuple(range((k - 1) * seg, k * seg))]; return recalc(mesh('t', V, F, m, sharp=ang))
def xsec(pts, x0, x1, z, m, b, open_=False):
    """section in the y-z plane carried along x"""
    n = len(pts); V = [(x, y, z + q) for x in (x0, x1) for y, q in pts]; F = [((i + 1) % n, i, i + n, (i + 1) % n + n) for i in range(n if not open_ else n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]; o = recalc(mesh('x', V, F, m, smooth=False)); return bev(o, b, 2 if b else 1, 25)
def dens(sec, st):
    out = []; n = len(sec)
    for i in range(n): a, b = np.array(sec[i], float), np.array(sec[(i + 1) % n], float); k = max(1, int(np.linalg.norm(b - a) / st)); out += [tuple(a + (b - a) * j / k) for j in range(k)]
    return out
def rrect(w0, w1, h0, h1, r, k=5):
    """rounded rectangle outline"""
    o = []
    for cx, cy, a in ((w1 - r, h1 - r, 0), (w0 + r, h1 - r, 90), (w0 + r, h0 + r, 180), (w1 - r, h0 + r, 270)): o += [(cx + r * math.cos(math.radians(a + 90 * i / k)), cy + r * math.sin(math.radians(a + 90 * i / k))) for i in range(k + 1)]
    return o
def mats():
    return dict(steel=M.brushed('steel'), bright=M.brushed('bright', (.56, .55, .54), .24), metal=M.gunmetal('metal', (.040, .041, .045), .40, 0, tone=(.004, .004, .010)), park=M.gunmetal('park', (.050, .051, .050), .56, 0, wear=.65, grain=.22), blued=M.gunmetal('blued', (.027, .028, .032), .30, 0, tone=(.0, .001, .007), wear=.75, grain=.05), alu=M.gunmetal('alu', (.034, .035, .038), .50, 0, bare=(.50, .50, .51), wear=.7, grain=.16), tan=M.gunmetal('tan', (.225, .170, .110), .58, 0, bare=(.10, .098, .095), wear=.75, grain=.18, oil=.05), olive=M.gunmetal('olive', (.080, .084, .054), .60, 0, bare=(.24, .23, .20), wear=.55, grain=.18, oil=.04), poly=M.gunpoly('poly', (.024, .0245, .026), .57, .0), grip=M.gunpoly('grip', (.022, .0225, .024), .64, 1.1), gray=M.gunpoly('gray', (.070, .073, .072), .58, .9), wood=M.gunwood('wood'), rubber=M.hard('rubber', (.017, .017, .018), .84, 0, scratch=.10, grain=.4), dark=M.hard('dark', (.006, .006, .007), .75, 0, scratch=0, grain=.1), brass=M.brushed('brass', (.72, .47, .18), .26, (300, 300, 300)), copper=M.brushed('copper', (.60, .30, .17), .30, (300, 300, 300)), glass=M.glass('glass', (.020, .012, .030), .05), ink=M.ink('ink', (.55, .55, .53)), red=M.ink('red', (.50, .035, .02)), bone=M.bone('bone'), blade=M.brushed('blade', (.50, .49, .47), .22, (900, 14, 900), .0), forged=M.brushed('forged', (.115, .108, .100), .50, (120, 120, 120)), film=M.gunpoly('film', (.115, .118, .062), .42, 0, .3), tape=M.nylon('b', (.052, .054, .050), (.052, .054, .050), 'tape', .3, .52), pcb=M.hard('pcb', (.012, .085, .040), .38, 0, scratch=.1), lcd=M.lcd('lcd'), wirer=M.gunpoly('wirer', (.42, .020, .014), .38, 0, .1), wirey=M.gunpoly('wirey', (.52, .36, .030), .38, 0, .1), wireb=M.gunpoly('wireb', (.022, .055, .28), .38, 0, .1), can=M.gunmetal('can', (.085, .098, .060), .46, 0, bare=(.36, .35, .32), wear=.9, grain=.10), yellow=M.ink('yellow', (.62, .46, .05)), orange=M.gunpoly('orange', (.62, .17, .02), .42, 0, .2), green=M.gunpoly('green', (.060, .095, .050), .50, 0, .3), white=M.gunpoly('white', (.56, .56, .53), .5), rubberred=M.gunpoly('rubberred', (.34, .022, .014), .46, 0, .3))
