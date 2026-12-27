"""Skeleton on the anatomical body, two-bone IK pose solver and all soldier animations."""
import bpy, math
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
        W['hips'] = (E(p.get('hrot', (0, 0, 0))), Vector((p['hips'][0], p['hips'][1], s.hipz(p['hips'][2]))))
        def child(b, par, rot): Rp, Hp = W[par]; W[b] = (Rp @ rot, Hp + Rp @ (hd(b) - hd(par)))
        for b, par in (('spine', 'hips'), ('chest', 'spine'), ('neck', 'chest'), ('head', 'neck')): child(b, par, E(p.get(b, (0, 0, 0))))
        Rc, Hc = W['chest']; gR = (E(p.get('grot', (0, 0, 0))) if p.get('gw', 1) else Rc @ E(p.get('grot', (0, 0, 0)))); gP = Hc + Rc @ Vector(p['butt']) + gR @ Vector((0, STOCK, 0)) if p.get('butt') else Hc + Rc @ Vector(p.get('gun', (.09, .30, .16))); W['weapon'] = (gR, gP)
        for sg, S in ((1, 'r'), (-1, 'l')):
            child('clav_' + S, 'chest', E(p.get('clav_' + S, (0, 0, 0)))); sh = W['clav_' + S][1] + W['clav_' + S][0] @ (hd('uarm_' + S) - hd('clav_' + S)); l1, l2 = (tl('uarm_' + S) - hd('uarm_' + S)).length, (tl('farm_' + S) - hd('farm_' + S)).length
            if 'arm_' + S in p: tgt, dirs, pole = p['arm_' + S]; tgt = Hc + Rc @ Vector(tgt); hd_, hu, pole = Rc @ Vector(dirs[0]), Rc @ Vector(dirs[1]), Rc @ Vector(pole)
            else:
                g = GRIP[S]; loc = Vector(g[0]) + (Vector(p.get('lh', (0, 0, 0))) if S == 'l' else Vector()); hd_, hu, pole = gR @ Vector(g[1]), gR @ Vector(g[2]), Rc @ Vector(g[3]); tgt = gP + gR @ loc
            hR = aim(tl('hand_' + S) - hd('hand_' + S), hd_, s.dors[S], hu)
            if s.grip and S in s.grip and 'arm_' + S not in p: Rg, wg = s.grip[S]; hR = gR @ Matrix(Rg); tgt = gP + gR @ (Vector(wg) + (Vector(p.get('lh', (0, 0, 0))) if S == 'l' else Vector()))      # solved natural grip
            el, wr = ik(sh, tgt, l1, l2, pole); fw = Vector((0, 1, 0)); W['uarm_' + S] = (aim(tl('uarm_' + S) - hd('uarm_' + S), el - sh, fw, Rc @ fw), sh); W['hand_' + S] = (hR, wr)
            fr = tl('farm_' + S) - hd('farm_' + S); hin = lambda R: R @ s.dors[S]; W['farm_' + S] = (twist(fr, wr - el, s.dors[S], W['uarm_' + S][0] @ s.dors[S], hin(hR), .62), el)      # forearm shares the hand's twist
            Rh, Hh = W['hips']; th = Hh + Rh @ (hd('thigh_' + S) - hd('hips')); l1, l2 = (tl('thigh_' + S) - hd('thigh_' + S)).length, (tl('shin_' + S) - hd('shin_' + S)).length
            if 'leg_' + S in p: tgt, fr_, pole = p['leg_' + S]; tgt = Hh + Rh @ (Vector(tgt) * s.k); fR = Rh @ E(fr_); pole = Rh @ Vector(pole)
            else: fp, fr_ = p.get('foot_' + S, ((sg * .13, .02, .095), (0, 0, -sg * 8))); tgt = Vector((fp[0], fp[1], s.ankle + (fp[2] - .095) * 1.08)); fR = E(fr_); pole = fR @ Vector((sg * .10, 1, .15))
            kn, an = ik(th, tgt, l1, l2, pole); W['thigh_' + S] = (aim(tl('thigh_' + S) - hd('thigh_' + S), kn - th, fw, pole), th); W['shin_' + S] = (aim(tl('shin_' + S) - hd('shin_' + S), an - kn, fw, pole), kn); W['foot_' + S] = (fR @ FOOT0[S], an)
        s.W = W; return {b[0]: Matrix.Translation(W[b[0]][1]) @ (W[b[0]][0] @ s.R0[b[0]]).to_4x4() for b in s.B}
    def delta(s, W=None): W = W or s.W; return {b: Matrix.Translation(W[b][1]) @ W[b][0].to_4x4() @ Matrix.Translation(-s.BD[b][2]) for b in W}      # unposed point -> posed point
    def set_bind(s, p): s.bind = s.solve(p); s.bindD = s.delta(); return s.bindD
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
def anims():
    A = {}; pi2 = 2 * math.pi; w = lambda t, k=1, o=0: math.sin(pi2 * k * t + o)
    A['idle'] = [dict(BASE, hips=(.004 * w(t), .003 * w(t, 1, 1), .905 + .0035 * w(t, 2)), hrot=(-3, .4 * w(t), -20), chest=(-7 + .8 * w(t, 2), .4 * w(t), -3), neck=(-8, 0, 10), head=(8 - .5 * w(t, 2), -8, 14 + 1.0 * w(t, 1, .5)), butt=bt(.001 * w(t), 0, .0025 * w(t, 2, -.6)), grot=(.35 * w(t, 2, .4), 0, .45 * w(t, 1, .8))) for t in (i / 90 for i in range(91))]
    n = 19; A['run_f'] = [gait(i / n, (0, 1), .47, .32, .27, -4, .092, .865, -14) for i in range(n + 1)]; A['run_b'] = [gait(i / n, (0, -1), .36, .40, .13, -6, .115, .865, -8) for i in range(n + 1)]; A['run_r'] = [gait(i / n, (1, 0), .40, .36, .18, -46, .085, .86, -9) for i in range(n + 1)]; A['run_l'] = [gait(i / n, (-1, 0), .40, .36, .18, 26, .090, .86, -9) for i in range(n + 1)]
    cr = upper(dict(BASE, hips=(0, -.05, .555), hrot=(-9, 0, -12), foot_r=((.17, -.27, .125), (-44, 0, -26)), foot_l=((-.14, .23, .095), (0, 0, -2))), 0, -17, 0, -14); A['crouch'] = [dict(cr, chest=(cr['chest'][0] + .7 * w(i / 60), 0, cr['chest'][2]), butt=bt(0, 0, .002 * w(i / 60, 1, -.6))) for i in range(61)]
    A['crouch_walk'] = []
    for i in range(25): q = gait(i / 24, (0, 1), .27, .52, .10, 0, .12, .60, -18); q['hrot'] = (-12, q['hrot'][1], q['hrot'][2]); A['crouch_walk'].append(upper(q, 0, -20, 0, -14))
    A['jump'] = [dict(BASE, hips=(0, .02, .90), foot_r=((.13, -.24, .34), (-38, 0, -14)), foot_l=((-.12, .14, .30), (-12, 0, 2)), spine=(-9, 0, -3), butt=bt(0, 0, .008 * math.sin(i / 10))) for i in range(11)]
    k = lambda t, pts: next((lerp(pts[j][1], pts[j + 1][1], (lambda u: u * u * (3 - 2 * u))((t - pts[j][0]) / (pts[j + 1][0] - pts[j][0]))) for j in range(len(pts) - 1) if pts[j][0] <= t <= pts[j + 1][0]), pts[-1][1])
    A['reload'] = [dict(BASE, grot=k(t, [(0, (0, 0, 0)), (.15, (13, 24, 14)), (.46, (10, 22, 13)), (.80, (13, 23, 13)), (1, (0, 0, 0))]), butt=k(t, [(0, bt()), (.15, bt(.03, .02, -.115)), (.8, bt(.03, .02, -.115)), (1, bt())]), lh=k(t, [(0, (0, 0, 0)), (.14, (.03, -.15, -.09)), (.24, (.03, -.15, -.13)), (.40, (-.05, -.34, -.36)), (.52, (-.05, -.34, -.36)), (.66, (.03, -.15, -.14)), (.74, (.03, -.15, -.10)), (.84, (.06, -.13, .05)), (1, (0, 0, 0))]), head=k(t, [(0, (8, -8, 14)), (.2, (-7, -6, 16)), (.75, (-7, -6, 16)), (1, (8, -8, 14))]), neck=k(t, [(0, (-8, 0, 10)), (.2, (-14, 0, 6)), (.75, (-14, 0, 6)), (1, (-8, 0, 10))])) for t in (i / 60 for i in range(61))]
    dn = ((0, .2, -1), (1, 0, 0)); pl = dict(cr, gw=0, butt=None, hips=(0, .02, .470), hrot=(-22, 0, 8), spine=(-24, 0, 0), chest=(-18, 0, 0), neck=(-6, 0, 0), head=(8, 0, 0), clav_r=(0, 0, 0), clav_l=(0, 0, 0), foot_r=((.16, -.30, .12), (-48, 0, -14)), foot_l=((-.15, .20, .095), (0, 0, 10)), gun=(.215, -.05, .02), grot=(-74, 6, 8)); A['plant'] = [dict(pl, arm_r=((.10 + .014 * math.sin(i * .62 / 1.0 * pi2 / 6), .45 + .016 * math.sin(pi2 * i / 10), -.16), ((-.12, .75, -.65), (.3, .6, .75)), (.8, -.3, -.5)), arm_l=((-.10, .44 + .016 * math.cos(pi2 * i / 15), -.16), ((.12, .75, -.65), (-.3, .6, .75)), (-.8, -.3, -.5))) for i in range(31)]
    lob = dict(BASE, butt=None, hips=(.012, 0, .925), hrot=(0, 2, 4), spine=(0, -1, -3), chest=(1, -1, -5), neck=(-3, 0, 1), head=(3, 0, 3), clav_r=(0, 0, 4), clav_l=(0, 2, -6), gun=(.052, .235, .005), grot=(-33, -14, 46), foot_r=((.150, -.05, .095), (0, 0, -24)), foot_l=((-.135, .09, .095), (0, 0, 12))); A['lobby'] = [dict(lob, hips=(.012 + .007 * w(t), 0, .925 + .0035 * w(t, 2)), chest=(1 + 1.3 * w(t, 2), -1 + .5 * w(t), -5), head=(3 - 1.0 * w(t, 2, .6), 0, 3 + 8 * w(t, 1, .4) * abs(w(t, 1, .4)) ** .5), gun=(.052, .235, .005 + .003 * w(t, 2, -.5))) for t in (i / 120 for i in range(121))]
    def death(keys, n=34):
        out = []; ks = [(0, dict(BASE, gw=0, butt=None, neck=(-6, 0, 6), clav_r=(0, 0, 4), clav_l=(0, 0, -6), arm_r=((.13, .11, .02), ((0, .8, .4), (0, -.3, .9)), (.7, -.3, -.7)), arm_l=((-.05, .34, .05), ((.3, .8, .2), (-.8, .1, -.4)), (-.7, .1, -.8)), leg_r=((.055, -.16, -.81), (0, 0, -28), (0, 1, .1)), leg_l=((-.035, .17, -.81), (0, 0, 8), (0, 1, .1))))] + keys
        for i in range(n + 1):
            t = i / n
            for j in range(len(ks) - 1):
                if ks[j][0] <= t <= ks[j + 1][0]: u = (t - ks[j][0]) / (ks[j + 1][0] - ks[j][0]); u = u * u * (3 - 2 * u) if j else u ** 1.4; a, b = ks[j][1], ks[j + 1][1]; out.append({q: lerp(a[q], b.get(q, a[q]), u) for q in a if q not in ('foot_r', 'foot_l')}); break
        return out
    full = lambda prev, **kw: dict(prev, **kw); b0 = dict(BASE, gw=0, butt=None, neck=(-6, 0, 6), clav_r=(0, 0, 4), clav_l=(0, 0, -6), arm_r=((.13, .11, .02), ((0, .8, .4), (0, -.3, .9)), (.7, -.3, -.7)), arm_l=((-.05, .34, .05), ((.3, .8, .2), (-.8, .1, -.4)), (-.7, .1, -.8)), leg_r=((.055, -.16, -.81), (0, 0, -28), (0, 1, .1)), leg_l=((-.035, .17, -.81), (0, 0, 8), (0, 1, .1)))
    a1 = full(b0, hips=(0, -.22, .70), hrot=(24, 0, 10), spine=(14, 0, 0), chest=(12, 0, 0), head=(-18, 0, 0), arm_r=((.42, .16, .14), ((.6, .5, .3), (0, 0, 1)), (.4, -.6, -.6)), arm_l=((-.42, .20, .16), ((-.6, .5, .3), (0, 0, 1)), (-.4, -.6, -.6)), leg_r=((.07, .20, -.62), (10, 0, -20), (.1, 1, .2)), leg_l=((-.07, .34, -.60), (20, 0, 12), (-.1, 1, .2))); a2 = full(a1, hips=(0, -.62, .150), hrot=(84, 4, 14), spine=(6, 0, 0), chest=(4, 0, 0), head=(-4, 10, 24), arm_r=((.50, .02, .05), ((.9, .1, -.2), (0, 0, 1)), (.2, -.5, -.6)), arm_l=((-.40, .05, .34), ((-.5, .1, .8), (0, 0, 1)), (-.4, -.6, .2)), leg_r=((.13, .02, -.82), (-34, 0, -30), (.3, 1, .1)), leg_l=((-.14, .24, -.66), (-10, 0, 26), (-.5, 1, .2))); A['death_b'] = death([(.42, a1), (.80, a2), (1, full(a2, hips=(0, -.63, .140)))])
    c1 = full(b0, hips=(0, .12, .56), hrot=(-24, 0, 6), spine=(-18, 0, 0), chest=(-16, 0, 0), head=(-10, 0, 0), arm_r=((.20, .22, -.24), ((.1, .5, -.8), (0, 1, .3)), (.6, -.5, -.3)), arm_l=((-.16, .26, -.20), ((0, .5, -.8), (0, 1, .3)), (-.6, -.5, -.3)), leg_r=((.09, -.36, -.40), (-60, 0, -10), (.1, 1, .0)), leg_l=((-.08, -.28, -.42), (-55, 0, 8), (-.1, 1, .0))); c2 = full(c1, hips=(.03, .42, .135), hrot=(-84, 0, 10), spine=(-3, 0, 0), chest=(-2, 0, 0), head=(12, 30, 20), arm_r=((.34, .02, .36), ((.3, .1, .9), (0, 1, 0)), (.8, .3, -.2)), arm_l=((-.36, .02, -.06), ((-.3, .1, -.9), (0, 1, 0)), (-.8, .3, .2)), leg_r=((.12, -.04, -.83), (-60, 0, -24), (.4, 1, .0)), leg_l=((-.17, .02, -.76), (-60, 0, 30), (-.8, 1, .0))); A['death_f'] = death([(.45, c1), (.84, c2), (1, full(c2, hips=(.03, .43, .128)))])
    e1 = full(b0, hips=(.16, -.05, .62), hrot=(4, 26, -14), spine=(-6, 10, 0), chest=(-8, 10, 0), head=(-14, 12, 0), leg_r=((.10, .16, -.50), (0, 0, -20), (.5, 1, .1)), leg_l=((-.10, -.10, -.66), (-20, 0, 10), (-.2, 1, .1)), arm_r=((.34, .16, -.12), ((.5, .6, -.4), (0, 0, 1)), (.5, -.6, -.4)), arm_l=((.02, .30, -.06), ((.5, .6, -.4), (0, 0, 1)), (-.6, -.3, -.6))); e2 = full(e1, hips=(.52, -.16, .165), hrot=(20, 82, -34), spine=(-10, 4, 0), chest=(-12, 2, 0), head=(-10, 14, 10), leg_r=((.10, .30, -.58), (-14, 0, -14), (.1, 1, .1)), leg_l=((-.04, .10, -.76), (-30, 0, 6), (.0, 1, .1)), arm_r=((.22, .40, .10), ((.0, .9, .2), (0, 0, 1)), (.2, -.2, -.9)), arm_l=((.04, .34, -.16), ((.3, .7, -.5), (0, 0, 1)), (-.7, -.2, -.5))); A['death_s'] = death([(.44, e1), (.82, e2), (1, full(e2, hips=(.53, -.16, .158)))])
    return A
