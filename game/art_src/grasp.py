"""Natural grips. Wrist position and all finger joints are solved together so that skin touches the object without entering it,
neighbouring fingers lie side by side and every joint stays in a comfortable human range. Weapon space: x right, y forward, z up."""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector
from scipy.optimize import least_squares
from scipy.spatial import ConvexHull
import human
FING = ('index', 'middle', 'ring', 'pinky'); nz = lambda v: np.asarray(v, float) / max(np.linalg.norm(v), 1e-9)
def rotv(v):
    """rotation vector (radians) -> 3x3"""
    a = np.linalg.norm(v)
    if a < 1e-9: return np.eye(3)
    k = np.asarray(v) / a; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
def quat(R): q = Matrix(R).to_quaternion(); return np.array((q.w, q.x, q.y, q.z))
def qmul(a, b): w1, x1, y1, z1 = np.moveaxis(a, -1, 0); w2, x2, y2, z2 = np.moveaxis(b, -1, 0); return np.stack([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2], -1)
def dqs(P, W, X):
    """dual quaternion skinning: fingers keep their thickness when they bend"""
    Q = np.array([quat(x[:3, :3]) for x in X]); Q[(Q @ Q[0]) < 0] *= -1; T = np.array([x[:3, 3] for x in X]); D = .5 * qmul(np.c_[np.zeros(len(T)), T], Q); q, d = W @ Q, W @ D; n = np.linalg.norm(q, axis=1, keepdims=True); q, d = q / n, d / n; c = q * np.array((1, -1, -1, -1)); t = 2 * qmul(d, c)[:, 1:]; u, w = q[:, 1:], q[:, :1]; return P + 2 * np.cross(u, np.cross(u, P) + w * P) + t
class Solid:
    """union of convex pieces with a signed distance"""
    def __init__(s, pieces): s.E = [ConvexHull(np.asarray(p, float), qhull_options='QJ').equations for p in pieces]
    def __call__(s, P): return np.min([(P @ e[:, :3].T + e[:, 3]).max(1) for e in s.E], 0) if s.E else np.full(len(P), 9.0)
def box(x0, x1, y0, y1, z0, z1, c=0.0):
    """box, long edges along y cut by c"""
    return [(x, y, z) for y in (y0, y1) for x, z in ((x0 + c, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0 + c, z1), (x0, z1 - c), (x0, z0 + c))]
class Hand:
    def __init__(s, H, side):
        s.S = side; s.J = human.joints(H); names, M = human.weights(); s.b = [f'hand_{side}'] + [f'{f}_0{k}_{side}' for f in FING + ('thumb',) for k in (1, 2, 3)]; ix = [names.index(b) for b in s.b]; m = M[:, ix].sum(1); s.id = np.where((m > .5) & H['body'])[0]; s.P = H['P'][s.id]; s.W = M[s.id][:, ix] / m[s.id][:, None]; h = lambda b: np.array(s.J[f'{b}_{side}'][0]); t = lambda b: np.array(s.J[f'{b}_{side}'][1]); s.h = h('hand'); sg = 1 if side == 'l' else -1; s.n = nz(np.cross(h('index_01') - s.h, h('pinky_01') - s.h) * sg); s.d = nz((h('index_01') + h('middle_01') + h('ring_01')) / 3 - s.h); s.head = np.array([s.J[b][0] for b in s.b]); s.tail = np.array([s.J[b][1] for b in s.b])
        me = bpy.data.meshes.new('t'); me.from_pydata([tuple(p) for p in H['P']], [], [f for f, g in zip(H['F'], H['G']) if g == 'body']); me.update(); s.N = np.array([v.normal[:] for v in me.vertices])[s.id]; bpy.data.meshes.remove(me); s.ax, s.ab, s.pal, s.rad = {}, {}, {}, {}
        for f in FING + ('thumb',):
            q = s.P[s.W[:, s.k(f, 3)] > .6]
            if f == 'thumb': c = q - q.mean(0); dn = np.linalg.svd(c)[2][2]; dn = dn * np.sign(dn @ (q.mean(0) - (h('middle_01') + s.h) / 2)); s.tn = dn
            else: dn = s.n
            for k in (1, 2, 3): j = s.k(f, k); d = nz(s.tail[j] - s.head[j]); up = nz(dn - d * (dn @ d)); s.ax[f, k] = nz(np.cross(d, -up) * -1) * 1.0; s.ax[f, k] = nz(np.cross(up, d)) * -1; s.ab[f, k] = up; v = np.where((s.W[:, j] > .55) & (s.N @ up < -.35))[0]; s.pal[f, k] = v; a = s.P[s.W[:, j] > .6] - s.head[j]; s.rad[f, k] = np.median(np.linalg.norm(a - (a @ d)[:, None] * d, axis=1))
        for f in FING + ('thumb',):                                            # positive bend must close the hand
            for k in (1, 2, 3):
                R = rotv(s.ax[f, k] * .3); d = s.tail[s.k(f, k)] - s.head[s.k(f, k)]
                if (R @ d - d) @ s.ab[f, k] > 0: s.ax[f, k] = -s.ax[f, k]
        pc = s.W[:, 0] > .8; rel = (s.P - s.h) @ s.d; ln = np.linalg.norm((h('middle_01') - s.h)); s.palm = np.where(pc & (s.N @ s.n < -.5) & (rel > .25 * ln) & (rel < .95 * ln))[0]; w = (h('index_01') + h('thumb_02')) / 2; s.web = np.argsort(np.linalg.norm(s.P - w, axis=1))[:6]
    def k(s, f, k): return 1 + 3 * (FING + ('thumb',)).index(f) + k - 1
    def rots(s, q):
        """joint parameters (degrees) -> local rotation of every finger bone. thumb: opposition (towards the palm), abduction, roll, middle and end joint"""
        R = {}; a = np.radians(q)
        for i, f in enumerate(FING): b1, ab, b2, b3 = a[4 * i:4 * i + 4]; R[f, 1] = rotv(s.ab[f, 1] * ab) @ rotv(s.ax[f, 1] * b1); R[f, 2] = rotv(s.ax[f, 2] * b2); R[f, 3] = rotv(s.ax[f, 3] * b3)
        t = a[16:21]; sg = 1 if s.S == 'r' else -1; R['thumb', 1] = rotv(s.n * t[1] * sg) @ rotv(s.d * t[0] * -sg) @ rotv(nz(s.tail[s.k('thumb', 1)] - s.head[s.k('thumb', 1)]) * t[2]); R['thumb', 2] = rotv(s.ax['thumb', 2] * t[3]); R['thumb', 3] = rotv(s.ax['thumb', 3] * t[4]); return R
    def fk(s, R, X0=np.eye(4)):
        X = [X0]
        for f in FING + ('thumb',):
            m = X0
            for k in (1, 2, 3): h = s.head[s.k(f, k)]; l = np.eye(4); l[:3, :3] = R[f, k]; l[:3, 3] = h - R[f, k] @ h; m = m @ l; X.append(m)
        return np.array(X)
    def lbs(s, X, ids=slice(None)): P = np.c_[s.P[ids], np.ones(len(s.P[ids]))]; return np.einsum('ij,jkl,il->ik', s.W[ids], X[:, :3, :], P)
    def place(s, w, R0, t0): """wrist frame"""; X = np.eye(4); X[:3, :3] = R0 @ rotv(np.radians(w[3:6])); X[:3, 3] = t0 + w[:3] / 1000 - X[:3, :3] @ s.h; return X
    def frame(s, d, n):
        """rotation that turns the hand axis to d and its back to n"""
        B = lambda d, n: np.stack([nz(d), nz(np.cross(nz(n - nz(d) * (n @ nz(d))), nz(d))), nz(n - nz(d) * (n @ nz(d)))], 1); return B(np.array(d, float), np.array(n, float)) @ B(s.d, s.n).T
# relaxed closing hand: proximal, spread, middle, end joint; thumb: bend, sweep, roll, bend, bend
REST = dict(fist=[48, -2, 66, 30, 58, 0, 78, 38, 62, 1, 80, 40, 64, 3, 78, 40, 34, -4, 0, 14, 16], clamp=[26, 0, 30, 15, 34, 0, 42, 22, 40, 0, 36, 18, 44, -4, 28, 14, 26, 0, 0, 10, 12])
def solve(hand, solid, R0, t0, prior, targets=(), contacts=(), wrist_free=(9, 16), skip=(), pen=.35, extra=None, label='', w0=(0, 0, 0, 0, 0, 0)):
    """targets: (kind, name, point, sigma mm); contacts: (finger, phalanx, sigma mm) or ('palm', 0, sigma)"""
    s = hand; q0 = np.r_[np.array(w0, float), np.array(prior, float)]; sub = np.arange(0, len(s.P)); ia = 24 if extra else 12; lo = np.r_[[-60] * 3, [-55] * 3, [-12, -ia, 0, -8], [-12, -12, 0, -8] * 3, [-15, -38, -32, -6, -10]]; hi = np.r_[[60] * 3, [55] * 3, [92, ia, 105, 68], [92, 12, 108, 72] * 3, [78, 28, 32, 48, 42]]; ex = [(np.where(s.W[:, [s.k(f, k) for k in (1, 2, 3)]].sum(1) > .55)[0], S_) for f, S_ in (extra or {}).items()]; tipv = {f: s.pal[f, 3][np.argsort(-((s.P[s.pal[f, 3]] - s.head[s.k(f, 3)]) @ nz(s.tail[s.k(f, 3)] - s.head[s.k(f, 3)])))[2:9]] for f in FING + ('thumb',)}; mid = lambda X, f, k, u=.5: (X[s.k(f, k)] @ np.r_[s.head[s.k(f, k)] * (1 - u) + s.tail[s.k(f, k)] * u, 1])[:3]
    def res(q):
        X = s.fk(s.rots(q[6:]), s.place(q, R0, t0)); P = s.lbs(X); d = solid(P); r = [np.minimum(d + .0004, 0) * 1000 / pen] + [np.minimum(S_(P[i]), 0) * 1000 / pen for i, S_ in ex]
        for kd, nm, pt, sg in targets:
            if kd == 'pad': c = P[tipv[nm]].mean(0)
            elif kd == 'web': c = P[s.web].mean(0)
            elif kd == 'joint': c = mid(X, *nm)
            elif kd == 'tip': c = (X[s.k(nm, 3)] @ np.r_[s.tail[s.k(nm, 3)], 1])[:3]
            m = np.array([x is not None for x in pt]); r.append((c[m] - np.array([x for x in pt if x is not None])) * 1000 / sg)
        for f, k, sg in contacts: v = s.palm if f == 'palm' else s.pal[f, k]; r.append([np.sort(d[v])[:max(2, len(v) // (6 if f == 'palm' else 4))].mean() * 1000 / sg])
        for a, b in (('index', 'middle'), ('middle', 'ring'), ('ring', 'pinky')):                                                 # fingers side by side
            for k, u in ((1, .55), (2, .5), (3, .5)):
                if (a, b) == ('index', 'middle') and 'index' in skip and k > 1: continue
                g = np.linalg.norm(mid(X, a, k, u) - mid(X, b, k, u)) - (s.rad[a, k] + s.rad[b, k]) * .98; r.append([min(g, 0) * 1000 / .7, max(g - .0015, 0) * 1000 / 3.0])
        r.append((q[6:] - np.array(prior)) / np.array([18, 14, 18, 14] + [18, 6, 18, 14] * 3 + [22, 14, 12, 12, 11])); r.append([(q[6 + 4 * i + 3] - .52 * q[6 + 4 * i + 2]) / 9 for i in range(4)]); r.append(q[:3] / wrist_free[0]); r.append(q[3:6] / wrist_free[1]); return np.concatenate([np.ravel(x) for x in r])
    st = np.r_[[.05] * 3, [.12] * 3, [.15] * 21]
    def jac(q): r = res(q); return np.stack([(res(q + np.eye(len(q))[i] * st[i]) - r) / st[i] for i in range(len(q))], 1)
    q = np.clip(q0, lo + .1, hi - .1)
    for ls, fs, n in (('linear', 1.0, 30), ('soft_l1', 3.0, 45)): q = least_squares(res, q, jac, bounds=(lo - .5, hi + .5), method='trf', x_scale=np.r_[[4] * 3, [8] * 3, [12] * 21], max_nfev=n, loss=ls, f_scale=fs).x
    X = s.fk(s.rots(q[6:]), s.place(q, R0, t0)); d = solid(s.lbs(X)); print(f'grip {label or s.S}: deepest {d.min() * 1000:.1f} mm, bends', np.round(q[6:]).astype(int).tolist(), 'wrist', np.round(q[:6]).astype(int).tolist(), flush=True); return q, X
def pose(s, q):
    """posed hand vertices in the rest frame of the wrist, thick joints and all"""
    R = s.rots(q[6:]); X = s.fk(R); P = dqs(s.P, s.W, X); a = q[6:]
    for i, f in enumerate(FING):                                               # knuckles stand out, pads bulge
        for k, an, amp in ((1, a[4 * i], .0030), (2, a[4 * i + 2], .0021), (3, a[4 * i + 3], .0010)):
            j = s.k(f, k); c = (X[j] @ np.r_[s.head[j], 1])[:3]; prev = X[j - 1] if k > 1 else X[0]; up = prev[:3, :3] @ s.ab[f, k]; dn = X[j][:3, :3] @ s.ab[f, k]; m = nz(up + dn); r = s.rad[f, k]; v = P - c; w = np.exp(-(np.linalg.norm(v - m * r * .75, axis=1) / (r * (.85 if k > 1 else 1.0))) ** 2); P = P + m * (w * amp * math.sin(math.radians(max(0, min(an, 90)))))[:, None]
    return P
def right(H, dz=0.0, guard=-.0745, trig=(-.0195, -.047), dy=0.0, under=-.030, init=None, label='right', thumb=((-.0150, -.050, -.050), (-.0245, -.078, -.046))):
    """pistol grip with the finger on the trigger; dz, dy: where the grip sits compared with the rifles"""
    h = Hand(H, 'r'); T = lambda x, y, z: (x, y + dy, z + dz); g = [T(x, y, z) for x in (-.0135, .0135) for y, z in ((-.0515, -.033), (-.056, -.060), (-.083, -.139), (-.118, -.139), (-.0985, -.060), (-.097, -.033))]; ty, tz = trig; solid = Solid([g, box(-.0155, .0155, -.118, .104, under, .05, .004)] + ([box(-.0155, .0155, .010, .104, -.056, .0)] if dz == 0 else []) + [box(-.005, .005, -.056, .002, guard, guard + .0105), box(-.003, .003, ty - .0095, ty, tz - .013, tz + .014)])
    ex = {'index': Solid([box(-.02, .02, ty + .018, .10, -.09, under), box(-.02, .02, -.08, .02, -.12, guard + .009), box(-.003, .003, -.060, ty, tz - .013, tz + .014)])}; ex.update({f: Solid([box(-.02, .02, -.055, .04, guard, -.02 + dz)]) for f in FING[1:]}); sh = np.array((0, dy, dz)); pr = np.r_[[24, 0, 62, 28], REST['fist'][4:16], [36, -4, 0, 14, 14]] if init is None else init[6:]
    q, X = solve(h, solid, h.frame((-.10, .97, -.18), (.95, .14, .16)), np.array((.036, -.160, -.066)) + sh, pr, [('pad', 'index', (-.003, ty + .0045, tz), 1.2), ('joint', ('index', 2, .1), (.0275, ty - .0145, tz + .003), 4), ('web', '', T(.004, -.106, -.040), 4), ('pad', 'thumb', T(*thumb[0]), 4), ('joint', ('thumb', 3, .0), T(*thumb[1]), 4), ('joint', ('middle', 2, .5), (None, None, guard - .0105), 4), ('joint', ('ring', 2, .5), (None, None, guard - .0275), 5), ('joint', ('pinky', 2, .5), (None, None, guard - .0435), 6)], [(f, k, 1.0) for f in FING[1:] for k in (1, 2, 3)] + [('thumb', 3, 1.0), ('thumb', 2, 2.0), ('palm', 0, 1.0)], (14, 18), ('index',), extra=ex, label=label, w0=(0,) * 6 if init is None else init[:6]); return done(h, q, X)
def done(h, q, X): return q, X[0][:3, :3], (X[0] @ np.r_[h.h, 1])[:3], h
GUARDS = dict(mag=([box(-.0125, .0125, -.045, .045, -.110, .0, .004)], .0, -.056), barq=([box(-.023, .023, .114, .352, -.009, .045, .008)], .196, .045), sher=([box(-.023, .023, .122, .300, -.015, .046, .007)], .184, .046), uqob=([box(-.0205, .0205, .15, .42, -.028, .042, .008)], .214, .042), tufon=([[(.0228 * math.cos(a), y, -.004 + .0225 * math.sin(a)) for y in (.19, .325) for a in np.linspace(0, 2 * math.pi, 13)[:-1]], box(-.0125, .0125, .118, .47, .0, .040, .004)], .258, .030))
def left(H, w='barq', init=None, d=(.74, .60, .30), n=(.20, .16, -.96), web=(-.0030, .004, -.016), pad=(.030, -.010), jt=(.014, -.030), wf=(16, 11), back=.030):
    """hand under the hand-guard of weapon w: the guard lies in the palm, fingers close from below on the right, the thumb closes on the left"""
    h = Hand(H, 'l'); S_, y0, zt = GUARDS[w]; zc = zt - .024; hx = max(abs(p[0]) for p in S_[0]); zb = min(p[2] for p in S_[0]); solid = Solid(S_); pr = np.r_[REST['clamp']] if init is None else init[6:]
    q, X = solve(h, solid, h.frame(d, n), np.array((-.065, y0 - back, -.047 + zb + .009)), pr, [('pad', 'thumb', (-hx - .0005, y0 + pad[0], zt + pad[1]), 4), ('joint', ('thumb', 3, .0), (-hx - .014, y0 + jt[0], zt + jt[1]), 5), ('pad', 'middle', (hx + .0005, None, zc + .003), 4), ('pad', 'ring', (hx + .0005, None, zc), 4), ('pad', 'index', (hx + .0005, None, zc), 4), ('pad', 'pinky', (hx + .0005, None, zc - .009), 5), ('web', '', (-hx + web[0], y0 + web[1], zt - .024 + web[2]), 7)], [(f, k, 1.0) for f in FING for k in (1, 3)] + [(f, 2, 1.6) for f in FING] + [('thumb', 3, 1.0), ('thumb', 2, 1.6), ('palm', 0, 1.2)], wf, label='left ' + w, w0=(0,) * 6 if init is None else init[:6]); return done(h, q, X)
def fist_l(H, solid, c, n0=(-.95, .16, .06), d0=(.12, .97, -.02), rx=.0125, label='left grip', half=.017):
    """left fist round an upright grip with centre c"""
    h = Hand(H, 'l'); c = np.array(c, float); P = lambda x, y, z: tuple(c + (x, y, z)); q, X = solve(h, Solid(solid), h.frame(d0, n0), c + (-.036, -.094, -.004), np.r_[REST['fist'][:16], [40, -6, 0, 18, 18]], [('web', '', P(-.004, -half - .012, .020), 5), ('pad', 'thumb', P(rx + .001, -.004, .016), 6), ('joint', ('index', 2, .5), P(None or -.006, half + .010, .018), 7), ('joint', ('pinky', 2, .5), P(-.006, half + .009, -.032), 8)], [(f, k, 1.0) for f in FING for k in (1, 2, 3)] + [('thumb', 3, 1.0), ('palm', 0, 1.0)], (16, 20), label=label); return done(h, q, X)
def knife(H):
    """hammer grip, thumb along the handle"""
    h = Hand(H, 'r'); solid = Solid([box(-.0105, .0105, -.117, .0, -.019, .017, .005), box(-.0105, .0105, .0, .014, -.022, .020)]); q, X = solve(h, solid, h.frame((-.06, .64, -.77), (.97, .10, .12)), np.array((.033, -.114, .066)), np.r_[[46, 0, 58, 30, 54, 0, 66, 34, 58, 0, 72, 37, 60, 0, 74, 38], [30, 0, 0, 10, 8]], [('joint', ('index', 2, .5), (None, -.022, -.026), 7), ('joint', ('middle', 2, .5), (None, -.044, -.028), 7), ('joint', ('ring', 2, .5), (None, -.066, -.028), 7), ('joint', ('pinky', 2, .5), (None, -.087, -.026), 8), ('pad', 'index', (-.0112, None, -.002), 5), ('pad', 'middle', (-.0112, None, .0), 5), ('pad', 'ring', (-.0112, None, .0), 5), ('pad', 'pinky', (-.0112, None, .0), 6), ('pad', 'thumb', (-.0100, -.012, .012), 5)], [(f, k, 1.0) for f in FING for k in (1, 2, 3)] + [('thumb', 3, 1.0), ('palm', 0, 1.2)], (20, 26), label='knife'); return done(h, q, X)
def nade(H):
    """right hand round a grenade: centre of the ball at the origin, lever under the palm"""
    h = Hand(H, 'r'); r = .0305; pts = [(r * math.cos(a) * math.cos(b), r * math.sin(a) * math.cos(b), r * 1.08 * math.sin(b)) for a in np.linspace(0, 2 * math.pi, 17)[:-1] for b in np.linspace(-1.35, 1.35, 9)]; d, n = nz((-.12, .62, .76)), nz((.86, -.42, .22)); n = nz(n - d * (n @ d)); fuse = [(x, y, z) for x in (-.009, .009) for y in (-.009, .009) for z in (.02, .055)]
    q, X = solve(h, Solid([pts, fuse]), h.frame(d, n), -d * .088 + n * .044, np.array([34, 7, 40, 20, 36, 0, 44, 22, 38, -2, 44, 22, 40, -7, 42, 20, 44, -8, 0, 12, 14]), [('pad', 'thumb', tuple(-n * .012 - np.cross(d, n) * -.029), 9), ('pad', 'middle', tuple(-n * .030 + d * .006), 8)], [(f, k, 1.0) for f in FING for k in (2, 3)] + [(f, 1, 2.5) for f in FING] + [('thumb', 3, 1.0), ('palm', 0, 1.2)], (18, 24), label='grenade'); return done(h, q, X)
def typing(H):
    """right hand with the index finger out, its tip at the origin"""
    h = Hand(H, 'r'); q = np.r_[np.zeros(6), [16, 1, 15, 8, 60, 0, 82, 44, 66, 0, 86, 46, 68, 0, 84, 44, 34, -8, 0, 20, 24]]; R0 = h.frame((-.22, .74, -.62), (.30, .62, .72)); X = h.fk(h.rots(q[6:]), h.place(q, R0, np.zeros(3))); tip = (X[h.k('index', 3)] @ np.r_[h.tail[h.k('index', 3)], 1])[:3]; return done(h, q, h.fk(h.rots(q[6:]), h.place(q, R0, -tip)))
def slab(H):
    """left hand carrying a flat pack by its left edge: thumb above, fingers below"""
    h = Hand(H, 'l'); d, n = nz((.74, .62, -.02)), nz((-.12, .08, -.98)); n = nz(n - d * (n @ d)); e = -.087
    q, X = solve(h, Solid([box(e, .087, -.128, .128, .0, .050, .005)]), h.frame(d, n), np.array((e, -.01, .010)) - d * .070 + n * .022, np.array([6, 6, 14, 6, 8, 0, 14, 7, 9, 0, 15, 7, 10, -6, 16, 7, 52, -16, 0, 6, 8]), [('pad', 'thumb', (e + .034, .030, .0505), 7), ('pad', 'middle', (e + .062, None, -.0005), 9)], [(f, k, 1.0) for f in FING for k in (2, 3)] + [('thumb', 3, 1.0), ('palm', 0, 2.5)], (20, 24), label='pack'); return done(h, q, X)
def support(H, d=(.52, .78, -.35), n=(-.74, .66, .10), t0=(-.066, -.112, -.046)):
    """left hand closed over the right one on the pistol, thumb forward along the frame"""
    h = Hand(H, 'l'); S_ = [box(-.029, .031, -.116, -.020, -.108, -.034, .010), box(-.0140, .0140, -.118, -.050, -.120, -.010, .003), box(-.0133, .0133, -.112, .088, -.014, .034, .002), box(-.0060, .0060, -.050, .010, -.052, -.012)]
    q, X = solve(h, Solid(S_), h.frame(d, n), np.array(t0), np.array([44, 4, 46, 22, 48, 0, 52, 26, 50, -2, 54, 28, 50, -6, 54, 28, 14, 10, 0, 4, 6]), [('pad', 'thumb', (-.0140, .022, .004), 6), ('joint', ('thumb', 3, .0), (-.0250, -.006, -.002), 7), ('joint', ('index', 2, .3), (.004, -.008, -.044), 6), ('joint', ('middle', 2, .3), (.004, -.009, -.062), 7), ('pad', 'index', (.0320, None, -.050), 5), ('pad', 'middle', (.0320, None, -.068), 5), ('pad', 'ring', (.0320, None, -.085), 6), ('web', '', (-.0290, -.062, -.018), 9)], [(f, k, 1.2) for f in FING for k in (2, 3)] + [('thumb', 3, 1.2), ('palm', 0, 2.0)], (16, 16), label='pistol support'); return done(h, q, X)
def variant(H, n, init=None):
    if n in ('nade', 'typing', 'slab'): return globals()[n](H)
    if n == 'pist2': return support(H)
    if n == 'rifle': return right(H, init=init)
    if n == 'palang': return right(H, .0190, -.0420, (-.0140, -.027), .001, -.018, label='pistol', thumb=((-.0160, -.034, -.034), (-.0245, -.066, -.037)))
    if n == 'kord': return knife(H)
    if n == 'mor': return fist_l(H, [box(-.0125, .0125, .132, .166, -.059, .012, .003), box(-.0175, .0175, -.05, .226, .0085, .054, .004)], (0, .149, -.022), label='left mor')
    return left(H, n, init, **THUMB.get(n, {}))
THUMB = dict(barq=dict(pad=(.036, -.022), jt=(.016, -.034)), sher=dict(pad=(.036, -.018), jt=(.016, -.030)), uqob=dict(pad=(.036, -.020), jt=(.016, -.032)), tufon=dict(pad=(.036, -.006), jt=(.016, -.018)))
def rifle(H, init=None): return {'r': right(H, init=init and init['r'][0]), 'l': left(H, 'barq', init and init['l'][0])}
def apply(H, G, P=None):
    """body vertices with both hands closed (hands still at rest on the arms)"""
    P = H['P'].copy() if P is None else P
    for S, (q, R, w, h) in G.items(): P[h.id] = pose(h, q)
    return P
