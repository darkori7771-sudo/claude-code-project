"""Stage 2 of a soldier: head, hands, boots and equipment on the dressed body. args: a|b clothes.blend out.blend"""
import sys, os, time, pickle; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree
import human, cloth as cl, matlib as M, rigkit as rk
from cloth import sm
from sold_cloth import Body, rest
from gearkit import *
TEX = os.environ.get('SKIN_TEX', '/tmp/claude-0/s/327318189982/scratchpad/work/human/tex')
nv = lambda P, sc, s=0.0: np.array([noise.noise(Vector((p[0] * sc + s, p[1] * sc + s * 1.3, p[2] * sc - s))) for p in P])
class Soldier:
    def __init__(s, k, blend):
        bpy.ops.wm.open_mainfile(filepath=blend); s.k = k; s.B = B = Body(k, None); z = np.load(blend.replace('.blend', '.npz')); B.PF, B.PP = z['PF'], z['PP']; s.parts = []; s.shirt, s.pants = bpy.data.objects['shirt'], bpy.data.objects['pants']; bpy.data.objects.remove(bpy.data.objects['body']); H = B.H
        ids = lambda n: np.array(sorted({i for f, q in zip(H['F'], H['G']) if q == n for i in f})); s.eyec = {}
        for S in 'rl': e = B.P0[ids(f'helper-{S}-eye')]; A = np.c_[2 * e, np.ones(len(e))]; q = np.linalg.lstsq(A, (e ** 2).sum(1), rcond=None)[0]; s.eyec[S] = (q[:3], math.sqrt(q[3] + q[:3] @ q[:3]))
        s.ez = s.eyec['r'][0][2]; s.ey = s.eyec['r'][0][1]; s.mz = B.H['J']['joint-mouth'][2]; s.F = {}
        s.arm_v = {o.name: s.vg(o, [f'{p}_{S}' for p in ('uarm', 'farm', 'hand') for S in 'rl']) for o in (s.shirt, s.pants)}
        # surfaces seen from the rigid frame of a bone
        inv = lambda b: B.D[b].inverted(); torso = lambda o, P: s.arm_v[o.name] < .42; s.T = {b: tree([s.shirt, s.pants], torso, inv(b)) for b in ('chest', 'spine', 'hips')}; own = lambda b, L: (lambda o, P: s.vg(o, [f'{q}_{b[-1]}' for q in L]) > .45); s.T.update({b: tree([s.pants], own(b, ('thigh', 'shin', 'foot')), inv(b)) for b in ('thigh_r', 'thigh_l', 'shin_r', 'shin_l')}); s.T.update({b: tree([s.shirt], own(b, ('uarm', 'farm', 'hand')), inv(b)) for b in ('uarm_r', 'uarm_l')})
        hw = B.bw('head', 'neck'); keep = B.body & (hw > .5); I, F = cl.region(H, keep); s.T['head'] = BVHTree.FromPolygons([Vector(p) for p in B.P0[I]], F); s.hP = B.P0[I]
        k_ = k; s.m = dict(camo=M.camo(k_), camo_h=M.camo(k_, 'camo_h_' + k_, dirt=0), skin=M.skin('skin_' + k_, f'{TEX}/skin_young_caucasian_male_bare.jpg', tint=(.64, .74, .82) if k_ == 'a' else (.70, .84, .98), full=.42 if k_ == 'a' else .25), eye=M.eye(), glass=M.glass('glass'), hskin=M.handskin('hskin_' + k_, f'{TEX}/skin_young_caucasian_male_bare.jpg', (.64, .74, .82) if k_ == 'a' else (.70, .84, .98)), rubber=M.hard('rubber', (.020, .020, .021), .82, 0, scratch=.12, grain=.4), poly=M.hard('poly', (.026, .027, .029), .50, 0, scratch=.35), metal=M.hard('metal', (.055, .056, .060), .38, 1, edge=(.42, .42, .43), scratch=.7), brass=M.hard('brass', (.40, .26, .10), .34, 1, edge=(.62, .45, .2)))
        if k_ == 'a': s.m.update(vest=M.nylon('a', (.128, .096, .056), (.150, .114, .068), 'vest_a'), pouch=M.nylon('a', (.112, .100, .060), (.135, .118, .074), 'pouch_a'), pack=M.nylon('a', (.098, .092, .058), (.120, .110, .072), 'pack_a'), boot=M.leather('boot_a', (.165, .118, .074), True, .5), sole=M.hard('sole_a', (.075, .055, .038), .88, 0, scratch=.2, grain=.5), glove=M.glove('glove_a', (.118, .088, .055), (.066, .046, .029)), scarf=M.scarf('scarf_a', (.33, .285, .215), (.105, .030, .024)), helm=M.camo('a', 'hat_a', dirt=0), band=M.nylon('a', (.46, .115, .014), (.46, .115, .014), 'band_a'), mag=M.hard('mag_a', (.040, .038, .036), .55, 0, edge=(.16, .15, .14)))
        else: s.m.update(vest=M.nylon('b', (.026, .030, .037), (.040, .045, .053), 'vest_b'), pouch=M.nylon('b', (.030, .035, .042), (.044, .050, .058), 'pouch_b'), pack=M.nylon('b', (.028, .032, .039), (.042, .047, .055), 'pack_b'), boot=M.leather('boot_b', (.030, .029, .030), False, .28), sole=M.hard('sole_b', (.018, .018, .019), .86, 0, scratch=.2, grain=.5), glove=M.glove('glove_b', (.030, .032, .036), (.022, .021, .021)), helm=M.hard('helm_b', (.040, .046, .054), .66, 0, edge=(.15, .16, .175), scratch=.30, grain=.55), gaiter=M.nylon('b', (.020, .023, .028), (.03, .03, .03), 'gaiter_b', .4, .92), band=M.nylon('b', (.012, .075, .30), (.012, .075, .30), 'band_b'), mag=M.hard('mag_b', (.028, .029, .031), .52, 0))
    def vg(s, o, names):
        w = np.zeros(len(o.data.vertices)); ix = {g.index for g in o.vertex_groups if g.name in names}
        for v in o.data.vertices: w[v.index] = sum(g.weight for g in v.groups if g.group in ix)
        return w
    def add(s, name, hi, lo, bone, uv=1.0, cage=.012, back=False):
        """parts are modelled on the upright body; here they move with their bone into the ready pose"""
        hi = hi if isinstance(hi, list) else [hi]; hi = [h for h in hi if h]; lo = join(lo, name) if isinstance(lo, list) else lo; lo.name = lo.data.name = name
        for h in hi:
            if 'rest' not in h.data.attributes: rest(h, co(h))
        if isinstance(bone, str):
            for o in hi + [lo]: xf(o, s.B.D[bone])
            g = lo.vertex_groups.new(name=bone); g.add(range(len(lo.data.vertices)), 1.0, 'REPLACE')
        s.parts.append(Part(name, hi, lo, bone, uv, cage, back)); return s.parts[-1]
    # ---- head -------------------------------------------------------------
    def head(s):
        B, H = s.B, s.B.H; P0 = B.P0; ez, mz = s.ez, s.mz - .0415; keep = B.body & (B.bw('head', 'neck') > .35) & (P0[:, 2] > 1.44); I, F = cl.region(H, keep); inn = np.zeros(len(P0), bool)
        o = cl.obj('head', B.PP[I], F, B.groups(I)); m = {tuple(f): j for j, f in enumerate(H['F'])}; FT = [H['FT'][m[tuple(I[i] for i in f)]] for f in F]; uv = o.data.uv_layers.new(name='MH'); uv.data.foreach_set('uv', [c for t in FT for q in t for c in H['uv'][q]]); rest(o, P0[I]); p = P0[I]; x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]; full = s.k == 'a'
        lipc = B.H['J']['joint-mouth']; fy = s.hP[(np.abs(s.hP[:, 0]) < .01) & (np.abs(s.hP[:, 2] - mz) < .01)][:, 1].max(); lip = np.exp(-((x / .0245) ** 4 + ((z - mz - .001) / .0080) ** 4)) * (y > fy - .022); nose = mz + .0195
        ub = mz + .004 + .62 * np.clip(x - .026, 0, .05); must = sm(mz + .0045, mz + .0085, z) * sm(nose + .001, nose - .005, z) * sm(.034, .024, x); jaw = sm(ub + .008, ub - .010, z) * sm(mz - .066, mz - .046, z) * sm(.030, .052, y); side = sm(ez + .012, ez - .012, z) * sm(mz - .01, mz + .01, z) * np.exp(-((y - .056) / .0095) ** 2) * sm(.052, .062, x); chinpatch = 1 - .60 * np.exp(-(((x - .014) / .008) ** 2 + ((z - mz + .013) / .006) ** 2)); beard = np.clip(np.maximum.reduce([must * .95, jaw * chinpatch, side * .9]) * (1 - lip), 0, 1) * (.92 if full else .55)
        ec = s.eyec['r'][0]; bx = (x - ec[0]) / .024; bz = z - (ez + .0195 + .004 * np.clip(bx, -1, 1) - .0045 * np.maximum(bx, 0) ** 2); brow = np.exp(-(bz / (.0042 - .0012 * np.clip(bx, -1, 1))) ** 2) * sm(-1.02, -.72, bx) * sm(1.12, .72, bx) * (y > ec[1] - .012); hair = sm(ez + .052, ez + .064, z + .35 * np.clip(y - .09, 0, 1) * 0 - .5 * np.clip(y - .10, 0, .06)) * 1.0; hair = np.maximum(hair, sm(.046, .030, y) * sm(ez - .055, ez - .030, z) * (y < .055)); red = np.exp(-((x / .016) ** 2 + ((z - mz - .032) / .014) ** 2)) * (y > .14) + .8 * np.exp(-(((x - .042) / .018) ** 2 + ((z - ez + .038) / .016) ** 2)) + np.exp(-(((x - .080) / .012) ** 2)) * (z < ez + .03)
        for n, v in dict(beard=beard, brow=brow, hair=hair, lip=lip, red=np.clip(red, 0, 1), oily=np.exp(-((x / .02) ** 2)) * (z > mz + .02)).items(): a = o.data.attributes.new(n, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(v, np.float32))
        o.data.materials.append(s.m['skin']); lo = cl.decimate(o, 2700, 'head_l'); cl.subdivide(o, 2, False); s.parts.append(Part('head', [o], lo, None, 1.9, .010))
        for S in 'rl':                                                          # eyeballs with their axis along the gaze
            c, r = s.eyec[S]; V, FF, gz = [], [], []; rg = 30; sg = 40
            for i in range(rg + 1):
                a = math.radians(100) * (i / rg) ** 1.0; bulge = .0011 * max(0, 1 - (a / math.radians(24)) ** 2)
                for j in range(sg): t = 2 * math.pi * j / sg; V.append((c[0] + (r + bulge) * math.sin(a) * math.cos(t), c[1] + (r + bulge) * math.cos(a), c[2] + (r + bulge) * math.sin(a) * math.sin(t))); gz.append(r * math.sin(a) * 1000 * .74)
            for i in range(rg):
                for j in range(sg): q, w = i * sg + j, i * sg + (j + 1) % sg; FF.append((q, w, w + sg, q + sg))
            e = mesh('eye_h' + S, V, FF, s.m['eye']); fix(e, (0, 1, 0)); a = e.data.attributes.new('gz', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.array(gz, np.float32)); l = mesh('eye_l' + S, *s.cap(c, r, 9, 4)); fix(l, (0, 1, 0)); s.add('eye_' + S, e, l, 'head', 2.2, .004)
    def cap(s, c, r, sg, rg):
        V, F = [(c[0], c[1] + r + .0011, c[2])], []
        for i in range(1, rg + 1): a = math.radians(88) * i / rg; V += [(c[0] + r * math.sin(a) * math.cos(2 * math.pi * j / sg), c[1] + r * math.cos(a), c[2] + r * math.sin(a) * math.sin(2 * math.pi * j / sg)) for j in range(sg)]
        F += [(0, 1 + j, 1 + (j + 1) % sg) for j in range(sg)]
        for i in range(rg - 1): F += [(1 + i * sg + j, 1 + (i + 1) * sg + j, 1 + (i + 1) * sg + (j + 1) % sg, 1 + i * sg + (j + 1) % sg) for j in range(sg)]
        return V, F
    # ---- hands ------------------------------------------------------------
    def hands(s):
        """bare fingers with nails and folds in half-finger gloves, closed on the rifle"""
        import handkit as hk
        B, H = s.B, s.B.H
        for S in 'rl':
            h = B.G[S][3]; arm = B.body & (B.bw('farm_' + S) > .3) & (B.wr > .885); hi, lo = hk.build(H, h, B.PP, s.m['hskin'], s.m['glove'], None, 3, 1000, 1150, arm)
            for q in lo:                                                        # everything follows the hand, the cuff also the forearm
                r = hk.restof(q); a, b = (np.array(v) for v in B.R.BD['farm_' + S][2:4]); t = ((r - a) @ (b - a)) / ((b - a) @ (b - a)); w = sm(1.03, .93, t)
                for n, ww in ((f'hand_{S}', 1 - w), (f'farm_{S}', w)): g = q.vertex_groups.new(name=n); [g.add([int(i)], float(ww[i]), 'REPLACE') for i in np.where(ww > .01)[0]]
            A, Bq = np.array(B.R.BD['farm_' + S][2]), np.array(B.R.BD['farm_' + S][3]); d = np.array(B.R.dors[S]); ax = nz(Bq - A); e1 = nz(np.cross(ax, d)); e2 = np.cross(ax, e1); c = A + (Bq - A) * .955; I, F = cl.region(H, arm | (B.body & (B.bw('hand_' + S) > .5))); T0 = BVHTree.FromPolygons([Vector(p) for p in B.P0[I] + cl.normals(B.P0[I], F) * .0040], F); Pw, Nw = [], []
            for i in range(41): t = 2 * math.pi * i / 40; u = e1 * math.cos(t) + e2 * math.sin(t); q = T0.ray_cast(Vector(c + u * .09), Vector(-u), .09); Pw.append(np.array(q[0]) if q[0] else c + u * .031); Nw.append(u)
            st = ribbon(f'ws{S}', Pw, Nw, .022, .0024, s.m['rubber'], 5); bpy.data.objects.remove(st[1]); w = st[0]; rest(w, co(w)); xf(w, B.D['farm_' + S]); s.parts.append(Part('hand_' + S, hi + [w], join(lo, 'hand_' + S), None, 1.5, .004))
    # ---- boots ------------------------------------------------------------
    def boots(s):
        B = s.B; P0 = B.P0
        for S in 'rl':
            an, ba, to = (np.array(B.R.J[f'{b}_{S}'][i]) for b, i in (('foot', 0), ('ball', 0), ('ball', 1))); f = to - an; f[2] = 0; f = nz(f); rt = np.array((f[1], -f[0], 0)); c0 = an * (1, 1, 0); Q = lambda P: np.stack([(P - c0) @ rt, (P - c0) @ f, P[:, 2]], 1); w3 = lambda q: c0 + rt * q[0] + f * q[1] + np.array((0, 0, q[2])); ft = Q(P0[B.body & (B.bw('foot_' + S) > .5)]); heel, toe = ft[:, 1].min() - .008, ft[:, 1].max() + .014; L = toe - heel; k = L / .30
            # shoe last: stations along the foot (t, half width, centre x, instep height)
            sg = 1 if S == 'r' else -1; st = [(0, .012, 0, .050), (.03, .024, 0, .080), (.10, .0335, 0, .100), (.22, .0375, -.001, .112), (.34, .0385, -.002, .112), (.46, .0425, -.001, .094), (.60, .0490, .003, .078), (.72, .0515, .005, .066), (.83, .0485, .004, .058), (.92, .0385, .001, .051), (.975, .0230, -.002, .040), (1, .0090, -.003, .026)]; t_ = [q[0] for q in st]; W = lambda t: np.interp(t, t_, [q[1] for q in st]) * k; CX = lambda t: np.interp(t, t_, [q[2] for q in st]) * sg * -1; HT = lambda t: np.interp(t, t_, [q[3] for q in st]); sole_h = .026
            def ring(t, n, grow=0.0, top=1.0): a = np.linspace(0, 2 * math.pi, n, endpoint=False); x = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .80; zz = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .86; hz = (HT(t) * top - sole_h) / 2; return np.stack([CX(t) + x * (W(t) + grow) * (1 - .16 * np.maximum(zz, 0)), np.full(n, heel + t * L), sole_h + hz + zz * hz], 1)
            ts = np.r_[0, .015, .04, np.linspace(.08, .92, 26), .95, .975, .99, 1]; n = 40; V = np.concatenate([ring(t, n) for t in ts]); F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(ts) - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple(range((len(ts) - 1) * n, len(ts) * n))]
            leg = Q(P0[B.body & (B.bw('shin_' + S) > .4)]); V2, F2 = [], []; zs = np.linspace(.055, .250, 16)
            for z in zs:
                q = near(leg, max(z, an[2] + .02)); c = (q[:, :2].max(0) + q[:, :2].min(0)) / 2; r = (q[:, :2].max(0) - q[:, :2].min(0)) / 2; k2 = sm(.05, .13, z); r = r + .011 + .004 * sm(.225, .25, z); c = c * k2 + np.array((0, .004)) * (1 - k2); r = np.array((r[0] * (1.0 - .04 * (1 - k2)), r[1] * (1 + .12 * (1 - k2))))
                for i in range(n): a = 2 * math.pi * i / n; V2.append((c[0] + r[0] * math.cos(a), c[1] + r[1] * math.sin(a), z))
            F2 = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(zs) - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple(range((len(zs) - 1) * n, len(zs) * n))]; b = len(V); VV = np.concatenate([V, V2]); o = mesh('boot_h' + S, VV, F + [tuple(b + i for i in q) for q in F2], s.m['boot']); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .0036; m.use_smooth_shade = True; cl.active(o); bpy.ops.object.modifier_apply(modifier='r'); cl.smooth(o, 7, .5); up = co(o); lo1 = cl.decimate(o, 560, 'bl')
            cl.subdivide(o, 1, False); up = co(o); N = nors(o); x, y, z = up.T; t = (y - heel) / L; crease = np.sin((y - heel) / L * 60 + 4 * nv(up, 30)) * np.exp(-((t - .60) / .10) ** 2) * sm(.045, .070, z) * .0014 + np.sin(z * 330 + 5 * nv(up, 24, 3)) * np.exp(-((z - .125) / .03) ** 2) * .0011; line = lambda d, w=.0016: np.exp(-(d / w) ** 2); capl = t - .80 - .9 * (x - CX(t)) ** 2 / .05; hc = t - .20 + .6 * np.clip(z - .05, 0, 1); cap = sm(-.006, .006, capl) * .0012 + sm(.006, -.006, hc) * sm(.115, .110, z) * .0012; col = np.exp(-((z - .238) / .010) ** 2) * .0045 - .0015 * line(z - .222, .002); st_ = -.0006 * (line(capl * L - .004) + line(hc * L + .004)); setco(o, up + N * (crease + cap + col + st_ + .0007 * nv(up, 90, 1))[:, None]); hi = [o]; Tb = tree([o])
            # sole: outline of the last, welt, heel and tread
            na = 72; ta = np.linspace(0, 2 * math.pi, na, endpoint=False); tt = (1 - np.cos(ta)) / 2; hw = np.maximum(W(np.clip(tt, .012, .988)), .010) + .0022; ox = CX(tt) + np.where(ta < math.pi, 1, -1) * hw * np.minimum(1, np.sqrt(np.maximum(1 - (2 * tt - 1) ** 2, 0)) * 3.0 + .0); oy = heel - .0015 + tt * (L + .003); lug = .0035 * (np.floor(tt * 17) % 2)
            def sole(nm, sel, det): ox_, oy_, tt_ = ox[sel], oy[sel], tt[sel]; lv = [(.99, sole_h + .008, 0), (1.0, sole_h + .003, .0014), (1.0, sole_h - .001, .0004), (1.0, .013, .0014), (.985, .002, 0), (.93, .0, 0)] if det else [(1.0, sole_h + .006, 0), (1.0, .012, .002), (.95, .0, 0)]; m_ = len(sel); V = []; [V.extend([(CX(tt_[i]) + (ox_[i] - CX(tt_[i])) * a + np.sign(ox_[i] - CX(tt_[i])) * g * (1 if not det else 1 - (lug[sel][i] / .0035) * .55 * (zz < .02)), oy_[i] * 1.0 + (oy_[i] - heel - L / 2) / L * 2 * g, max(zz, .0055 * (1 if .30 < tt_[i] < .47 and zz < .01 else 0)) + .006 * sm(.86, 1, tt_[i]) * (zz < .02)) for i in range(m_)]) for a, zz, g in lv]; F = [(j * m_ + i, (j + 1) * m_ + i, (j + 1) * m_ + (i + 1) % m_, j * m_ + (i + 1) % m_) for j in range(len(lv) - 1) for i in range(m_)] + [tuple((len(lv) - 1) * m_ + i for i in range(m_))]; q = mesh(nm, V, F, s.m['sole'], sharp=40); bm_ok(q); return q
            hi.append(sole('sole_h' + S, np.arange(na), True)); lo2 = sole('sole_l' + S, np.arange(0, na, 4), False)
            # laces
            pth = [];
            for i in range(9): u = i / 8; yy = .098 * k - .070 * k * u ** .75 if i < 5 else None; pth.append(u)
            prev = None; Lc = []
            for i in range(9):
                u = i / 8; ctr = Vector((CX(.5) * .5, heel + L * (.60 - .36 * min(1, u / .5)) if u < .5 else heel + L * .285, .062 + .06 * (u / .5) if u < .5 else .122 + .095 * (u - .5) / .5)); dr = Vector((0, .75 + .25 * max(0, (u - .4)), .85 * max(0, 1 - 1.55 * u) + .05)).normalized(); E = []
                for q in (-1, 1): org = ctr + Vector((q * (.017 - .002 * u), 0, 0)) + dr * .10; h = Tb.ray_cast(org, -dr, .2); E.append((np.array(h[0]) if h[0] else np.array(ctr), np.array(h[1]) if h[0] else np.array(dr)))
                for (p, nn), q in zip(E, (-1, 1)): e = rbox(f'ey{S}{i}{q}', -.0032, .0032, -.0032, .0032, 0, .0024, .0012, 2, s.m['metal']); xf(e, Matrix.Translation(Vector(p)) @ Vector(nn).to_track_quat('Z', 'Y').to_matrix().to_4x4()); Lc.append(e)
                cr = lambda a_, b_: [a_[0] * (1 - w) + b_[0] * w + nz(a_[1] + b_[1]) * (.0030 + .0045 * math.sin(math.pi * w)) for w in np.linspace(0, 1, 9)]
                Lc.append(tube(f'lh{S}{i}', cr(E[0], E[1]), .0017, s.m['sole'], 6)); 
                if prev: Lc += [tube(f'lx{S}{i}', cr(prev[0], E[1]), .0017, s.m['sole'], 6), tube(f'ly{S}{i}', cr(prev[1], E[0]), .0017, s.m['sole'], 6)]
                prev = E
            for q in Lc:
                if isinstance(q, tuple): hi.append(q[0]); bpy.data.objects.remove(q[1])
                else: hi.append(q)
            Mx = Matrix(np.c_[rt, f, (0, 0, 1)]).to_4x4(); Mx.translation = Vector(c0); lo = join([lo1, lo2], 'boot_' + S)
            for q in hi + [lo]: xf(q, Mx); rest(q, co(q))
            for q in hi + [lo]:                                                 # ankle bends: blend foot and shin
                P = co(q); w = sm(.085, .150, P[:, 2])[:, None]; h = np.c_[P, np.ones(len(P))]; setco(q, (h @ np.array(B.D['foot_' + S]).T)[:, :3] * (1 - w) + (h @ np.array(B.D['shin_' + S]).T)[:, :3] * w)
                if q is lo:
                    for b, ww in (('foot_' + S, 1 - w[:, 0]), ('shin_' + S, w[:, 0])): g = lo.vertex_groups.new(name=b); [g.add([int(i)], float(ww[i]), 'REPLACE') for i in np.where(ww > .01)[0]]
            s.parts.append(Part('boot_' + S, hi, lo, None, 1.05, .010))
def near(P, z, n=10):
    """points of a slice, widened until there are enough"""
    w = .010
    while (np.abs(P[:, 2] - z) < w).sum() < n: w *= 1.4
    return P[np.abs(P[:, 2] - z) < w]
def bm_ok(o): bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
import bmesh
if __name__ == '__main__':
    t0 = time.time(); k, src, out = sys.argv[1:4]; S = Soldier(k, src); print('loaded', round(time.time() - t0, 1), flush=True); import sold_equip as E
    for f in ('head', 'hands', 'boots'): getattr(S, f)(); print(f, round(time.time() - t0, 1), flush=True)
    E.dress(S); E.cloth_parts(S); print('gear', round(time.time() - t0, 1), flush=True); n = 0
    for p in S.parts: c = tris(p.lo); n += c; print(f'{p.name:12s} lo {c:5d}  hi {sum(tris(h) for h in p.hi):7d}')
    print('TOTAL', n); bpy.data.objects.remove(S.pants) if S.pants.name in bpy.data.objects and not any(S.pants in p.hi for p in S.parts) else None
    pickle.dump([(p.name, [h.name for h in p.hi], p.lo.name, p.uv, p.cage) for p in S.parts], open(out.replace('.blend', '.pkl'), 'wb')); pickle.dump(dict(ez=S.ez, mz=S.mz), open(out.replace('.blend', '.lm'), 'wb')); bpy.ops.wm.save_as_mainfile(filepath=out)
