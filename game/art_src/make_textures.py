import sys, numpy as np
from multiprocessing import Pool
from texlib import *
N = 1024

def bricks(n, rows, cols, gap, seed, wob=0.0):
    """running-bond layout; returns mask(1 on brick), per-brick random id noise, local u,v and edge distance (in brick-height units)"""
    x, y = grid(n); w1 = (fbm(n, 2.4, seed + 5, 2, 40) - .5) * wob; w2 = (fbm(n, 2.4, seed + 6, 2, 40) - .5) * wob
    x = (x + w1) % 1; y = (y + w2) % 1
    r = np.floor(y * rows).astype(int) % rows; off = (r % 2) * .5
    cx = x * cols + off; c = np.floor(cx).astype(int) % cols; u = cx - np.floor(cx); v = y * rows - np.floor(y * rows)
    asp = rows / cols; ex = np.minimum(u, 1 - u) * asp; ey = np.minimum(v, 1 - v); e = np.minimum(ex, ey)
    R = rng(seed).random((rows, cols, 4))[r, c]
    return e - gap, R, u, v

def t_brick():
    e, R, u, v = bricks(N, 32, 8, .09, 1, .006)
    chip = fbm(N, 1.6, 2, 8, 200); fine = fbm(N, 1.2, 3, 20, 400); big = fbm(N, 2.2, 4, 1, 12)
    e = e - np.clip(chip - .52, 0, 1) * .55
    m = smooth(0, .10, e)
    h = m * (.010 + (R[..., 0] - .5) * .006) + (fine - .5) * .004 * (.4 + m) + (chip - .5) * .004
    base = ramp(np.clip(R[..., 1] * .75 + (big - .5) * .9 + .12, 0, 1), [(0, col(134, 88, 58)), (.35, col(168, 118, 78)), (.7, col(196, 148, 101)), (1, col(214, 174, 128))])
    burnt = (R[..., 2] > .93)[..., None]; base = np.where(burnt, base * .62, base)
    mort = ramp(fine, [(0, col(142, 122, 98)), (1, col(190, 170, 140))])
    alb = lerp(mort, base * (0.82 + .36 * fine[..., None]), m[..., None])
    ao = np.clip(.55 + .45 * smooth(-.06, .16, e) , 0, 1); alb *= (.72 + .28 * ao)[..., None]
    save('brick', alb, .86 + .1 * (1 - m) - .1 * R[..., 3] * m, h, 2.0, 1.0, ao)

def t_wallmix():
    """old mud plaster with exposed bricks"""
    e, R, u, v = bricks(N, 48, 12, .10, 11, .008)
    fine = fbm(N, 1.3, 12, 16, 400); big = fbm(N, 2.6, 13, 1, 40); med = fbm(N, 2.0, 14, 4, 120); drip = fbm(N, 2.2, 15, 1, 60, aniso=(1, .18))
    m = smooth(0, .12, e - np.clip(med - .5, 0, 1) * .5)
    pl = smooth(.485, .505, big * .75 + med * .25)            # 1 = plaster
    edge = smooth(.44, .505, big * .75 + med * .25) - pl
    hb = m * (.012 + (R[..., 0] - .5) * .006); hp = .030 + (med - .5) * .016 + (fine - .5) * .003
    d1, d2, _ = worley(N, 9, 16); w = (fbm(N, 2, 17, 3, 60) - .5) * 60
    crack = warp(d2 - d1, w, np.roll(w, 200, 0)); cr = 1 - smooth(.0, .035, crack); cr *= smooth(.5, .62, fbm(N, 2.2, 18, 1, 10))
    hp = hp - cr * .010
    h = lerp(hb, hp, pl)
    brick = ramp(np.clip(R[..., 1] * .8 + .1, 0, 1), [(0, col(140, 94, 64)), (.5, col(176, 128, 88)), (1, col(206, 162, 116))]) * (.8 + .4 * fine[..., None])
    brick = lerp(col(150, 130, 104) * np.ones_like(brick), brick, m[..., None])
    plast = ramp(np.clip(big * .5 + med * .5 + (drip - .5) * .5, 0, 1), [(0, col(170, 138, 101)), (.5, col(203, 172, 131)), (1, col(224, 197, 157))]) * (.90 + .2 * fine[..., None])
    alb = lerp(brick, plast, pl[..., None]) * (1 - .45 * cr * pl)[..., None]
    ao = np.clip(lerp(.55 + .45 * smooth(-.06, .18, e), 1, pl) - .35 * edge, .3, 1); alb *= (.7 + .3 * ao)[..., None]
    save('wallmix', alb, .92 - .06 * m * (1 - pl), h, 3.0, .9, ao)

def t_clay():
    fine = fbm(N, 1.1, 21, 20, 500); med = fbm(N, 2.0, 22, 3, 100); big = fbm(N, 2.6, 23, 1, 10); drip = fbm(N, 2.2, 25, 1, 80, aniso=(1, .12))
    trowel = fbm(N, 2.0, 24, 2, 80, aniso=(.35, 1))
    x, y = grid(N); straw = np.zeros((N, N)); r = rng(26)
    for i in range(900):
        cx, cy, a, L = r.random() * N, r.random() * N, r.random() * np.pi, r.uniform(5, 16)
        t = np.linspace(-L, L, 34); straw[(cy + np.sin(a) * t).astype(int) % N, (cx + np.cos(a) * t).astype(int) % N] = r.uniform(.4, 1)
    straw = blur(straw, .7)
    d1, d2, _ = worley(N, 6, 27); w = (fbm(N, 2, 28, 3, 60) - .5) * 80; cr = 1 - smooth(0, .03, warp(d2 - d1, w, np.roll(w, 300, 1))); cr *= smooth(.52, .62, fbm(N, 2.4, 29, 1, 8))
    h = (med - .5) * .014 + (trowel - .5) * .008 + (fine - .5) * .003 + straw * .0016 - cr * .008
    alb = ramp(np.clip(.5 + (big - .5) * .8 + (med - .5) * .5 + (drip - .5) * .55, 0, 1), [(0, col(178, 146, 108)), (.5, col(209, 180, 141)), (1, col(228, 205, 169))]) * (.92 + .16 * fine[..., None])
    alb = lerp(alb, alb * 1.12, straw[..., None] * .8) * (1 - .5 * cr)[..., None]
    ao = np.clip(1 - .5 * cr - .3 * np.clip(.5 - med, 0, 1), 0, 1)
    save('clay', alb, .93 + 0 * h, h, 3.0, .9, ao)

def t_paving():
    x, y = grid(N); w = .010; x = (x + (fbm(N, 2.4, 31, 2, 30) - .5) * w) % 1; y = (y + (fbm(N, 2.4, 32, 2, 30) - .5) * w) % 1
    rows = 6; ry = np.floor(y * rows).astype(int) % rows; cols = np.array([5, 6, 5, 7, 6, 5])[ry]; off = np.array([.1, .55, .3, .8, .05, .45])[ry]
    cx = x * cols + off; c = np.floor(cx).astype(int) % cols; u = cx - np.floor(cx); v = y * rows - np.floor(y * rows)
    e = np.minimum(np.minimum(u, 1 - u) * rows / cols, np.minimum(v, 1 - v))
    R = rng(33).random((rows, 8, 4))[ry, c]; fine = fbm(N, 1.2, 34, 16, 480); med = fbm(N, 2.0, 35, 3, 100); big = fbm(N, 2.4, 36, 1, 10)
    e2 = e - .030 - np.clip(med - .55, 0, 1) * .30; m = smooth(0, .035, e2)
    d1, d2, _ = worley(N, 7, 37); ww = (fbm(N, 2, 38, 3, 60) - .5) * 60; cr = (1 - smooth(0, .022, warp(d2 - d1, ww, np.roll(ww, 99, 0)))) * (R[..., 3] > .62) * m
    h = m * (.016 + (R[..., 0] - .5) * .012 + (u - .5) * (R[..., 1] - .5) * .012 + (med - .5) * .008) + (fine - .5) * .0035 - cr * .008
    st = ramp(np.clip(R[..., 2] * .8 + (big - .5) * .6 + .1, 0, 1), [(0, col(138, 122, 104)), (.5, col(171, 153, 130)), (1, col(198, 180, 154))]) * (.84 + .32 * fine[..., None])
    dust = ramp(fine, [(0, col(170, 143, 108)), (1, col(200, 174, 137))]); d = np.clip(1 - m + np.clip(big - .52, 0, 1) * 2.4 * (med), 0, 1)
    alb = lerp(st, dust, d[..., None]) * (1 - .45 * cr)[..., None]
    ao = np.clip(.6 + .4 * smooth(-.03, .07, e2), 0, 1) * (1 - .3 * cr); alb *= (.72 + .28 * ao)[..., None]
    save('paving', alb, .80 + .14 * d - .10 * R[..., 1] * m, h, 3.0, 1.0, ao)

def t_dirt():
    fine = fbm(N, 1.0, 41, 24, 512); med = fbm(N, 1.9, 42, 3, 120); big = fbm(N, 2.6, 43, 1, 8)
    d1, d2, i = worley(N, 46, 44); R = rng(45).random(46 * 46)[i]; peb = (R > .80) * smooth(.42, .20, d1 / (.55 + R * .6)); 
    e1, e2, j = worley(N, 16, 46); Q = rng(47).random(256)[j]; st = (Q > .86) * smooth(.34, .16, e1)
    h = (med - .5) * .030 + (fine - .5) * .006 + peb * .010 + st * .020
    alb = ramp(np.clip(.5 + (big - .5) * .8 + (med - .5) * .7, 0, 1), [(0, col(152, 121, 86)), (.5, col(184, 153, 114)), (1, col(207, 180, 141))]) * (.85 + .3 * fine[..., None])
    pc = ramp(R, [(0, col(150, 132, 112)), (.9, col(168, 150, 128)), (1, col(205, 190, 168))]); alb = lerp(alb, pc, (np.clip(peb + st, 0, 1) * .75)[..., None])
    ao = np.clip(1 - .5 * np.clip(blur(peb + st, 4) - (peb + st), 0, 1), 0, 1)
    save('dirt', alb * (.8 + .2 * ao)[..., None], .95 + 0 * h, h, 4.0, .9, ao)

def wood_grain(n, seed, planks, vertical=True):
    x, y = grid(n);
    if not vertical: x, y = y, x
    p = np.floor(x * planks).astype(int) % planks; u = x * planks - np.floor(x * planks); R = rng(seed).random((planks, 4))[p]
    g1 = fbm(n, 1.5, seed + 1, 2, 400, aniso=(1, 14) if vertical else (14, 1)); g2 = fbm(n, 2.0, seed + 2, 1, 40, aniso=(1, 6) if vertical else (6, 1))
    rings = .5 + .5 * np.sin((g2 * 9 + u * 1.2 + R[..., 0] * 7) * 2 * np.pi)
    return p, u, y, R, g1, g2, rings

def t_wood():
    p, u, y, R, g1, g2, ring = wood_grain(N, 51, 8)
    e = np.minimum(u, 1 - u) / 8; y2 = (y + R[..., 1]) % 1; ej = np.minimum(y2 % 1, 1 - y2 % 1)
    gap = np.minimum(smooth(.0014, .0060, e), smooth(.0008, .004, ej))
    fine = fbm(N, 1.2, 55, 20, 500); wear = fbm(N, 2.2, 56, 1, 40)
    h = gap * (.006 + (R[..., 2] - .5) * .003) + (g1 - .5) * .0045 + (ring - .5) * .0009
    alb = ramp(np.clip(.15 + R[..., 3] * .35 + g1 * .45 + ring * .18 - .1, 0, 1), [(0, col(84, 54, 34)), (.4, col(130, 88, 56)), (.75, col(168, 122, 82)), (1, col(200, 158, 112))])
    alb = lerp(alb, col(150, 130, 108) * np.ones_like(alb), (np.clip(wear - .55, 0, 1) * 1.6)[..., None])
    nail = np.zeros((N, N)); 
    for k in range(8):
        for yy in (R[0, 0, 1],):
            pass
    ao = .45 + .55 * gap; alb *= (.55 + .45 * gap)[..., None]
    save('wood', alb, .74 + .16 * (1 - g1), h, 1.6, 1.0, ao)

def star_pattern(n, k):
    """8-fold girih: distance to strapwork lines and region index"""
    x, y = grid(n); u = (x * k) % 1 - .5; v = (y * k) % 1 - .5
    def lines(px, py, r):
        d = 9 * np.ones_like(px)
        for i in range(8):
            a = np.pi / 4 * i + np.pi / 8; d = np.minimum(d, np.abs(px * np.cos(a) + py * np.sin(a) - r)) if False else d
        return d
    sq = np.maximum(np.abs(u), np.abs(v)); di = (np.abs(u) + np.abs(v)) / np.sqrt(2)
    star = np.minimum(np.maximum(sq, 0), 9); s8 = np.minimum(sq, di)       # union of two squares = 8-point star
    cu, cv = .5 - np.abs(u), .5 - np.abs(v); csq = np.maximum(cu, cv); cdi = (cu + cv) / np.sqrt(2); c8 = np.minimum(csq, cdi)
    return s8, c8, sq, di, u, v

def t_tile():
    n = N; s8, c8, sq, di, u, v = star_pattern(n, 4); fine = fbm(n, 1.4, 61, 10, 400); big = fbm(n, 2.4, 62, 1, 16); tone = fbm(n, 1.8, 63, 4, 60)
    lw = .022; L1 = np.abs(s8 - .30); L2 = np.abs(c8 - .13); L3 = np.abs(s8 - .17); L4 = np.minimum(np.abs(u), np.abs(v)); 
    strap = np.minimum(np.minimum(L1, L2), np.where(s8 > .30, np.where(c8 > .13, L4, 9), 9))
    st = 1 - smooth(lw * .8, lw * 1.25, strap)
    cob, tur, whi, och, dk = col(24, 58, 132), col(22, 146, 158), col(226, 224, 206), col(212, 150, 58), col(12, 30, 72)
    c = np.ones((n, n, 3)) * tur
    c = np.where((s8 < .30)[..., None], cob, c); c = np.where((c8 < .13)[..., None], och, c)
    ang = np.arctan2(v, u); pet = .17 * (.62 + .38 * np.abs(np.cos(4 * ang))); r = np.hypot(u, v)
    c = np.where((r < pet)[..., None], tur, c); c = np.where((np.abs(r - pet) < .010)[..., None], whi, c); c = np.where((r < .045)[..., None], och, c)
    c = lerp(c, whi * np.ones_like(c), st[..., None])
    c = c * (.80 + .40 * tone[..., None]) * (.92 + .16 * fine[..., None])
    # individual glazed tiles 8x8 and lost glaze
    x, y = grid(n); tu, tv = (x * 8) % 1, (y * 8) % 1; e = np.minimum(np.minimum(tu, 1 - tu), np.minimum(tv, 1 - tv)); joint = smooth(.012, .030, e)
    R = rng(64).random((8, 8, 3))[(y * 8).astype(int) % 8, (x * 8).astype(int) % 8]
    lost = smooth(.63, .66, big * .7 + fbm(n, 1.9, 65, 6, 120) * .3); clayc = ramp(fine, [(0, col(160, 122, 86)), (1, col(196, 158, 118))])
    c = c * (.88 + .24 * R[..., :1]); c = lerp(c, clayc, lost[..., None]); c = lerp(col(150, 134, 112) * np.ones_like(c), c, joint[..., None])
    h = joint * .004 + (R[..., 1] - .5) * .0016 + (u * (R[..., 2] - .5)) * .002 - lost * .004 + (fine - .5) * .0008 + st * .0006
    save('tile', c, lerp(.16 + .16 * tone, .9, np.clip(lost + 1 - joint, 0, 1)), h, 1.6, 1.0, .55 + .45 * joint)

def t_dome():
    e, R, u, v = bricks(N, 16, 8, .07, 71, .002); fine = fbm(N, 1.5, 72, 8, 400); big = fbm(N, 2.2, 73, 1, 20)
    m = smooth(0, .06, e); c = ramp(np.clip(R[..., 1] * .7 + (big - .5) * .8 + .15, 0, 1), [(0, col(9, 88, 112)), (.45, col(20, 137, 150)), (.8, col(58, 176, 176)), (1, col(120, 206, 196))]) * (.9 + .2 * fine[..., None])
    lost = smooth(.62, .65, big * .5 + R[..., 2] * .5); c = lerp(c, ramp(fine, [(0, col(150, 112, 80)), (1, col(190, 150, 110))]), lost[..., None])
    c = lerp(col(142, 126, 104) * np.ones_like(c), c, m[..., None])
    save('dome', c, lerp(.18 + .12 * fine, .9, np.clip(lost + 1 - m, 0, 1)), m * .008 + (R[..., 0] - .5) * .003 * m, 1.6, 1.0, .5 + .5 * m)

def t_metal():
    fine = fbm(N, 1.0, 81, 20, 512); med = fbm(N, 1.9, 82, 3, 160); big = fbm(N, 2.4, 83, 1, 14); drip = fbm(N, 2.0, 84, 2, 120, aniso=(1, .08))
    rust = smooth(.56, .62, big * .45 + med * .35 + drip * .2); r = rng(85); sc = np.zeros((N, N))
    for i in range(260):
        cx, cy, a, L = r.random() * N, r.random() * N, r.normal(0, .5), r.uniform(10, 90); t = np.linspace(-L, L, 200)
        sc[(cy + np.sin(a) * t).astype(int) % N, (cx + np.cos(a) * t).astype(int) % N] = r.uniform(.3, 1)
    sc = blur(sc, .6); paint = np.ones((N, N, 3)) * col(200, 200, 200) * (.88 + .2 * med[..., None]) * (.95 + .1 * fine[..., None])
    rc = ramp(np.clip(med * .7 + fine * .4 - .05, 0, 1), [(0, col(58, 30, 18)), (.5, col(118, 62, 32)), (1, col(168, 98, 52))])
    alb = lerp(paint, rc, rust[..., None]); alb = lerp(alb, col(140, 138, 134) * np.ones_like(alb), (sc * (1 - rust) * .7)[..., None])
    h = -rust * .0012 + (fine - .5) * .0010 * rust - sc * .0004 + (med - .5) * .0012
    save('metal', alb, lerp(.46 + .12 * med, .9, rust), h, 1.0, 1.0, 1 - .25 * rust)

def ikat(name, seed, pal, k):
    """Atlas / adras silk: symmetric motifs with feathered warp edges"""
    n = N; x, y = grid(n); r = rng(seed); feather = (r.random((1, n)) - .5); feather = np.repeat(feather, n, 0); fz = blur(feather, (0, .8)) * .085 + (fbm(n, 1.2, seed + 1, 8, 400, aniso=(1, .02)) - .5) * .05
    u = np.abs((x * k) % 1 - .5) * 2; v = ((y * k * .5 + fz) % 1)
    w = np.abs(v - .5) * 2
    d1 = u * .95 + w * .80; d2 = u * .9 + (1 - w) * .85
    idx = np.zeros((n, n), int)
    for t, c in [(1.02, 1), (.80, 2), (.62, 3), (.42, 4), (.20, 5)]: idx = np.where(d1 < t, c, idx)
    for t, c in [(.62, 3), (.46, 1), (.28, 2), (.12, 5)]: idx = np.where(d2 < t, c, idx)
    stripe = (u > .93); idx = np.where(stripe, 4, idx)
    P = np.array([col(*c) for c in pal]); a = P[idx]; a = np.stack([blur(a[..., i], (1.6, .35)) for i in range(3)], -1)
    thr = .5 + .5 * np.sin(x * n * np.pi / 2); th2 = .5 + .5 * np.sin(y * n * np.pi / 2); fold = fbm(n, 2.6, seed + 3, 1, 8)
    a = a * (.86 + .10 * thr + .06 * th2)[..., None] * (.86 + .28 * fold[..., None])
    save(name, a, .52 + .1 * th2, (thr + th2) * .00012 + (fold - .5) * .012, 1.5, 1.0, None, 512)
def t_ikat1(): ikat('ikat1', 91, [(132, 22, 40), (236, 192, 58), (24, 104, 72), (238, 232, 214), (30, 36, 96), (196, 40, 56)], 3)
def t_ikat2(): ikat('ikat2', 95, [(20, 74, 140), (236, 230, 212), (22, 150, 158), (240, 176, 48), (110, 24, 62), (20, 40, 92)], 3)

def t_carpet():
    n = N; x, y = grid(n); fine = fbm(n, 1.0, 101, 40, 512); fold = fbm(n, 2.4, 102, 1, 10)
    red, dk, cr, bl, og = col(128, 24, 28), col(46, 14, 22), col(224, 206, 172), col(26, 44, 88), col(198, 104, 44)
    c = np.ones((n, n, 3)) * red; bx = np.minimum(x, 1 - x); by = np.minimum(y, 1 - y); b = np.minimum(bx, by)
    u = ((x - .16) / .68 * 4) % 1 - .5; v = ((y - .16) / .68 * 6) % 1 - .5; o = np.maximum(np.maximum(np.abs(u), np.abs(v) ), (np.abs(u) + np.abs(v)) * .72)
    inner = b > .16
    for t, cc in [(.44, dk), (.41, cr), (.38, bl), (.30, cr), (.28, red), (.18, og), (.13, dk), (.06, cr)]: c = np.where((inner & (o < t))[..., None], cc, c)
    c = np.where((inner & (np.abs(u) < .02) & (np.abs(v) < .30))[..., None], cr, c); c = np.where((inner & (np.abs(v) < .02) & (np.abs(u) < .30))[..., None], cr, c)
    s = np.where(bx < by, y, x); z = np.abs((s * 26) % 1 - .5) * 2
    for lo, hi, cc in [(0, .012, dk), (.012, .024, cr), (.024, .036, bl), (.036, .118, dk), (.118, .128, cr), (.128, .150, bl), (.150, .16, cr)]: c = np.where(((b >= lo) & (b < hi))[..., None], cc, c)
    q = (b - .036) / .082; c = np.where(((q > 0) & (q < 1) & (np.abs(q - .5) * 2 < 1 - z))[..., None], og, c); c = np.where(((q > 0) & (q < 1) & (np.abs(q - .5) * 2 < .5 - z))[..., None], cr, c)
    k = .5 + .5 * np.sin(y * n * np.pi / 3); c = np.stack([blur(c[..., i], .8) for i in range(3)], -1) * (.78 + .20 * k + .26 * (fine - .5))[..., None] * (.85 + .3 * fold[..., None])
    save('carpet', c, .95 + 0 * x, k * .0006 + fine * .0008 + (fold - .5) * .01, 1.6, 1.0)

def t_crate():
    n = N; p, u, y, R, g1, g2, ring = wood_grain(n, 111, 6); x, yy = grid(n); fine = fbm(n, 1.2, 116, 20, 500); wear = fbm(n, 2.1, 117, 2, 80)
    f = .12; bx = np.minimum(x, 1 - x); by = np.minimum(yy, 1 - yy); b = np.minimum(bx, by); frame = b < f
    dg = np.abs((x - yy)) / np.sqrt(2); diag = (dg < .062) & ~frame
    g1h = np.rot90(g1); g = np.where(frame & (by < bx), g1h, g1); g = np.where(diag, np.roll(g1, 37, 1), g)
    e = np.minimum(u, 1 - u) / 6; gap = smooth(.0022, .0075, e); gap = np.where(frame | diag, 1, gap)
    ed = np.where(frame, np.minimum(np.abs(b - f), b + .004), np.where(diag, np.minimum(.062 - dg, b - f), 1)); eb = smooth(0, .006, ed)
    miter = np.where(frame, smooth(0, .003, np.abs(bx - by)), 1)
    lev = np.where(frame, .022, np.where(diag, .016, 0)); h = lev * eb + gap * .004 + (g - .5) * .003; h = blur(h, .8)
    tone = np.where(frame | diag, .56, .36 + R[..., 3] * .25)
    a = ramp(np.clip(tone + (g - .5) * .9 + ring * .06 - .03, 0, 1), [(0, col(118, 82, 50)), (.4, col(170, 126, 82)), (.7, col(202, 160, 110)), (1, col(226, 192, 144))])
    a = lerp(a, a * .62, (np.clip(wear - .60, 0, 1) * 1.5)[..., None])
    ns = np.zeros((n, n))
    for (nx, ny) in [(i / 10 + .05, s) for i in range(10) for s in (.045, .955)] + [(s, i / 10 + .05) for i in range(10) for s in (.045, .955)]: ns = np.maximum(ns, smooth(.0062, .0045, np.hypot(x - nx, yy - ny)))
    a = lerp(a, col(70, 66, 62) * np.ones_like(a), ns[..., None])
    sh = np.clip(blur(lev, 9) - lev, 0, .02) / .02; ao = np.clip(1 - .75 * sh, 0, 1) * (.5 + .5 * gap) * (.6 + .4 * miter)
    save('crate', a * (.6 + .4 * ao)[..., None], .80 - .3 * ns, h, 1.0, .8, ao)

def t_burlap():
    n = 512; x, y = grid(n); k = 48; w1 = np.abs(np.sin(x * k * np.pi)); w2 = np.abs(np.sin(y * k * np.pi)); ck = ((np.floor(x * k) + np.floor(y * k)) % 2)
    h = np.where(ck > 0, w1 * .6 + .4 * w2 * .5, w2 * .6 + .4 * w1 * .5); fine = fbm(n, 1.0, 121, 10, 250); big = fbm(n, 2.2, 122, 1, 10)
    a = ramp(np.clip(.25 + .5 * h + (big - .5) * .8, 0, 1), [(0, col(104, 86, 58)), (.5, col(154, 132, 94)), (1, col(190, 168, 126))]) * (.9 + .2 * fine[..., None])
    save('burlap', a, .95 + 0 * h, h * .0025, .5, 1.0, .5 + .5 * h)

def t_concrete():
    fine = fbm(N, 1.0, 131, 24, 512); med = fbm(N, 1.9, 132, 3, 120); big = fbm(N, 2.5, 133, 1, 8); drip = fbm(N, 2.1, 134, 1, 80, aniso=(1, .1))
    d1, _, i = worley(N, 40, 135); hole = (rng(136).random(1600)[i] > .86) * smooth(.22, .10, d1)
    a = ramp(np.clip(.5 + (big - .5) * .7 + (med - .5) * .5 + (drip - .5) * .6, 0, 1), [(0, col(118, 112, 104)), (.5, col(158, 152, 142)), (1, col(188, 183, 172))]) * (.92 + .16 * fine[..., None]) * (1 - .4 * hole)[..., None]
    save('concrete', a, .85 + 0 * med, (med - .5) * .006 + (fine - .5) * .0016 - hole * .006, 2.0, 1.0, 1 - .5 * hole)

def t_carved():
    n = N; s8, c8, sq, di, u, v = star_pattern(n, 3); p, uu, y, R, g1, g2, ring = wood_grain(n, 141, 2); fine = fbm(n, 1.2, 145, 20, 500)
    r = np.hypot(u, v); a = np.arctan2(v, u); fl = .22 * (.70 + .30 * np.abs(np.cos(4 * a))); d = np.minimum.reduce([np.abs(s8 - .36), np.abs(c8 - .11), np.abs(r - fl), np.abs(r - .09)])
    rel = smooth(.010, .030, d); leaf = .5 + .5 * np.cos(16 * a + 40 * r); h = rel * (.55 + .30 * leaf * (r < .36)); h = blur(h, 1.1)
    al = ramp(np.clip(.10 + .30 * h + g1 * .55 + ring * .1 - .05, 0, 1), [(0, col(66, 40, 25)), (.4, col(118, 76, 48)), (.8, col(162, 114, 74)), (1, col(192, 146, 100))]); ao = np.clip(.35 + .65 * h / .7, 0, 1)
    save('carved', al * (.55 + .45 * ao)[..., None], .60 + .2 * (1 - h), h * .014 + (g1 - .5) * .002, 1.0, 1.0, ao)

ALL = [t_brick, t_wallmix, t_clay, t_paving, t_dirt, t_wood, t_tile, t_dome, t_metal, t_ikat1, t_ikat2, t_carpet, t_crate, t_burlap, t_concrete, t_carved]
def run(i): ALL[i]()
if __name__ == '__main__':
    pick = [i for i, f in enumerate(ALL) if len(sys.argv) < 2 or f.__name__[2:] in sys.argv[1:]]
    with Pool(4) as p: p.map(run, pick, chunksize=1)
