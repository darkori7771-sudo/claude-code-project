"""Falling soldiers: the body with its real weights and joint limits is simulated in MuJoCo while the muscles let go. Result: rotations of all bones, 30 per second.
usage: falls.py rig.json out.npz [sheet.jpg] [name,name]"""
import mujoco as mj, numpy as np, json, sys, math
nz = lambda v: np.asarray(v, float) / max(np.linalg.norm(v), 1e-9)
RIG = json.load(open(sys.argv[1]))['a']; H = {b: np.array(h) for b, p, h, t in RIG['bones']}; T = {b: np.array(t) for b, p, h, t in RIG['bones']}; PAR = {b: p for b, p, h, t in RIG['bones']}
FLOOR = 0.0; deg = math.pi / 180
f = lambda v: ' '.join(f'{x:.5f}' for x in np.ravel(v))
def model():
    L = []; o = L.append; hp = H['hips']; HX = {}
    def cap(a, b, r, m, extra=''): return f'<geom type="capsule" fromto="{f(np.r_[a, b])}" size="{r}" mass="{m}" {extra}/>'
    o('<mujoco><compiler angle="degree" autolimits="true"/><option timestep="0.001" integrator="implicitfast" cone="elliptic" impratio="4" iterations="60" gravity="0 0 -9.81"/><default><geom friction=".85 .02 .002" solref=".008 1" solimp=".9 .97 .004" condim="4"/><joint damping="2.2" armature=".012" solreflimit=".012 1" solimplimit=".88 .97 1"/></default><worldbody><geom name="floor" type="plane" size="20 20 1" friction="1 .02 .002"/>')
    j3 = lambda n, x, y, z, st, d: ''.join(f'<joint name="{n}_{a}" type="hinge" axis="{ax}" range="{r[0]} {r[1]}" damping="{d}" stiffness="{st}"/>' for a, ax, r in (('x', '1 0 0', x), ('y', '0 1 0', y), ('z', '0 0 1', z)))
    o(f'<body name="hips" pos="{f(hp)}"><freejoint name="root"/><geom type="box" size=".150 .105 .085" pos="0 -.005 -.02" mass="12"/>' + cap((-.09, .0, -.06), (.09, .0, -.06), .095, 4))
    o(f'<body name="spine" pos="{f(H["spine"] - hp)}">' + j3('spine', (-34, 16), (-20, 20), (-28, 28), 14, 5) + '<geom type="box" size=".140 .105 .095" pos="0 .0 .07" mass="11"/>')
    c = H['chest'] - H['spine']; o(f'<body name="chest" pos="{f(c)}">' + j3('chest', (-28, 16), (-18, 18), (-26, 26), 16, 5) + '<geom type="box" size=".165 .110 .125" pos="0 .015 .055" mass="19"/><geom type="box" size=".130 .055 .120" pos="0 .125 .02" mass="4"/><geom type="box" size=".130 .070 .150" pos="0 -.150 .02" mass="4"/>' + cap((-.17, -.01, .15), (.17, -.01, .15), .055, 3))
    hd = H['head']; o(f'<body name="neck" pos="{f(H["neck"] - H["chest"])}">' + j3('neck', (-42, 30), (-32, 32), (-55, 55), 2.5, .9) + cap((0, 0, .0), hd - H['neck'], .055, 1.2) + f'<geom type="sphere" size=".118" pos="{f(hd - H["neck"] + np.array((0, .02, .095)))}" mass="5.6"/><geom type="sphere" size=".06" pos="{f(hd - H["neck"] + np.array((0, .085, .035)))}" mass=".2"/></body>')
    for S, sg in (('r', 1), ('l', -1)):
        a, e, w = H['uarm_' + S], H['farm_' + S], H['hand_' + S]; d1 = nz(e - a); HX['farm_' + S] = nz(np.cross(d1, (0, 1, 0))); k = T['hand_' + S]
        o(f'<body name="uarm_{S}" pos="{f(a - H["chest"])}"><joint name="uarm_{S}" type="ball" range="0 105" damping="2.0" stiffness="1.5"/>' + cap((0, 0, 0), e - a, .050, 2.7) + f'<body name="farm_{S}" pos="{f(e - a)}"><joint name="farm_{S}" type="hinge" axis="{f(HX["farm_" + S])}" range="-4 142" damping="1.0" stiffness=".6"/>' + cap((0, 0, 0), w - e, .042, 1.5) + f'<body name="hand_{S}" pos="{f(w - e)}"><joint name="hand_{S}" type="ball" range="0 48" damping=".25" stiffness="1.2"/>' + cap((0, 0, 0), (k - w) * 1.5, .032, .6) + '</body></body></body>')
    o('</body></body>')
    for S, sg in (('r', 1), ('l', -1)):
        a, e, w = H['thigh_' + S], H['shin_' + S], H['foot_' + S]; ab = (-42, 16) if S == 'r' else (-16, 42)
        o(f'<body name="thigh_{S}" pos="{f(a - hp)}">' + j3('thigh_' + S, (-18, 112), ab, (-36, 36), 2.0, 4.0) + cap((0, 0, -.02), e - a, .078, 9.6) + f'<body name="shin_{S}" pos="{f(e - a)}"><joint name="shin_{S}" type="hinge" axis="1 0 0" range="-138 2" damping="2.6" stiffness=".8"/>' + cap((0, 0, 0), w - e, .056, 4.0) + f'<body name="foot_{S}" pos="{f(w - e)}"><joint name="foot_{S}_x" type="hinge" axis="1 0 0" range="-48 24" damping="1.4" stiffness="6"/><joint name="foot_{S}_y" type="hinge" axis="0 1 0" range="-18 18" damping="1.0" stiffness="8"/><geom type="box" size=".046 .135 .034" pos="0 .062 {-w[2] + .036:.4f}" mass="1.5" friction="1.1 .02 .002"/></body></body></body>')
    o('</body></worldbody>'); ex = [('hips', 'chest')] + [('chest', 'uarm_' + S) for S in 'rl'] + [('hips', 'shin_' + S) for S in 'rl'] + [('spine', 'thigh_' + S) for S in 'rl'] + [('spine', 'neck'), ('thigh_r', 'thigh_l')]
    o('<contact>' + ''.join(f'<exclude body1="{a}" body2="{b}"/>' for a, b in ex) + '</contact></mujoco>'); return mj.MjModel.from_xml_string('\n'.join(L)), HX
M, HX = model(); BN = [mj.mj_id2name(M, mj.mjtObj.mjOBJ_BODY, i) for i in range(1, M.nbody)]; ADR = lambda n: (M.jnt_qposadr[M.joint(n).id], M.jnt_dofadr[M.joint(n).id])
def quat(R): q = np.zeros(4); mj.mju_mat2Quat(q, np.asarray(R, float).ravel()); return q
def mat(q): R = np.zeros(9); mj.mju_quat2Mat(R, np.asarray(q, float)); return R.reshape(3, 3)
def frame(d, a): d = nz(d); a = nz(a - d * (a @ d)); return np.stack([d, a, np.cross(d, a)], 1)
def eul(R):
    """R = Rx Ry Rz"""
    y = math.asin(np.clip(R[0, 2], -1, 1)); return math.atan2(-R[1, 2], R[2, 2]), y, math.atan2(-R[0, 1], R[0, 0])
def pose(W):
    """bone matrices of the game skeleton -> joint positions of the simulation"""
    q = np.zeros(M.nq); W = {b: (np.array(r), np.array(p)) for b, (r, p) in W.items()}; R = {b: W[b][0] for b in ('hips', 'spine', 'chest')}; q[:3] = W['hips'][1]; q[3:7] = quat(R['hips'])
    def h3(n, par, me): e = eul(par.T @ me); [q.__setitem__(ADR(f'{n}_{a}')[0], np.clip(v, *M.jnt_range[M.joint(f'{n}_{a}').id])) for a, v in zip('xyz', e)]
    h3('spine', R['hips'], R['spine']); h3('chest', R['spine'], R['chest']); h3('neck', R['chest'], W['neck'][0] @ W['head'][0].T @ W['head'][0])
    for S in 'rl':
        a, e, w = W['uarm_' + S][1], W['farm_' + S][1], W['hand_' + S][1]; d1, d2 = nz(e - a), nz(w - e); ax = nz(np.cross(d1, d2)); r1, r2 = nz(H['farm_' + S] - H['uarm_' + S]), nz(H['hand_' + S] - H['farm_' + S]); Ra = frame(d1, ax) @ frame(r1, HX['farm_' + S]).T; q[ADR('uarm_' + S)[0]:][:4] = quat(R['chest'].T @ Ra); bend = lambda u, v, x: math.atan2(np.cross(u, v) @ x, u @ v); t = bend(d1, d2, ax) - bend(r1, r2, HX['farm_' + S]); q[ADR('farm_' + S)[0]] = t; q[ADR('hand_' + S)[0]:][:4] = quat(np.eye(3))
        a, e, w = W['thigh_' + S][1], W['shin_' + S][1], W['foot_' + S][1]; d1, d2 = nz(e - a), nz(w - e); X = nz(W['thigh_' + S][0] @ np.array((1., 0, 0))); r1, r2 = nz(H['shin_' + S] - H['thigh_' + S]), nz(H['foot_' + S] - H['shin_' + S]); ax = -nz(np.cross(d1, d2)) if np.linalg.norm(np.cross(d1, d2)) > .06 else X; ax = -ax if ax @ X < 0 else ax; Rt = frame(d1, ax) @ frame(r1, np.array((1., 0, 0))).T; h3('thigh_' + S, R['hips'], Rt); t = bend(d1, d2, ax) - bend(r1, r2, np.array((1., 0, 0))); q[ADR('shin_' + S)[0]] = np.clip(t, -138 * deg, 0); Rs = Rt @ mat(quat(np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]))); e3 = eul(Rs.T @ W['foot_' + S][0]); q[ADR(f'foot_{S}_x')[0]] = np.clip(e3[0], -48 * deg, 24 * deg); q[ADR(f'foot_{S}_y')[0]] = np.clip(e3[1], -18 * deg, 18 * deg)
    return q
KP = dict(spine=260, chest=260, neck=26, uarm=55, farm=38, hand=6, thigh=330, shin=300, foot=130)
def fall(stance='stance', J=(0, 0, 0), at=(0, 0, .10), body='chest', v=(0, 0), hold=.05, tau=.13, floor=.05, knees=1.0, arms=None, armk=.5, armt=.55, twist=0.0, T_=2.6, seed=0, post=None, pk=.22, pt=9.0):
    """J impulse (N s) on `body` at the local point `at`; hold/tau: how quickly the muscles give up; arms: target pose for the reflex of the arms"""
    r = np.random.RandomState(seed); d = mj.MjData(M); d.qpos[:] = pose(RIG[stance]); mj.mj_kinematics(M, d); low = min(d.geom_xpos[g][2] - (M.geom_size[g] @ np.abs(d.geom_xmat[g].reshape(3, 3)[2]) if M.geom_type[g] == mj.mjtGeom.mjGEOM_BOX else 9) for g in range(1, M.ngeom) if M.geom_type[g] == mj.mjtGeom.mjGEOM_BOX); d.qpos[2] -= low - .001; q0 = d.qpos.copy(); d.qvel[0:2] = v; d.qvel[5] = twist; mj.mj_forward(M, d); bid = M.body(body).id; out = []; N = int(T_ / M.opt.timestep); hinge = [(M.jnt_qposadr[j], M.jnt_dofadr[j], KP[mj.mj_id2name(M, mj.mjtObj.mjOBJ_JOINT, j).split('_')[0]], mj.mj_id2name(M, mj.mjtObj.mjOBJ_JOINT, j)) for j in range(1, M.njnt) if M.jnt_type[j] == 3]; ball = [(M.jnt_qposadr[j], M.jnt_dofadr[j], KP[mj.mj_id2name(M, mj.mjtObj.mjOBJ_JOINT, j).split('_')[0]], mj.mj_id2name(M, mj.mjtObj.mjOBJ_JOINT, j)) for j in range(1, M.njnt) if M.jnt_type[j] == 1]; dq = np.zeros(3); T0 = .012
    for i in range(N):
        t = i * M.opt.timestep; k = 1.0 if t < hold else floor + (1 - floor) * math.exp(-(t - hold) / tau); d.qfrc_applied[:] = 0; ka = armk * min(1, max(0, (t - .06) / .12)) * max(0, 1 - max(0, t - armt) / .25) if arms else 0
        for a, b, kp, n in hinge:
            kk = k * (knees if n.startswith(('shin', 'thigh')) and t >= hold else 1); tg = q0[a]
            if post and n in post and t >= hold: u = min(1, (t - hold) / .15); tg = q0[a] * (1 - u) + post[n] * deg * u; kk = max(kk, pk * max(0, 1 - max(0, t - pt) / .2))
            if arms and n in arms: d.qfrc_applied[b] += 34 * ka * (arms[n] * deg - d.qpos[a]) - 1.5 * ka * d.qvel[b]; kk *= 1 - min(1, ka * 2)
            d.qfrc_applied[b] += kp * kk * (tg - d.qpos[a]) - .075 * kp * kk * d.qvel[b]
        for a, b, kp, n in ball:
            kk = k; q = d.qpos[a:a + 4]
            if arms and n in arms: Rg = mat(d.xquat[M.body('chest').id]).T; tgq = quat(frame(np.array(arms[n], float), np.cross(np.array(arms[n], float), (0, 1, .3))) @ frame(H['farm_' + n[-1]] - H['uarm_' + n[-1]], HX['farm_' + n[-1]]).T); mj.mju_subQuat(dq, tgq, q); d.qfrc_applied[b:b + 3] += 46 * ka * dq - 2.2 * ka * d.qvel[b:b + 3]; kk *= 1 - min(1, ka * 2)
            mj.mju_subQuat(dq, q0[a:a + 4], q); d.qfrc_applied[b:b + 3] += kp * kk * dq - .075 * kp * kk * d.qvel[b:b + 3]
        d.xfrc_applied[:] = 0
        if t < .04: F = np.array(J, float) / .04; p = d.xpos[bid] + d.xmat[bid].reshape(3, 3) @ np.array(at, float); d.xfrc_applied[bid, :3] = F; d.xfrc_applied[bid, 3:] = np.cross(p - d.xipos[bid], F)
        if i % 1 == 0 and abs((t * 30) - round(t * 30)) < M.opt.timestep * 15 + 1e-9 and round(t * 30) == len(out): out.append((d.qpos[:3].copy(), {b: d.xmat[M.body(b).id].reshape(3, 3).copy() for b in BN}))
        mj.mj_step(M, d)
    return out, float(np.abs(d.qvel).max())
FWD = dict(uarm_r=(.38, .75, -.45), uarm_l=(-.38, .75, -.45), farm_r=55, farm_l=55); BACK = dict(uarm_r=(.78, -.25, -.45), uarm_l=(-.78, -.25, -.45), farm_r=38, farm_l=38); CLUTCH = dict(uarm_r=(.30, .45, -.80), uarm_l=(-.30, .45, -.80), farm_r=112, farm_l=112)
FLAT = dict(thigh_r_x=-6, thigh_l_x=-4, spine_x=4, chest_x=4, shin_r=-14, shin_l=-20)
SET = {
    'death_b0': dict(J=(4, -62, 8), at=(.03, .1, .14), hold=.07, tau=.22, knees=.75, arms=BACK, armk=.8, seed=1),
    'death_b1': dict(J=(-14, -66, 6), at=(.15, .1, .12), hold=.05, tau=.17, knees=.60, arms=dict(BACK, uarm_l=(-.55, .45, -.60), farm_l=85), armk=.7, twist=.6, seed=2),
    'death_b2': dict(J=(6, -50, 0), at=(-.04, .1, .10), hold=.03, tau=.12, knees=.35, arms=CLUTCH, armk=.5, seed=3),
    'death_f0': dict(J=(3, 74, 2), at=(.02, -.1, .20), hold=.09, tau=.28, knees=.85, arms=FWD, armk=.9, post=FLAT, pk=.30, pt=1.0, seed=4),
    'death_f1': dict(J=(16, 66, 2), at=(.12, -.1, .16), hold=.05, tau=.20, knees=.55, arms=dict(CLUTCH, uarm_l=(-.55, .65, -.45), farm_l=60), armk=.8, twist=.5, post=FLAT, pk=.22, pt=.9, seed=5),
    'death_run0': dict(stance='run', v=(0, 4.3), J=(4, -16, -10), at=(.05, .1, .10), hold=.04, tau=.12, knees=.35, arms=FWD, armk=.9, seed=6),
    'death_run1': dict(stance='run', v=(0, 4.3), J=(26, -22, -4), at=(.14, .1, .12), hold=.05, tau=.15, knees=.4, arms=dict(FWD, uarm_r=(.75, .35, -.5)), armk=.7, twist=-1.4, post=FLAT, pk=.20, pt=.8, seed=7),
    'death_r': dict(J=(76, -14, 6), at=(.1, .0, .16), hold=.07, tau=.24, knees=.7, arms=dict(FWD, uarm_r=(.90, .10, -.30), farm_r=30), armk=.8, post=dict(FLAT, thigh_l_y=-14), pk=.24, pt=.9, seed=8),
    'death_l': dict(J=(-60, -8, 4), at=(-.1, .0, .12), hold=.05, tau=.17, knees=.5, arms=dict(FWD, uarm_l=(-.85, .30, -.35)), armk=.8, seed=9),
    'death_h0': dict(J=(3, -20, 0), body='neck', at=(0, .1, .15), hold=.0, tau=.05, knees=.12, floor=.03, seed=10),
    'death_h1': dict(J=(10, -26, 4), body='neck', at=(0, .1, .15), hold=.0, tau=.07, knees=.25, floor=.03, twist=.5, seed=11),
    'death_c': dict(stance='crouch', J=(6, -40, 0), at=(.05, .1, .1), hold=.04, tau=.12, knees=.4, arms=CLUTCH, armk=.5, seed=12)}
def fk(p, R):
    """positions of all game bones with these rotations"""
    P = {'hips': p}
    for b, par, h, t in RIG['bones']:
        if par: rp = R['chest'] if par.startswith('clav') or par in ('neck', 'weapon') and par not in R else R.get(par, R['chest']); P[b] = P[par] + rp @ (H[b] - H[par])
    return P
if __name__ == '__main__':
    import time; t0 = time.time(); names = sys.argv[4].split(',') if len(sys.argv) > 4 else list(SET); res = {}
    for n in names:
        o, v = fall(**SET[n]); res[n] = o; e = o[-1]; Pp = fk(e[0], e[1]); print(f'{n:11s} frames {len(o)} last speed {v:.2f} hips z {e[0][2]:.2f} at {np.round(e[0][:2], 2).tolist()} head z {Pp["head"][2]:.2f}', flush=True)
    def mixr(A, B, u): U, _, V = np.linalg.svd(A * u + B * (1 - u)); return U @ V
    for o in res.values():                                                      # the last quarter second eases into complete rest
        e = o[-1]
        for q in range(8): i = len(o) - 1 - q; u = q / 8; o[i] = (o[i][0] * u + e[0] * (1 - u), {b: mixr(o[i][1][b], e[1][b], u) for b in BN})
    np.savez_compressed(sys.argv[2], names=np.array(names), bones=np.array(BN), **{n + '_p': np.array([q[0] for q in o], np.float32) for n, o in res.items()}, **{n + '_R': np.array([[q[1][b] for b in BN] for q in o], np.float32) for n, o in res.items()}); print(round(time.time() - t0, 1), 's')
    if len(sys.argv) > 3:
        from PIL import Image, ImageDraw
        F = [0, 3, 6, 9, 12, 15, 18, 22, 26, 31, 36, 42, 50, 60, 77]; Wd, Ht = 124, 118; im = Image.new('RGB', (Wd * len(F), Ht * 2 * len(names)), (24, 26, 30)); dr = ImageDraw.Draw(im); seg = [(b, p) for b, p, h, t in RIG['bones'] if p and b != 'weapon']
        for r, n in enumerate(names):
            for c, fr_ in enumerate(F):
                p, R = res[n][min(fr_, len(res[n]) - 1)]; P = fk(p, R); tips = {'head': P['head'] + R['neck'] @ np.array((0, .02, .17)), **{f'hand_{S}': P[f'hand_{S}'] + R[f'hand_{S}'] @ (T[f'hand_{S}'] - H[f'hand_{S}']) * 1.6 for S in 'rl'}, **{f'foot_{S}': P[f'foot_{S}'] + R[f'foot_{S}'] @ np.array((0, .17, -.05)) for S in 'rl'}}
                for v, (ax, yy) in enumerate(((1, r * Ht * 2), (0, r * Ht * 2 + Ht))):
                    pt = lambda q: (c * Wd + Wd / 2 + (q[ax] - (p[ax] * .75)) * 56, yy + Ht - 8 - q[2] * 56); dr.line((c * Wd, yy + Ht - 8, c * Wd + Wd, yy + Ht - 8), fill=(70, 74, 80))
                    for b, pr in seg: dr.line((*pt(P[pr]), *pt(P[b])), fill=(255, 150, 90) if b.endswith('_r') else ((110, 190, 255) if b.endswith('_l') else (225, 225, 225)), width=3)
                    for b, q in tips.items(): dr.line((*pt(P[b]), *pt(q)), fill=(255, 220, 120) if b == 'head' else (200, 200, 200), width=5 if b == 'head' else 3)
                if c == 0: dr.text((3, r * Ht * 2 + 2), n, fill=(255, 255, 120))
        im.save(sys.argv[3], quality=88)
