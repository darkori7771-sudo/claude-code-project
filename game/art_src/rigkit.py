"""Skeleton on the anatomical body, two-bone IK pose solver and all soldier animations."""
import bpy, math, json, os
import numpy as np
from mathutils import Matrix, Vector, Euler, Quaternion
import human
OLD_LEG, OLD_HIP = .83, .025                                                    # the animation keys were authored on shorter legs
class Rig:
    """20 bones placed on the joints of a human body H"""
    MAP = dict(pelvis='hips', spine_01='spine', spine_02='spine', spine_03='chest', neck_01='neck', head='head')
    def __init__(s, H):
        J = human.joints(H); s.H = H; s.J = J; h = lambda b: Vector(J[b][0]); t = lambda b: Vector(J[b][1]); s.B = [('hips', None, h('pelvis'), h('spine_01')), ('spine', 'hips', h('spine_01'), h('spine_03')), ('chest', 'spine', h('spine_03'), h('neck_01')), ('neck', 'chest', h('neck_01'), h('head')), ('head', 'neck', h('head'), t('head')), ('weapon', 'chest', Vector((.09, .30, 1.42)), Vector((.09, .45, 1.42)))]
        s.dors = {}
        for S in 'rl':
            q = lambda b: b + '_' + S; kn = (h(q('index_01')) + h(q('middle_01')) + h(q('ring_01'))) / 3; s.B += [('clav_' + S, 'chest', h(q('clavicle')), h(q('upperarm'))), ('uarm_' + S, 'clav_' + S, h(q('upperarm')), h(q('lowerarm'))), ('farm_' + S, 'uarm_' + S, h(q('lowerarm')), h(q('hand'))), ('hand_' + S, 'farm_' + S, h(q('hand')), kn), ('thigh_' + S, 'hips', h(q('thigh')), h(q('calf'))), ('shin_' + S, 'thigh_' + S, h(q('calf')), h(q('foot'))), ('foot_' + S, 'shin_' + S, h(q('foot')), h(q('ball')))]
            n = (h(q('index_01')) - h(q('hand'))).cross(h(q('pinky_01')) - h(q('hand'))) * (1 if S == 'l' else -1); s.dors[S] = n.normalized()       # back of the hand
        s.grip = None; s.BD = {b[0]: b for b in s.B}; hd = lambda b: s.BD[b][2]; s.ankle = hd('foot_r').z; s.leg = (s.BD['thigh_r'][3] - hd('thigh_r')).length + (s.BD['shin_r'][3] - hd('shin_r')).length; s.k = (hd('thigh_r').z - s.ankle) / OLD_LEG; s.hip = hd('hips').z - hd('thigh_r').z; s.R0 = {}
        ar = bpy.data.armatures.new('tmp'); o = bpy.data.objects.new('tmp', ar); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT')
        for n, p, a, b in s.B: e = ar.edit_bones.new(n); e.head, e.tail = a, b; e.align_roll(Vector((0, 1, 0)) if abs((b - a).normalized().y) < .8 else Vector((0, 0, 1)))
        bpy.ops.object.mode_set(mode='OBJECT'); s.R0 = {b.name: b.matrix_local.to_3x3() for b in ar.bones}; bpy.data.objects.remove(o); s.bind = None
    def hipz(s, z): k = max(0, min(1, (z - .25) / .2)); return z * (1 - k) + k * ((z - OLD_HIP - .095) * s.k + s.ankle + s.hip)
    def solve(s, p):
        """pose dictionary -> world matrices of all bones (for the body standing at the origin)"""
        E = lambda v: Euler([math.radians(x) for x in v], 'XYZ').to_matrix(); hd = lambda b: s.BD[b][2]; tl = lambda b: s.BD[b][3]; W = {}
        if 'W' in p: s.W = W = p['W'](s); return {b[0]: Matrix.Translation(W[b[0]][1]) @ (W[b[0]][0] @ s.R0[b[0]]).to_4x4() for b in s.B}
        W['hips'] = (E(p.get('hrot', (0, 0, 0))), Vector((p['hips'][0], p['hips'][1], s.hipz(p['hips'][2]))))
        if 'mo' in p:                                                             # motion capture: pelvis, chest and head are given in the world, the spine shares the difference
            km = s.leg / p['mo']; W['hips'] = (p['Rhips'], Vector((p['hipm'][0] * km, p['hipm'][1] * km, s.ankle + s.hip + p['hipm'][2] * km))); part = lambda A, B, u: Matrix.Identity(3).to_quaternion().slerp((A.transposed() @ B).to_quaternion(), u).to_matrix(); sp = part(p['Rhips'], p['Rchest'], .5)
            rel = {'spine': sp, 'chest': (p['Rhips'] @ sp).transposed() @ p['Rchest'], 'neck': part(p['Rchest'], p['Rhead'], .45)}; rel['head'] = (p['Rchest'] @ rel['neck']).transposed() @ p['Rhead']
        def child(b, par, rot): Rp, Hp = W[par]; W[b] = (Rp @ rot, Hp + Rp @ (hd(b) - hd(par)))
        for b, par in (('spine', 'hips'), ('chest', 'spine'), ('neck', 'chest'), ('head', 'neck')): child(b, par, rel[b] if 'mo' in p else E(p.get(b, (0, 0, 0))))
        Rc, Hc = W['chest']; gR = (E(p.get('grot', (0, 0, 0))) if p.get('gw', 1) else Rc @ E(p.get('grot', (0, 0, 0)))); gP = Hc + Rc @ Vector(p['butt']) + gR @ Vector((0, STOCK, 0)) if p.get('butt') else Hc + Rc @ Vector(p.get('gun', (.09, .30, .16))); W['weapon'] = (gR, gP)
        for sg, S in ((1, 'r'), (-1, 'l')):
            child('clav_' + S, 'chest', E(p.get('clav_' + S, (0, 0, 0)))); sh = W['clav_' + S][1] + W['clav_' + S][0] @ (hd('uarm_' + S) - hd('clav_' + S)); l1, l2 = (tl('uarm_' + S) - hd('uarm_' + S)).length, (tl('farm_' + S) - hd('farm_' + S)).length
            if 'arm_' + S in p: tgt, dirs, pole = p['arm_' + S]; tgt = Hc + Rc @ Vector(tgt); hd_, hu, pole = Rc @ Vector(dirs[0]), Rc @ Vector(dirs[1]), Rc @ Vector(pole)
            else:
                g = GRIP[S]; loc = Vector(g[0]) + (Vector(p.get('lh', (0, 0, 0))) if S == 'l' else Vector()); hd_, hu, pole = gR @ Vector(g[1]), gR @ Vector(g[2]), Rc @ Vector(g[3]); tgt = gP + gR @ loc
            hR = aim(tl('hand_' + S) - hd('hand_' + S), hd_, s.dors[S], hu)
            if s.grip and S in s.grip and 'arm_' + S not in p:                    # solved natural grip
                Rg, wg = Matrix(s.grip[S][0]), Vector(s.grip[S][1])
                if S == 'l' and 'lrot' in p: Q = around_guard(Rg @ s.dors[S], *p['lrot']); Rg, wg = Q @ Rg, GUARD_C + Q @ (wg - GUARD_C)
                hR = gR @ Rg; tgt = gP + gR @ (wg + (Vector(p.get('lh', (0, 0, 0))) if S == 'l' else Vector()))
            pole = Rc @ Vector(p['pole_' + S]) if 'pole_' + S in p else pole
            el, wr = ik(sh, tgt, l1, l2, pole); fw = Vector((0, 1, 0)); W['uarm_' + S] = (aim(tl('uarm_' + S) - hd('uarm_' + S), el - sh, fw, Rc @ fw), sh); W['hand_' + S] = (hR, wr)
            fr = tl('farm_' + S) - hd('farm_' + S); hin = lambda R: R @ s.dors[S]; W['farm_' + S] = (twist(fr, wr - el, s.dors[S], W['uarm_' + S][0] @ s.dors[S], hin(hR), .62), el)      # forearm shares the hand's twist
            Rh, Hh = W['hips']; th = Hh + Rh @ (hd('thigh_' + S) - hd('hips')); l1, l2 = (tl('thigh_' + S) - hd('thigh_' + S)).length, (tl('shin_' + S) - hd('shin_' + S)).length
            if 'mo' in p: q, fR, kn_ = p['footm_' + S]; tgt = Vector((q[0] * km, q[1] * km, s.ankle + q[2] * km)); tgt.z = max(tgt.z, s.sole(fR, S)); pole = Vector((kn_[0] * km, kn_[1] * km, s.ankle + kn_[2] * km)) - (th + tgt) / 2
            elif 'leg_' + S in p: tgt, fr_, pole = p['leg_' + S]; tgt = Hh + Rh @ (Vector(tgt) * s.k); fR = Rh @ E(fr_); pole = Rh @ Vector(pole)
            else: fp, fr_ = p.get('foot_' + S, ((sg * .13, .02, .095), (0, 0, -sg * 8))); tgt = Vector((fp[0], fp[1], s.ankle + (fp[2] - .095) * 1.08)); fR = E(fr_); pole = fR @ Vector((sg * .10, 1, .15))
            kn, an = ik(th, tgt, l1, l2, pole); W['thigh_' + S] = (aim(tl('thigh_' + S) - hd('thigh_' + S), kn - th, fw, pole), th); W['shin_' + S] = (aim(tl('shin_' + S) - hd('shin_' + S), an - kn, fw, pole), kn); W['foot_' + S] = (fR @ FOOT0[S], an)
        s.W = W; return {b[0]: Matrix.Translation(W[b[0]][1]) @ (W[b[0]][0] @ s.R0[b[0]]).to_4x4() for b in s.B}
    def sole(s, fR, S):
        """lowest ankle height that keeps heel and toe above the ground"""
        F = fR @ FOOT0[S]; return -min((F @ Vector(q)).z for q in ((0, -.060, -s.ankle), (0, .125, -s.ankle), (0, .185, -s.ankle + .016)))
    def delta(s, W=None): W = W or s.W; return {b: Matrix.Translation(W[b][1]) @ W[b][0].to_4x4() @ Matrix.Translation(-s.BD[b][2]) for b in W}      # unposed point -> posed point
    def set_bind(s, p): s.bind = s.solve(p); s.stance = dict(s.W); s.bindD = s.delta(); return s.bindD
    def local(s, PM):
        out = {}
        for b, par, _, _ in s.B: rl = (s.bind[par].inverted() @ s.bind[b]) if par else s.bind[b]; out[b] = rl.inverted() @ (PM[par].inverted() if par else Matrix.Identity(4)) @ PM[b]
        return out
    def armature(s):
        ar = bpy.data.armatures.new('Armature'); o = bpy.data.objects.new('Armature', ar); bpy.context.scene.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT')
        for n, p, a, b in s.B: e = ar.edit_bones.new(n); e.head = (0, 0, 0); e.tail = (0, (b - a).length, 0); e.matrix = s.bind[n]; e.parent = ar.edit_bones[p] if p else None
        bpy.ops.object.mode_set(mode='OBJECT'); return o
    def bone_weights(s):
        """weights of the 20 bones for every vertex of the human mesh"""
        names, M = human.weights(); cols = [b[0] for b in s.B]; out = np.zeros((len(M), len(cols)), np.float32)
        for j, n in enumerate(names):
            if n in s.MAP: t = s.MAP[n]
            else:
                b, S = n.rsplit('_', 1) if '_' in n else (n, ''); base = b.split('_')[0]; t = {'clavicle': 'clav', 'upperarm': 'uarm', 'lowerarm': 'farm', 'thigh': 'thigh', 'calf': 'shin', 'foot': 'foot', 'ball': 'foot'}.get(base, 'hand') + '_' + S
            if t in cols: out[:, cols.index(t)] += M[:, j]
        return cols, out
FOOT0 = {'r': Matrix.Rotation(math.radians(6), 3, 'Z'), 'l': Matrix.Rotation(math.radians(-6), 3, 'Z')}
# wrist position, direction to the knuckles, back of the hand (all in weapon space) and elbow direction (chest space)
GRIP = {'r': ((.040, -.176, -.104), (-.10, .95, .28), (.96, .12, -.06), (.62, -.25, -.95)), 'l': ((-.036, .168, -.070), (.55, .70, .45), (.30, .35, -.89), (-.42, .05, -1.0))}
GUARD_C = Vector((0, .196, .018))                                               # middle of the hand-guard in weapon space
def around_guard(back, roll, skew):
    """the left hand slides around the hand-guard (roll) and lies across it at another angle (skew): a lowered rifle needs both, or the wrist is wrung"""
    ax = Vector((back.x, 0, back.z)).normalized(); return Matrix.Rotation(math.radians(roll), 3, 'Y') @ Matrix.Rotation(math.radians(skew), 3, ax)
def ik(a, t, l1, l2, pole):
    d = t - a; L = min(d.length, (l1 + l2) * .9985); d = d.normalized(); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(0, l1 * l1 - x * x)); p = pole - d * pole.dot(d); p.normalize(); return a + d * x + p * h, a + d * L
def fr(y, u): y = y.normalized(); x = y.cross(u); x.normalize(); z = x.cross(y); return Matrix((x, y, z)).transposed()
def aim(rest, d, up_rest, up_new): return fr(d, up_new) @ fr(rest, up_rest).transposed()
def twist(rest, d, u_rest, u0, u1, k):
    """like aim, with the roll taken between u0 and u1"""
    A, B = aim(rest, d, u_rest, u0).to_quaternion(), aim(rest, d, u_rest, u1).to_quaternion(); return A.slerp(B, k).to_matrix()
def lerp(a, b, t):
    if a is None or b is None or (isinstance(a, int) and a == b): return a
    if isinstance(a, (tuple, list)): return tuple(lerp(x, y, t) for x, y in zip(a, b))
    return a + (b - a) * t
# rifle shouldered, body bladed, head down to the stock
BASE = dict(hips=(0, 0, .893), hrot=(-3, 0, -20), spine=(-7, 0, -3), chest=(-7, 0, -3), neck=(-9, 0, 10), head=(6, -9, 14), gun=(-.029, .353, .372), grot=(0, 0, 0), clav_r=(0, -7, 10), clav_l=(0, 3, -16), foot_r=((.16, -.20, .095), (0, 0, -38)), foot_l=((-.13, .20, .095), (0, 0, -6)))
STOCK = .33                                                                     # the butt sits in the shoulder pocket, the rifle points where the eyes look
def _rc(p): E = lambda v: Euler([math.radians(x) for x in v], 'XYZ').to_matrix(); return E(p['hrot']) @ E(p['spine']) @ E(p['chest'])
BUTT = tuple(Vector(BASE['gun']) - _rc(BASE).transposed() @ Vector((0, STOCK, 0))); BASE['butt'] = BUTT
def bt(x=0, y=0, z=0): return (BUTT[0] + x, BUTT[1] + y, BUTT[2] + z)
def upper(p, yaw, lean, sway=0.0, face=-15):
    """torso turned to the firing side whatever the hips do, eyes level"""
    r = -26 - p['hrot'][2]; p['spine'] = (lean * .55, -sway * 1.4, r * .52); p['chest'] = (lean * .45, -sway * 1.0, r * .48); tot = p['hrot'][0] + lean; p['neck'] = (-6, 0, 10); p['head'] = (face - tot + 6, -8, 14); return p
def gait(ph, d, S, stance, lift, yaw, wid, hz=.87, lean=-12):
    """one frame of a locomotion cycle; d = unit direction of travel"""
    p = dict(BASE); d = Vector((*d, 0)); f = {}; fwd = d.y > -.3
    for s, k, off in ((1, 'r', 0), (-1, 'l', .5)):
        q = (ph + off) % 1
        if q < stance: t = q / stance; a = S * (1 - 2 * t); z = 0; pit = lerp(12, -28, t ** 1.5) if fwd else lerp(-22, 8, t)
        else: t = (q - stance) / (1 - stance); e = t * t * (3 - 2 * t); a = S * (-1 + 2 * e); z = lift * math.sin(math.pi * t) ** .9 * (1.25 - .5 * t); pit = lerp(-52 if fwd else -8, 14, t ** .8)
        si = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Vector((s * wid, 0, 0)); f['foot_' + k] = ((si.x + d.x * a, si.y + d.y * a - .02, .095 + z + max(0, -pit) * .0016), (pit, 0, yaw - s * 5))
    p.update(f); bob = math.cos(4 * math.pi * (ph + .12)); sw = math.sin(2 * math.pi * ph); sl = math.sin(2 * math.pi * (ph - .06)); p['hips'] = (sw * -.014, .02, hz + .024 * bob); p['hrot'] = (-6 if d.y > .3 else 2, sw * 3.0, yaw + sw * 8); upper(p, yaw, lean + 1.0 * bob, sl); p['butt'] = bt(sl * .004, 0, .004 * bob); p['grot'] = (bob * 1.1, sl * 1.6, sl * 1.3); p['clav_r'] = (0, -7 + bob * 1.0, 10); p['clav_l'] = (0, 3 - bob * 1.2, -16 + sl * 1.5); return p
# rifle lowered: the left hand turns a little around the guard, elbows close to the body. Found by a search that keeps both wrists within human limits
LOW = dict(lrot=(10.5, -1), lh=(0, .014, 0), pole_l=(.20, -.45, -.87), pole_r=(.77, -.63, -.08))
AIM = dict(lrot=(-14, 0), lh=(0, .030, 0), pole_l=(.10, .05, -1.0))              # rifle shouldered: the supporting elbow goes under the rifle
HERE = os.path.dirname(os.path.abspath(__file__))
def runner(src='run', travel=0.0, pelvis=0.0, stride=1.0, lift=1.0, back=False, low=0.0, lean=-15, aim_=True, n=None, wide=1.0, bob=1.0):
    """locomotion from a recorded run. travel and pelvis: direction of movement and of the hips (degrees, + left). Returns frames and natural speed for a leg of 1 m"""
    C = json.load(open(HERE + '/motion.json'))[src]; A = {k: np.array(v) for k, v in C.items() if isinstance(v, list)}; N = len(A['hip']); n = n or round(C['period'] * 30 * 1.0); fr_ = []; rz = lambda a: Matrix.Rotation(math.radians(a), 3, 'Z'); rx = lambda a: Matrix.Rotation(math.radians(a), 3, 'X'); ry = lambda a: Matrix.Rotation(math.radians(a), 3, 'Y'); za = C['ankle']; zm = A['hip'][:, 2].mean()
    rv = lambda v, k=1.0: Matrix.Rotation(np.linalg.norm(v) * k, 3, Vector(v).normalized()) if np.linalg.norm(v) > 1e-6 else Matrix.Identity(3)
    def at(k, t): x = (t % 1) * N; i = int(x); u = x - i; a = A[k]; return a[i % N] * (1 - u) + a[(i + 1) % N] * u
    dv = rz(travel) @ Vector((0, 1, 0)); res = travel - pelvis; res = (res + 90) % 180 - 90 if back else res; ft = pelvis + res * .5; mch, mhp = A['Rchest'].mean(0), A['Rhips'].mean(0)
    for i in range(n + 1):
        t = (-i / n if back else i / n); h = at('hip', t); p = dict(BASE, mo=C['leg']); sg = -1 if back else 1; dc = at('Rchest', t) - mch; dh = at('Rhips', t) - mhp; p['Rhips'] = rz(pelvis) @ rx(math.degrees(mhp[0]) * .6 - low * 18) @ rv(dh, bob); side = rz(pelvis) @ Vector((h[0], 0, 0)); p['hipm'] = (side.x + dv.x * h[1], side.y + dv.y * h[1] - .01 - low * .08, zm + (h[2] - zm) * bob - za - low)
        for S, s1 in (('r', 1), ('l', -1)):
            def path(k): q = at(k + '_' + S, t); o = rz(pelvis) @ Vector((q[0] * wide, 0, 0)); y = q[1] * stride * sg if False else q[1] * stride; return o + dv * y * (1 if not back else -1) * (1 if not back else -1), q[2]
            o, z = path('foot'); z = za + (z - za) * (lift if z > za else 1); kn, kz = path('knee'); p['footm_' + S] = ((o.x, o.y, z - za), rz(ft - s1 * 3) @ rv(at('Rfoot_' + S, t), 1.0 if not back else .8), (kn.x + (rz(ft) @ Vector((0, .25, 0))).x, kn.y + (rz(ft) @ Vector((0, .25, 0))).y, kz - za - low * .5))
        dz = (at('hip', t - .05)[2] - zm) * bob
        if aim_: p['Rchest'] = rz(-26 + math.degrees(dc[2]) * .30) @ rx(lean + math.degrees(dc[0]) * .45) @ ry(math.degrees(dc[1]) * .5); p['Rhead'] = rz(-2) @ rx(-15) @ ry(-8); p['grot'] = (math.degrees(dc[0]) * .28 + dz * 40, math.degrees(dc[1]) * .5, math.degrees(dc[2]) * .16); p['butt'] = bt(0, 0, dz * .22)
        else:
            y = math.degrees(dc[2]); p['Rchest'] = rz(pelvis + y * .85) @ rx(lean + math.degrees(dc[0]) * .7) @ ry(math.degrees(dc[1])); p['Rhead'] = rz(0) @ rx(-10); p['butt'] = None; p['gw'] = 0; p.update(LOW, lrot=(-1, -1.5), lh=(0, .034, 0), pole_l=(.11, .17, -.98), pole_r=(.68, -.72, -.12)); p['gun'] = (-.052 + y * .0006, .382, .067 + dz * .5); p['grot'] = (-17 + dz * 60, 13, 59 + y * .35); p['clav_r'] = (0, 0, 4); p['clav_l'] = (0, 2, -6)
        fr_.append(p)
    return fr_, C['speed'] / C['leg'] * stride
def falls():
    """simulated falls (falls.py): name -> frames"""
    Z = np.load(HERE + '/falls.npz'); B = {str(b): i for i, b in enumerate(Z['bones'])}; out = {}
    for n in Z['names']:
        P, Q = Z[f'{n}_p'].astype(float), Z[f'{n}_R'].astype(float)
        def mk(p, q):
            def f(s):
                W = {'hips': (Matrix(q[B['hips']].tolist()), Vector(p))}; W0 = s.stance
                for b, par, _, _ in s.B:
                    if par: Rp, Hp = W[par]; R = Rp @ (W0['chest'][0].transposed() @ W0['weapon'][0]) if b == 'weapon' else (Matrix(q[B[b]].tolist()) if b in B else Rp); W[b] = (R, Hp + (Rp @ (W0['chest'][0].transposed() @ (W0['weapon'][1] - W0['chest'][1])) if b == 'weapon' else Rp @ (s.BD[b][2] - s.BD[par][2])))
                return W
            return dict(W=f)
        out[str(n)] = [mk(p, q) for p, q in zip(P, Q)]
    return out
SPEED = {}
def anims():
    A = {}; pi2 = 2 * math.pi; w = lambda t, k=1, o=0: math.sin(pi2 * k * t + o)
    A['idle'] = [dict(BASE, hips=(.004 * w(t), .003 * w(t, 1, 1), .905 + .0035 * w(t, 2)), hrot=(-3, .4 * w(t), -20), chest=(-7 + .8 * w(t, 2), .4 * w(t), -3), neck=(-8, 0, 10), head=(8 - .5 * w(t, 2), -8, 14 + 1.0 * w(t, 1, .5)), butt=bt(.001 * w(t), 0, .0025 * w(t, 2, -.6)), grot=(.35 * w(t, 2, .4), 0, .45 * w(t, 1, .8))) for t in (i / 90 for i in range(91))]
    def run(name, **kw): A[name], SPEED[name] = runner(**kw)
    run('run_f', src='run', lean=-17); run('sprint', src='fast', lean=-20, aim_=False); run('run_b', src='slow', back=True, stride=1.0, lift=.60, lean=-10, n=20, wide=1.25); run('run_r', src='run', travel=-90, pelvis=-52, stride=.88, lift=.8, lean=-14, wide=1.15); run('run_l', src='run', travel=90, pelvis=40, stride=.88, lift=.8, lean=-14, wide=1.15)
    cr = upper(dict(BASE, hips=(0, -.05, .555), hrot=(-9, 0, -12), foot_r=((.17, -.27, .125), (-44, 0, -26)), foot_l=((-.14, .23, .095), (0, 0, -2))), 0, -17, 0, -14); A['crouch'] = [dict(cr, chest=(cr['chest'][0] + .7 * w(i / 60), 0, cr['chest'][2]), butt=bt(0, 0, .002 * w(i / 60, 1, -.6))) for i in range(61)]
    run('crouch_walk', src='slow', stride=.62, lift=.42, low=.30, lean=-24, n=22, wide=1.5, bob=.5)
    A['jump'] = [dict(BASE, hips=(0, .02, .90), foot_r=((.13, -.24, .34), (-38, 0, -14)), foot_l=((-.12, .14, .30), (-12, 0, 2)), spine=(-9, 0, -3), butt=bt(0, 0, .008 * math.sin(i / 10))) for i in range(11)]
    k = lambda t, pts: next((lerp(pts[j][1], pts[j + 1][1], (lambda u: u * u * (3 - 2 * u))((t - pts[j][0]) / (pts[j + 1][0] - pts[j][0]))) for j in range(len(pts) - 1) if pts[j][0] <= t <= pts[j + 1][0]), pts[-1][1])
    A['reload'] = [dict(BASE, grot=k(t, [(0, (0, 0, 0)), (.15, (13, 24, 14)), (.46, (10, 22, 13)), (.80, (13, 23, 13)), (1, (0, 0, 0))]), butt=k(t, [(0, bt()), (.15, bt(.03, .02, -.115)), (.8, bt(.03, .02, -.115)), (1, bt())]), pole_l=AIM['pole_l'], lrot=k(t, [(0, AIM['lrot']), (.14, (0, 0)), (.84, (0, 0)), (1, AIM['lrot'])]), lh=k(t, [(0, AIM['lh']), (.14, (.03, -.15, -.09)), (.24, (.03, -.15, -.13)), (.40, (-.05, -.34, -.36)), (.52, (-.05, -.34, -.36)), (.66, (.03, -.15, -.14)), (.74, (.03, -.15, -.10)), (.84, (.06, -.13, .05)), (1, AIM['lh'])]), head=k(t, [(0, (8, -8, 14)), (.2, (-7, -6, 16)), (.75, (-7, -6, 16)), (1, (8, -8, 14))]), neck=k(t, [(0, (-8, 0, 10)), (.2, (-14, 0, 6)), (.75, (-14, 0, 6)), (1, (-8, 0, 10))])) for t in (i / 60 for i in range(61))]
    dn = ((0, .2, -1), (1, 0, 0)); pl = dict(cr, gw=0, butt=None, hips=(0, .02, .470), hrot=(-22, 0, 8), spine=(-24, 0, 0), chest=(-18, 0, 0), neck=(-6, 0, 0), head=(8, 0, 0), clav_r=(0, 0, 0), clav_l=(0, 0, 0), foot_r=((.16, -.30, .12), (-48, 0, -14)), foot_l=((-.15, .20, .095), (0, 0, 10)), gun=(.215, -.05, .02), grot=(-74, 6, 8)); A['plant'] = [dict(pl, arm_r=((.10 + .014 * math.sin(i * .62 / 1.0 * pi2 / 6), .45 + .016 * math.sin(pi2 * i / 10), -.16), ((-.12, .75, -.65), (.3, .6, .75)), (.8, -.3, -.5)), arm_l=((-.10, .44 + .016 * math.cos(pi2 * i / 15), -.16), ((.12, .75, -.65), (-.3, .6, .75)), (-.8, -.3, -.5))) for i in range(31)]
    lob = dict(BASE, **LOW, butt=None, hips=(.012, 0, .925), hrot=(0, 2, 4), spine=(0, -1, -3), chest=(1, -1, -5), neck=(-3, 0, 1), head=(3, 0, 3), clav_r=(0, 0, 4), clav_l=(0, 2, -6), gun=(-.012, .402, .057), grot=(-22, 13, 47), foot_r=((.150, -.05, .095), (0, 0, -24)), foot_l=((-.135, .09, .095), (0, 0, 12))); A['lobby'] = [dict(lob, hips=(.012 + .007 * w(t), 0, .925 + .0035 * w(t, 2)), chest=(1 + 1.3 * w(t, 2), -1 + .5 * w(t), -5), head=(3 - 1.0 * w(t, 2, .6), 0, 3 + 8 * w(t, 1, .4) * abs(w(t, 1, .4)) ** .5), gun=(-.012, .402, .057 + .003 * w(t, 2, -.5))) for t in (i / 120 for i in range(121))]
    for n in ('idle', 'run_f', 'run_b', 'run_l', 'run_r', 'crouch', 'crouch_walk', 'jump'): [p.update(AIM) for p in A[n]]
    A.update(falls())
    return A
