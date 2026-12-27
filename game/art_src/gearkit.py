"""Modelling helpers for equipment. Everything exists twice: a detailed version (hi) and a light one (lo) for the game."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree
from scipy.interpolate import RectBivariateSpline
from scipy.spatial import ConvexHull
import cloth as cl
from cloth import sm
nz = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
V3 = lambda *a: np.array(a, float)
class Part:
    def __init__(s, name, hi, lo, bone=None, uv=1.0, cage=.012, back=False): s.name, s.hi, s.lo, s.bone, s.uv, s.cage, s.back = name, [h for h in (hi if isinstance(hi, list) else [hi]) if h], lo, bone, uv, cage, back
def mesh(name, V, F, mat=None, mask=None, smooth=True, sharp=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.validate(); me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons)); me.update(); o = cl.link(bpy.data.objects.new(name, me))
    if mat: me.materials.append(mat)
    if mask is not None and len(mask) == len(me.vertices): a = me.attributes.new('mask', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(mask, np.float32).ravel())
    if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    return o
def co(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3).astype(float)
def setco(o, P): o.data.vertices.foreach_set('co', np.asarray(P, np.float32).ravel()); o.data.update()
def nors(o): a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('normal', a); return a.reshape(-1, 3).astype(float)
def xf(o, M): o.data.transform(M if isinstance(M, Matrix) else Matrix(M)); o.data.update(); return o
def mat4(p=(0, 0, 0), r=(0, 0, 0), s=1.0): return Matrix.LocRotScale(Vector(p), Euler([math.radians(x) for x in r]), Vector((s, s, s)) if isinstance(s, (int, float)) else Vector(s))
def join(L, name): L = [o for o in L if o]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]; (bpy.ops.object.join() if len(L) > 1 else None); o = bpy.context.view_layer.objects.active; o.name = o.data.name = name; return o
def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
def tree(objs, keep=None, M=None):
    V, F = [], []
    for o in objs:
        P = co(o); k = np.ones(len(P), bool) if keep is None else keep(o, P)
        if M is not None: P = (np.c_[P, np.ones(len(P))] @ np.array(M).T)[:, :3]
        b = len(V); V += [Vector(p) for p in P]; F += [tuple(b + i for i in f.vertices) for f in o.data.polygons if all(k[i] for i in f.vertices)]
    return BVHTree.FromPolygons(V, F)
class Tab:
    """smooth surface through a table of points T[b][a]; a in [-1,1], b in [0,1]"""
    def __init__(s, T, out, wrap=False, k=3):
        T = np.asarray(T, float); nb, na = T.shape[:2]; s.wrap = wrap; b = np.linspace(0, 1, nb)
        if wrap: T = np.concatenate([T[:, -4:], T, T[:, :5]], 1); a = (np.arange(-4, na + 5) / na) * 2 - 1
        else: a = np.linspace(-1, 1, na)
        s.f = [RectBivariateSpline(b, a, T[..., c], kx=min(k, nb - 1), ky=min(k, na - 1)) for c in range(3)]; s.out = out
    def __call__(s, a, b):
        P = np.stack([f.ev(b, a) for f in s.f], -1); da = np.stack([f.ev(b, a, dy=1) for f in s.f], -1); db = np.stack([f.ev(b, a, dx=1) for f in s.f], -1); N = nz(np.cross(da, db)); c = s.out(P) if callable(s.out) else np.broadcast_to(np.asarray(s.out, float), P.shape); return P, N * np.sign((N * c).sum(-1, keepdims=True))
def patch(tr, o, d, up, W, H, n=11, lift=.002, q=.8, order=2, reach=.6):
    """gently curved surface lying on a body: rays from the plane at o along d, polynomial fit, shifted outward"""
    o, d, up = Vector(o), Vector(d).normalized(), Vector(up); r = up.cross(d).normalized() * -1; up = d.cross(r).normalized() * -1 if d.cross(r).dot(up) < 0 else d.cross(r).normalized(); A, B, D = [], [], []
    for a in np.linspace(-1, 1, n):
        for b in np.linspace(-1, 1, n):
            h = tr.ray_cast(o + r * (a * W / 2) + up * (b * H / 2), d, reach)
            if h[0] is not None: A.append(a); B.append(b); D.append(h[3])
    A, B, D = map(np.array, (A, B, D)); X = lambda a, b: np.stack([np.ones_like(a), a, b, a * a, b * b, a * b] + ([a * a * b, a ** 4] if order > 2 else []), -1); c = np.linalg.lstsq(X(A, B), D, rcond=None)[0]
    for _ in range(3): e = D - X(A, B) @ c; w = np.abs(e) < 2.2 * e.std() + 1e-4; c = np.linalg.lstsq(X(A[w], B[w]), D[w], rcond=None)[0]
    e = X(A[w], B[w]) @ c - D[w]; c[0] -= np.quantile(e, q) + lift; g = np.linspace(-1, 1, 9); T = [[np.array(o + r * (a * W / 2) + up * (b * H / 2) + d * float(X(np.array(a), np.array(b)) @ c)) for a in g] for b in g]; return Tab(T, -np.array(d))
def sheet(name, S, W, H, t, r=.006, detail=None, outline=None, mat=None, res=.0028, na=5, nb=5, pw=2.3, inset=.0, aa=None, bb=None, ends=True):
    """raised panel on surface S. detail(x, z) -> (height, mask) in metres; outline(b) -> relative half width"""
    ol = outline or (lambda b: np.ones_like(b)); wrap = S.wrap
    def make(A, B, det):
        A, B = np.meshgrid(A, B); o = ol(B); d = np.minimum(B * H, (1 - B) * H) if ends else np.full_like(B, 9.0)
        if not wrap: d = np.minimum(d, (1 - np.abs(A)) * o * W / 2)
        x = A * o; P, N = S(x, B); q = np.clip(d / r, 0, 1); e = (1 - (1 - q) ** pw) ** (1 / pw); hh, mk = (detail(x * W / 2, B * H) if det and detail else (0.0, 0.0)); return P + N * (t * e + inset + hh * sm(0, r * .6, d))[..., None], np.broadcast_to(mk, A.shape), N
    def build(nm, A, B, det):
        P, mk, N = make(A, B, det); nb_, na_ = P.shape[:2]; idx = np.arange(nb_ * na_).reshape(nb_, na_); F = []
        for j in range(nb_ - 1):
            for i in range(na_ if wrap else na_ - 1): i2 = (i + 1) % na_; F.append((idx[j, i], idx[j, i2], idx[j + 1, i2], idx[j + 1, i]))
        a, b, c = P[0, 0], P[0, 1], P[1, 0]; n = np.cross(b - a, c - a); m = P.shape[0] // 2, P.shape[1] // 2; n = np.cross(P[m[0], (m[1] + 1) % na_] - P[m], P[min(m[0] + 1, nb_ - 1), m[1]] - P[m]); F = F if n @ N[m] > 0 else [f[::-1] for f in F]; return mesh(nm, P.reshape(-1, 3), F, mat, mk.ravel())
    ha = np.linspace(-1, 1, max(8, int(W / res)) + 1); hb = np.linspace(0, 1, max(8, int(H / res)) + 1)
    if wrap: ha = ha[:-1]; la = aa if aa is not None else np.linspace(-1, 1, na + 1)[:-1]
    else: k = min(.45, r / (W / 2)); la = aa if aa is not None else np.r_[-1, -(1 - k * .3), np.linspace(-(1 - k * 1.05), 1 - k * 1.05, max(2, na - 2)), 1 - k * .3, 1]
    k = min(.45, r / H); lb = bb if bb is not None else (np.r_[0, k * .3, np.linspace(k * 1.05, 1 - k * 1.05, max(2, nb - 2)), 1 - k * .3, 1] if ends else np.linspace(0, 1, nb)); return build(name + '_h', ha, hb, True), build(name + '_l', la, lb, False)
def molle(z0, n, pitch=.0381, h=.0024, w=.0125, x0=0.0, extra=None):
    """rows of webbing with bar tacks"""
    def f(x, z):
        hh = np.zeros_like(x); mk = np.zeros_like(x)
        for i in range(n): d = np.abs(z - (z0 + i * pitch)); row = sm(w, w - .0016, d); tk = ((x - x0) / .0381 + .5) % 1 - .5; tack = np.exp(-(tk * .0381 / .0017) ** 2); hh += row * (h * (1 + .25 * np.cos(tk * 2 * np.pi)) - h * .85 * tack); mk = np.maximum(mk, row * (1 - .5 * tack))
        if extra: e, m = extra(x, z); hh = np.maximum(hh, e); mk = np.maximum(mk, m)
        return hh, mk
    return f
def frame_path(P):
    P = np.asarray(P, float); T = nz(np.gradient(P, axis=0)); return P, T
def tube(name, P, r, mat=None, seg=8, lo_seg=5, lo_step=3, up=(0, 0, 1), closed=False, cap=True, rl=None):
    P, T = frame_path(P); r = np.broadcast_to(np.asarray(r, float), (len(P),))
    def b(nm, idx, sg, k=1.0):
        V, F = [], []; u = np.array(up, float); n = len(idx)
        for q, i in enumerate(idx):
            u = u - T[i] * (u @ T[i]); u = u / max(np.linalg.norm(u), 1e-6); w = np.cross(T[i], u)
            for s in range(sg): a = 2 * math.pi * s / sg; V.append(P[i] + (u * math.cos(a) + w * math.sin(a)) * r[i] * k)
        for q in range(n if closed else n - 1):
            for s in range(sg): a, c = q * sg + s, q * sg + (s + 1) % sg; e, f = ((q + 1) % n) * sg + s, ((q + 1) % n) * sg + (s + 1) % sg; F.append((a, c, f, e))
        if cap and not closed: F += [tuple(range(sg))[::-1], tuple(range((n - 1) * sg, n * sg))]
        return mesh(nm, V, F, mat, sharp=60)
    hi = b(name + '_h', list(range(len(P))), seg); li = list(range(0, len(P), lo_step)); li = li if closed or li[-1] == len(P) - 1 else li + [len(P) - 1]; return hi, b(name + '_l', li, lo_seg, 1.06)
def ribbon(name, P, N, w, t, mat=None, lo_step=3, tack=None):
    """flat strap along a path with given outward normals"""
    P, T = frame_path(P); N = nz(np.asarray(N, float)); N = nz(N - T * (N * T).sum(1, keepdims=True)); X = np.cross(T, N)
    def b(nm, idx, prof, mk):
        V, F, K = [], [], []; m = len(prof)
        for i in idx:
            for (x, y), k in zip(prof, mk): V.append(P[i] + X[i] * x * w / 2 + N[i] * y * t); K.append(k)
        for q in range(len(idx) - 1):
            for s in range(m - 1): a = q * m + s; F.append((a, a + 1, a + 1 + m, a + m))
        o = mesh(nm, V, F, mat, K, sharp=50); fix(o, N[idx[0]]); return o
    hi = b(name + '_h', range(len(P)), [(-1, 0), (-1, .75), (-.95, 1), (-.80, 1), (-.78, .86), (-.74, 1), (-.4, 1), (0, 1), (.4, 1), (.74, 1), (.78, .86), (.80, 1), (.95, 1), (1, .75), (1, 0)], [1] * 15); li = list(range(0, len(P), lo_step)); li = li if li[-1] == len(P) - 1 else li + [len(P) - 1]; return hi, b(name + '_l', li, [(-1, 0), (-1, .95), (1, .95), (1, 0)], [1] * 4)
def fix(o, n):
    """make the average normal agree with n"""
    s = sum((p.normal * p.area for p in o.data.polygons), Vector())
    if s.dot(Vector(n)) < 0: o.data.flip_normals()
def rbox(name, x0, x1, y0, y1, z0, z1, r, seg, mat=None, drop=()):
    bm = bmesh.new(); vs = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; [bm.faces.new([vs[i] for i in f]) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if r: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(r, .49 * min(x1 - x0, y1 - y0, z1 - z0)), segments=seg, profile=.5, affect='EDGES')
    dl = [f for f in bm.faces if any((f.normal - Vector(d)).length < .05 for d in drop)]; bmesh.ops.delete(bm, geom=dl, context='FACES'); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = cl.link(bpy.data.objects.new(name, me)); me.set_sharp_from_angle(angle=math.radians(50)); (me.materials.append(mat) if mat else None); return o
def soft(name, w, d, h, r=.006, bulge=.004, wr=.0012, vox=.0030, seed=0, mat=None, pipe=True, sag=0.0, top=1.0, drop=((0, -1, 0),)):
    """sewn pouch: x centred, y from 0 (body side) outwards, z from 0 up"""
    o = rbox(name + '_h', -w / 2, w / 2, 0, d, 0, h, r, 3, mat); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = vox; m.use_smooth_shade = True; cl.active(o); bpy.ops.object.modifier_apply(modifier='r'); lo = rbox(name + '_l', -w / 2, w / 2, 0, d, 0, h, r * .9, 1, mat, drop); s = Vector((seed * 1.7, seed * .9, seed * 2.3))
    def f(P):
        x, y, z = P.T; u, v, q = np.clip(2 * x / w, -1, 1), np.clip(2 * z / h - 1, -1, 1), np.clip(2 * y / d - 1, -1, 1); Q = P.copy(); Q[:, 1] += bulge * (1 - u ** 4) * (1 - v ** 4) * (y > d * .5) - sag * sm(.2, 1, v) * (y / d); Q[:, 0] += np.sign(x) * bulge * .45 * (1 - v ** 4) * (1 - q ** 4) * np.abs(u) ** 3; Q[:, 0] *= 1 - (1 - top) * (z / h); return Q
    P = f(co(o)); setco(o, P); N = nors(o); setco(lo, f(co(lo)))
    if wr: k = np.array([noise.noise(Vector(p) * 26 + s) * 1.0 + noise.noise(Vector((p[0] * 70, p[1] * 70, p[2] * 34)) + s) * .55 for p in P]); setco(o, P + N * (wr * k)[:, None])
    a = o.data.attributes.new('mask', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.zeros(len(P), np.float32)); L = [o]
    if pipe:
        c = r * .75; ins = r * .275; pts = []
        for cx, cz, a0 in ((w / 2 - c - ins, h - c - ins, 0), (-w / 2 + c + ins, h - c - ins, 90), (-w / 2 + c + ins, c + ins, 180), (w / 2 - c - ins, c + ins, 270)): pts += [(cx + c * math.cos(math.radians(a0 + q)), d - r * .30, cz + c * math.sin(math.radians(a0 + q))) for q in (0, 30, 60, 90)]
        pts = np.array(pts); den = []; n = len(pts)
        for i in range(n): a_, b_ = pts[i], pts[(i + 1) % n]; k = max(1, int(np.linalg.norm(b_ - a_) / .008)); den += [a_ + (b_ - a_) * j / k for j in range(k)]
        den = f(np.array(den)); den[:, 1] = np.minimum(den[:, 1], d - r * .25); ph, pl = tube(name + '_p', den, .0013, mat, 6, 3, 4, (0, 1, 0), True); bpy.data.objects.remove(pl); L.append(ph)
    return L, lo
def boxes(name, L, mat, r=.0015, seg=2):
    """several small bevelled boxes [(x0,x1,y0,y1,z0,z1)] -> hi, lo"""
    return [rbox(f'{name}_h{i}', *b, r, seg, mat) for i, b in enumerate(L)], [rbox(f'{name}_l{i}', *b, r, 1, mat) if r > .0024 else rbox(f'{name}_l{i}', *b, 0, 1, mat) for i, b in enumerate(L)]
def buckle(mat, s=1.0):
    """side release buckle, 25 mm, lying in the xz plane"""
    b = [(-.0155, .0155, 0, .0062, -.018, -.002), (-.0135, .0135, .0008, .0070, .000, .018), (-.0165, -.0118, .0005, .0058, -.009, .011), (.0118, .0165, .0005, .0058, -.009, .011), (-.0125, .0125, .0062, .0080, -.0155, -.0135), (-.0125, .0125, .0062, .0080, .0135, .0155)]; return [xf(rbox(f'bk{i}', *q, .0014, 2, mat), Matrix.Scale(s, 4)) for i, q in enumerate(b)]
def dense(P, step=.008):
    from scipy.interpolate import splprep, splev
    P = np.asarray(P, float); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); t, _ = splprep(P.T, s=0, k=min(3, len(P) - 1)); return np.stack(splev(np.linspace(0, 1, max(6, int(L / step))), t), 1)
