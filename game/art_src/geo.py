"""Small geometry kit on top of Blender: accumulates indexed pieces per material, box-projected UVs in metres, vertex tint."""
import math, random
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
TILE = dict(brick=2.0, wallmix=3.0, clay=3.0, paving=3.0, dirt=4.0, wood=1.6, tile=1.6, dome=1.6, metal=1.0, ikat1=1.5, ikat2=1.5,
            carpet=1.6, crate=1.0, burlap=.5, concrete=2.0, carved=1.0, leaves=1.0, emit=1.0, water=2.0, plain=1.0, decalA=1.0, decalB=1.0, banA=1.0, banB=1.0)
pi = math.pi

class Geo:
    def __init__(s, seed=1):
        s.parts = {}; s.cols = []; s.occs = []; s.m = Matrix.Identity(4); s.st = []; s.rnd = random.Random(seed); s.tintmul = (1, 1, 1); s.nocol = False
    def push(s, x=0, y=0, z=0, rz=0, rx=0, ry=0, sc=1.0):
        s.st.append(s.m.copy()); s.m = s.m @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(rx), 4, 'X') @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Scale(sc, 4)
    def pop(s): s.m = s.st.pop()
    # ---- raw piece
    def add(s, mat, V, F, uv=None, smooth=False, tint=(1, 1, 1), grain=None, col=None, tile=None):
        """V verts, F faces (tuples), uv: per-face list of uv tuples or None -> projection; grain axis for wood"""
        W = [s.m @ Vector(v) for v in V]; T = tile or TILE[mat]; L = [Vector(v) for v in V]
        P = s.parts.setdefault(mat, dict(v=[], f=[], uv=[], sm=[], c=[])); b = len(P['v']); P['v'] += [tuple(w) for w in W]
        t = tuple(tint[i] * s.tintmul[i] for i in range(3))
        for k, f in enumerate(F):
            P['f'].append(tuple(b + i for i in f)); P['sm'].append(smooth); P['c'].append(t)
            if uv is not None and uv[k] is not None: P['uv'].append(list(uv[k])); continue
            src = L if grain else W; p = [src[i] for i in f]; n = Vector((0, 0, 0))
            for i in range(1, len(p) - 1): n += (p[i] - p[0]).cross(p[i + 1] - p[0])
            a = [abs(n.x), abs(n.y), abs(n.z)]; ax = a.index(max(a))
            if grain:
                g = 'xyz'.index(grain); rest = [i for i in range(3) if i != ax]
                if g == ax: ui, vi = rest
                else: vi = g; ui = [i for i in rest if i != g][0]
                o = s.rnd.random() if k == 0 else o
                P['uv'].append([(q[ui] / T + o, q[vi] / T + o * .7) for q in p])
            else:
                ui, vi = [(1, 2), (0, 2), (0, 1)][ax]; P['uv'].append([(q[ui] / T, q[vi] / T) for q in p])
        if col and not s.nocol: s.cols.append(([tuple(w) for w in W], [tuple(f) for f in F]))
    # ---- collision only
    def cbox(s, x0, y0, z0, x1, y1, z1, occ=True):
        V, F = boxvf(x0, y0, z0, x1, y1, z1); W = [tuple(s.m @ Vector(v)) for v in V]; s.cols.append((W, F))
        if occ and z1 - z0 > 2.4 and max(x1 - x0, y1 - y0) > 1.8: s.occs.append((W, F))
    def occ(s, x0, y0, z0, x1, y1, z1): V, F = boxvf(x0, y0, z0, x1, y1, z1); s.occs.append(([tuple(s.m @ Vector(v)) for v in V], F))
    # ---- primitives
    def box(s, x0, y0, z0, x1, y1, z1, mat, skip='', tint=(1, 1, 1), grain=None, col=True, tile=None, inv=False):
        """skip: string of faces to omit among -x +x -y +y -z +z written as 'wesnbt'"""
        V, F = boxvf(x0, y0, z0, x1, y1, z1); names = 'btsnwe'; F2 = [f[::-1] if inv else f for f, n in zip(F, names) if n not in skip]
        s.add(mat, V, F2, None, False, tint, grain, None, tile)
        if col and not s.nocol: s.cbox(x0, y0, z0, x1, y1, z1)
    def bbox(s, x0, y0, z0, x1, y1, z1, mat, c=.02, uv01=False, tint=(1, 1, 1), grain=None, col=True, tile=None):
        """box with chamfered edges"""
        X, Y, Z = (x0, x1), (y0, y1), (z0, z1); V = []; idx = {}
        for i in range(2):
            for j in range(2):
                for k in range(2):
                    for a in range(3):
                        p = [X[i] + (c if i == 0 else -c), Y[j] + (c if j == 0 else -c), Z[k] + (c if k == 0 else -c)]; p[a] = (X[i], Y[j], Z[k])[a]
                        idx[(i, j, k, a)] = len(V); V.append(tuple(p))
        F = []; UV = []
        def q(keys, uvs=None):
            f = [idx[k] for k in keys]; p = [Vector(V[i]) for i in f]; n = Vector((0, 0, 0))
            for i in range(1, len(p) - 1): n += (p[i] - p[0]).cross(p[i + 1] - p[0])
            ctr = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); mid = sum(p, Vector()) / len(p)
            if n.dot(mid - ctr) < 0: f.reverse(); uvs = uvs[::-1] if uvs else None
            F.append(tuple(f)); UV.append(uvs)
        cu = min(.12, c / max(x1 - x0, .001))
        for a in range(3):
            o = [i for i in range(3) if i != a]
            for e in range(2):
                ks = []
                for (g, h) in [(0, 0), (1, 0), (1, 1), (0, 1)]:
                    k = [0, 0, 0]; k[a] = e; k[o[0]] = g; k[o[1]] = h; ks.append((k[0], k[1], k[2], a))
                q(ks, [(cu, cu), (1 - cu, cu), (1 - cu, 1 - cu), (cu, 1 - cu)] if uv01 else None)
            for g in range(2):
                for h in range(2):
                    k0 = [0, 0, 0]; k0[o[0]] = g; k0[o[1]] = h; k1 = k0[:]; k1[a] = 1
                    q([(*k0, o[0]), (*k1, o[0]), (*k1, o[1]), (*k0, o[1])], [(0, 0), (0, 1), (cu, 1), (cu, 0)] if uv01 else None)
        for i in range(2):
            for j in range(2):
                for k in range(2): q([(i, j, k, 0), (i, j, k, 1), (i, j, k, 2)], [(0, 0), (cu, 0), (0, cu)] if uv01 else None)
        s.add(mat, V, F, UV if uv01 else None, False, tint, grain, None, tile)
        if col and not s.nocol: s.cbox(x0, y0, z0, x1, y1, z1)
    def quad(s, a, b, c, d, mat, uv=None, tint=(1, 1, 1), two=False, col=False, grain=None):
        s.add(mat, [a, b, c, d], [(0, 1, 2, 3)], [uv] if uv else None, False, tint, grain, col)
        if two: s.add(mat, [d, c, b, a], [(0, 1, 2, 3)], [uv[::-1]] if uv else None, False, tint, grain)
    def revolve(s, prof, mat, seg=16, a0=0, a1=2 * pi, tint=(1, 1, 1), smooth=True, urep=None, vscale=None, caps=False, inward=False, col=None, sx=1, sy=1):
        """prof: [(r,z)...] bottom->top"""
        full = abs(a1 - a0 - 2 * pi) < 1e-6; n = seg + 1; V = []; T = TILE[mat]; rm = max(p[0] for p in prof)
        vl = [0]
        for i in range(1, len(prof)): vl.append(vl[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
        cu = urep if urep else max(1, round((a1 - a0) * rm / T)); 
        for r, z in prof:
            for i in range(n):
                a = a0 + (a1 - a0) * i / seg; V.append((r * math.cos(a) * sx, r * math.sin(a) * sy, z))
        F, U = [], []
        for j in range(len(prof) - 1):
            for i in range(seg):
                a, b, c, d = j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i
                uv = [(i / seg * cu, vl[j] / T), ((i + 1) / seg * cu, vl[j] / T), ((i + 1) / seg * cu, vl[j + 1] / T), (i / seg * cu, vl[j + 1] / T)]
                f = (a, b, c, d)
                if inward: f = f[::-1]; uv = uv[::-1]
                F.append(f); U.append(uv)
        s.add(mat, V, F, U, smooth, tint)
        if caps:
            r, z = prof[-1]; 
            if r > 1e-4:
                C = [(r * math.cos(a0 + (a1 - a0) * i / seg) * sx, r * math.sin(a0 + (a1 - a0) * i / seg) * sy, z) for i in range(seg)]; s.add(mat, C, [tuple(range(seg))], None, False, tint)
            r, z = prof[0]
            if caps == 'both' and r > 1e-4:
                C = [(r * math.cos(a0 + (a1 - a0) * i / seg) * sx, r * math.sin(a0 + (a1 - a0) * i / seg) * sy, z) for i in range(seg)]; s.add(mat, C, [tuple(range(seg))[::-1]], None, False, tint)
        if col:
            k = 8; R, z0, z1 = col; V = [(R * math.cos(2 * pi * i / k + pi / 8) * sx, R * math.sin(2 * pi * i / k + pi / 8) * sy, z) for z in (z0, z1) for i in range(k)]
            F = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [tuple(range(k, 2 * k)), tuple(range(k))[::-1]]; s.cols.append(([tuple(s.m @ Vector(v)) for v in V], F))
    def cyl(s, r, z0, z1, mat, seg=12, r2=None, caps=True, **k): s.revolve([(r, z0), (r2 if r2 is not None else r, z1)], mat, seg, caps='both' if caps else False, **k)
    def tube(s, p0, p1, r, mat, seg=8, r2=None, tint=(1, 1, 1), caps=True):
        a, b = Vector(p0), Vector(p1); d = b - a; L = d.length; q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        s.st.append(s.m.copy()); s.m = s.m @ Matrix.Translation(a) @ q; nc = s.nocol; s.nocol = True; s.revolve([(r, 0), (r2 if r2 is not None else r, L)], mat, seg, tint=tint, caps='both' if caps else False); s.nocol = nc; s.pop()
    def poly(s, pts, mat, h, axis='z', tint=(1, 1, 1), grain=None, col=False):
        """extrude polygon pts (CCW) by h along local z"""
        n = len(pts); V = [(x, y, 0) for x, y in pts] + [(x, y, h) for x, y in pts]; tr = tessellate_polygon([[Vector((x, y, 0)) for x, y in pts]])
        F = []
        for t in tr:
            a, b, c = [Vector(V[i]) for i in t]; up = (b - a).cross(c - a).z > 0; t = tuple(t) if up else tuple(t)[::-1]
            F.append(tuple(i + n for i in t)); F.append(t[::-1])
        for i in range(n): j = (i + 1) % n; F.append((i, j, j + n, i + n))
        s.add(mat, V, F, None, False, tint, grain, col)
    # ---- walls
    def awall(s, x0, y0, x1, y1, z0, z1, t, mat, ops=(), mrev=None, top=True, tint=(1, 1, 1), sides='fb', ends=True, col=True):
        """straight wall from (x0,y0) to (x1,y1), thickness t (centred). ops: list of (s_mid, width, spring, apex) arched openings from the floor.
        sides: f = left side of the direction, b = right side"""
        d = Vector((x1 - x0, y1 - y0, 0)); L = d.length; ang = math.degrees(math.atan2(d.y, d.x)); s.push(x0, y0, z0, ang); H = z1 - z0; h = t / 2
        pts = [(0, 0)]; arcs = []
        for (m, w, sp, ap) in sorted(ops):
            c = archcurve(w, sp, ap); a = [(m - w / 2, 0)] + [(m + x, z) for x, z in c] + [(m + w / 2, 0)]; pts += a; arcs.append(a)
        pts += [(L, 0), (L, H), (0, H)]
        tri = tessellate_polygon([[Vector((x, z, 0)) for x, z in pts]]); V = [(x, 0, z) for x, z in pts]
        F = []
        for tt in tri:
            a, b, c = [pts[i] for i in tt]; ccw = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0; F.append(tuple(tt) if ccw else tuple(tt)[::-1])
        if 'b' in sides: s.add(mat, [(x, -h, z) for x, _, z in V], F, None, False, tint)
        if 'f' in sides: s.add(mat, [(x, h, z) for x, _, z in V], [f[::-1] for f in F], None, False, tint)
        if top: s.add(mat, [(0, -h, H), (L, -h, H), (L, h, H), (0, h, H)], [(0, 1, 2, 3)], None, False, tint)
        if ends: s.add(mat, [(0, -h, 0), (0, h, 0), (0, h, H), (0, -h, H)], [(0, 3, 2, 1)], None, False, tint); s.add(mat, [(L, -h, 0), (L, h, 0), (L, h, H), (L, -h, H)], [(0, 1, 2, 3)], None, False, tint)
        T = TILE[mrev or mat]
        for a in arcs:
            V2 = [(x, -h, z) for x, z in a] + [(x, h, z) for x, z in a]; n = len(a); F2 = []; U2 = []; l = 0
            for i in range(n - 1):
                l2 = l + math.hypot(a[i + 1][0] - a[i][0], a[i + 1][1] - a[i][1]); F2.append((i + 1, i, n + i, n + i + 1)); U2.append([(0, l2 / T), (0, l / T), (t / T, l / T), (t / T, l2 / T)]); l = l2
            s.add(mrev or mat, V2, F2, U2, True, tint)
        if col and not s.nocol:
            cur = 0
            for (m, w, sp, ap) in sorted(ops):
                if m - w / 2 > cur + .01: s.cbox(cur, -h, 0, m - w / 2, h, H)
                cur = m + w / 2; s.cbox(m - w / 2, -h, ap, m + w / 2, h, H)
                for fr in (.30, .62): 
                    xx = w / 2 * (1 - fr * .5); zz = archz(xx, w, sp, ap); s.cbox(m - w / 2, -h, zz, m - xx, h, ap); s.cbox(m + xx, -h, zz, m + w / 2, h, ap)
            if L > cur + .01: s.cbox(cur, -h, 0, L, h, H)
        s.pop()

def boxvf(x0, y0, z0, x1, y1, z1):
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return V, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (3, 0, 4, 7), (1, 2, 6, 5)]
def archz(x, w, sp, ap): return sp + (ap - sp) * max(0.0, 1 - (abs(x) / (w / 2)) ** 1.35) ** .62
def archcurve(w, sp, ap, n=14):
    out = []
    for i in range(n + 1):
        a = pi * i / n; x = -w / 2 * math.cos(a); out.append((x, archz(x, w, sp, ap)))
    return out
