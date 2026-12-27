"""Two original soldiers (attackers 'a', defenders 'b'), skeleton, skin weights and generated animations. usage: people.py a|b [size]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
from mathutils import noise, Quaternion, Euler
from arms import chain
kit.SCALE[0] = 3.2; kit.BEV[0] = .004
# ------------------------------------------------------------ skeleton (x right, y forward, z up)
J = dict(hips=(0, 0, .95), spine=(0, 0, 1.06), chest=(0, -.005, 1.22), neck=(0, -.005, 1.47), head=(0, .010, 1.555), top=(0, .02, 1.80))
B = [('hips', None, J['hips'], J['spine']), ('spine', 'hips', J['spine'], J['chest']), ('chest', 'spine', J['chest'], J['neck']), ('neck', 'chest', J['neck'], J['head']), ('head', 'neck', J['head'], J['top']), ('weapon', 'chest', (.09, .30, 1.38), (.09, .45, 1.38))]
for s, S in ((1, 'r'), (-1, 'l')): B += [('clav_' + S, 'chest', (s * .03, .0, 1.42), (s * .175, -.01, 1.435)), ('uarm_' + S, 'clav_' + S, (s * .175, -.01, 1.435), (s * .345, -.025, 1.215)), ('farm_' + S, 'uarm_' + S, (s * .345, -.025, 1.215), (s * .500, .035, 1.020)), ('hand_' + S, 'farm_' + S, (s * .500, .035, 1.020), (s * .560, .065, .945)), ('thigh_' + S, 'hips', (s * .095, 0, .925), (s * .110, .018, .505)), ('shin_' + S, 'thigh_' + S, (s * .110, .018, .505), (s * .115, -.020, .095)), ('foot_' + S, 'shin_' + S, (s * .115, -.020, .095), (s * .118, .125, .028))]
BD = {b[0]: b for b in B}
def rig():
    ar = bpy.data.armatures.new('Armature'); o = link(bpy.data.objects.new('Armature', ar)); active(o); bpy.ops.object.mode_set(mode='EDIT')
    for n, p, h, t in B: e = ar.edit_bones.new(n); e.head, e.tail = h, t; e.roll = 0; e.parent = ar.edit_bones[p] if p else None
    for e in ar.edit_bones: e.align_roll(Vector((0, 1, 0)) if abs((e.tail - e.head).normalized().y) < .8 else Vector((0, 0, 1)))
    bpy.ops.object.mode_set(mode='OBJECT'); return o
def segd(p, a, b): a, b = Vector(a), Vector(b); d = b - a; t = max(0, min(1, (p - a).dot(d) / d.length_squared)); return (p - a - d * t).length
def weights(o, bones, power=5.0, rad=None):
    vg = {b: o.vertex_groups.new(name=b) for b in bones}; rad = rad or {}
    for v in o.data.vertices:
        d = sorted(((max(.004, segd(v.co, BD[b][2], BD[b][3]) * rad.get(b, 1.0)), b) for b in bones))[:3]; w = [1 / x[0] ** power for x in d]; s = sum(w)
        for (x, b), q in zip(d, w):
            if q / s > .02: vg[b].add([v.index], q / s, 'REPLACE')
    return o
def rigid(o, b): g = o.vertex_groups.new(name=b); g.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE'); return o
def cloth(o, amp, sc=11, rings=()):
    o.data.update(); N = [v.normal.copy() for v in o.data.vertices]
    for v, n in zip(o.data.vertices, N):
        a = noise.noise(v.co * sc) * 1.0 + noise.noise(v.co * sc * 2.3) * .6; r = sum(math.exp(-((v.co - Vector(c)).length / w) ** 2) * math.sin(v.co.z * 120 + 6 * noise.noise(v.co * 9)) for c, w in rings); v.co += n * amp * (a + 1.1 * r)
    return o
def rbox(c, d, m, bv=.012, rot=(0, 0, 0), seg=3): o = box(-d[0] / 2, -d[1] / 2, -d[2] / 2, d[0] / 2, d[1] / 2, d[2] / 2, m, bv, seg); return move(o, c, rot)
def body(team):
    A = team == 'a'; cm, vs = ('camo', 'vest') if A else ('camo2', 'vest2'); P = []; LE = ['hips', 'spine', 'thigh_r', 'thigh_l', 'shin_r', 'shin_l']; UP = ['hips', 'spine', 'chest', 'neck', 'clav_r', 'clav_l', 'uarm_r', 'uarm_l', 'farm_r', 'farm_l']
    c, e = [], []
    for s in (1, -1): c += [((s * .085, .0, .90), (s * .108, .014, .52), .092, .070), ((s * .110, .016, .50), (s * .115, -.018, .17), .069, .064), ((s * .115, -.018, .19), (s * .115, -.018, .15), .068, .066)]
    e += [((0, -.005, .945), (.160, .118, .105), (0, 0, 0))]; P.append(weights(cloth(blob(c, .0125, cm, 'legs', 3, 2600, e), .0055, 10, [((s * .11, .02, .50), .10) for s in (1, -1)] + [((s * .115, -.02, .2), .08) for s in (1, -1)]), LE, 5, {'hips': .8, 'spine': 1.5}))
    c = [((0, 0, 1.03), (0, 0, 1.20), .132, .140)]; e = [((0, -.004, 1.315), (.180, .120, .165), (0, 0, 0)), ((0, 0, 1.08), (.152, .112, .13), (0, 0, 0)), ((0, -.012, 1.44), (.115, .075, .06), (0, 0, 0))]
    for s in (1, -1): c += [((s * .150, -.008, 1.420), (s * .190, -.012, 1.410), .070, .068), ((s * .185, -.012, 1.420), (s * .340, -.025, 1.222), .064, .054), ((s * .345, -.025, 1.215), (s * .478, .026, 1.048), .053, .043)]
    P.append(weights(cloth(blob(c, .0125, cm, 'jacket', 3, 3000, e), .0050, 11, [((s * .345, -.025, 1.215), .09) for s in (1, -1)]), UP, 5, {'hips': 1.3, 'clav_r': 1.15, 'clav_l': 1.15}))
    for s, S in ((1, 'r'), (-1, 'l')):                                          # boots, gloves
        f = [((s * .115, -.020, .150), (s * .115, -.020, .080), .060, .058), ((s * .115, -.045, .052), (s * .118, .095, .044), .050, .043), ((s * .118, .06, .046), (s * .118, .110, .040), .046, .040)]; b = blob(f, .0085, 'boot', 'boot', 3, 700)
        for v in b.data.vertices: v.co.z = max(v.co.z, .012)
        P.append(rigid(b, 'foot_' + S)); P.append(rigid(prof([(-.105, .0), (.150, .0), (.168, .012), (.160, .024), (-.100, .026), (-.108, .014)], -.045, .045, 'rubber', .006, 2), 'foot_' + S)); move(P[-1], (0, 0, 0), (0, 0, 90)); move(P[-1], (s * .117, -.005, 0)); P.append(rigid(rbox((s * .112, .083, .510), (.105, .035, .135), 'poly', .016, (4, 0, 0)), 'shin_' + S))
        w, k = Vector((s * .500, .035, 1.020)), Vector((s * .560, .065, .945)); d = (k - w).normalized(); sd = Vector((0, 1, 0)); sd = (sd - d * sd.dot(d)).normalized(); nr = d.cross(sd) * s; f = [(w - d * .02, w + d * .05, .034, .036)]
        for i in range(4): q = w + d * .075 + sd * (.030 - .020 * i); a1 = q + d * .034 - nr * .010; a2 = a1 - nr * .030 + d * .004; a3 = a2 - d * .026; f += [(w + d * .03 + sd * (.018 - .012 * i), q, .022, .0145), (q, a1, .0140, .0125), (a1, a2, .0125, .0115), (a2, a3, .0115, .010)]
        t0 = w + d * .03 + sd * .030; f += [(t0, t0 + d * .038 + sd * .016 - nr * .018, .0165, .0130), (t0 + d * .038 + sd * .016 - nr * .018, t0 + d * .058 - nr * .030, .0130, .0105)]; P.append(rigid(blob([(tuple(a), tuple(b), x, y) for a, b, x, y in f], .0048, 'glove', 'glove', 3, 620), 'hand_' + S))
    # head
    P.append(rigid(blob([((0, .000, 1.50), (0, .008, 1.58), .062, .066)], .0085, 'skin', 'hd', 4, 900, [((0, .012, 1.680), (.077, .096, .108), (0, 0, 0)), ((0, .034, 1.620), (.056, .070, .052), (0, 0, 0)), ((0, .108, 1.662), (.012, .016, .022), (12, 0, 0))]), 'head'))
    if A:                                                                       # wrapped scarf, boonie hat, dark glasses, orange armband
        P.append(rigid(cloth(blob([((-.035, .022, 1.625), (.035, .022, 1.625), .062, .062), ((0, .012, 1.56), (0, .010, 1.60), .070, .068)], .0085, 'scarf', 'sc', 3, 900, [((0, .034, 1.630), (.064, .080, .050), (6, 0, 0))]), .0030, 26), 'head')); P.append(rigid(cloth(blob([((-.055, -.004, 1.478), (.055, -.004, 1.478), .074, .074), ((-.02, .05, 1.455), (.05, .075, 1.415), .050, .030)], .0100, 'scarf', 'sc2', 3, 900), .0060, 20), 'chest')); P.append(rigid(turn([(1.716, .158), (1.722, .162), (1.732, .120), (1.742, .096), (1.792, .092), (1.812, .078), (1.818, .040), (1.819, .002)], cm, 30, 'z', (0, .010, 0), ang=60, sy=.93), 'head')); P.append(rigid(turn([(1.742, .0975), (1.758, .0965)], 'vest2', 30, 'z', (0, .010, 0), sy=.93), 'head'))
        for s in (1, -1): P.append(rigid(rbox((s * .036, .104, 1.694), (.060, .014, .036), 'lens', .012, (0, 0, -s * 14)), 'head'))
        P.append(rigid(rbox((0, .110, 1.700), (.030, .008, .008), 'poly', .003), 'head')); arm = 'orange'
    else:                                                                       # helmet, goggles, mask, headset, blue armband
        P.append(rigid(cloth(blob([((-.04, .01, 1.505), (.04, .01, 1.505), .066, .066)], .0095, 'vest2', 'mask', 2, 1000, [((0, .030, 1.616), (.066, .084, .060), (0, 0, 0))]), .0030, 20), 'head')); h = turn([(-.012, .112), (.000, .1165), (.030, .1165), (.070, .108), (.104, .083), (.124, .046), (.130, .003)], 'vest2', 34, 'z', (0, 0, 0), ang=70); 
        for v in h.data.vertices: v.co.y = v.co.y * 1.10 + .006; v.co.z += 1.690 + (.030 * max(0, v.co.y / .12) if v.co.z < .02 else 0) - (.022 * max(0, -v.co.y / .12) if v.co.z < .02 else 0)
        P.append(rigid(h, 'head')); P.append(rigid(rbox((0, .128, 1.775), (.040, .022, .034), 'poly', .005, (-16, 0, 0)), 'head'))
        for s in (1, -1): P.append(rigid(rbox((s * .112, .0, 1.742), (.012, .120, .020), 'poly', .003), 'head')); P.append(rigid(turn([(-.016, .034), (-.010, .040), (.012, .038), (.018, .026)], 'poly', 18, 'x', (s * .092, .000, 1.655), ang=50), 'head')); P.append(rigid(rbox((s * .036, .110, 1.692), (.066, .026, .050), 'lens', .014, (0, 0, -s * 12)), 'head'))
        P.append(rigid(rbox((0, .108, 1.692), (.148, .020, .062), 'poly', .012), 'head')); P.append(rigid(capo((.092, .03, 1.640), (.040, .118, 1.612), .005, 'poly'), 'head')); arm = 'blue'
    for s, S in ((1, 'r'), (-1, 'l')): a, b = Vector(BD['uarm_' + S][2]), Vector(BD['uarm_' + S][3]); d = (b - a).normalized(); o = turn([(-.024, .067), (-.022, .070), (.022, .068), (.024, .065)], arm, 22, 'z'); o.data.transform(Matrix.LocRotScale(a.lerp(b, .40), d.to_track_quat('Z', 'Y'), Vector((1, 1, 1)))); P.append(rigid(o, 'uarm_' + S))
    # plate carrier
    G = []; G += [rbox((0, .118, 1.290), (.265, .062, .315), vs, .024, (-3, 0, 0)), rbox((0, -.128, 1.300), (.275, .062, .335), vs, .024, (3, 0, 0))] + [rbox((s * .152, -.004, 1.225), (.052, .230, .150), vs, .018) for s in (1, -1)] + [rbox((s * .098, -.005, 1.452), (.052, .225, .030), vs, .012, (0, s * 14, 0)) for s in (1, -1)]
    G += [rbox((x, .168, 1.205), (.066, .046, .130), vs, .010) for x in (-.076, .0, .076)] + [rbox((x, .186, 1.262), (.050, .024, .040), 'poly', .006) for x in (-.076, .0, .076)] + [rbox((-.060, .156, 1.375), (.088, .030, .058), vs, .010), rbox((.076, .160, 1.372), (.050, .036, .090), 'polyg', .010), rbox((-.060, .173, 1.375), (.052, .006, .030), arm, .003)] + [capo((.098, .150, 1.41), (.112, .110, 1.60), .0035, 'poly')]
    G += [rbox((0, -.196, 1.330), (.230, .100, .300), cm if A else vs, .040, (3, 0, 0)), rbox((0, -.250, 1.270), (.170, .050, .140), cm if A else vs, .022, (3, 0, 0))] + ([turn([(-.150, .050), (-.140, .056), (.140, .056), (.150, .050)], 'camo', 18, 'x', (0, -.205, 1.520))] if A else [rbox((s * .060, -.235, 1.40), (.018, .020, .12), 'poly', .004) for s in (1, -1)]); P += [rigid(x, 'chest') for x in G]
    H = [turn([(1.000, .166), (1.004, .171), (1.048, .169), (1.052, .164)], 'poly', 28, 'z', (0, -.002, 0), sy=.76)] ; 
    for v in H[0].data.vertices: v.co.x, v.co.y = v.co.x / .76 * 1.0, v.co.y * .76
    H += [rbox((s * .150, .040, .985), (.050, .085, .105), vs, .012) for s in (1, -1)] + [rbox((-.075, -.125, .990), (.110, .050, .100), vs, .014), rbox((.070, -.122, .985), (.085, .045, .120), 'poly', .012), rbox((0, .124, 1.026), (.050, .014, .040), 'metal', .004)]; P += [rigid(x, 'hips') for x in H]; P += [rigid(rbox((.182, .012, .800), (.040, .090, .170), 'poly', .012, (0, 3, 0)), 'thigh_r'), rigid(rbox((.196, .000, .880), (.032, .040, .070), 'polyg', .008), 'thigh_r'), rigid(rbox((-.180, .008, .800), (.040, .105, .125), vs, .014, (0, -3, 0)), 'thigh_l')]
    return P
def capo(a, b, r, m): v, f = capsule(a, b, r, r, 8, 3); return mesh('c', v, f, m, True)
# ------------------------------------------------------------ pose solver
def ik(a, t, l1, l2, pole):
    d = t - a; L = min(d.length, (l1 + l2) * .9995); d = d.normalized(); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(0, l1 * l1 - x * x)); p = pole - d * pole.dot(d); p.normalize(); return a + d * x + p * h, a + d * L
def aim(rest, d, up_rest, up_new):
    """rotation taking the rest bone direction to d while up_rest goes near up_new"""
    def fr(y, u): y = y.normalized(); x = y.cross(u); x.normalize(); z = x.cross(y); return Matrix((x, y, z)).transposed()
    return fr(d, up_new) @ fr(rest, up_rest).transposed()
RL = {}
def solve(ao, p):
    """p: hips(pos), hrot, spine, chest, head eulers in degrees, gun(pos in chest frame), grot, lh offset, feet targets"""
    E = lambda v: Euler([math.radians(x) for x in v], 'XYZ').to_matrix(); R = {b: ao.data.bones[b].matrix_local.copy() for b in BD}; hd = lambda b: Vector(BD[b][2]); tl = lambda b: Vector(BD[b][3]); W = {}                     # W[b] = (rotation delta 3x3 world, head pos)
    W['hips'] = (E(p.get('hrot', (0, 0, 0))), Vector(p['hips'])); 
    def child(b, par, rot): Rp, Hp = W[par]; W[b] = (Rp @ rot, Hp + Rp @ (hd(b) - hd(par)))
    child('spine', 'hips', E(p.get('spine', (0, 0, 0)))); child('chest', 'spine', E(p.get('chest', (0, 0, 0)))); child('neck', 'chest', E(p.get('neck', (0, 0, 0)))); child('head', 'neck', E(p.get('head', (0, 0, 0))))
    Rc, Hc = W['chest']; gR = (E(p.get('grot', (0, 0, 0))) if p.get('gw', 1) else Rc @ E(p.get('grot', (0, 0, 0)))); gP = Hc + Rc @ (Vector(p.get('gun', (.09, .30, .16)))); W['weapon'] = (gR, gP)
    for s, S in ((1, 'r'), (-1, 'l')):
        child('clav_' + S, 'chest', E(p.get('clav_' + S, (0, 0, 0)))); Rk, Hk = W['clav_' + S]; sh = Hk + Rk @ (hd('uarm_' + S) - hd('clav_' + S)); l1, l2 = (tl('uarm_' + S) - hd('uarm_' + S)).length, (tl('farm_' + S) - hd('farm_' + S)).length
        if 'arm_' + S in p: tgt, hdirs, pole = p['arm_' + S]; tgt = Hc + Rc @ Vector(tgt); hd_ = Rc @ Vector(hdirs[0]); hu = Rc @ Vector(hdirs[1]); pole = Rc @ Vector(pole)
        else:
            if S == 'r': loc, hd_, hu = Vector((.020, -.128, -.105)), Vector((-.10, .86, .40)), Vector((-.25, -.20, .90)); pole = Vector((.75, -.25, -.80))
            else: loc, hd_, hu = Vector((-.012, .135, -.060)) + Vector(p.get('lh', (0, 0, 0))), Vector((.30, .85, .20)), Vector((-.80, .15, -.45)); pole = Vector((-.75, .15, -.90))
            tgt = gP + gR @ loc; hd_ = gR @ hd_; hu = gR @ hu; pole = Rc @ pole
        el, wr = ik(sh, tgt, l1, l2, pole); W['uarm_' + S] = (aim(tl('uarm_' + S) - hd('uarm_' + S), el - sh, Vector((0, 1, 0)), Rc @ Vector((0, 1, 0))), sh); W['farm_' + S] = (aim(tl('farm_' + S) - hd('farm_' + S), wr - el, Vector((0, 1, 0)), Rc @ Vector((0, 1, .3))), el); W['hand_' + S] = (aim(tl('hand_' + S) - hd('hand_' + S), hd_, Vector((s * .55, .0, .6)).normalized(), hu), wr)
        Rh, Hh = W['hips']; th = Hh + Rh @ (hd('thigh_' + S) - hd('hips')); l1, l2 = (tl('thigh_' + S) - hd('thigh_' + S)).length, (tl('shin_' + S) - hd('shin_' + S)).length
        if 'leg_' + S in p: tgt, fr, pole = p['leg_' + S]; tgt = Hh + Rh @ Vector(tgt); fR = Rh @ E(fr); pole = Rh @ Vector(pole)
        else: fp, fr = p.get('foot_' + S, ((s * .13, .02, .095), (0, 0, -s * 8))); tgt = Vector(fp); fR = E(fr); pole = fR @ Vector((s * .10, 1, .15))
        kn, an = ik(th, tgt, l1, l2, pole); W['thigh_' + S] = (aim(tl('thigh_' + S) - hd('thigh_' + S), kn - th, Vector((0, 1, 0)), pole), th); W['shin_' + S] = (aim(tl('shin_' + S) - hd('shin_' + S), an - kn, Vector((0, 1, 0)), pole), kn); W['foot_' + S] = (fR, an)
    out = {}; PM = {}
    for b, par, h, t in B:
        Rb, Hb = W[b]; rot = Rb @ R[b].to_3x3(); PM[b] = Matrix.Translation(Hb) @ rot.to_4x4(); rl = (R[par].inverted() @ R[b]) if par else R[b]; out[b] = rl.inverted() @ (PM[par].inverted() if par else Matrix.Identity(4)) @ PM[b]
    return out
def lerp(a, b, t):
    if isinstance(a, int) and a == b: return a
    if isinstance(a, (tuple, list)): return tuple(lerp(x, y, t) for x, y in zip(a, b))
    return a + (b - a) * t
BASE = dict(hips=(0, 0, .905), hrot=(0, 0, 14), spine=(-6, 0, -4), chest=(-6, 0, -10), neck=(4, 0, 0), head=(7, -4, 2), gun=(.098, .245, .175), grot=(0, 0, 0), clav_r=(0, -6, 8), clav_l=(0, 4, -18), foot_r=((.15, -.16, .095), (0, 0, -28)), foot_l=((-.13, .17, .095), (0, 0, 8)))
def gait(ph, d, S, stance, lift, yaw, wid, hz=.87, crouch=False):
    """one frame of a locomotion cycle; d = unit direction of travel"""
    p = dict(BASE); d = Vector((*d, 0)); f = {}
    for s, k, off in ((1, 'r', 0), (-1, 'l', .5)):
        q = (ph + off) % 1
        if q < stance: t = q / stance; a = S * (1 - 2 * t); z = 0; pit = lerp(12, -26, t ** 1.5) if d.y > -.3 else lerp(-22, 8, t)
        else: t = (q - stance) / (1 - stance); e = t * t * (3 - 2 * t); a = S * (-1 + 2 * e); z = lift * math.sin(math.pi * t) ** .9 * (1.25 - .5 * t); pit = lerp(-50 if d.y > -.3 else -8, 14, t ** .8)
        si = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Vector((s * wid, 0, 0)); f['foot_' + k] = ((si.x + d.x * a, si.y + d.y * a - .02, .095 + z + max(0, -pit) * .0016), (pit, 0, yaw - s * 4))
    p.update(f); bob = math.cos(4 * math.pi * (ph + .12)); sw = math.sin(2 * math.pi * ph); p['hips'] = (sw * -.012, .02, hz + .022 * bob); p['hrot'] = (-7 if d.y > .3 else 3, sw * 2.5, yaw + sw * 7); lean = -7 if d.y > .3 else (2 if d.y < -.3 else -3); ty = -yaw - sw * 7
    p['spine'] = (lean, -sw * 1.5, ty * .5); p['chest'] = (lean * .8, -sw * 1.2, ty * .5 + 2); p['head'] = (10 if d.y > .3 else 5, -4, 2); p['gun'] = (.098 + sw * .010, .240, .170 + .008 * bob); p['grot'] = (bob * .8, sw * 2, sw * 1.6); return p
def anims():
    A = {}; pi2 = 2 * math.pi
    A['idle'] = [dict(BASE, hips=(0, 0, .905 + .004 * math.sin(pi2 * i / 60)), chest=(-6 + .9 * math.sin(pi2 * i / 60), 0, -10), gun=(.098, .245, .175 + .003 * math.sin(pi2 * i / 60 - .6))) for i in range(61)]
    n = 19; A['run_f'] = [gait(i / n, (0, 1), .47, .32, .27, 0, .095) for i in range(n + 1)]; A['run_b'] = [gait(i / n, (0, -1), .36, .40, .13, 6, .115, .865) for i in range(n + 1)]; A['run_r'] = [gait(i / n, (1, 0), .40, .36, .18, -48, .085, .86) for i in range(n + 1)]; A['run_l'] = [gait(i / n, (-1, 0), .40, .36, .18, 48, .085, .86) for i in range(n + 1)]
    cr = dict(BASE, hips=(0, -.04, .560), hrot=(-10, 0, 18), spine=(-14, 0, -6), chest=(-8, 0, -12), head=(20, -4, 2), foot_r=((.17, -.26, .125), (-42, 0, -22)), foot_l=((-.13, .22, .095), (0, 0, 10))); A['crouch'] = [dict(cr, chest=(-8 + .8 * math.sin(pi2 * i / 60), 0, -12)) for i in range(61)]
    A['crouch_walk'] = []
    for i in range(25): q = gait(i / 24, (0, 1), .27, .52, .10, 0, .12, .60); q['hrot'] = (-16, q['hrot'][1], q['hrot'][2]); q['spine'] = (-16, 0, q['spine'][2]); q['head'] = (24, -4, 2); A['crouch_walk'].append(q)
    A['jump'] = [dict(BASE, hips=(0, .02, .90), foot_r=((.13, -.24, .34), (-38, 0, -10)), foot_l=((-.12, .14, .30), (-12, 0, 6)), spine=(-10, 0, -4), gun=(.098, .24, .17 + .01 * math.sin(i / 10))) for i in range(11)]
    k = lambda t, pts: next((lerp(pts[j][1], pts[j + 1][1], (lambda u: u * u * (3 - 2 * u))((t - pts[j][0]) / (pts[j + 1][0] - pts[j][0]))) for j in range(len(pts) - 1) if pts[j][0] <= t <= pts[j + 1][0]), pts[-1][1])
    A['reload'] = [dict(BASE, grot=k(i / 60, [(0, (0, 0, 0)), (.15, (14, 24, 8)), (.80, (14, 22, 8)), (1, (0, 0, 0))]), gun=k(i / 60, [(0, (.098, .245, .175)), (.15, (.085, .235, .150)), (.8, (.085, .235, .150)), (1, (.098, .245, .175))]), lh=k(i / 60, [(0, (0, 0, 0)), (.14, (.0, -.17, -.10)), (.24, (0, -.17, -.13)), (.40, (-.06, -.34, -.32)), (.52, (-.06, -.34, -.32)), (.66, (0, -.17, -.13)), (.74, (0, -.17, -.10)), (.84, (.03, -.14, .05)), (1, (0, 0, 0))]), head=k(i / 60, [(0, (7, -4, 2)), (.2, (-6, -8, 6)), (.75, (-6, -8, 6)), (1, (7, -4, 2))])) for i in range(61)]
    dn = ((0, .2, -1), (1, 0, 0)); pl = dict(cr, gw=0, hips=(0, .02, .470), hrot=(-22, 0, 8), spine=(-26, 0, 0), chest=(-20, 0, 0), head=(6, 0, 0), foot_r=((.16, -.30, .12), (-48, 0, -14)), foot_l=((-.15, .20, .095), (0, 0, 10)), gun=(.0, -.20, .10), grot=(0, -30, 70)); A['plant'] = [dict(pl, arm_r=((.11 + .015 * math.sin(i * .9), .47 + .02 * math.sin(i * 1.3), -.20), ((0, .75, -.65), (0, .6, .8)), (.7, -.3, -.4)), arm_l=((-.11, .46 + .02 * math.cos(i * 1.1), -.20), ((0, .75, -.65), (0, .6, .8)), (-.7, -.3, -.4))) for i in range(31)]
    lob = dict(BASE, hips=(0, 0, .915), hrot=(0, 0, 10), spine=(-1, 0, -4), chest=(-1, 0, -6), head=(2, 0, 4), gun=(.055, .20, .035), grot=(-30, -12, 40), foot_r=((.15, -.06, .095), (0, 0, -20)), foot_l=((-.15, .08, .095), (0, 0, 14))); A['lobby'] = [dict(lob, hips=(.006 * math.sin(pi2 * i / 90), 0, .915 + .004 * math.sin(pi2 * i / 90 * 2)), chest=(-1 + 1.4 * math.sin(pi2 * i / 90), 0, -6), head=(2 + 1.2 * math.sin(pi2 * i / 90 + 1), 0, 4 + 7 * math.sin(pi2 * i / 90))) for i in range(91)]
    def death(keys, n=34):
        out = []; ks = [(0, dict(BASE, gw=0, arm_r=((.13, .11, .02), ((0, .8, .4), (0, -.3, .9)), (.7, -.3, -.7)), arm_l=((-.05, .34, .05), ((.3, .8, .2), (-.8, .1, -.4)), (-.7, .1, -.8)), leg_r=((.055, -.16, -.81), (0, 0, -28), (0, 1, .1)), leg_l=((-.035, .17, -.81), (0, 0, 8), (0, 1, .1))))] + keys
        for i in range(n + 1):
            t = i / n
            for j in range(len(ks) - 1):
                if ks[j][0] <= t <= ks[j + 1][0]: u = (t - ks[j][0]) / (ks[j + 1][0] - ks[j][0]); u = u * u * (3 - 2 * u) if j else u ** 1.4; a, b = ks[j][1], ks[j + 1][1]; out.append({q: lerp(a[q], b.get(q, a[q]), u) for q in a if q not in ('foot_r', 'foot_l')}); break
        return out
    full = lambda prev, **kw: dict(prev, **kw); b0 = dict(BASE, gw=0, arm_r=((.13, .11, .02), ((0, .8, .4), (0, -.3, .9)), (.7, -.3, -.7)), arm_l=((-.05, .34, .05), ((.3, .8, .2), (-.8, .1, -.4)), (-.7, .1, -.8)), leg_r=((.055, -.16, -.81), (0, 0, -28), (0, 1, .1)), leg_l=((-.035, .17, -.81), (0, 0, 8), (0, 1, .1)))
    a1 = full(b0, hips=(0, -.22, .70), hrot=(24, 0, 10), spine=(14, 0, 0), chest=(12, 0, 0), head=(-18, 0, 0), arm_r=((.42, .16, .14), ((.6, .5, .3), (0, 0, 1)), (.4, -.6, -.6)), arm_l=((-.42, .20, .16), ((-.6, .5, .3), (0, 0, 1)), (-.4, -.6, -.6)), leg_r=((.07, .20, -.62), (10, 0, -20), (.1, 1, .2)), leg_l=((-.07, .34, -.60), (20, 0, 12), (-.1, 1, .2))); a2 = full(a1, hips=(0, -.62, .150), hrot=(84, 4, 14), spine=(6, 0, 0), chest=(4, 0, 0), head=(-4, 10, 24), arm_r=((.50, .02, .05), ((.9, .1, -.2), (0, 0, 1)), (.2, -.5, -.6)), arm_l=((-.40, .05, .34), ((-.5, .1, .8), (0, 0, 1)), (-.4, -.6, .2)), leg_r=((.13, .02, -.82), (-34, 0, -30), (.3, 1, .1)), leg_l=((-.14, .24, -.66), (-10, 0, 26), (-.5, 1, .2))); A['death_b'] = death([(.42, a1), (.80, a2), (1, full(a2, hips=(0, -.63, .140)))])
    c1 = full(b0, hips=(0, .12, .56), hrot=(-24, 0, 6), spine=(-18, 0, 0), chest=(-16, 0, 0), head=(-10, 0, 0), arm_r=((.20, .22, -.24), ((.1, .5, -.8), (0, 1, .3)), (.6, -.5, -.3)), arm_l=((-.16, .26, -.20), ((0, .5, -.8), (0, 1, .3)), (-.6, -.5, -.3)), leg_r=((.09, -.36, -.40), (-60, 0, -10), (.1, 1, .0)), leg_l=((-.08, -.28, -.42), (-55, 0, 8), (-.1, 1, .0))); c2 = full(c1, hips=(.03, .42, .135), hrot=(-84, 0, 10), spine=(-3, 0, 0), chest=(-2, 0, 0), head=(12, 30, 20), arm_r=((.34, .02, .36), ((.3, .1, .9), (0, 1, 0)), (.8, .3, -.2)), arm_l=((-.36, .02, -.06), ((-.3, .1, -.9), (0, 1, 0)), (-.8, .3, .2)), leg_r=((.12, -.04, -.83), (-60, 0, -24), (.4, 1, .0)), leg_l=((-.17, .02, -.76), (-60, 0, 30), (-.8, 1, .0))); A['death_f'] = death([(.45, c1), (.84, c2), (1, full(c2, hips=(.03, .43, .128)))])
    e1 = full(b0, hips=(.16, -.05, .62), hrot=(4, 26, -14), spine=(-6, 10, 0), chest=(-8, 10, 0), head=(-14, 12, 0), leg_r=((.10, .16, -.50), (0, 0, -20), (.5, 1, .1)), leg_l=((-.10, -.10, -.66), (-20, 0, 10), (-.2, 1, .1)), arm_r=((.34, .16, -.12), ((.5, .6, -.4), (0, 0, 1)), (.5, -.6, -.4)), arm_l=((.02, .30, -.06), ((.5, .6, -.4), (0, 0, 1)), (-.6, -.3, -.6))); e2 = full(e1, hips=(.52, -.16, .165), hrot=(20, 82, -34), spine=(-10, 4, 0), chest=(-12, 2, 0), head=(-10, 14, 10), leg_r=((.10, .30, -.58), (-14, 0, -14), (.1, 1, .1)), leg_l=((-.04, .10, -.76), (-30, 0, 6), (.0, 1, .1)), arm_r=((.22, .40, .10), ((.0, .9, .2), (0, 0, 1)), (.2, -.2, -.9)), arm_l=((.04, .34, -.16), ((.3, .7, -.5), (0, 0, 1)), (-.7, -.2, -.5))); A['death_s'] = death([(.44, e1), (.82, e2), (1, full(e2, hips=(.53, -.16, .158)))])
    return A
if __name__ == '__main__':
    team = sys.argv[1]; size = int(sys.argv[2]) if len(sys.argv) > 2 else 1024; reset(); parts = body(team); o = join(parts, 'body'); n = tris(o); print('tris', n); bake([o], 'soldier_' + team, size, 6, .003); ao = rig(); o.parent = ao; md = o.modifiers.new('Armature', 'ARMATURE'); md.object = ao
    sc = bpy.context.scene; sc.render.fps = 30; ao.animation_data_create(); acts = []
    for nm, fr in anims().items():
        ac = bpy.data.actions.new(nm); ao.animation_data.action = ac; prev = {}
        for f, p in enumerate(fr):
            for b, m in solve(ao, p).items():
                pb = ao.pose.bones[b]; pb.rotation_mode = 'QUATERNION'; l, q, _ = m.decompose(); 
                if b in prev and prev[b].dot(q) < 0: q.negate()
                prev[b] = q; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f)
                if b in ('hips', 'weapon'): pb.location = l; pb.keyframe_insert('location', frame=f)
        acts.append(ac)
    ao.animation_data.action = None
    for ac in acts: t = ao.animation_data.nla_tracks.new(); t.name = ac.name; s = t.strips.new(ac.name, 0, ac); s.name = ac.name
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active = ao
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, f'soldier_{team}.glb'), use_selection=True, export_format='GLB', export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_yup=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_force_sampling=True, export_def_bones=False, export_optimize_animation_size=True)
    print('SOLDIER', team, n, 'tris', round(os.path.getsize(os.path.join(MODELS, f'soldier_{team}.glb')) / 1e6, 2), 'MB', len(acts), 'anims')
