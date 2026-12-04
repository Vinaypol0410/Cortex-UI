"""Leap — a 10-second voxel film.

A clownfish swims through a reef, bursts out of the sea in a flipping leap,
and the camera rides that motion out until the whole little voxel Earth turns
in space.

Renderer: instanced cubes in OpenGL (moderngl), numpy for scene building.
Run under a virtual display when headless:
    xvfb-run -a -s "-screen 0 640x480x24" python3 film.py --out film.mp4
"""
import argparse, math, subprocess, sys, time
import numpy as np
import moderngl

FPS = 30
DUR = 10.0

# ----------------------------------------------------------------- world scale
S_PL = 16.0                     # planet voxel size (world units)
R_PL = 60                       # planet radius in planet voxels
R_W = R_PL * S_PL               # planet radius in world units (sea level)
C = np.array([0.0, -R_W, 0.0])  # planet centre; local scene sits at the top
PATCH_R = 240.0                 # radius of the fine local sea patch
SUN = np.array([0.45, 0.80, 0.40]); SUN /= np.linalg.norm(SUN)


def wrap(p):
    """Bend flat local coords (y = height above sea) onto the planet sphere."""
    p = np.asarray(p, dtype=np.float64)
    d = np.stack([p[..., 0], np.full(p.shape[:-1], R_W), p[..., 2]], -1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return C + d * (R_W + p[..., 1:2])


# ----------------------------------------------------------------- noise
def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263
         + iz.astype(np.int64) * 1442695041 + seed * 2654435761) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def vnoise(p, seed=0):
    f = np.floor(p); t = p - f; f = f.astype(np.int64)
    t = t * t * (3 - 2 * t)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[..., 0] if dx else 1 - t[..., 0]) * \
                    (t[..., 1] if dy else 1 - t[..., 1]) * \
                    (t[..., 2] if dz else 1 - t[..., 2])
                out = out + w * _hash(f[..., 0] + dx, f[..., 1] + dy, f[..., 2] + dz, seed)
    return out * 2 - 1


def fbm(p, seed=0, octaves=4):
    a, s, tot = 1.0, 0.0, 0.0
    for o in range(octaves):
        s += a * vnoise(p * (2 ** o), seed + o * 17); tot += a; a *= 0.5
    return s / tot


# ----------------------------------------------------------------- palette
def rgb(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])

ORANGE, WHITE, BLACK = rgb('ff6a12'), rgb('fbf6ee'), rgb('1a1412')
SAND, SAND2 = rgb('e8cf96'), rgb('d6b878')
KELP, KELP2 = rgb('2f9a4a'), rgb('6cc24a')
CORALS = [rgb('ff5a8a'), rgb('b45cff'), rgb('ffd23f'), rgb('35d0c0'), rgb('ff8a3d')]
ROCK = rgb('6e7a8a')
SEA = rgb('1f86c8')
DEEP = rgb('0b4f9e')
SHALLOW = rgb('2fb4d8')
GRASS, GRASS2, FOREST = rgb('5cc45a'), rgb('3e9e45'), rgb('2a7a3c')
MOUNT, SNOW, ICE = rgb('8a7f72'), rgb('f4f7fb'), rgb('dff2ff')
TRUNK, PALM = rgb('9a6a3c'), rgb('3fbf4a')

# kinds: 0 solid, 1 water surface, 2 planet ocean, 3 cloud, 4 bubbles/droplets


class Batch:
    """Accumulates cube instances: pos(3) size(1) colour(3) kind(1)."""
    def __init__(self): self.parts = []

    def add(self, pos, size, col, kind=0):
        pos = np.atleast_2d(np.asarray(pos, np.float32))
        n = len(pos)
        size = np.broadcast_to(np.asarray(size, np.float32).reshape(-1, 1), (n, 1))
        col = np.broadcast_to(np.asarray(col, np.float32).reshape(-1, 3), (n, 3))
        kind = np.full((n, 1), kind, np.float32)
        self.parts.append(np.hstack([pos, size, col, kind]).astype(np.float32))

    def array(self):
        if not self.parts: return np.zeros((0, 8), np.float32)
        return np.vstack(self.parts)


# ----------------------------------------------------------------- the fish
def build_fish():
    vox = []  # x y z r g b
    def put(x, y, z, c): vox.append((x, y, z, *c))
    for x in range(-9, 11):
        k = max(0.0, 1 - ((x - 1.0) / 10.0) ** 2)
        hh, hw = 4.7 * math.sqrt(k), 2.7 * math.sqrt(k)
        if x >= 9: hh, hw = hh * 0.9, hw * 0.9
        for y in range(-5, 6):
            for z in range(-3, 4):
                if (y / (hh + 0.3)) ** 2 + (z / (hw + 0.3)) ** 2 > 1.0: continue
                if x in (4, 5) or x in (-3, -2) or x == -8: c = WHITE
                elif x in (3, 6, -4, -1, -9): c = BLACK
                else: c = ORANGE
                if y < -hh * 0.55 and c is ORANGE: c = ORANGE * 0.9 + WHITE * 0.1
                put(x, y, z, c)
    # eyes (both sides)
    for s in (-1, 1):
        for (x, y, c) in [(7, 1, BLACK), (8, 1, BLACK), (7, 2, BLACK), (8, 2, WHITE)]:
            put(x, y, 3 * s, c)
    # tail fin
    for x in range(-14, -9):
        spread = (-9 - x) * 1.15 + 1.0
        for y in range(-int(spread), int(spread) + 1):
            if abs(y) < 1 and x < -12: continue          # forked tail
            c = BLACK if x == -14 or abs(y) >= int(spread) else ORANGE
            put(x, y, 0, c)
    # dorsal fin
    for x in range(-5, 6):
        top = 4.7 * math.sqrt(max(0, 1 - ((x - 1.0) / 10.0) ** 2))
        hgt = 2.6 * math.sin((x + 5) / 10 * math.pi) + 0.5
        for y in range(int(top) + 1, int(top + hgt) + 1):
            put(x, y, 0, BLACK if y == int(top + hgt) else ORANGE)
    # pectoral fins
    for s in (-1, 1):
        for (x, y) in [(3, -1), (2, -1), (2, -2), (1, -2)]:
            put(x, y, s * 4, ORANGE if x > 1 else BLACK)
    a = np.array(vox, np.float32)
    return a[:, :3], a[:, 3:]


FISH_POS, FISH_COL = build_fish()


# ----------------------------------------------------------------- choreography
T_EXIT = 3.3            # fish breaks the surface
VX_AIR, VY_AIR, G = 12.0, 50.0, 41.7
T_APEX = T_EXIT + VY_AIR / G
T_LAND = T_EXIT + 2 * VY_AIR / G
EXIT_X = 8.0


def fish_state(t):
    """Fish position (local flat coords) and velocity."""
    def swim(t):
        return np.array([-50 + 14 * t, -14 + 1.2 * math.sin(1.3 * t), 0.0])
    t0, t1 = 2.4, T_EXIT
    if t <= t0:
        p = swim(t); v = np.array([14.0, 1.2 * 1.3 * math.cos(1.3 * t), 0.0])
        return p, v
    if t <= t1:
        P0, V0 = swim(t0), np.array([14.0, 1.2 * 1.3 * math.cos(1.3 * t0), 0.0])
        P1, V1 = np.array([EXIT_X, 0.0, 0.0]), np.array([VX_AIR, VY_AIR, 0.0])
        T = t1 - t0; s = (t - t0) / T
        h00, h10, h01, h11 = 2*s**3-3*s**2+1, s**3-2*s**2+s, -2*s**3+3*s**2, s**3-s**2
        p = h00 * P0 + h10 * T * V0 + h01 * P1 + h11 * T * V1
        d00, d10, d01, d11 = 6*s**2-6*s, 3*s**2-4*s+1, -6*s**2+6*s, 3*s**2-2*s
        v = (d00 * P0 + d10 * T * V0 + d01 * P1 + d11 * T * V1) / T
        return p, v
    tau = t - t1
    if t <= T_LAND:
        p = np.array([EXIT_X + VX_AIR * tau, VY_AIR * tau - 0.5 * G * tau * tau, 0.0])
        v = np.array([VX_AIR, VY_AIR - G * tau, 0.0])
        return p, v
    # back under: glide down and slow
    q = min(t - T_LAND, 0.6)
    pl = np.array([EXIT_X + VX_AIR * (T_LAND - t1), 0.0, 0.0])
    vl = np.array([VX_AIR, VY_AIR - G * (T_LAND - t1), 0.0])
    p = pl + vl * (q - 0.8 * q * q); v = vl * (1 - 1.6 * q)
    extra = max(0.0, t - T_LAND - 0.6)
    p = p + np.array([6.0, -1.0, 0.0]) * extra
    if extra > 0: v = np.array([6.0, -1.0, 0.0])
    return p, v


def rot_x(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_y(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_z(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def smoothstep(a, b, x):
    x = min(max((x - a) / (b - a), 0.0), 1.0); return x * x * (3 - 2 * x)


def ease_io(u):
    u = min(max(u, 0.0), 1.0)
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


# smoothed camera target, integrated deterministically
_DT = 1 / 480
_TS = np.arange(0, DUR + 0.5, _DT)
_TGT = np.zeros((len(_TS), 3))
_cur = fish_state(0)[0] + np.array([3.0, 0.0, 0.0])
for _i, _t in enumerate(_TS):
    _goal = fish_state(min(_t, T_LAND))[0] + np.array([3.0, 0.0, 0.0])
    _goal[1] = max(_goal[1], -16.0)
    _k = 1 - math.exp(-_DT / (0.10 if 2.6 < _t < 3.7 else 0.25))
    _cur = _cur + (_goal - _cur) * _k
    _TGT[_i] = _cur


def smoothed_target(t):
    i = min(int(t / _DT), len(_TS) - 1); return _TGT[i]


Z0, Z1 = 4.45, 9.3
D_NEAR, D_FAR = 44.0, 3900.0


def camera(t):
    """Returns eye, target, zoom-progress s (0 near .. 1 planet), distance."""
    if t < Z0:
        d = 36 + 8 * smoothstep(2.4, 4.3, t)
        s = 0.0
    else:
        u = ease_io((t - Z0) / (Z1 - Z0))
        d = D_NEAR * (D_FAR / D_NEAR) ** u
        s = math.log(d / D_NEAR) / math.log(D_FAR / D_NEAR)
        if t > Z1: d *= 1 + 0.025 * (t - Z1)
    e = 0.05 + (-0.20 - 0.05) * smoothstep(2.6, 3.8, t)
    e += (0.50 + 0.20) * smoothstep(4.3, 5.7, t)            # tilt down to watch the fall
    a = -0.18 + 0.10 * smoothstep(2.6, 4.2, t)
    w = ease_io(min(s / 0.8, 1.0))
    e = e + (0.86 - e) * w
    a = a + (0.34 - a) * w + 0.05 * max(0.0, t - 8.2)
    D = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    tgt = wrap(smoothed_target(t))
    wc = smoothstep(0.55, 1.0, s)
    tgt = tgt * (1 - wc) + C * wc
    eye = tgt + D * d
    return eye, tgt, s, d


# ----------------------------------------------------------------- static scene
def floor_h(x, z):
    p = np.stack([x * 0.035, np.zeros_like(x), z * 0.035], -1)
    return -36 + 5 * fbm(p, 3, 3) + 3 * np.exp(-((x + 10) ** 2 + (z + 30) ** 2) / 900)


def build_local(rng):
    b = Batch()
    # fine sand floor near the action
    xs, zs = np.meshgrid(np.arange(-130, 100, 2.0), np.arange(-110, 50, 2.0))
    xs, zs = xs.ravel(), zs.ravel()
    hs = np.round(floor_h(xs, zs) / 2) * 2
    var = (fbm(np.stack([xs * 0.2, xs * 0 + 3, zs * 0.2], -1), 9, 2) * 0.5 + 0.5)[:, None]
    col = SAND * (1 - var) + SAND2 * var
    for dy in (0, -2, -4):
        b.add(np.stack([xs, hs + dy - 1, zs], -1), 2.0, col * (1 - 0.06 * (-dy / 2)))
    # coarse deep floor across the rest of the patch
    gx, gz = np.meshgrid(np.arange(-PATCH_R, PATCH_R + 1, 8.0), np.arange(-PATCH_R, PATCH_R + 1, 8.0))
    gx, gz = gx.ravel(), gz.ravel()
    m = (gx ** 2 + gz ** 2 <= (PATCH_R + 8) ** 2) & ~((gx > -130) & (gx < 98) & (gz > -110) & (gz < 48))
    gx, gz = gx[m], gz[m]
    gh = np.round((floor_h(gx, gz) - 6) / 8) * 8
    for dy in (0, -8, -16, -24):
        b.add(np.stack([gx, gh + dy - 4, gz], -1), 8.0, SAND2 * 0.8)
    # rocks
    for _ in range(26):
        cx, cz = rng.uniform(-120, 90), rng.uniform(-100, 30)
        if abs(cz) < 10 and -60 < cx < 40: continue
        r = rng.uniform(3, 7); base = float(floor_h(np.array([cx]), np.array([cz]))[0])
        g = np.mgrid[-4:5, 0:5, -4:5].reshape(3, -1).T * 2.0
        dd = (g[:, 0] / r) ** 2 + (g[:, 1] / (r * 0.8)) ** 2 + (g[:, 2] / r) ** 2
        g = g[dd < 1]
        b.add(g + [cx, base, cz], 2.0, ROCK * rng.uniform(0.8, 1.1))
    # coral clumps: branching stacks
    for _ in range(70):
        cx, cz = rng.uniform(-120, 90), rng.uniform(-95, 35)
        if abs(cz) < 6: continue
        base = float(np.round(floor_h(np.array([cx]), np.array([cz]))[0] / 2) * 2)
        col = CORALS[rng.integers(len(CORALS))]
        for br in range(rng.integers(2, 6)):
            x, y, z = cx, base, cz
            for k in range(rng.integers(3, 9)):
                b.add([x, y + 1, z], 2.0, col * (0.85 + 0.03 * k))
                y += 2; x += rng.choice([-2, 0, 0, 2]); z += rng.choice([-2, 0, 0, 2])
            b.add([x, y + 1, z], 2.0, np.minimum(col * 1.25, 1))
    # island with a palm tree
    ix, iz = 70.0, -140.0
    g = np.mgrid[-24:25:2, -46:8:2, -24:25:2].reshape(3, -1).T.astype(np.float64)
    r = np.hypot(g[:, 0], g[:, 2])
    top = 6 - (r / 20) ** 2 * 8 + 1.5 * fbm(np.stack([g[:, 0] * 0.1, r * 0, g[:, 2] * 0.1], -1), 5, 2)
    keep = g[:, 1] <= top
    g = g[keep]; top = top[keep]
    col = np.where((g[:, 1] > top - 2)[:, None] & (g[:, 1] > 1)[:, None], GRASS, SAND)
    b.add(g + [ix, 0, iz], 2.0, col)
    tx, tz = ix + 3, iz + 2
    for k in range(9):
        b.add([tx + (k * k) * 0.06, 7 + 2 * k, tz], 2.0, TRUNK * (1 - 0.03 * (k % 2)))
    hx, hy = tx + 81 * 0.06, 7 + 18
    for ang in np.linspace(0, 2 * math.pi, 7, endpoint=False):
        for k in range(1, 6):
            b.add([hx + math.cos(ang) * 2 * k, hy - 0.35 * k * k + 1, tz + math.sin(ang) * 2 * k], 2.0,
                  PALM * (1 - 0.05 * k))
    return b.array()


def build_kelp(rng):
    st = []
    for _ in range(34):
        cx, cz = rng.uniform(-125, 95), rng.uniform(-100, 40)
        if -8 < cz < 22: continue
        base = float(np.round(floor_h(np.array([cx]), np.array([cz]))[0] / 2) * 2)
        st.append((cx, cz, base, int(rng.integers(8, 15)), rng.uniform(0, 6.28)))
    return st


def kelp_instances(t, stalks):
    b = Batch()
    for (cx, cz, base, n, ph) in stalks:
        for k in range(n):
            f = k / n
            sx = 2.5 * f * f * math.sin(1.4 * t + ph + k * 0.35)
            sz = 1.2 * f * f * math.sin(1.1 * t + ph * 1.7 + k * 0.3)
            y = base + 1 + 2 * k
            col = KELP * (1 - f) + KELP2 * f
            b.add([cx + sx, y, cz + sz], 2.0, col)
            if k % 2 == 1 and k > 1:
                side = 1 if (k // 2) % 2 else -1
                b.add([cx + sx + 2 * side, y, cz + sz], 2.0, KELP2 * 0.95)
    return b.array()


# ----------------------------------------------------------------- planet
def build_planet():
    n = R_PL + 9
    g = np.mgrid[-n:n + 1, -n:n + 1, -n:n + 1].astype(np.float64)
    v = np.moveaxis(g, 0, -1)
    r = np.linalg.norm(v, axis=-1) + 1e-9
    d = v / r[..., None]
    thr = 0.10
    M = rot_x(0.55) @ rot_z(-0.25)          # planet frame: scene is not at a pole
    pd = d @ M.T
    e = fbm(pd * 2.4 + 7.0, 11, 4)
    up = np.array([0, 1, 0.0])
    ang_up = np.arccos(np.clip(d @ up, -1, 1))
    cont = np.array([0.62, 0.70, -0.36]); cont /= np.linalg.norm(cont)
    ang_c = np.arccos(np.clip(d @ cont, -1, 1))
    isl = wrap(np.array([70.0, 0.0, -140.0])) - C; isl /= np.linalg.norm(isl)
    ang_i = np.arccos(np.clip(d @ isl, -1, 1))
    e = e - 0.30 * np.exp(-(ang_up / 0.24) ** 2) + 0.42 * np.exp(-(ang_c / 0.32) ** 2)
    e = np.where(ang_i < 0.017, np.maximum(e, thr + 0.05), np.minimum(e, np.where(ang_up < 0.26, thr - 0.02, 9)))
    land = e > thr
    hgt = np.where(land, 1 + np.clip(np.floor((e - thr) * 13), 0, 3), 0)
    solid = r <= R_PL + hgt
    pad = np.pad(solid, 1)
    exposed = np.zeros_like(solid)
    for ax in range(3):
        for sh in (1, -1):
            exposed |= ~np.roll(pad, sh, axis=ax)[1:-1, 1:-1, 1:-1]
    surf = solid & exposed
    under_patch = (ang_up < PATCH_R / R_W * 0.97) & (r > R_PL - 4)   # replaced by the fine patch up close
    groups = []
    for sel in (surf & ~under_patch, surf & under_patch):
        groups.append(_planet_voxels(sel, v, r, e, hgt, pd, thr))
    clouds = _clouds(v, r, pd, ang_up, e < thr + 2 / 13)
    return groups[0], groups[1], clouds


def _planet_voxels(surf, v, r, e, hgt, pd, thr):
    idx = np.nonzero(surf)
    vv, rr, ee, hh, pp = v[idx], r[idx], e[idx], hgt[idx], pd[idx]
    col = np.zeros((len(vv), 3)); kind = np.zeros(len(vv))
    ocean = hh == 0
    shallow = np.clip((ee - (thr - 0.12)) / 0.12, 0, 1)[:, None]
    col[ocean] = (DEEP * (1 - shallow) + SHALLOW * shallow)[ocean]
    kind[ocean & (rr > R_PL - 1.5)] = 2
    lv = hh.astype(int)
    col[lv == 1] = np.where(((ee - thr) < 0.035)[lv == 1, None], SAND, GRASS)
    col[lv == 2] = GRASS2
    col[lv == 3] = FOREST
    col[lv == 4] = MOUNT
    col[lv >= 5] = SNOW
    polar = np.abs(pp[:, 1]) > 0.91
    col[polar] = ICE; kind[polar] = 0
    jitter = 0.94 + 0.06 * _hash(vv[:, 0].astype(np.int64), vv[:, 1].astype(np.int64), vv[:, 2].astype(np.int64), 3)[:, None]
    col *= jitter
    pos = C + vv * S_PL
    return np.hstack([pos, np.full((len(pos), 1), S_PL), col, kind[:, None]]).astype(np.float32)


def _clouds(v, r, pd, ang_up, low):
    # one shell, stored planet-relative so it can drift
    shell = (r > R_PL + 3.5) & (r <= R_PL + 4.5) & low
    cn = fbm(pd * 3.2 + 31.0, 23, 4)
    cl = shell & (cn > 0.28) & (ang_up > 0.42)
    ci = np.nonzero(cl)
    cv = v[ci]
    cc = np.ones((len(cv), 3)) * (0.93 + 0.07 * (cn[ci][:, None] - 0.28) / 0.4)
    return np.hstack([cv * S_PL, np.full((len(cv), 1), S_PL), cc, np.full((len(cv), 1), 3)]).astype(np.float32)


# ----------------------------------------------------------------- water + particles
WX, WZ = np.meshgrid(np.arange(-PATCH_R, PATCH_R + 1, 2.0), np.arange(-PATCH_R, PATCH_R + 1, 2.0))
_m = WX ** 2 + WZ ** 2 <= PATCH_R ** 2
WX, WZ = WX[_m], WZ[_m]
WR_EXIT = np.hypot(WX - EXIT_X, WZ)
LAND_X = EXIT_X + VX_AIR * (T_LAND - T_EXIT)
WR_LAND = np.hypot(WX - LAND_X, WZ)


def ripple(r, dt, amp):
    if dt <= 0: return 0 * r, 0 * r
    front = 14 * dt + 2
    w = amp * np.exp(-dt * 1.4) * np.exp(-((r - front) / 5.0) ** 2) * np.cos((r - front) * 0.9)
    foam = np.exp(-dt * 2.0) * np.exp(-((r - front) / 4.0) ** 2) + np.exp(-dt * 3) * np.exp(-(r / 6) ** 2)
    return w, foam


def water_height(x, z, t):
    y = 0.35 * np.sin(0.17 * x + 1.3 * t) + 0.28 * np.sin(0.21 * z - 1.05 * t + 0.4 * np.sin(0.05 * x))
    w1, f1 = ripple(np.hypot(x - EXIT_X, z), t - T_EXIT, 2.2)
    w2, f2 = ripple(np.hypot(x - LAND_X, z), t - T_LAND, 1.8)
    return y + w1 + w2, np.clip(f1 + f2, 0, 1)


# continuous sheet used for the surface seen from below (voxel slabs crack there)
_SG = np.arange(-PATCH_R, PATCH_R + 0.1, 3.0)
SX, SZ = [a.ravel() for a in np.meshgrid(_SG, _SG)]
_n = len(_SG)
_q = np.arange(_n - 1)
_i0 = (_q[:, None] * _n + _q[None, :]).ravel()
SHEET_IDX = np.concatenate([np.stack([_i0, _i0 + 1, _i0 + _n], -1), np.stack([_i0 + 1, _i0 + _n + 1, _i0 + _n], -1)]).astype('i4')


def sheet_vertices(t):
    y, _ = water_height(SX, SZ, t)
    return wrap(np.stack([SX, y - 0.15, SZ], -1)).astype(np.float32)


def water_instances(t):
    y, foam = water_height(WX, WZ, t)
    foam = foam[:, None]
    col = SEA * (1 - foam) + WHITE * foam
    pos = np.stack([WX, np.round(y * 2) / 2 - 0.25, WZ], -1)
    wp = wrap(pos)
    n = len(wp)
    return np.hstack([wp, np.full((n, 1), 2.0), col, np.full((n, 1), 1.0)]).astype(np.float32)


def splash(rng, n, origin, up_bias, vx_bias):
    ang = rng.uniform(0, 2 * math.pi, n)
    hs = rng.uniform(2, 13, n)
    vy = rng.uniform(6, 30, n) * up_bias
    v = np.stack([np.cos(ang) * hs + vx_bias, vy, np.sin(ang) * hs], -1)
    size = rng.uniform(0.5, 1.3, n)
    return np.array(origin, float), v, size


def particles(t, PS):
    b = Batch()
    for (t0, o, v, size) in PS['splashes']:
        tau = t - t0
        if tau <= 0 or tau > 3: continue
        p = o + v * tau + np.array([0, -0.5 * 40 * tau * tau, 0])
        alive = p[:, 1] > -0.5
        if alive.any():
            c = np.where(size[alive, None] > 0.9, WHITE, rgb('bfe9ff'))
            b.add(wrap(p[alive]), size[alive], c, 4)
    for (ts, x0, y0, z0, ph) in PS['bubbles']:
        tau = t - ts
        if tau <= 0: continue
        y = y0 + 6 * tau + 1.2 * tau * tau
        if y > -0.6: continue
        p = [x0 + 0.6 * math.sin(4 * tau + ph), y, z0 + 0.6 * math.cos(3 * tau + ph)]
        b.add(wrap(np.array(p)), 0.55 + 0.25 * math.sin(ph), rgb('d8f6ff'), 4)
    m = PS['motes']
    mp = m[:, :3] + np.stack([0.8 * np.sin(0.3 * t + m[:, 3]), 0.25 * t + 0 * m[:, 3], 0.8 * np.cos(0.25 * t + m[:, 3])], -1)
    keep = mp[:, 1] < -0.8
    b.add(wrap(mp[keep]), 0.28, rgb('cfefff'), 4)
    return b.array()


def build_particle_plan(rng):
    PS = {'splashes': [], 'bubbles': []}
    o, v, s = splash(rng, 260, [EXIT_X, 0.2, 0], 1.0, 4.0)
    PS['splashes'].append((T_EXIT, o, v, s))
    o, v, s = splash(rng, 200, [LAND_X, 0.2, 0], 0.8, 2.0)
    PS['splashes'].append((T_LAND, o, v, s))
    for ts in np.arange(0.1, T_EXIT - 0.5, 0.33):
        p, _ = fish_state(ts)
        PS['bubbles'].append((ts, p[0] + 9, p[1] + 1, p[2] + 1.5, rng.uniform(0, 6)))
    for vx, vz in [(-30, -40), (40, -55), (-90, -20)]:
        for ts in np.arange(-6, 10, 0.45):
            PS['bubbles'].append((ts + rng.uniform(0, 0.3), vx + rng.uniform(-1, 1), -34, vz, rng.uniform(0, 6)))
    PS['motes'] = np.column_stack([rng.uniform(-90, 80, 420), rng.uniform(-36, -2, 420),
                                   rng.uniform(-60, 30, 420), rng.uniform(0, 6, 420)])
    return PS


# ----------------------------------------------------------------- shaders
CUBE_VS = """
#version 330
in vec3 in_pos; in vec3 in_norm; in vec2 in_uv;
in vec3 i_pos; in float i_size; in vec3 i_col; in float i_kind;
uniform mat4 u_vp; uniform mat4 u_model;
out vec3 v_world; out vec3 v_norm; out vec3 v_col; out vec2 v_uv; out float v_kind;
flat out float v_hash;
void main(){
  vec3 sc = vec3(i_size, i_kind == 1.0 ? i_size * 0.25 : i_size, i_size);
  vec4 wp = u_model * vec4(i_pos + in_pos * sc, 1.0);
  v_world = wp.xyz; v_norm = mat3(u_model) * in_norm; v_col = i_col; v_uv = in_uv; v_kind = i_kind;
  v_hash = fract(sin(dot(floor(i_pos * 0.5 + 0.25), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
  gl_Position = u_vp * wp;
}
"""

COMMON = """
uniform vec3 u_cam; uniform vec3 u_sun; uniform vec3 u_C; uniform float u_R;
uniform float u_time; uniform float u_space;
float hgt(vec3 p){ return length(p - u_C) - u_R; }
vec3 waterFog(float depth){
  return mix(vec3(0.02,0.16,0.30), vec3(0.06,0.42,0.62), exp(-max(depth,0.0)*0.035));
}
"""

CUBE_FS = """
#version 330
in vec3 v_world; in vec3 v_norm; in vec3 v_col; in vec2 v_uv; in float v_kind;
flat in float v_hash;
out vec4 frag;
uniform float u_alpha_water; uniform int u_mode; uniform float u_dissolve;
""" + COMMON + """
void main(){
  if (v_kind == 3.0 && dot(normalize(v_world - u_C), u_sun) < -0.12) discard;
  if (u_mode == 1 && v_hash < u_dissolve) discard;
  if (u_mode == 2 && v_hash >= u_dissolve) discard;
  vec3 n = normalize(v_norm);
  vec3 up = normalize(v_world - u_C);
  float day = smoothstep(-0.22, 0.25, dot(up, u_sun));
  float diff = max(dot(n, u_sun), 0.0);
  float amb = (0.34 + 0.16 * dot(n, up));
  vec3 base = v_col;
  float hf = hgt(v_world);
  float hc = hgt(u_cam);
  vec3 V = normalize(u_cam - v_world);
  float under = hf < 0.0 ? exp(hf * 0.018) : 1.0;
  vec3 col = base * (amb * (0.18 + 0.82 * day) + 0.80 * diff * day * under);
  if (hf < -1.0 && v_kind < 0.5) {
    vec2 q = v_world.xz * 0.22;
    float c = sin(q.x + u_time*1.3 + sin(q.y*1.7 + u_time)) * sin(q.y*1.1 - u_time*1.1 + sin(q.x*1.3));
    col += base * 0.35 * pow(abs(c), 3.0) * max(dot(n, up), 0.0) * exp(hf * 0.03);
  }
  vec2 e = abs(v_uv - 0.5) * 2.0;
  float edge = smoothstep(0.78, 0.98, max(e.x, e.y));
  col *= 1.0 - (v_kind == 3.0 ? 0.08 : (v_kind == 1.0 ? (hc < 0.0 ? 0.0 : 0.10) : 0.16)) * edge;
  float alpha = 1.0;
  if (v_kind == 1.0 || v_kind == 2.0) {
    vec3 R = reflect(-u_sun, up);
    float sp = pow(max(dot(R, V), 0.0), v_kind == 2.0 ? 40.0 : 90.0) * day;
    col += vec3(1.0, 0.95, 0.85) * sp * (v_kind == 2.0 ? 0.6 : 1.1);
    if (v_kind == 1.0) {
      float fres = pow(1.0 - abs(dot(V, up)), 3.0);
      if (hc < 0.0) { col = mix(col, vec3(0.55, 0.85, 0.95), 0.55); alpha = 0.55; }
      else alpha = mix(u_alpha_water, 0.95, fres);
    }
  }
  if (v_kind == 4.0) { col = base * (0.75 + 0.35 * day); }
  float dist = length(v_world - u_cam);
  float uwFrac = 0.0;
  if (hc < 0.0 && hf < 0.0) uwFrac = 1.0;
  else if (hc < 0.0 || hf < 0.0) uwFrac = (hc < 0.0 ? -hc : -hf) / (abs(hc) + abs(hf) + 1e-4);
  float uw = dist * uwFrac;
  if (v_kind == 1.0 && hc >= 0.0) uw = 0.0;
  col = mix(col, waterFog(-min(hf, 0.0)), 1.0 - exp(-uw * 0.017));
  float air = dist * (1.0 - uwFrac);
  vec3 haze = vec3(0.70, 0.84, 0.96);
  col = mix(col, haze, (1.0 - exp(-air * 0.0022)) * (1.0 - u_space) * 0.85);
  frag = vec4(col, alpha);
}
"""

SHEET_VS = """
#version 330
in vec3 in_world;
uniform mat4 u_vp; uniform vec3 u_C;
out vec3 v_world; out vec3 v_norm; out vec3 v_col; out vec2 v_uv; out float v_kind;
flat out float v_hash;
void main(){
  v_world = in_world; v_norm = normalize(in_world - u_C); v_col = vec3(0.12, 0.52, 0.78);
  v_uv = vec2(0.5); v_kind = 1.0; v_hash = 0.999;
  gl_Position = u_vp * vec4(in_world, 1.0);
}
"""

BG_VS = """
#version 330
in vec2 in_xy; out vec2 v_xy;
void main(){ v_xy = in_xy; gl_Position = vec4(in_xy, 0.0, 1.0); }
"""

BG_FS = """
#version 330
in vec2 v_xy; out vec4 frag;
uniform mat4 u_inv_vp;
""" + COMMON + """
float h2(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
void main(){
  vec4 a = u_inv_vp * vec4(v_xy, -1.0, 1.0); vec4 b = u_inv_vp * vec4(v_xy, 1.0, 1.0);
  vec3 ro = u_cam; vec3 rd = normalize(b.xyz / b.w - a.xyz / a.w);
  vec3 upc = normalize(ro - u_C);
  float hc = hgt(ro);
  float upn = dot(rd, upc);
  vec3 sky = mix(vec3(0.74, 0.87, 0.97), vec3(0.25, 0.55, 0.93), smoothstep(-0.05, 0.55, upn));
  sky += vec3(1.0, 0.85, 0.6) * pow(max(dot(rd, u_sun), 0.0), 60.0) * 0.6;
  vec3 cell = floor(rd * 260.0);
  float st = h2(cell.xy + cell.z * 17.13);
  vec3 sp = vec3(0.004, 0.008, 0.025) + vec3(step(0.9965, st)) * (0.6 + 0.4 * sin(u_time * 3.0 + st * 100.0));
  float bb = dot(u_C - ro, rd);
  float dmin = length(ro + rd * max(bb, 0.0) - u_C);
  float glow = bb > 0.0 ? exp(-max(dmin - u_R, 0.0) / (u_R * 0.07)) : 0.0;
  sp += vec3(0.35, 0.62, 1.0) * glow * 0.9;
  vec3 col = mix(sky, sp, u_space);
  if (hc < 0.0) {
    float s = upn > 0.02 ? -hc / upn : 1e5;
    vec3 surf = vec3(0.50, 0.85, 0.95);
    vec3 deep = waterFog(-hc + max(-upn, 0.0) * 60.0);
    col = mix(surf, deep, 1.0 - exp(-s * 0.017));
    vec2 q = rd.xz / (abs(rd.y) + 0.35);
    float ray = pow(0.5 + 0.5 * sin(q.x * 9.0 + q.y * 4.0 + u_time * 0.6), 6.0) * smoothstep(-0.1, 0.5, upn);
    col += vec3(0.25, 0.45, 0.5) * ray * 0.35;
  }
  frag = vec4(col, 1.0);
}
"""


def cube_mesh():
    faces = []
    for ax in range(3):
        for sgn in (1, -1):
            n = np.zeros(3); n[ax] = sgn
            u_ax, v_ax = [(1, 2), (2, 0), (0, 1)][ax]
            corners = []
            for (uu, vv) in [(0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)]:
                p = np.zeros(3); p[ax] = 0.5 * sgn
                p[u_ax] = uu - 0.5; p[v_ax] = vv - 0.5
                corners.append((*p, *n, uu, vv))
            if sgn < 0: corners = corners[::-1]
            faces += corners
    return np.array(faces, np.float32)


def perspective(fovy, aspect, near, far):
    f = 1 / math.tan(fovy / 2)
    return np.array([[f / aspect, 0, 0, 0], [0, f, 0, 0],
                     [0, 0, (far + near) / (near - far), 2 * far * near / (near - far)],
                     [0, 0, -1, 0]])


def look_at(eye, tgt, up):
    f = tgt - eye; f /= np.linalg.norm(f)
    s = np.cross(f, up); s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4); m[0, :3] = s; m[1, :3] = u; m[2, :3] = -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def dissolve(t):
    """0 = fine local scene, 1 = planet-scale voxels in its place."""
    return smoothstep(6.75, 7.65, t)


class Renderer:
    def __init__(self, W, H, samples=4):
        self.W, self.H = W, H
        self.ctx = moderngl.create_standalone_context(require=330)
        ctx = self.ctx
        self.prog = ctx.program(vertex_shader=CUBE_VS, fragment_shader=CUBE_FS)
        self.bg = ctx.program(vertex_shader=BG_VS, fragment_shader=BG_FS)
        self.cube = ctx.buffer(cube_mesh().tobytes())
        self.sheet_prog = ctx.program(vertex_shader=SHEET_VS, fragment_shader=CUBE_FS)
        self.sheet_buf = ctx.buffer(reserve=len(SX) * 12)
        self.sheet_vao = ctx.vertex_array(self.sheet_prog, [(self.sheet_buf, '3f', 'in_world')],
                                          index_buffer=ctx.buffer(SHEET_IDX.tobytes()))
        quad = np.array([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], np.float32)
        self.bg_vao = ctx.vertex_array(self.bg, [(ctx.buffer(quad.tobytes()), '2f', 'in_xy')])
        self.fbo_ms = ctx.framebuffer(color_attachments=[ctx.renderbuffer((W, H), 4, samples=samples)],
                                      depth_attachment=ctx.depth_renderbuffer((W, H), samples=samples))
        self.fbo = ctx.framebuffer(color_attachments=[ctx.renderbuffer((W, H), 4)])
        self.buffers = {}

    def upload(self, name, data):
        need = max(len(data), 1) * 32
        if name not in self.buffers or self.buffers[name][0].size < need:
            buf = self.ctx.buffer(reserve=int(need * 1.3))
            vao = self.ctx.vertex_array(self.prog, [
                (self.cube, '3f 3f 2f', 'in_pos', 'in_norm', 'in_uv'),
                (buf, '3f 1f 3f 1f/i', 'i_pos', 'i_size', 'i_col', 'i_kind')])
            self.buffers[name] = [buf, vao, 0]
        if len(data): self.buffers[name][0].write(np.ascontiguousarray(data, np.float32).tobytes())
        self.buffers[name][2] = len(data)

    def set_common(self, prog, t, eye, space):
        for k, v in (('u_cam', eye), ('u_sun', SUN), ('u_C', C)):
            if k in prog: prog[k].value = tuple(float(x) for x in v)
        for k, v in (('u_R', R_W), ('u_time', t), ('u_space', space)):
            if k in prog: prog[k].value = float(v)

    def render(self, t, groups, sheet=None, under=False):
        """groups: list of (buffer name, model matrix bytes or None, translucent?, dissolve mode)"""
        ctx = self.ctx
        eye, tgt, s, d = camera(t)
        near = max(0.25, d * 0.015)
        far = d * 2.2 + 2600
        P = perspective(math.radians(40), self.W / self.H, near, far)
        VP = P @ look_at(eye, tgt, np.array([0, 1.0, 0]))
        space = smoothstep(120, 1400, float(np.linalg.norm(eye - C) - R_W))
        self.fbo_ms.use(); ctx.clear(0, 0, 0, 1)
        ctx.disable(moderngl.DEPTH_TEST | moderngl.BLEND | moderngl.CULL_FACE)
        self.bg['u_inv_vp'].write(np.linalg.inv(VP).T.astype('f4').tobytes())
        self.set_common(self.bg, t, eye, space)
        self.bg_vao.render(moderngl.TRIANGLES)
        pr = self.prog
        pr['u_vp'].write(VP.T.astype('f4').tobytes())
        self.set_common(pr, t, eye, space)
        pr['u_alpha_water'].value = 0.62
        ident = np.eye(4, dtype='f4').tobytes()
        for translucent in (False, True):
            if translucent:
                ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
                ctx.depth_mask = False; ctx.disable(moderngl.CULL_FACE); ctx.enable(moderngl.DEPTH_TEST)
            else:
                ctx.enable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
            pr['u_dissolve'].value = dissolve(t)
            if translucent and sheet is not None and dissolve(t) < 1.0:
                sp = self.sheet_prog
                sp['u_vp'].write(VP.T.astype('f4').tobytes())
                self.set_common(sp, t, eye, space)
                sp['u_alpha_water'].value = 0.62; sp['u_mode'].value = 1; sp['u_dissolve'].value = dissolve(t)
                self.sheet_buf.write(sheet.tobytes())
                self.sheet_vao.render(moderngl.TRIANGLES)
            for name, model, tr, mode in groups:
                if tr != translucent: continue
                if name == 'water' and under: continue
                pr['u_mode'].value = mode
                buf, vao, n = self.buffers[name]
                if not n: continue
                pr['u_model'].write(model if model is not None else ident)
                vao.render(moderngl.TRIANGLES, instances=n)
        ctx.depth_mask = True; ctx.disable(moderngl.BLEND)
        ctx.copy_framebuffer(self.fbo, self.fbo_ms)
        img = np.frombuffer(self.fbo.read(components=3), np.uint8).reshape(self.H, self.W, 3)
        return img[::-1]


class Film:
    def __init__(self, W, H):
        rng = np.random.default_rng(7)
        t0 = time.time()
        local = build_local(rng)
        local[:, :3] = wrap(local[:, :3])
        self.kelp = build_kelp(rng)
        planet, patch, self.clouds_rel = build_planet()
        self.PS = build_particle_plan(rng)
        print(f'scene: local {len(local)} planet {len(planet)} patch {len(patch)} clouds {len(self.clouds_rel)} '
              f'({time.time() - t0:.1f}s)', file=sys.stderr)
        self.r = Renderer(W, H)
        self.r.upload('local', local)
        self.r.upload('planet', planet)
        self.r.upload('patch', patch)

    def frame(self, t):
        r = self.r
        cr = self.clouds_rel.copy()
        cr[:, :3] = cr[:, :3] @ rot_y(0.012 * t).T + C
        r.upload('clouds', cr)
        kelp = kelp_instances(t, self.kelp)
        kelp[:, :3] = wrap(kelp[:, :3])
        r.upload('kelp', kelp)
        r.upload('parts', particles(t, self.PS))
        # fish: bent body, oriented along its velocity, one flip in the air
        p, v = fish_state(t)
        pitch = math.atan2(v[1], math.hypot(v[0], v[2]))
        roll = 2 * math.pi * smoothstep(T_EXIT + 0.25, T_LAND - 0.35, t) if t > T_EXIT else 0.0
        air = T_EXIT < t < T_LAND
        phase = 9.0 * t + 7.0 * max(0.0, min(t, T_EXIT) - 2.4) - 4.0 * max(0.0, min(t, T_LAND) - T_EXIT)
        amp = 0.6 if air else 1.5
        x = FISH_POS[:, 0]
        bend = amp * np.sin(phase - 0.42 * x) * np.clip((10.0 - x) / 20.0, 0, 2) ** 1.6
        fp = FISH_POS.copy(); fp[:, 2] += bend
        fish = np.hstack([fp, np.full((len(fp), 1), 1.04), FISH_COL, np.zeros((len(fp), 1))]).astype(np.float32)
        r.upload('fish', fish)
        M = np.eye(4); M[:3, :3] = rot_z(pitch) @ rot_x(roll); M[:3, 3] = wrap(p)
        r.upload('water', water_instances(t))
        eye = camera(t)[0]
        under = np.linalg.norm(eye - C) - R_W < 0.6
        groups = [('planet', None, False, 0), ('patch', None, False, 2), ('local', None, False, 1),
                  ('clouds', None, False, 0), ('kelp', None, False, 1), ('parts', None, False, 1),
                  ('fish', M.T.astype('f4').tobytes(), False, 1), ('water', None, True, 1)]
        return r.render(t, groups, sheet_vertices(t) if dissolve(t) < 1.0 else None, under)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--w', type=int, default=1920)
    ap.add_argument('--h', type=int, default=1080)
    ap.add_argument('--fps', type=int, default=FPS)
    ap.add_argument('--out', default='film_silent.mp4')
    ap.add_argument('--stills', default='')   # comma-separated times -> PNGs
    ap.add_argument('--crf', type=int, default=16)
    a = ap.parse_args()
    film = Film(a.w, a.h)
    if a.stills:
        from PIL import Image
        for ts in a.stills.split(','):
            t = float(ts); t0 = time.time()
            img = film.frame(t)
            Image.fromarray(img).save(f'{a.out}_{t:05.2f}.png')
            print(f'still t={t} {time.time() - t0:.2f}s', file=sys.stderr)
        return
    n = int(round(DUR * a.fps))
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{a.w}x{a.h}', '-r', str(a.fps), '-i', '-', '-c:v', 'libx264',
                           '-preset', 'slow', '-crf', str(a.crf), '-pix_fmt', 'yuv420p',
                           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                           a.out], stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(n):
        t = i / a.fps
        ff.stdin.write(film.frame(t).tobytes())
        if i % 30 == 0:
            print(f'frame {i}/{n} {(time.time() - t0) / (i + 1):.2f}s/f', file=sys.stderr)
    ff.stdin.close(); ff.wait()
    print(f'done {time.time() - t0:.1f}s', file=sys.stderr)


if __name__ == '__main__':
    main()
