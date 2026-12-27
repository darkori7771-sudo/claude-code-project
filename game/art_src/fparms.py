"""First-person arms: the same living hands as the soldiers, one natural pose per weapon, one shared texture. args: gear_b.blend [size] [samples]"""
import sys, os, math, time, pickle, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import human, grasp, cloth as cl, matlib as M, handkit as hk, rigkit as rk
from cloth import sm
from gearkit import *
import sold_bake as SB
from sold_cloth import Body, rest, CACHE
MODELS = SB.MODELS; TEX = os.environ.get('SKIN_TEX', CACHE + '/tex')
RIGHT = ('rifle', 'palang', 'kord', 'nade', 'typing'); LEFT = ('barq', 'sher', 'mor', 'tufon', 'uqob', 'mag', 'slab')
ELBOW = dict(r=(.30, -.80, -.52), l=(-.42, -.66, -.62), kord=(.34, -.60, .30), nade=(.38, -.62, -.68), typing=(.42, -.80, .10), slab=(-.62, -.70, -.34))                                      # where the forearm comes from, weapon space
def weights(H, h, o, sleeve=False):
    """influence of the 16 hand bones and the forearm for every point of o, taken from the anatomical mesh"""
    R = hk.restof(o); n = len(R)
    if sleeve: W = np.zeros((n, 17)); W[:, 16] = 1; return R, W
    names, MW = human.weights(); ix = [names.index(b) for b in h.b] + [names.index('lowerarm_' + h.S)]; A = np.array(h.J['lowerarm_' + h.S][0]); near = np.linalg.norm(H['P'] - h.h, axis=1) < .20; ids = np.where(H['body'] & near & (MW[:, ix].sum(1) > .3))[0]; from scipy.spatial import cKDTree; d, j = cKDTree(H['P'][ids]).query(R, k=6); w = 1 / np.maximum(d, 1e-5) ** 2; w /= w.sum(1, keepdims=True); W = np.einsum('nk,nkb->nb', w, MW[ids][:, ix][j]); s = W.sum(1, keepdims=True); W = np.where(s > 1e-4, W / np.maximum(s, 1e-4), np.eye(17)[16]); return R, W
def pose(h, q, Rw, w, P, W, elbow):
    """points in rest position -> weapon space"""
    X = h.fk(h.rots(q[6:])); a0 = nz(h.h - np.array(h.J['lowerarm_' + h.S][0])); v = Rw.T @ -nz(np.array(elbow, float)); ha = h.d; mx = math.radians(34); ang = math.acos(np.clip(v @ ha, -1, 1))
    if ang > mx: ax = nz(np.cross(ha, v)); v = grasp.rotv(ax * mx) @ ha
    ax = np.cross(a0, v); s = np.linalg.norm(ax); Rf = grasp.rotv(ax / max(s, 1e-9) * math.atan2(s, a0 @ v)); F = np.eye(4); F[:3, :3] = Rf; F[:3, 3] = h.h - Rf @ h.h; XX = np.concatenate([X, F[None]]); Q = grasp.dqs(P, W, XX); a = q[6:]
    for i, f in enumerate(grasp.FING):
        for k, an, amp in ((1, a[4 * i], .0030), (2, a[4 * i + 2], .0021), (3, a[4 * i + 3], .0010)): j = h.k(f, k); c = (X[j] @ np.r_[h.head[j], 1])[:3]; pv = X[j - 1] if k > 1 else X[0]; m = nz(pv[:3, :3] @ h.ab[f, k] + X[j][:3, :3] @ h.ab[f, k]); r = h.rad[f, k]; e = Q - c; ww = np.exp(-(np.linalg.norm(e - m * r * .75, axis=1) / (r * (.85 if k > 1 else 1.0))) ** 2); Q = Q + m * (ww * amp * math.sin(math.radians(max(0, min(an, 90)))))[:, None]
    return (Q - h.h) @ Rw.T + w
def watch(h, c, ax, up, m):
    """field watch on the left wrist"""
    e = nz(np.cross(ax, up)); L = Matrix(np.c_[e, ax, up]).to_4x4(); L.translation = Vector(c); b = []; b.append(cyl('wc', .0198, .0, .0085, m['metal'])); b.append(cyl('wb', .0208, .0060, .0098, m['poly'])); b.append(cyl('wd', .0166, .0080, .0094, m['glass'])); b += [rbox(f'wk{i}', -.0012, .0012, .0186, .0222, .0062, .0092, .0005, 1, m['poly']) for i in range(12)]
    for i, k in enumerate(b[3:]): xf(k, Matrix.Rotation(i * math.pi / 6, 4, 'Z'))
    b.append(rbox('wx', .0198, .0238, -.0022, .0022, .0028, .0068, .0010, 2, m['metal'])); lo = [cyl('wl', .0206, .0, .0094, None, 14)]; [xf(o, L) for o in b + lo]; return b, lo
def cyl(n, r, z0, z1, mat, seg=40):
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False); b = min(.0012, (z1 - z0) * .3); pr = [(r * .0 + 1e-5, z0), (r, z0), (r, z1 - b), (r - b, z1), (1e-5, z1)]; V = [(q * math.cos(t), q * math.sin(t), z) for q, z in pr for t in a]; F = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i) for j in range(len(pr) - 1) for i in range(seg)]; o = mesh(n, V, F, mat, sharp=40); fix(o, (0, 0, 1)); return o
if __name__ == '__main__':
    t0 = time.time(); src = sys.argv[1]; size = int(sys.argv[2]) if len(sys.argv) > 2 else 2048; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 8; bpy.ops.wm.open_mainfile(filepath=src); parts0 = pickle.load(open(src.replace('.blend', '.pkl'), 'rb')); shirt = bpy.data.objects[next(p[1][0] for p in parts0 if p[0] == 'shirt')]; B = Body('b'); H = B.H; mt = {n: bpy.data.materials[n] for n in ('camo_b', 'glove_b', 'hskin_b', 'rubber', 'poly', 'metal', 'glass')}; wn = {g.name: g.index for g in shirt.vertex_groups}; SW = np.zeros((len(shirt.data.vertices), 2))
    for v in shirt.data.vertices:
        for g in v.groups:
            if g.group == wn['farm_r']: SW[v.index, 0] += g.weight
            if g.group == wn['farm_l']: SW[v.index, 1] += g.weight
    SP = co(shirt); SR = hk.restof(shirt); parts = []; hold = {}
    for si, S in enumerate('rl'):
        h = grasp.Hand(H, S); A, Bq = np.array(B.R.BD['farm_' + S][2]), np.array(B.R.BD['farm_' + S][3]); ax = nz(Bq - A); L = np.linalg.norm(Bq - A); arm = B.body & (B.bw('farm_' + S) > .3) & (B.wr > .86); hi, lo = hk.build(H, h, H['P'], mt['hskin_b'], mt['glove_b'], None, 3, 2300, 3000, arm)
        # sleeve of the simulated shirt, brought back to the straight forearm
        inv = np.array(B.D['farm_' + S].inverted()); keep = (SW[:, si] > .55) & (((SR - A) @ ax) / L > .10); m_ = {}; F = []
        for f in shirt.data.polygons:
            if all(keep[i] for i in f.vertices): F.append([m_.setdefault(i, len(m_)) for i in f.vertices])
        I = np.array(list(m_)); P = (np.c_[SP[I], np.ones(len(I))] @ inv.T)[:, :3]; sl = mesh('sleeve_h' + S, P, F, mt['camo_b']); fix_out(sl, A, ax) if 0 else None; rest(sl, P); r2 = sl.data.attributes['rest']; l2 = cl.decimate(sl, 1500, 'sleeve_l' + S); lo.append(l2); cl.subdivide(sl, 1, False); hi.append(sl)
        # glove strap, watch
        d = np.array(B.R.dors[S]); e1 = nz(np.cross(ax, d)); e2 = np.cross(ax, e1); I2, F2 = cl.region(H, arm | (B.body & (B.bw('hand_' + S) > .5))); T0 = BVHTree.FromPolygons([Vector(p) for p in H['P'][I2] + cl.normals(H['P'][I2], F2) * .0036], F2); ring_ = lambda c, off: tuple(np.array(v) for v in zip(*[((np.array(q[0]) if q[0] else c + u * .031) + u * off, u) for u in (e1 * math.cos(t) + e2 * math.sin(t) for t in np.linspace(0, 2 * math.pi, 61)) for q in [T0.ray_cast(Vector(c + u * .09), Vector(-u), .09)]])); c = A + (Bq - A) * .955; p_, n_ = ring_(c, 0); a, b = ribbon('ws' + S, p_, n_, .022, .0024, mt['rubber'], 4); hi.append(a); lo.append(b); rest(a, co(a)); rest(b, co(b))
        if S == 'l':
            c = A + (Bq - A) * .865; TT = tree([l2]); up = nz(d - ax * (d @ ax)); p_, n_ = [], []
            for t in np.linspace(0, 2 * math.pi, 61): u = e1 * math.cos(t) + e2 * math.sin(t); q = TT.ray_cast(Vector(c + u * .12), Vector(-u), .12); p_.append(np.array(q[0]) if q[0] else c + u * .04); n_.append(u)
            rad = np.array([np.linalg.norm(q - c) for q in p_]); rad = np.minimum(rad, np.median(rad) * 1.04) - .003; p_ = np.array([c + u * r for u, r in zip(n_, rad)]); a, b = ribbon('wsb', p_, n_, .019, .0030, mt['rubber'], 4); hi.append(a); lo.append(b); rest(a, co(a)); rest(b, co(b)); top = c + up * (np.median(rad) + .0015); w1, w2 = watch(h, top, ax, up, mt); [rest(o, co(o)) for o in w1 + w2]; hi += w1; lo += w2
        for o in lo: o['sl'] = o.name.startswith(('sleeve', 'wsb', 'wl'))
        parts.append((S, h, hi, lo))
    # one atlas for both arms, baked with straight fingers
    PL = []
    for S, h, hi, lo in parts:
        for l in lo: PL.append(dict(name=l.name, hi=[], lo=l, uv=1.0 if l['sl'] else 1.55))
    SB.SOFT = SB.SOFT + tuple(p['name'] for p in PL if p['name'].startswith(('glove', 'fing', 'sleeve'))); SB.unwrap(PL, size, 6)
    for o in [o for o in bpy.data.objects if o not in [x for p in parts for x in p[2] + p[3]]]: bpy.data.objects.remove(o)
    bk = []; G = {}
    for S, h, hi, lo in parts:
        for tag, sel, cage in (('f', 'fing', .0030), ('g', 'glove', .0040), ('s', None, .0100)):
            L = [l for l in lo if (l.name.startswith(sel) if sel else not l.name.startswith(('fing', 'glove')))]; Hh = [x for x in hi if (x.name.startswith(sel) if sel else not x.name.startswith(('fing', 'glove')))]
            if sel == 'glove': L += [l for l in lo if l.name.startswith('ws' + S)]; Hh += [x for x in hi if x.name.startswith('ws' + S)]
            c = []
            for l in L: q = l.copy(); q.data = l.data.copy(); cl.link(q); c.append(q)
            j = join(c, f'{tag}{S}'); bk.append(dict(name=f'{tag}{S}', hi=Hh if tag != 's' else [x for x in Hh if not x.name.startswith('ws' + S)], lo=j, uv=1)); G[f'{tag}{S}'] = ([f'{tag}{S}'], cage)
    [setattr(l, 'hide_render', True) for p in parts for l in p[3]]; SB.run(bk, G, size, spp, 'vm_arms'); [setattr(l, 'hide_render', False) for p in parts for l in p[3]]; [bpy.data.objects.remove(b['lo']) for b in bk]; out = []; info = {}
    for S, h, hi, lo in parts:
        D = [(l, *weights(H, h, l, l['sl'])) for l in lo]; offs = {l.name: co(l) - R for l, R, W in D}
        for n in (RIGHT if S == 'r' else LEFT):
            f = f'{CACHE}/gv_{n}.npz'
            if os.path.exists(f) and os.path.getmtime(f) > os.path.getmtime(grasp.__file__): z = np.load(f); q, Rw, w = z['q'], z['R'], z['w']
            else: q, Rw, w, _ = grasp.variant(H, n); np.savez(f, q=q, R=Rw, w=w)
            C = []
            for l, R, W in D: k = l.copy(); k.data = l.data.copy(); cl.link(k); P = pose(h, q, Rw, w, R + offs[l.name], W, ELBOW.get(n, ELBOW[S])); setco(k, P); k.data.polygons.foreach_set('use_smooth', [True] * len(k.data.polygons)); SB.KIND[k.name] = .5 if l.name.startswith('fing') else (1.0 if l.name.startswith('wl') else .75); C.append(dict(name=k.name, lo=k))
            SB.colours(C); j = join([c['lo'] for c in C], f'hand_{S}_{n}'); j.data.materials.clear(); j.data.materials.append(bpy.data.materials.get('B_vm') or bpy.data.materials.new('B_vm')); j.data.polygons.foreach_set('material_index', [0] * len(j.data.polygons)); j.vertex_groups.clear(); out.append(j); pc = pose(h, q, Rw, w, h.P[h.palm], np.eye(17)[np.zeros(len(h.palm), int)], ELBOW.get(n, ELBOW[S])).mean(0); info[f'{S}_{n}'] = [round(float(x), 4) for x in pc]
    from kit import export
    for o in list(bpy.data.objects):
        if o not in out: bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=f'{CACHE}/fp.blend'); mb = export(out, 'vm_arms.glb'); print('ARMS', {o.name: tris(o) for o in out}, mb, 'MB'); print('PALMS', json.dumps(info)); print(round(time.time() - t0), 's')
