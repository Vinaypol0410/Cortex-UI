// coffee-neon — a Neon Tubes film about a family coffee farm. Canvas 2D, deterministic: render(t).
const W = 1920, H = 1080, FPS = 30, BEAT = 0.5, DUR = 40;
const cv = document.getElementById('c'), ctx = cv.getContext('2d');
const mk = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const Bc = mk(W, H), bctx = Bc.getContext('2d');
const Q = mk(640, 360), qctx = Q.getContext('2d'), BS = mk(320, 180), bsctx = BS.getContext('2d');
const P1 = mk(480, 270), P2 = mk(240, 135), P3 = mk(120, 68), P4 = mk(60, 34);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const lerp = (a, b, t) => a + (b - a) * t;
const ss = t => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t); };
const eio = t => { t = clamp(t, 0, 1); return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
const rnd = (i, s = 0) => { const x = Math.sin(i * 127.1 + s * 311.7 + 1.3) * 43758.5453; return x - Math.floor(x); };
const mix = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];
const rgba = (c, a) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${clamp(a, 0, 1).toFixed(3)})`;

// ---------- palette ----------
const C = {
  hero: [255, 58, 26], green: [156, 255, 53], leaf: [51, 232, 122], bean: [255, 176, 46], fam: [31, 242, 217],
  blue: [61, 117, 255], white: [205, 224, 255], pink: [255, 122, 200], gold: [255, 194, 31], orange: [255, 138, 31],
  yellow: [255, 214, 60], eye: [255, 110, 190], violet: [150, 100, 255], pale: [228, 218, 255], warm: [255, 206, 100],
};
const BD = { navy: [8, 16, 36], ox: [38, 10, 14], aub: [28, 10, 38], grn: [8, 28, 20], brn: [34, 20, 8], teal: [4, 32, 32] };

// ---------- timeline (single source of truth for picture and EV/audio) ----------
const X = { hills: 0, rain: 3.2, bloom: 6.4, sun: 9.6, family: 13.6, tree: 18.0, fire: 21.2, basket: 24.8, roast: 28.2, cup: 31.6 };
const YC = { hills: 2.4, rain: 2.4, bloom: 2.4, sun: 2.4, family: 2.4, tree: 2.2, fire: 2.4, basket: 2.4, roast: 2.4, cup: 2.6 };
const TS = {
  reflHills: .75, hills: 1.5, hero: 3.0, rain: 4.75, bloom: 6.75, sun: 8.75, ripen: 9.5, fam: [11.25, 11.5, 11.75],
  frost: 14.5, flick: 15.0, crack: 15.5, leave: 15.75, fire: 18.0, basket: 20.0, cherries: [20.25, 20.5, 20.75, 21.0],
  roast: 22.75, bean: 23.5, cup: 25.25, chorus: 26.0, wide: 29.5, text0: 33.0,
};
const OFF = { hills: 32, rain: 32.5, bloom: 33, sun: 33.5, family: 34, tree: 34.5, frost: 34.5, fire: 35, basket: 35.25, roast: 35.5 };
const LETTER_DT = 0.1;

const anchors = {
  hills: { x: X.hills - .45, y: YC.hills + .35 + .38 }, rain: { x: X.rain, y: YC.rain + .72 + .38 },
  bloom: { x: X.bloom, y: YC.bloom + .25 + .55 + .38 }, sun: { x: X.sun, y: YC.sun + .05 },
  family: { x: X.family + 1.1, y: YC.family + .38 }, tree: { x: X.tree + .2, y: YC.tree - .2, hang: true },
  basket: { x: X.basket, y: YC.basket + .5 }, roast: { x: X.roast, y: YC.roast + 1.2 }, cup: { x: X.cup, y: YC.cup + .55 },
};
const HOPS = [
  { T: 4.0, a: .75, to: 'rain', h: .9 }, { T: 6.0, a: .75, to: 'bloom', h: .9 }, { T: 8.0, a: .75, to: 'sun', h: .8 },
  { T: 10.5, a: .75, to: 'family', h: 1.2 }, { T: 13.5, a: .75, to: 'tree', h: 1.0 }, { T: 19.0, a: 1.0, to: 'basket', h: 1.4 },
  { T: 22.0, a: .75, to: 'roast', h: 1.1 }, { T: 24.5, a: .75, to: 'cup', h: 1.1 },
];

// camera keys [t, cx, cy, S]
const CAM = [
  [0, 0, .25, 215], [1.4, 0, .25, 215], [3.4, 0, 2.55, 300], [3.95, .2, 2.55, 305],
  [4.7, 3.2, 2.5, 260], [5.9, 3.2, 2.5, 260], [6.7, 6.4, 2.5, 260], [7.9, 6.4, 2.5, 260], [8.8, 9.6, 2.45, 265],
  [9.2, 9.6, 2.45, 270], [10.4, 9.6, 2.4, 340], [11.3, 13.6, 2.3, 235], [13.4, 13.6, 2.3, 235],
  [14.25, 18.0, 2.85, 235], [14.9, 18.0, 2.85, 235], [15.9, 18.0, 2.1, 330], [16.25, 14.8, .55, 235],
  [17.8, 18.2, .55, 235], [18.9, 19.6, 2.3, 245], [19.1, 19.8, 2.3, 245], [20.0, 24.4, 2.4, 250], [21.9, 24.6, 2.4, 250],
  [22.8, 28.0, 2.4, 250], [24.3, 28.1, 2.4, 250], [25.2, 31.6, 2.7, 250], [26.0, 31.6, 2.75, 300],
  [29.5, 16.0, 3.15, 52], [33.0, 16.4, 3.1, 56], [35.5, 31.6, 2.4, 140], [37.0, 31.6, 2.0, 190], [39.0, 31.6, .6, 215], [40, 31.6, .6, 215],
];
function camAt(t) {
  let i = 0; while (i < CAM.length - 2 && t >= CAM[i + 1][0]) i++;
  const a = CAM[i], b = CAM[i + 1], k = eio((t - a[0]) / (b[0] - a[0]));
  return { cx: lerp(a[1], b[1], k), cy: lerp(a[2], b[2], k), S: lerp(a[3], b[3], k) };
}

// ---------- intensities ----------
const strikeI = (t, t0) => { const d = t - t0; if (d < 0) return 0; if (d < .05) return 1; if (d < .12) return 0; if (d < .17) return .7; if (d < .24) return 0; if (d < .34) return (d - .24) / .1; return 1; };
const offM = (t, to) => { const d = t - to; if (d < 0) return 1; if (d >= .5) return 0; return (rnd(Math.floor(t * FPS), 9) < .55 ? .15 : .75) * (1 - d / .5); };
const signI = (t, t0, to) => strikeI(t, t0) * (to === undefined ? 1 : offM(t, to));
const pulse = (t, tp) => { const d = t - tp; return d < 0 || d > 1.2 ? 1 : 1 + .5 * Math.exp(-d / .14); };
const mains = t => 1 + .022 * Math.sin(t * 51.3) + .014 * Math.sin(t * 133.7 + 1);
const warmCol = (t, t0) => mix(C.violet, C.blue, ss((t - t0) / 1.4));

// ---------- geometry helpers ----------
const place = (poly, ox, oy, k = 1, fx = 1) => poly.map(p => [ox + p[0] * k * fx, oy + p[1] * k]);
function circ(cx, cy, r, n = 30, gap = .5, gdir = -Math.PI / 2) {
  const o = []; for (let i = 0; i <= n; i++) { const a = gdir + gap / 2 + (Math.PI * 2 - gap) * i / n; o.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r]); } return o;
}
function lens(pts) { const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); return L; }
function sub(pts, u0, u1) {
  const L = lens(pts), tot = L[L.length - 1]; if (tot <= 0) return pts; const a = u0 * tot, b = u1 * tot, o = [];
  const at = d => { let i = 1; while (i < L.length - 1 && L[i] < d) i++; const k = (d - L[i - 1]) / ((L[i] - L[i - 1]) || 1); return [lerp(pts[i - 1][0], pts[i][0], k), lerp(pts[i - 1][1], pts[i][1], k)]; };
  o.push(at(a)); for (let i = 0; i < pts.length; i++) if (L[i] > a && L[i] < b) o.push(pts[i]); o.push(at(b)); return o;
}
function leafLoop(cx, cy, ang, s) {
  const rot = (x, y) => [cx + x * Math.cos(ang) - y * Math.sin(ang), cy + x * Math.sin(ang) + y * Math.cos(ang)];
  return [rot(0, 0), rot(.35 * s, .17 * s), rot(.8 * s, 0), rot(.35 * s, -.17 * s), rot(0, 0)];
}

// ---------- block-letter font (monoline, glass-bent) ----------
const GL = {
  A: { w: .8, s: [[[0, 0], [.4, 1], [.8, 0]], [[.14, .36], [.66, .36]]] }, B: { w: .75, s: [[[0, 0], [0, 1], [.5, 1], [.7, .85], [.7, .65], [.5, .52], [0, .52]], [[.5, .52], [.75, .4], [.75, .15], [.55, 0], [0, 0]]] },
  C: { w: .8, s: [[[.8, .85], [.6, 1], [.2, 1], [0, .8], [0, .2], [.2, 0], [.6, 0], [.8, .15]]] }, D: { w: .8, s: [[[0, 0], [0, 1], [.45, 1], [.8, .7], [.8, .3], [.45, 0], [0, 0]]] },
  E: { w: .7, s: [[[.7, 1], [0, 1], [0, 0], [.7, 0]], [[0, .5], [.5, .5]]] }, F: { w: .7, s: [[[.7, 1], [0, 1], [0, 0]], [[0, .5], [.5, .5]]] },
  G: { w: .8, s: [[[.8, .85], [.6, 1], [.2, 1], [0, .8], [0, .2], [.2, 0], [.6, 0], [.8, .2], [.8, .45], [.45, .45]]] }, H: { w: .8, s: [[[0, 0], [0, 1]], [[.8, 0], [.8, 1]], [[0, .5], [.8, .5]]] },
  I: { w: .12, s: [[[.06, 0], [.06, 1]]] }, J: { w: .6, s: [[[.6, 1], [.6, .2], [.4, 0], [.2, 0], [0, .2]]] },
  K: { w: .75, s: [[[0, 0], [0, 1]], [[.75, 1], [0, .45]], [[.2, .62], [.75, 0]]] }, L: { w: .65, s: [[[0, 1], [0, 0], [.65, 0]]] },
  M: { w: .9, s: [[[0, 0], [0, 1], [.45, .4], [.9, 1], [.9, 0]]] }, N: { w: .8, s: [[[0, 0], [0, 1], [.8, 0], [.8, 1]]] },
  O: { w: .8, s: [[[.2, 0], [.6, 0], [.8, .2], [.8, .8], [.6, 1], [.2, 1], [0, .8], [0, .2], [.18, .02]]] }, P: { w: .8, s: [[[0, 0], [0, 1], [.55, 1], [.8, .85], [.8, .62], [.55, .48], [0, .48]]] },
  Q: { w: .85, s: [[[.2, 0], [.6, 0], [.8, .2], [.8, .8], [.6, 1], [.2, 1], [0, .8], [0, .2], [.18, .02]], [[.5, .25], [.85, -.08]]] },
  R: { w: .8, s: [[[0, 0], [0, 1], [.55, 1], [.8, .85], [.8, .65], [.55, .5], [0, .5]], [[.45, .5], [.8, 0]]] },
  S: { w: .8, s: [[[.8, .85], [.6, 1], [.2, 1], [0, .82], [0, .65], [.2, .52], [.6, .48], [.8, .35], [.8, .18], [.6, 0], [.2, 0], [0, .15]]] },
  T: { w: .8, s: [[[0, 1], [.8, 1]], [[.4, 1], [.4, 0]]] }, U: { w: .8, s: [[[0, 1], [0, .2], [.2, 0], [.6, 0], [.8, .2], [.8, 1]]] }, V: { w: .8, s: [[[0, 1], [.4, 0], [.8, 1]]] },
  W: { w: .95, s: [[[0, 1], [.2, 0], [.47, .6], [.72, 0], [.95, 1]]] }, X: { w: .8, s: [[[0, 1], [.8, 0]], [[0, 0], [.8, 1]]] },
  Y: { w: .8, s: [[[0, 1], [.4, .5], [.8, 1]], [[.4, .5], [.4, 0]]] }, Z: { w: .8, s: [[[0, 1], [.8, 1], [0, 0], [.8, 0]]] },
};
function textStrokes(str, cx, cy, h) {
  const gap = .38; let tw = 0; const gl = [...str.toUpperCase()].map(ch => GL[ch] || (ch === ' ' ? { w: .45, s: [] } : null)).filter(Boolean);
  gl.forEach(g => tw += g.w + gap); tw = (tw - gap) * h; let x = cx - tw / 2; const out = [];
  gl.forEach((g, i) => { out.push({ i, strokes: g.s.map(st => st.map(p => [x + p[0] * h, cy - h / 2 + p[1] * h])) }); x += (g.w + gap) * h; });
  return out;
}

// ---------- scene ----------
let tubes, boards, flashes;
function tb(pts, col, I, o = {}) { if (pts.length >= 2) tubes.push(Object.assign({ pts, col, I }, o)); }

function figure(sc, pose, x, fy) {
  const s = sc, hipY = fy + .44 * s, shY = fy + .72 * s, neckY = fy + .76 * s, out = {};
  out.head = circ(x, fy + .88 * s, .11 * s, 20, .7);
  out.torso = [[x, hipY - .01 * s], [x, neckY]];
  const run = pose === 'run1' || pose === 'run2', sg = pose === 'run2' ? -1 : 1;
  out.legs = run ? [[x - sg * .2 * s, fy + .04 * s], [x, hipY], [x + sg * .16 * s, fy]] : [[x - .11 * s, fy], [x, hipY], [x + .11 * s, fy]];
  if (pose === 'cheer1') out.arms = [[x - .24 * s, fy + 1.0 * s], [x, shY], [x + .24 * s, fy + 1.0 * s]];
  else if (pose === 'cheer2') out.arms = [[x - .24 * s, fy + .95 * s], [x, shY], [x + .2 * s, fy + .5 * s]];
  else if (run) out.arms = [[x - sg * .18 * s, fy + .55 * s], [x, shY], [x + sg * .2 * s, fy + .82 * s]];
  else out.arms = [[x - .2 * s, fy + .42 * s], [x, shY], [x + .2 * s, fy + .42 * s]];
  return out;
}
const FAMS = [{ sc: 1.5, lx: -1.0, id: 0 }, { sc: 1.3, lx: .1, id: 1 }, { sc: .95, lx: 1.1, id: 2 }];
function pushFigure(f, col, I, extra = {}) { tb(f.head, col, I, Object.assign({ D: .024, fr: .04, coat: true }, extra)); tb(f.torso, col, I, Object.assign({ D: .024, coat: true, nocap: true }, extra)); tb(f.legs, col, I, Object.assign({ D: .024, fr: .015, coat: true }, extra)); tb(f.arms, col, I, Object.assign({ D: .024, fr: .02, coat: true }, extra)); }
function famPose(t, k) { const b = Math.floor(t / BEAT); return (b + k) % 2 ? 'cheer1' : 'cheer2'; }

const POSES = {
  IDLE: { rx: 1, ry: 1, taper: 0, tilt: 0, legs: 'stand', eye: 'open' }, IDLE2: { rx: 1.07, ry: .94, taper: 0, tilt: 0, legs: 'stand', eye: 'open' },
  GATHER: { rx: 1.22, ry: .78, taper: 0, tilt: 0, legs: 'fold', eye: 'closed' }, STRETCH: { rx: .8, ry: 1.38, taper: .3, tilt: 0, legs: 'trail', eye: 'wide' },
  FALL: { rx: .88, ry: 1.2, taper: .18, tilt: 0, legs: 'reach', eye: 'wide' }, LAND: { rx: 1.32, ry: .68, taper: 0, tilt: 0, legs: 'fold', eye: 'closed' },
  SAD: { rx: .98, ry: .94, taper: 0, tilt: -.28, legs: 'none', eye: 'hurt' }, HANG: { rx: 1, ry: 1, taper: 0, tilt: 0, legs: 'none', eye: 'wide' },
  CHEER: { rx: 1.05, ry: .97, taper: 0, tilt: 0, legs: 'stand', eye: 'happy' },
};
function heroState(t) {
  let cur = anchors.hills;
  for (const h of HOPS) {
    const T = h.T, L = T + h.a, to = anchors[h.to];
    if (t < T - .25) break;
    if (t < T) return { x: cur.x, y: cur.y, pose: 'GATHER', air: false };
    if (t < L) { const u = (t - T) / h.a; return { x: lerp(cur.x, to.x, u), y: lerp(cur.y, to.y, u) + 4 * h.h * u * (1 - u), pose: (t - T) < .5 ? 'STRETCH' : 'FALL', air: true }; }
    if (t < L + .25) return { x: to.x, y: to.y, pose: 'LAND', air: false, hang: to.hang };
    cur = to;
  }
  const b = Math.floor(t / BEAT) % 2; let pose = b ? 'IDLE2' : 'IDLE', y = cur.y;
  if (cur === anchors.tree) pose = t >= TS.crack && t < TS.fire ? 'SAD' : (t < TS.frost ? 'HANG' : 'HANG');
  if (cur === anchors.cup && t >= 25.75) y = cur.y - lerp(0, .5, ss((t - 25.75) / .4));
  return { x: cur.x, y, pose, air: false, hang: cur.hang, rest: true, at: cur };
}
function heroLife(t) {
  if (t < TS.crack) return 1; if (t < 16) return .78; if (t < 16.5) return .6; if (t < 17) return .42; if (t < 17.5) return .26; if (t < TS.fire) return .12; return 1;
}
function heroBody(p, R, bean) {
  const pts = [], n = 44, gap = .26, rx = p.rx * R * (bean ? .62 : 1), ry = p.ry * R * (bean ? 1.08 : 1), ca = Math.cos(p.tilt), sa = Math.sin(p.tilt);
  for (let k = 0; k <= n; k++) {
    const th = -Math.PI / 2 + gap / 2 + (Math.PI * 2 - gap) * k / n, c = Math.cos(th), s = Math.sin(th);
    const x = rx * c * (1 - p.taper * Math.max(0, s)), y = ry * s; pts.push([x * ca - y * sa, x * sa + y * ca]);
  }
  return pts;
}
function heroTubes(t, st, alpha = 1) {
  const bean = t >= TS.bean, kindCol = bean ? C.bean : (t < TS.ripen ? C.green : C.hero);
  let I = bean ? strikeI(t, TS.bean) : (t < TS.ripen ? strikeI(t, TS.hero) : strikeI(t, TS.ripen));
  let L = heroLife(t), K = 1;
  if (t >= TS.fire && t < TS.fire + 1.4) { I = strikeI(t, TS.fire); K = 1 + .35 * (1 - ss((t - TS.fire - .3) / 1.1)); }
  else if (t >= TS.flick && t < TS.crack) { I *= rnd(Math.floor(t * FPS), 5) < .4 ? .25 : 1; }
  else if (t >= TS.crack && t < TS.fire) { I = rnd(Math.floor(t * FPS), 6) < .3 * (1 - L) + .1 ? .3 : 1; }
  if (bean && t >= TS.cup) I = signI(t, TS.bean) ;
  I *= alpha;
  const p = Object.assign({}, POSES[st.pose]), R = bean ? .22 : .26;
  let eye = p.eye;
  if (st.rest) { if (t >= TS.crack && t < TS.fire) eye = 'hurt'; else if (t >= TS.frost && t < TS.crack) eye = 'wide'; else if (t >= 9.5 && t < 14.25 || t >= TS.fire) eye = 'happy'; else eye = 'open'; }
  if (st.air && t >= TS.fire) eye = 'wide';
  const ox = st.x, oy = st.y, pale = clamp((1 - L) * 1.6, 0, .85), col = mix(kindCol, C.pale, pale), a = clamp(L * .6, 0, .5);
  const o = { D: .028, k: K };
  const full = heroBody(p, R, bean).map(q => [ox + q[0], oy + q[1]]);
  if (L >= .84) tb(full, col, I, o);
  else { tb(sub(full, 0, a), col, I, o); tb(sub(full, 1 - a, 1), col, I, o); tb(sub(full, a, 1 - a), col, 0, o); }
  const ry = p.ry * R * (bean ? 1.08 : 1), rx = p.rx * R * (bean ? .62 : 1), ca = Math.cos(p.tilt), sa = Math.sin(p.tilt);
  const loc = (x, y) => [ox + x * ca - y * sa, oy + x * sa + y * ca];
  const eyeI = L > .55 ? I : 0, ecol = C.eye;
  const ex = .3 * rx, ey = .14 * ry, e = (sx) => {
    const x = ex * sx;
    if (eye === 'open') return [loc(x, ey - .14 * R), loc(x, ey + .14 * R)];
    if (eye === 'wide') return [loc(x, ey - .2 * R), loc(x, ey + .2 * R)];
    if (eye === 'happy') return [loc(x - .09 * R, ey - .04 * R), loc(x, ey + .07 * R), loc(x + .09 * R, ey - .04 * R)];
    if (eye === 'hurt') return [loc(x - .07 * R, ey + .07 * R), loc(x + .07 * R, ey - .07 * R)];
    return [loc(x - .08 * R, ey), loc(x + .08 * R, ey)];
  };
  tb(e(-1), ecol, eyeI, { D: .02, k: K }); tb(e(1), ecol, eyeI, { D: .02, k: K });
  if (bean) tb([loc(-.02 * R, .85 * ry), loc(.07 * R, .4 * ry), loc(-.07 * R, -.15 * ry), loc(.05 * R, -.55 * ry), loc(0, -.85 * ry)], col, L > .3 ? I * .8 : 0, { D: .016, fr: .1, k: K });
  const legI = L > .4 ? I : 0, lg = p.legs;
  if (lg !== 'none') {
    const LG = (sx) => { const hx = .32 * R * sx, hy = -.95 * ry;
      if (lg === 'stand') return [loc(hx, hy), loc(hx * 1.05, hy - .2 * R), loc(hx * 1.1, -ry - .38 * R)];
      if (lg === 'fold') return [loc(hx, hy), loc(hx * 1.6, -ry - .04 * R), loc(hx * 1.0, -ry - .06 * R)];
      if (lg === 'trail') return [loc(hx * .6, hy), loc(hx * .35, -ry - .25 * R), loc(hx * .3, -ry - .6 * R)];
      if (lg === 'reach') return [loc(hx, hy), loc(hx * 1.5, -ry - .2 * R), loc(hx * 1.8, -ry - .45 * R)];
      return [loc(hx, hy), loc(hx * 1.4, hy - .25 * R), loc(hx * 1.6, -ry - .3 * R)]; };
    tb(LG(-1), col, legI, { D: .02, fr: .05, k: K }); tb(LG(1), col, legI, { D: .02, fr: .05, k: K });
  }
  if (!bean) {
    const top = ry, stemL = st.hang ? (anchors.tree.y + .5 - oy - top) : .22 * R; const sI = L > .25 ? I : 0;
    tb([loc(0, top - .02 * R), loc(.06 * R, top + Math.max(stemL, .35 * R))], C.leaf, sI, { D: .016, k: K });
    if (!st.hang) tb(leafLoop(ox + .04 * R, oy + top + .22 * R, .55, 1.5 * R), C.leaf, sI, { D: .014, fr: .04, k: K });
  }
}

function buildScene(t) {
  tubes = []; boards = []; flashes = [];
  const step8 = Math.floor(t * 8), beat = Math.floor(t / BEAT);
  const sg = (id, pts) => place(pts, X[id], YC[id]);
  // --- HILLS ---
  { const Ih = signI(t, TS.hills, OFF.hills), Im = t < TS.hills ? strikeI(t, TS.reflHills) : Ih, col = warmCol(t, TS.hills);
    boards.push({ x: X.hills, y: YC.hills, w: 2.6, h: 2.0, col: BD.navy });
    const o = { I: Ih, Im, D: .026 };
    tb(sg('hills', [[-1.05, -.65], [-.45, .35], [-.05, -.12], [.35, .5], [1.05, -.65]]), col, Ih, { Im, fr: .08 });
    tb(sg('hills', [[-1.1, -.72], [1.1, -.72]]), col, Ih, { Im });
    tb(place(circ(.7, .7, .24, 22, .5, -Math.PI / 2), X.hills, YC.hills), C.gold, signI(t, TS.hills + .3, OFF.hills), { Im: t < TS.hills ? 0 : signI(t, TS.hills + .3, OFF.hills) });
    for (let k = 0; k < 5; k++) { const a = Math.PI * (.12 + .19 * k), c = Math.cos(a), s = Math.sin(a), lit = ((step8 + k) % 5) < 3 ? 1 : .2;
      tb(place([[.7 + c * .32, .7 + s * .32], [.7 + c * .46, .7 + s * .46]], X.hills, YC.hills), C.gold, signI(t, TS.hills + .5, OFF.hills) * lit, { D: .018, Im: 0 }); } }
  // --- RAIN ---
  { const I = signI(t, TS.rain, OFF.rain);
    boards.push({ x: X.rain, y: YC.rain, w: 2.1, h: 1.9, col: BD.navy });
    tb(sg('rain', [[-.75, .05], [-.78, .3], [-.5, .5], [-.25, .46], [-.05, .7], [.3, .68], [.5, .48], [.78, .4], [.82, .15], [.6, 0], [-.6, 0], [-.75, .05]]), C.white, I, { fr: .13, coat: true });
    for (let k = 0; k < 5; k++) for (let j = 0; j < 3; j++) { const lv = (step8 + k * 2) % 6, lit = (lv === j * 2 || lv === j * 2 + 1) ? 1 : (t < TS.rain + .4 ? 0 : .12);
      tb(sg('rain', [[-.5 + .25 * k, -.16 - .22 * j], [-.54 + .25 * k, -.3 - .22 * j]]), C.blue, I * lit, { D: .02, nocap: true }); } }
  // --- BLOOM ---
  { const I = signI(t, TS.bloom, OFF.bloom), open = beat % 2 === 0;
    boards.push({ x: X.bloom, y: YC.bloom, w: 1.9, h: 2.2, col: BD.aub });
    const pet = (r, w, lit) => { for (let k = 0; k < 5; k++) { const a = Math.PI / 2 + k * 2 * Math.PI / 5, d = [Math.cos(a), Math.sin(a)], n = [-d[1], d[0]];
      const pp = [], at = (u, sd) => { const rr = .14 + (r - .14) * u, off = sd * w * Math.sin(Math.PI * Math.pow(u, .75)); return [d[0] * rr + n[0] * off, d[1] * rr + n[1] * off + .25]; };
      for (let u = 0; u <= 1.001; u += .125) pp.push(at(u, 1)); for (let u = .875; u >= -.001; u -= .125) pp.push(at(u, -1));
      tb(sg('bloom', pp), C.pink, I * lit, { fr: .03, D: .022 }); } };
    pet(.58, .2, open ? 1 : .08); pet(.38, .13, open ? .08 : 1);
    tb(place(circ(0, .25, .12, 18, .5), X.bloom, YC.bloom), C.gold, I, { D: .022 });
    tb(sg('bloom', [[0, .1], [0, -.9]]), C.leaf, I, { D: .02 }); tb(leafLoop(X.bloom, YC.bloom - .45, .5, .6), C.leaf, I, { D: .016, fr: .05 }); }
  // --- SUN ---
  { const I = signI(t, TS.sun, OFF.sun);
    boards.push({ x: X.sun, y: YC.sun, w: 2.0, h: 2.0, col: BD.brn });
    tb(place(circ(0, .05, .46, 34, .3, -Math.PI / 2), X.sun, YC.sun), C.gold, I, { D: .03 });
    for (let k = 0; k < 8; k++) { const a = Math.PI / 2 + k * Math.PI / 4, c = Math.cos(a), s = Math.sin(a), lit = ((step8 + k) % 4) < 2 ? 1 : .25;
      tb(place([[c * .62, .05 + s * .62], [c * .88, .05 + s * .88]], X.sun, YC.sun), C.gold, I * lit, { D: .022 }); } }
  // --- FAMILY ---
  { const run = t >= TS.leave, boardI = t < TS.leave ? 1 : 0;
    boards.push({ x: X.family, y: YC.family, w: 3.3, h: 2.3, col: BD.teal });
    FAMS.forEach((f, k) => { const I = strikeI(t, TS.fam[k]) * (t < TS.leave ? 1 : (t < TS.leave + .3 ? offM(t, TS.leave) : 0));
      const pose = t < 13.5 && t >= TS.fam[k] + .5 ? famPose(t, k) : 'idle';
      const fg = figure(f.sc, pose, X.family + f.lx, YC.family - .95); pushFigure(fg, C.fam, I); });
    if (run) {
      FAMS.forEach((f, k) => { const t0 = TS.leave, t1 = 17.9, end = [17.0, 18.4, 19.4][k] + [0, 0, 0][k], start = X.family + f.lx;
        let I = t < OFF.family ? 1 : offM(t, OFF.family); if (t >= OFF.family + .5) I = 0;
        let x, pose;
        if (t < t1) { const u = clamp((t - t0) / (t1 - t0), 0, 1), idx = Math.floor((t - t0) / .25); x = lerp(start, end, u); pose = idx % 2 ? 'run1' : 'run2'; }
        else { x = end + [0, .5, .9][k] * 0 + 0; pose = t >= TS.fire ? famPose(t, k) : 'idle'; if (t < TS.fire) pose = 'idle'; }
        const fy = 0, fgr = figure(f.sc * (k === 2 ? 1 : 1), pose, x, fy), fl = k === 0 ? 1 : 1;
        const ramp = t < TS.leave + .3 ? strikeI(t, TS.leave + .02) : 1; pushFigure(fgr, C.fam, I * ramp * (t >= OFF.family ? 1 : 1)); }); } }
  // --- TREE + FROST ---
  { const I = signI(t, TS.fam[0] + .5, OFF.tree), If = strikeI(t, TS.frost) * offM(t, OFF.frost), fcol = warmCol(t, TS.frost);
    boards.push({ x: X.tree, y: YC.tree, w: 2.5, h: 1.7, col: BD.grn });
    tb(sg('tree', [[-1.1, -.35], [-.5, -.1], [.2, .1], [.9, .45]]), C.leaf, I, { D: .036, fr: .1 });
    tb(sg('tree', [[-.5, -.1], [-.7, .3]]), C.leaf, I, { D: .02 }); tb(sg('tree', [[.55, .26], [.7, -.05]]), C.leaf, I, { D: .02 });
    [[-.7, .3, 1.2], [.7, -.05, -1.0], [.9, .45, .9], [-.95, -.3, 2.4]].forEach(l => tb(leafLoop(X.tree + l[0], YC.tree + l[1], l[2], .55), C.leaf, I, { D: .016, fr: .05 }));
    const fy = 4.55; boards.push({ x: X.tree, y: fy, w: 1.8, h: 1.8, col: [8, 14, 40] });
    for (let k = 0; k < 3; k++) { const a = Math.PI / 6 + k * Math.PI / 3, c = Math.cos(a), s = Math.sin(a);
      tb([[X.tree - c * .72, fy - s * .72], [X.tree + c * .72, fy + s * .72]], C.white, If, { D: .022, coat: true });
      for (const sgn of [-1, 1]) for (const f of [.45, .8]) { const bx = X.tree + sgn * c * .72 * f, by = fy + sgn * s * .72 * f;
        for (const da of [-.7, .7]) { const aa = Math.atan2(sgn * s, sgn * c) + da; tb([[bx, by], [bx + Math.cos(aa) * .2 * (1.1 - f * .5), by + Math.sin(aa) * .2 * (1.1 - f * .5)]], fcol, If, { D: .016 }); } } } }
  // --- FIRE ---
  { const I = signI(t, TS.fire, OFF.fire) * (t > TS.fire + .4 && t < OFF.fire ? (rnd(Math.floor(t * 15), 3) < .12 ? .8 : 1) : 1), a = step8 % 2 === 0;
    boards.push({ x: X.fire, y: YC.fire, w: 1.9, h: 2.1, col: [32, 14, 6] });
    const oA = [[-.45, -.75], [-.6, -.3], [-.32, 0], [-.38, .4], [-.02, .85], [.12, .4], [.38, .12], [.58, -.3], [.46, -.75]], oB = [[-.45, -.75], [-.55, -.25], [-.2, .05], [-.1, .55], [.18, .85], [.2, .3], [.42, .2], [.6, -.3], [.46, -.75]];
    const iA = [[-.2, -.65], [-.28, -.35], [0, .05], [.26, -.35], [.2, -.65]], iB = [[-.2, -.65], [-.22, -.3], [.06, .2], [.28, -.3], [.2, -.65]];
    tb(sg('fire', oA), C.orange, I * (a ? 1 : .06), { fr: .1 }); tb(sg('fire', oB), C.orange, I * (a ? .06 : 1), { fr: .1 });
    tb(sg('fire', iA), C.yellow, I * (a ? 1 : .06), { fr: .1, D: .02 }); tb(sg('fire', iB), C.yellow, I * (a ? .06 : 1), { fr: .1, D: .02 });
    tb(sg('fire', [[-.75, -.9], [.75, -.65]]), C.orange, I * .7, { D: .03, coat: true }); tb(sg('fire', [[.75, -.9], [-.75, -.65]]), C.orange, I * .7, { D: .03, coat: true }); }
  // --- BASKET ---
  { const I = signI(t, TS.basket, OFF.basket);
    boards.push({ x: X.basket, y: YC.basket, w: 2.2, h: 2.0, col: BD.brn });
    tb(sg('basket', [[-.8, .2], [-.6, -.7], [.6, -.7], [.8, .2]]), C.gold, I, { fr: .06 }); tb(sg('basket', [[-.86, .2], [.86, .2]]), C.gold, I);
    tb(sg('basket', [[-.8, .2], [-.72, .95], [.72, .95], [.8, .2]]), C.gold, I, { fr: .25, D: .02 });
    [[-.71, -.15, .71, -.15], [-.66, -.42, .66, -.42]].forEach(w => tb(sg('basket', [[w[0], w[1]], [w[2], w[3]]]), C.gold, I * .7, { D: .016 }));
    [[-.4, .05], [-.15, .12], [.17, .07], [.42, .03]].forEach((c, k) => tb(place(circ(c[0], c[1], .1, 14, .6), X.basket, YC.basket), C.hero, strikeI(t, TS.cherries[k]) * offM(t, OFF.basket), { D: .02 })); }
  // --- ROAST ---
  { const I = signI(t, TS.roast, OFF.roast), d = step8 % 2 === 0;
    boards.push({ x: X.roast, y: YC.roast, w: 2.1, h: 2.3, col: BD.navy });
    tb(place(circ(0, .35, .6, 34, .3), X.roast, YC.roast), C.blue, I, { D: .03 });
    for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2 + (d ? 0 : Math.PI / 4), c = Math.cos(a), s = Math.sin(a);
      tb(place([[c * .12, .35 + s * .12], [c * .52, .35 + s * .52]], X.roast, YC.roast), C.blue, I * .85, { D: .018 }); }
    const ca = Math.floor(t * 4) * Math.PI / 4; tb(place([[.6 * Math.cos(ca), .35 + .6 * Math.sin(ca)], [.82 * Math.cos(ca), .35 + .82 * Math.sin(ca)]], X.roast, YC.roast), C.white, I, { D: .02 });
    tb(sg('roast', [[-.5, -.2], [-.75, -.95]]), C.blue, I, { D: .02 }); tb(sg('roast', [[.5, -.2], [.75, -.95]]), C.blue, I, { D: .02 });
    const fa = [[-.22, -.98], [-.28, -.78], [0, -.5], [.28, -.78], [.22, -.98]], fb = [[-.22, -.98], [-.2, -.7], [.08, -.55], [.3, -.8], [.22, -.98]];
    tb(sg('roast', fa), C.orange, I * (d ? 1 : .1), { fr: .08, D: .022 }); tb(sg('roast', fb), C.orange, I * (d ? .1 : 1), { fr: .08, D: .022 }); }
  // --- CUP + TEXT ---
  { const I = signI(t, TS.cup), cx = X.cup, cy = YC.cup;
    boards.push({ x: cx, y: cy - .1, w: 4.0, h: 3.95, col: [26, 14, 6] });
    tb(sg('cup', [[-.78, .5], [-.62, -.55], [.62, -.55], [.78, .5]]), C.gold, I, { fr: .08 }); tb(sg('cup', [[-.82, .5], [.82, .5]]), C.gold, I);
    tb(sg('cup', [[.76, .35], [1.1, .3], [1.1, -.2], [.66, -.3]]), C.gold, I, { fr: .12 });
    tb(sg('cup', [[-1.1, -.68], [-.7, -.76], [.7, -.76], [1.1, -.68]]), C.gold, I, { fr: .12 });
    for (let k = 0; k < 3; k++) { const x0 = -.35 + .35 * k, base = [[x0, .75], [x0 + .12, .95], [x0 - .12, 1.15], [x0 + .1, 1.35], [x0, 1.6]];
      for (let j = 0; j < 3; j++) { const lv = (step8 + k * 2) % 6, lit = (lv === j * 2 || lv === j * 2 + 1) ? 1 : .15;
        tb(sub(place(base, cx, cy), j / 3, (j + 1) / 3), C.fam, strikeI(t, TS.cup + .5) * lit * (t < OFF.roast + 3 ? 1 : 1), { D: .02, fr: .06 }); } }
    const L1 = content.line1, L2 = content.line2; let idx = 0;
    const lines = [{ s: L1, y: cy - 1.18, h: .27 }, { s: L2, y: cy - 1.66, h: .4 }];
    lines.forEach(ln => textStrokes(ln.s, cx, ln.y, ln.h).forEach(g => { const tt = TS.text0 + idx * LETTER_DT; idx++;
      g.strokes.forEach(st => tb(st, C.warm, strikeI(t, tt), { D: .022, fr: .03 })); })); }
  // --- hero ---
  const st = heroState(t);
  if (st.air && t >= TS.fire) { const sp = heroState(t - 2 / FPS); heroTubes(t, sp, .1); }
  heroTubes(t, st);
  if (t >= TS.crack && t < TS.crack + .12) { const s = anchors.tree; flashes.push({ x: s.x, y: s.y + .2, r: 1.2, col: [255, 255, 255], a: 1 - (t - TS.crack) / .12 }); }
  if (t >= TS.fire && t < TS.fire + .4) flashes.push({ x: X.fire, y: YC.fire, r: 3, col: C.orange, a: .5 * (1 - (t - TS.fire) / .4) });
}

// ---------- world: street ----------
const MF = .4;
const BUILD = []; { let x = -16, i = 0; while (x < 54) { const w = 6.2 + rnd(i, 1) * 3.4; BUILD.push({ x0: x, x1: x + w, top: 7.5 + rnd(i, 2) * 3.5, amb: mix([10, 14, 24], [[22, 10, 14], [10, 22, 18], [20, 14, 28], [12, 18, 32]][i % 4], .55 + rnd(i, 3) * .3), shutter: i % 3 === 1, i }); x += w; i++; } }
const PUD = []; { for (let x = -3, i = 0; x < 38; x += 2.1, i++) PUD.push({ x: x + rnd(i, 4) * 1.4, z: .35 + rnd(i, 5) * 1.5, rx: .7 + rnd(i, 6) * 1.0 }); PUD.push({ x: .2, z: .9, rx: 1.9 }, { x: 31.6, z: .9, rx: 2.3 }); }
const brick = (() => { const c = mk(64, 32), g = c.getContext('2d'); g.fillStyle = '#383838'; g.fillRect(0, 0, 64, 32);
  for (let r = 0; r < 2; r++) for (let b = -1; b < 3; b++) { const v = 150 + rnd(r * 7 + b, 8) * 90, x = b * 32 + (r ? 16 : 0); g.fillStyle = `rgb(${v | 0},${(v * .97) | 0},${(v * .95) | 0})`; g.fillRect(x + 1, r * 16 + 1, 30, 14); }
  return c; })();
let content = { line1: 'FAMILY FARM', line2: 'COFFEE' };

function drawPass(c, mirror, cam, t, dawn) {
  const S = cam.S, X_ = x => (x - cam.cx) * S + W / 2, y0 = H / 2 + cam.cy * S, Y_ = y => mirror ? y0 + y * MF * S : y0 - y * S;
  const lightsOn = [];
  for (const tbb of tubes) { const I = (mirror && tbb.Im !== undefined) ? tbb.Im : tbb.I; if (I < .04) continue; let x0 = 1e9, x1 = -1e9, y0_ = 1e9, y1 = -1e9; for (const p of tbb.pts) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0_ = Math.min(y0_, p[1]); y1 = Math.max(y1, p[1]); }
    const L = lens(tbb.pts); lightsOn.push({ x: (x0 + x1) / 2, y: (y0_ + y1) / 2, r: .55 + .55 * Math.max(x1 - x0, y1 - y0), a: .42 * I * (tbb.k || 1) * Math.min(1, .2 + L[L.length - 1] * .35), col: tbb.col }); }
  for (const f of flashes) lightsOn.push({ x: f.x, y: f.y, r: f.r, a: f.a, col: f.col });
  // sky
  const sk = c.createLinearGradient(0, Y_(14), 0, Y_(0)); sk.addColorStop(0, rgba(mix([4, 6, 12], [40, 48, 66], dawn), 1)); sk.addColorStop(1, rgba(mix([14, 18, 30], [64, 70, 92], dawn), 1));
  c.globalCompositeOperation = 'source-over'; c.fillStyle = sk; c.fillRect(0, 0, W, H);
  // buildings
  for (const b of BUILD) {
    const xa = X_(b.x0), xb = X_(b.x1); if (xb < -10 || xa > W + 10) continue; const amb = mix(b.amb, [46, 54, 72], dawn * .85);
    c.fillStyle = rgba(amb, 1); const ya = Y_(b.top), yb2 = y0; c.fillRect(xa, Math.min(ya, yb2), xb - xa + 1, Math.abs(yb2 - ya));
    // upper windows
    for (let row = 0; row < 3; row++) { const wy = 4.5 + row * 1.7; if (wy + 1.1 > b.top - .4) break; for (let wx = b.x0 + 1; wx < b.x1 - 1.3; wx += 2.1) { const lit = rnd(b.i * 31 + row * 5 + Math.floor(wx), 7) > .9;
      c.fillStyle = lit ? 'rgba(64,44,22,1)' : rgba(mix(amb, [0, 0, 0], .55), 1); const wy0 = Math.min(Y_(wy + 1.1), Y_(wy)), wh = Math.abs(Y_(wy + 1.1) - Y_(wy)); c.fillRect(X_(wx), wy0, .9 * S, wh); c.strokeStyle = 'rgba(0,0,0,.5)'; c.strokeRect(X_(wx), wy0, .9 * S, wh); } }
    // shopfront
    c.fillStyle = 'rgba(2,3,6,1)'; const sy = Math.min(Y_(1.25), Y_(.1)); c.fillRect(X_(b.x0 + .7), sy, (b.x1 - b.x0 - 1.4) * S, Math.abs(Y_(1.25) - Y_(.1)));
    if (b.shutter) { c.strokeStyle = 'rgba(0,0,0,.55)'; c.lineWidth = 1; for (let yy = .05; yy < 2.3; yy += .09) { const Y = Y_(yy); c.beginPath(); c.moveTo(xa + .25 * S, Y); c.lineTo(xb - .25 * S, Y); c.stroke(); } }
    c.strokeStyle = 'rgba(0,0,0,.6)'; c.lineWidth = Math.max(2, .05 * S); c.beginPath(); c.moveTo(X_(b.x0 + .3), y0); c.lineTo(X_(b.x0 + .3), Y_(b.top)); c.stroke();
    c.strokeStyle = 'rgba(0,0,0,.8)'; c.lineWidth = 1; c.beginPath(); c.moveTo(xa, Y_(5.6)); c.quadraticCurveTo((xa + xb) / 2, Y_(5.0), xb, Y_(5.6)); c.stroke();
    c.fillStyle = 'rgba(0,0,0,.6)'; c.fillRect(xa, y0 - (mirror ? 0 : 0), 1, 0);
  }
  // wall light
  c.globalCompositeOperation = 'lighter';
  for (const l of lightsOn) { const x = X_(l.x), y = Y_(l.y), r = l.r * S; if (x + r < 0 || x - r > W || y + r < 0 || y - r > H) continue; const g = c.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, rgba(l.col, l.a * .55)); g.addColorStop(.35, rgba(l.col, l.a * .22)); g.addColorStop(1, rgba(l.col, 0)); c.fillStyle = g; c.fillRect(x - r, y - r, r * 2, r * 2); }
  c.globalCompositeOperation = 'multiply'; const pat = c.createPattern(brick, 'repeat'), tw = .6 * S / 64, th = .3 * S / 32; pat.setTransform(new DOMMatrix([tw, 0, 0, th, X_(0), y0])); c.fillStyle = pat; c.globalAlpha = .92; c.fillRect(0, 0, W, H); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
  // boards
  for (const b of boards) { const x = X_(b.x - b.w / 2), y = Math.min(Y_(b.y + b.h / 2), Y_(b.y - b.h / 2)), w = b.w * S, h = Math.abs(Y_(b.y + b.h / 2) - Y_(b.y - b.h / 2)); if (x > W || x + w < 0) continue;
    c.fillStyle = rgba(mix(b.col, [60, 70, 90], dawn * .5), 1); c.beginPath(); c.roundRect(x, y, w, h, .06 * S); c.fill(); c.strokeStyle = 'rgba(0,0,0,.85)'; c.lineWidth = Math.max(2, .035 * S); c.stroke();
    c.fillStyle = 'rgba(0,0,0,.9)'; for (const [px, py] of [[x + .08 * S, y + .08 * S], [x + w - .08 * S, y + .08 * S], [x + .08 * S, y + h - .08 * S], [x + w - .08 * S, y + h - .08 * S]]) { c.beginPath(); c.arc(px, py, Math.max(1.5, .03 * S), 0, 7); c.fill(); } }
  // tubes
  const M = mains(t);
  for (const tbb of tubes) drawTube(c, tbb, X_, Y_, S, mirror, M);
}
function trace(path, sp, r) {
  path.moveTo(sp[0][0], sp[0][1]);
  for (let i = 1; i < sp.length - 1; i++) {
    const a = sp[i - 1], b = sp[i], c = sp[i + 1], v1x = a[0] - b[0], v1y = a[1] - b[1], v2x = c[0] - b[0], v2y = c[1] - b[1], l1 = Math.hypot(v1x, v1y), l2 = Math.hypot(v2x, v2y);
    if (l1 < 1e-6 || l2 < 1e-6) { path.lineTo(b[0], b[1]); continue; }
    const cosp = clamp((v1x * v2x + v1y * v2y) / (l1 * l2), -1, 1), phi = Math.acos(cosp), tn = Math.tan(phi / 2);
    // tangent length d = r / tan(phi/2) must stay within half of each neighbouring segment
    const rr = tn > 1e-4 ? Math.min(r, .5 * Math.min(l1, l2) * tn) : 0;
    if (rr < .3) path.lineTo(b[0], b[1]); else path.arcTo(b[0], b[1], c[0], c[1], rr);
  }
  path.lineTo(sp[sp.length - 1][0], sp[sp.length - 1][1]);
}
function drawTube(c, tbb, X_, Y_, S, mirror, M) {
  const I0 = (mirror && tbb.Im !== undefined) ? tbb.Im : tbb.I, I = I0 * M, sp = tbb.pts.map(p => [X_(p[0]), Y_(p[1])]);
  let mnx = 1e9, mxx = -1e9, mny = 1e9, mxy = -1e9; for (const p of sp) { mnx = Math.min(mnx, p[0]); mxx = Math.max(mxx, p[0]); mny = Math.min(mny, p[1]); mxy = Math.max(mxy, p[1]); }
  const D = tbb.D || .026, Dp = Math.max(D * S, 3), pad = Dp * 8 * (I > .04 ? 1 : 0) + 20; if (mxx < -pad || mnx > W + pad || mxy < -pad || mny > H + pad) return;
  const r = clamp((tbb.fr || .05) * S * (mirror ? .35 : 1), 1, 80), path = new Path2D(), col = tbb.col, k = tbb.k || 1; trace(path, sp, r);
  c.lineCap = 'round'; c.lineJoin = 'round';
  if (I > .03) {
    c.globalCompositeOperation = 'lighter';
    for (const [wm, a] of [[11, .03], [6, .05], [3, .09]]) { c.lineWidth = Dp * wm; c.strokeStyle = rgba(col, a * I * k); c.stroke(path); }
    c.lineWidth = Dp * 1.12; c.strokeStyle = rgba(col, .38 * I); c.stroke(path);
    c.globalCompositeOperation = 'source-over'; c.lineWidth = Dp * .8; c.strokeStyle = rgba(mix(col, [255, 255, 255], .12 * Math.min(1, I)), clamp(I * k, 0, 1)); c.stroke(path);
    c.lineWidth = Dp * .36; c.strokeStyle = rgba(mix(col, [255, 255, 255], .82), clamp(I * k, 0, 1)); c.stroke(path);
    c.save(); c.translate(0, -Dp * .22); c.lineWidth = Math.max(1, Dp * .12); c.strokeStyle = `rgba(255,255,255,${(.5 * Math.min(1, I)).toFixed(3)})`; c.stroke(path); c.restore();
  } else {
    c.globalCompositeOperation = 'source-over'; c.lineWidth = Dp; c.strokeStyle = tbb.coat ? 'rgba(214,222,218,.34)' : 'rgba(150,172,196,.2)'; c.stroke(path);
    c.save(); c.translate(0, -Dp * .22); c.lineWidth = Math.max(1, Dp * .13); c.strokeStyle = 'rgba(255,255,255,.2)'; c.stroke(path); c.restore();
  }
  if (!tbb.nocap && sp.length >= 2) for (const [a, b] of [[sp[0], sp[1]], [sp[sp.length - 1], sp[sp.length - 2]]]) { const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, n = Math.min(Dp * 1.6, l * .5);
    c.lineWidth = Dp * 1.3; c.strokeStyle = '#06070b'; c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(a[0] + dx / l * n, a[1] + dy / l * n); c.stroke(); }
}

// ---------- street: ground, puddles, rain, post ----------
function drawGround(c, cam, t, dawn) {
  const S = cam.S, y0 = H / 2 + cam.cy * S; if (y0 >= H) return; const X_ = x => (x - cam.cx) * S + W / 2;
  c.save(); c.beginPath(); c.rect(0, Math.max(0, y0), W, H - Math.max(0, y0)); c.clip();
  const g = c.createLinearGradient(0, y0, 0, H); g.addColorStop(0, rgba(mix([22, 25, 34], [60, 66, 84], dawn), 1)); g.addColorStop(.25, rgba(mix([8, 10, 16], [40, 46, 60], dawn), 1)); g.addColorStop(1, rgba(mix([4, 5, 8], [28, 32, 44], dawn), 1)); c.fillStyle = g; c.fillRect(0, y0, W, H - y0);
  qctx.drawImage(Bc, 0, 0, 640, 360); bsctx.drawImage(Q, 0, 0, 320, 180);
  c.globalCompositeOperation = 'lighter'; c.globalAlpha = .85; c.drawImage(BS, 0, y0 / 6, W / 6, (H - y0) / 6, 0, y0, W, H - y0); c.globalAlpha = 1;
  c.globalCompositeOperation = 'source-over'; const gg = c.createLinearGradient(0, y0, 0, H); gg.addColorStop(0, 'rgba(4,5,8,0)'); gg.addColorStop(1, 'rgba(4,5,8,.7)'); c.fillStyle = gg; c.fillRect(0, y0, W, H - y0);
  c.fillStyle = rgba(mix([40, 44, 56], [96, 102, 120], dawn), 1); c.fillRect(0, y0, W, Math.max(3, .07 * S)); c.fillStyle = 'rgba(0,0,0,.6)'; c.fillRect(0, y0 + Math.max(3, .07 * S), W, 2);
  for (const p of PUD) {
    const px = X_(p.x), py = y0 + (.25 + p.z * .45) * S * .9, rx = p.rx * S, ry = rx * .2 + 6; if (px + rx < 0 || px - rx > W || py - ry > H) continue;
    c.save(); c.beginPath(); c.ellipse(px, py, rx, ry, 0, 0, 7); c.clip(); c.fillStyle = 'rgba(5,7,12,.85)'; c.fillRect(px - rx, py - ry, rx * 2, ry * 2);
    const ya = Math.max(py - ry, y0), yb = Math.min(py + ry, H);
    const shift = (py - y0) * .9;
    for (let yy = ya; yy < yb; yy += 3) { const dx = 1.6 * Math.sin(yy * .19 + t * 2.3 + p.x * 3) * (1 + .3 * Math.sin(t * 1.3 + p.x)); if (yy + shift + 3 > H) break;
      c.globalAlpha = .95; c.drawImage(Bc, 0, yy + shift, W, 3, dx, yy, W, 3); }
    c.globalAlpha = 1; c.restore();
    c.strokeStyle = 'rgba(120,140,180,.16)'; c.lineWidth = 1.5; c.beginPath(); c.ellipse(px, py, rx, ry, 0, 0, 7); c.stroke();
    for (let q = 0; q < 3; q++) { const ph = (t * .9 + rnd(q, p.x) * 3) % 1, cx_ = px + (rnd(q, p.x + 1) - .5) * rx * 1.2, cy_ = py + (rnd(q, p.x + 2) - .5) * ry; c.strokeStyle = `rgba(215,228,255,${((1 - ph) * .4).toFixed(3)})`; c.lineWidth = 1.5; c.beginPath(); c.ellipse(cx_, cy_, ph * rx * .22, ph * rx * .22 * .17 + 1, 0, 0, 7); c.stroke(); }
  }
  c.restore();
}
function drawRain(c, cam, t, lit) {
  const S = cam.S; c.save(); c.globalCompositeOperation = 'lighter'; c.lineCap = 'round';
  for (const [n, spd, len, al, wd] of [[110, 7, 34, .4, 1.3], [90, 5, 20, .22, 1]]) for (let i = 0; i < n; i++) {
    const sc = S / 230, cyc = H + 160, y = ((rnd(i, 21 + n) * cyc + t * spd * S * .85) % cyc) - 80, x = (rnd(i, 22 + n) * (W + 300) - 100 + y * .1), L = len * Math.max(.5, sc);
    c.strokeStyle = `rgba(170,190,230,${((.05 + .22 * lit) * al).toFixed(3)})`; c.lineWidth = wd; c.beginPath(); c.moveTo(x, y); c.lineTo(x + L * .1, y + L); c.stroke(); }
  c.restore();
}
function post(c, t) {
  P1.getContext('2d').clearRect(0, 0, 480, 270); const g1 = P1.getContext('2d'); g1.filter = 'brightness(.85) contrast(1.5)'; g1.drawImage(cv, 0, 0, 480, 270); g1.filter = 'none';
  const g2 = P2.getContext('2d'); g2.clearRect(0, 0, 240, 135); g2.filter = 'blur(2px)'; g2.drawImage(P1, 0, 0, 240, 135); g2.filter = 'none';
  const g3 = P3.getContext('2d'); g3.clearRect(0, 0, 120, 68); g3.filter = 'blur(2px)'; g3.drawImage(P2, 0, 0, 120, 68); g3.filter = 'none';
  const g4 = P4.getContext('2d'); g4.clearRect(0, 0, 60, 34); g4.filter = 'blur(2px)'; g4.drawImage(P3, 0, 0, 60, 34); g4.filter = 'none';
  c.save(); c.globalCompositeOperation = 'lighter'; c.imageSmoothingEnabled = true; c.imageSmoothingQuality = 'high';
  c.globalAlpha = .45; c.drawImage(P2, 0, 0, W, H); c.globalAlpha = .5; c.drawImage(P3, 0, 0, W, H); c.globalAlpha = .45; c.drawImage(P4, 0, 0, W, H); c.restore();
  c.globalCompositeOperation = 'source-over'; const v = c.createRadialGradient(W / 2, H / 2, H * .45, W / 2, H / 2, H * .95); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.55)'); c.fillStyle = v; c.fillRect(0, 0, W, H);
}

// ---------- render ----------
function render(t) {
  const cam = camAt(t), dawn = ss((t - 33) / 5) * .6;
  buildScene(t);
  bctx.globalCompositeOperation = 'source-over'; bctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1;
  if (H / 2 + cam.cy * cam.S < H) drawPass(bctx, true, cam, t, dawn); else bctx.clearRect(0, 0, W, H);
  drawPass(ctx, false, cam, t, dawn);
  drawGround(ctx, cam, t, dawn);
  let lit = 0; for (const tbb of tubes) lit += tbb.I > .1 ? 1 : 0; drawRain(ctx, cam, t, clamp(lit / 40, 0, 1));
  post(ctx, t);
}

// ---------- events for the mixer ----------
const EV = [];
(function () {
  const e = (t, type, o = {}) => EV.push(Object.assign({ t, type }, o)); let n = 0;
  e(TS.reflHills, 'strike', { sign: 'refl', n: -1 }); e(TS.hills, 'strike', { sign: 'hills', n: n++ }); e(TS.hills + .3, 'strike', { sign: 'sun', n: -2 }); e(TS.hero, 'wake', { n: -2 });
  e(TS.rain, 'strike', { sign: 'rain', n: n++ }); e(TS.bloom, 'strike', { sign: 'bloom', n: n++ }); e(TS.sun, 'strike', { sign: 'sun', n: n++ }); e(TS.ripen, 'ripen');
  TS.fam.forEach(t0 => e(t0, 'strike', { sign: 'family', n: n++ })); e(TS.frost, 'frost'); e(TS.flick, 'flicker'); e(TS.crack, 'crack');
  [16, 16.5, 17, 17.5].forEach(t0 => e(t0, 'drain')); for (let t0 = 16; t0 < 17.9; t0 += .25) e(t0, 'step'); e(17.6, 'firecrackle'); e(TS.fire, 'revive');
  e(TS.basket, 'strike', { sign: 'basket', n: n++ }); TS.cherries.forEach(t0 => e(t0, 'strike', { sign: 'cherry', n: n++ })); e(TS.roast, 'strike', { sign: 'roast', n: n++ }); e(TS.bean, 'bean'); e(TS.cup, 'strike', { sign: 'cup', n: n++ }); e(25.75, 'splash');
  HOPS.forEach(h => { e(h.T - .25, 'pose'); e(h.T, 'launch'); e(h.T + .5, 'pose'); e(h.T + h.a, 'land'); });
  for (let k = 0; k < 14; k++) e(TS.chorus + k * .25, 'chase', { k });
  Object.entries(OFF).forEach(([s, t0], i) => e(t0, 'off', { sign: s, i }));
  e(TS.text0 - .0, 'musicstop');
  for (let k = 0; k < 17; k++) e(TS.text0 + k * LETTER_DT, 'letter', { k });
  [4, 10, 15.5, 18, 26, 29.5, 33, 36].forEach(t0 => e(t0, 'section'));
  EV.sort((a, b) => a.t - b.t);
})();

// ---------- readcheck text boxes ----------
function textBoxes(t) {
  if (t < TS.text0 + 17 * LETTER_DT) return [];   // reported once every letter is lit (the last strikes at text0 + 1.6 s)
  const cam = camAt(t), S = cam.S, X_ = x => (x - cam.cx) * S + W / 2, Y_ = y => H / 2 - (y - cam.cy) * S, cx = X.cup, cy = YC.cup, out = [];
  [{ id: 'line1', s: content.line1, y: cy - 1.18, h: .27 }, { id: 'line2', s: content.line2, y: cy - 1.66, h: .4 }].forEach(l => {
    let wd = 0; [...l.s.toUpperCase()].forEach(ch => wd += ((GL[ch] || { w: .45 }).w + .38)); wd = (wd - .38) * l.h;
    out.push({ id: l.id, text: l.s, x0: X_(cx - wd / 2), x1: X_(cx + wd / 2), y0: Y_(l.y + l.h / 2), y1: Y_(l.y - l.h / 2) }); });
  return out;
}

window.DUR = DUR; window.EV = EV; window.render = render; window.TEXTS = textBoxes;
fetch('./content.json').then(r => r.json()).then(j => { content = Object.assign(content, j); }).catch(() => { }).finally(() => { window.READY = true; });
