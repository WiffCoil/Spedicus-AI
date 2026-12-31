// What makes a style of his own more than a filter: how things are built, how they move, how one scene turns into the next, and what is around the picture.
// Paint is laid over a finished picture (brush.js, looks.js). This works before that, on the shapes themselves: a tall style has long thin people, not a stretched picture.
// Without a design nothing here does anything, and every picture stays as it is, dot for dot.
//   FORM.take({id: design})   the designs of a job. Whatever is wrong in one becomes a default
//   FORM.use(id, T)           from now on everything is built like that, until FORM.use()
//   FORM.warp(picture, design), FORM.step(id, T), FORM.change(design, k, closing), FORM.border(design, pen)
const FORM = (() => {
  const W = 1080, H = 1920, TAU = Math.PI * 2, OWN = {}, me = {now: null, T: 0, boil: 0};
  const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k, io = k => (k = cl(k), k * k * (3 - 2 * k)), wob = (t, f, p = 0) => Math.sin(t * f * TAU + p), rnd = n => { const x = Math.sin(n * 127.1 + 31.7) * 43758.5453; return x - Math.floor(x); };
  const KNOWN = {form: ['true', 'round', 'angular', 'wavy', 'tall', 'wide', 'paperdoll'], motion: ['smooth', 'twos', 'threes', 'stopmotion', 'swing', 'jitter'], change: ['cut', 'wipe', 'fade', 'page', 'curtain', 'iris', 'tear', 'drip'], border: ['none', 'thin', 'thick', 'deckle', 'vine', 'stitched', 'film', 'arch']};
  const hex = (q, or) => /^#[0-9a-f]{6}$/i.test(q) ? q : or, part = (v, or) => typeof v == 'number' && isFinite(v) ? cl(v) : or, sheet = (w, h) => Object.assign(document.createElement('canvas'), {width: Math.max(1, Math.ceil(w)), height: Math.max(1, Math.ceil(h))});
  const rgb = q => [1, 3, 5].map(i => parseInt(q.slice(i, i + 2), 16)), lum = q => { const [r, g, b] = rgb(q); return (r * .3 + g * .59 + b * .11) / 255; }, tint = (q, to, k) => '#' + rgb(q).map((v, i) => Math.round(mix(v, rgb(to)[i], k)).toString(16).padStart(2, '0')).join(''), far = (a, b) => Math.hypot(...rgb(a).map((v, i) => v - rgb(b)[i])) / 441;
  const clean = (d, id) => {
    d = d && typeof d == 'object' ? d : {}; const q = {id: String(id), bend: part(d.bend, .5), weight: part(d.weight, .5), ground: hex(d.ground, '#f1e7d0'), line: hex(d.line_color, '#2b2140')};
    for (const [n, all] of Object.entries(KNOWN)) q[n] = all.includes(d[n]) ? d[n] : all[0];
    q.palette = (Array.isArray(d.palette) ? d.palette : []).filter(v => hex(v)).slice(0, 7); if (q.palette.length < 3) q.palette = ['#2b2140', '#b5493f', '#e0a13c', '#f4e2b8']; q.palette.sort((a, b) => lum(a) - lum(b));
    // The strongest color, for cloth and paint. Where it lies on the ground, it has to be seen there.
    const strong = v => { const p = rgb(v); return (Math.max(...p) - Math.min(...p)) / 255 + .5 * far(v, q.ground); }; q.bright = [...q.palette].sort((a, b) => strong(b) - strong(a)); q.b = .25 + .75 * q.bend; q.key = q.form + q.bend; return q;
  };
  me.take = styles => { for (const [id, d] of Object.entries(styles || {})) OWN[id] = clean(d, id); };
  me.of = id => typeof id == 'string' && Object.hasOwn(OWN, id) ? OWN[id] : null;
  const is = name => me.now && me.now.form == name;

  // ---- how it moves ----
  const HOLD = {smooth: 1, twos: 2, threes: 3, stopmotion: 3, swing: 1, jitter: 2};
  me.hold = (id, was = 1) => { const q = me.of(id); return q ? HOLD[q.motion] : was; };
  // How long the picture of time t is there already. Counted in whole pictures, so that each one stays equally long.
  me.rest = (t, hold) => hold > 1 ? t - Math.floor((t * 30 + 1e-4) / hold) * hold / 30 : 0;
  // Where a figure is a little off, as a hand puts it down anew for each picture: x, y, turned by r. light: how much brighter this picture is.
  me.step = (id, T, key = 0) => {
    const q = typeof id == 'object' ? id : me.of(id), z = {hold: q ? HOLD[q.motion] : 1, x: 0, y: 0, r: 0, light: 0}; if (!q || !['stopmotion', 'jitter'].includes(q.motion)) return z;
    let n = 0; for (const v of String(key)) n = (n * 31 + v.charCodeAt(0)) % 997; const j = q.motion == 'jitter', s = Math.floor(T * (j ? 15 : 10) + 1e-6), r = i => rnd(s * 3.7 + n + i * 41) - .5;
    return {...z, x: r(1) * (j ? 13 : 7), y: -Math.abs(r(2)) * (j ? 8 : 4), r: r(3) * (j ? .05 : .018), light: j ? 0 : r(4) * .07};
  };
  const NONE = {x: 0, y: 0, r: 0};
  me.nudge = key => me.now ? me.step(me.now, me.T, key) : NONE;
  // A swinging style overdoes it: the body sways, is pulled long and pressed flat, the head comes after it, and what happens makes everything bounce. free: nothing is touched, so arms and things may swing as well.
  me.sway = (v, u, free) => {
    me.free = !!free;    if (!me.now || me.now.motion != 'swing') return v; const T = me.T, z = u > 0 ? Math.exp(-u * 2.6) * Math.sin(u * 15) : 0, a = wob(T, .62), b = wob(T, .62, -.9), e = wob(T, 1.24, .4);
    const w = {...v, lean: v.lean + .075 * a + .05 * z, psq: v.psq + .42 * e + 1.1 * z, tilt: v.tilt - .13 * b, twist: v.twist + .5 * a, hy: v.hy + 9 * e};
    return free ? {...w, q: v.q - .5 * wob(T, 1.24, 1.6) + .9 * z, r: v.r + .1 * wob(T, .62, .8), A: v.A && v.A.map((m, i) => [m[0] + 30 * b, m[1] - 20 * wob(T, .62, i * 2.4), ...m.slice(2)])} : w;
  };

  // ---- how it is built ----
  // Everything is measured from the feet to the hands of a body that is 640 to the head, and that stays so: who is built wide still has the hands where the thing is.
  const BUILT = { // high: all of it, girth: how wide the body is from the shoulders (0) to the hips (1), head: [wide, high], hip: how much lower the legs begin
    tall: b => ({high: 1 + .3 * b, girth: v => 1 - (.4 + .06 * Math.sin(cl(v) * Math.PI)) * b, limb: 1 - .46 * b, head: [1 - .42 * b, 1 - .2 * b], paw: 1 - .16 * b, hip: -64 * b}),
    wide: b => ({high: 1 - .24 * b, girth: v => 1 + (.72 + .3 * Math.sin(cl(v) * Math.PI)) * b, limb: 1 + .66 * b, head: [1 + .42 * b, 1 - .12 * b], paw: 1 + .22 * b, hip: 62 * b}),
    round: b => ({high: 1 - .1 * b, girth: v => 1 + (.12 + 1.05 * Math.sin(cl(v * .86 + .1) * Math.PI)) * b, limb: 1 + .7 * b, head: [1 + .3 * b, 1 + .1 * b], paw: 1 + .28 * b, soft: .46, hip: 58 * b}),
    angular: b => ({high: 1 + .05 * b, girth: v => 1 + mix(.42, -.34, cl(v * 1.5)) * b + (v > .7 ? (v - .7) * .8 * b : 0), limb: 1 - .08 * b, head: [1 - .04 * b, 1.02], paw: 1, piece: 'cut', hip: -26 * b}),
    wavy: b => ({high: 1 + .1 * b, girth: () => 1 - .2 * b, limb: 1 - .36 * b, head: [1 - .08 * b, 1], paw: 1, soft: .5, hip: -30 * b}),
    paperdoll: () => ({high: 1, girth: () => 1, limb: 1.04, head: [1.04, 1.04], paw: 1.04, piece: 'doll', hip: 0}),
  }, built = () => me.now && BUILT[me.now.form] ? me.now.built ||= BUILT[me.now.form](me.now.b) : null;
  me.high = () => built()?.high || 1;
  me.doll = () => is('paperdoll');
  me.joint = () => built()?.piece ? .06 : .42; // How round an elbow is, see bone() in body.js.
  me.hip = sit => sit ? 0 : built()?.hip || 0;
  me.build = (g, sit) => { const q = built(); if (!q) return g; g.hip += me.hip(sit); g.S *= q.girth(0); g.C *= q.girth(.25); g.W *= q.girth(.6); g.H *= q.girth(1); g.ar *= q.limb; g.lr *= q.limb; g.lx *= mix(1, q.girth(1), .7); return g; };
  // The head of a drawn person gets its shape from the chin up, because there it sits on the neck.
  me.head = (draw, x, y, s, f, look) => { const q = built(); if (!q) return draw(x, y, s, f, look); G(x, y + 146 * s, q.head, 0, () => draw(0, -146 * s, s, f, look)); };
  // One and the same person, but told apart by how they are built, for whoever keeps something about them.
  const KIN = new Map(); me.kin = look => { if (!built()) return look; const m = KIN.get(look) || KIN.set(look, {}).get(look); return m[me.now.key] ||= {}; };
  // A painted person in another build. Every piece of the puppet is made anew once, and then moved like the others.
  const DOLLS = new Map();
  me.puppet = P => {
    const q = P && built(); if (!q) return P; const all = DOLLS.get(P) || DOLLS.set(P, {}).get(P); if (all[me.now.key]) return all[me.now.key];
    const d = Object.assign(Object.create(P), {girth: q.girth, head: q.head, paw: q.paw, last: null}), b = me.now.b, piece = q.piece, k = 1 / P.k, limb = z => { const n = Object.assign(Object.create(z), {fat: q.limb, soft: q.soft, piece}); if (piece == 'doll') { n.rim = rimmed(z.a, 6 * k, '#fbf5e6', true); const w = z.a.width, h = z.a.height, D = alpha(z.a, w, h), half = x => { let i = 0; for (let y = 0; y < h; y++) if (D[(y * w + cl(Math.round(x), 0, w - 1)) * 4 + 3] > 128) i++; return Math.min(i / 2, z.r0 * 1.02); }; n.half = [half(z.back + z.r0 * .4), half(z.back + z.l)]; } return n; };
    d.arm = P.arm.map(limb); d.leg = P.leg.map(limb);
    if (piece == 'cut') { // Cut with a knife: straight edges and corners, and light on the bevels.
      const size = P.H * (.016 + .026 * b); for (const n of ['torso', 'upper', 'front', 'cape']) if (P[n]) d[n] = facets(P[n], size, b * .8); d.leg.forEach(z => z.foot = {...z.foot, a: facets(z.foot.a, size * .55, b)});
      const calm = P.faces.calm, slack = calm.height * (.018 + .04 * b), way = outline(calm, slack), done = new Map(); d.faces = {}; for (const n in P.faces) { const a = P.faces[n]; if (!done.has(a)) done.set(a, facets(a, slack, b * .55, a.width == calm.width && a.height == calm.height ? way : 0)); d.faces[n] = done.get(a); }
    }
    return all[me.now.key] = d;
  };
  me.girth = (P, v) => P.girth ? P.girth(v) : 1;
  // A piece of an arm or a leg that does not bend: laid from a to e with an elbow at b. sh: only its shadow.
  me.limb = (z, k, T, a, b, e, w) => {
    const doll = z.piece == 'doll', R = z.r0 * w, L = [[a, b, 0, z.l], [b, e, z.l, z.l + z.m]];
    for (const [i, [p, q, from, to]] of L.entries()) {
      const l = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, f = l / (to - from), over = Math.min(z.r0 * .8, i ? z.l * .3 : z.back), end = i ? z.tail : Math.min(z.r0 * .8, z.m * .3), draw = (T, grow) => c.drawImage(T, from + z.back - over, 0, to - from + over + end, 2 * z.R, -over * f, -z.R * w, l + (over + end) * f, 2 * z.R * w);
      c.save(); c.translate(...p); c.rotate(Math.atan2(q[1] - p[1], q[0] - p[0])); c.beginPath(); const x0 = -over * f - 5, x1 = l + end * f + (i ? 9 : 5), m = Math.min(R * .9, (x1 - x0) / 2), Y = z.R * w, r = doll ? z.half.map(v => Math.max(6, v * w * .97)) : 0;
      if (doll) { // Round ends: a disc in what the sleeve has at that place, with a paper edge, and between them the sleeve itself.
        for (const [x, j] of i ? [[0, 1]] : [[0, 0], [l, 1]]) { const v = r[j]; c.save(); c.beginPath(); c.arc(x, 0, v + 5, 0, TAU); if (T == z.a) { c.fillStyle = '#fbf5e6'; c.fill(); } c.beginPath(); c.arc(x, 0, v, 0, TAU); c.clip(); c.drawImage(T, z.back + (j ? z.l : z.r0 * .4), 0, 1.5, 2 * z.R, x - v, -Y * 1.08, 2 * v, 2 * Y * 1.08); c.restore(); }
        c.beginPath(); c.rect(0, -Y, i ? x1 : l, 2 * Y); } else { c.moveTo(x0 + m * .5, -Y); c.lineTo(x1, -Y); c.lineTo(x1, Y); c.lineTo(x0 + m * .5, Y); c.lineTo(x0, m * .4); c.lineTo(x0, -m * .4); c.closePath(); }
      c.clip(); if (doll && z.rim && T == z.a) draw(z.rim); draw(T); c.restore();
    }
    if (doll && T != z.sh && T != z.sn) { me.pin(...a, 10); me.pin(...b, 9); }
  };
  // The pins that hold a paper doll together.
  me.pin = (x, y, r = 9) => { if (!is('paperdoll')) return; const q = me.now.bright[0]; c.save(); c.setLineDash([]); c.beginPath(); c.arc(x + 1.5, y + 3, r + 1.5, 0, TAU); c.fillStyle = 'rgba(20,10,30,.4)'; c.fill(); c.beginPath(); c.arc(x, y, r, 0, TAU); c.fillStyle = q; c.fill(); c.lineWidth = 2.5; c.strokeStyle = tint(q, '#1a1024', .6); c.stroke(); c.beginPath(); c.arc(x - r * .3, y - r * .3, r * .32, 0, TAU); c.fillStyle = 'rgba(255,255,255,.85)'; c.fill(); c.restore(); };
  // Somebody who was put together on a sheet of their own, before they go onto the picture. M: where their feet are and how large they are.
  let back; const wet = () => me.now && (me.now.form == 'wavy' || me.now.motion == 'jitter');
  me.lay = (L, x, y, w, h, M) => {
    if (!me.now) return false; const s = Math.hypot(M.a, M.b);
    if (is('paperdoll')) {
      back ||= sheet(W, H); if (back.width < L.width) back.width = L.width; if (back.height < L.height) back.height = L.height; const p = back.getContext('2d'), r = 6.5 * s; p.globalCompositeOperation = 'copy'; p.save(); p.beginPath(); p.rect(x, y, w, h); p.clip(); p.drawImage(L, 0, 0); p.restore(); p.globalCompositeOperation = 'source-in'; p.fillStyle = '#fbf5e6'; p.fillRect(x, y, w, h);
      c.save(); c.shadowColor = 'rgba(24,12,38,.34)'; c.shadowOffsetX = 11 * s; c.shadowOffsetY = 13 * s; c.shadowBlur = 7 * s; c.drawImage(back, x, y, w, h, x, y, w, h); c.restore(); for (let i = 0; i < 12; i++) c.drawImage(back, x, y, w, h, x + r * Math.cos(i * TAU / 12), y + r * Math.sin(i * TAU / 12), w, h);
    }
    if (!wet()) { if (is('paperdoll')) c.drawImage(L, x, y, w, h, x, y, w, h); return is('paperdoll'); }
    // Rows that move to the side, less and less toward the feet, so that nobody slides over the floor. From the neck up it is only a slope, so a face stays a face, and whoever has something in their hands moves less, so that it stays in them.
    const wavy = is('wavy'), A = (wavy ? (me.free ? 40 : 10) * me.now.b : 0) * s, B = (me.now.motion == 'jitter' ? 3.2 : 0) * s, d = Math.max(2, Math.round(3 * s)), at = y => { const v = (M.f - y) / s, n = Math.min(v, 520), up = Math.max(0, v - 520); return cl(v / 260) * A * (Math.sin(n * .0145 + me.T * 1.5) + .3 * Math.sin(n * .034 - me.T * 2.1) + up * .0022 * Math.sin(me.T * 1.5 + 1)) + B * (Math.sin(v * .05 + me.boil * 2.3) + .6 * Math.sin(v * .12 + me.boil * 4.1)); };
    for (let Y = y; Y < y + h; Y += d) { const n = Math.min(d, y + h - Y); c.drawImage(L, x, Y, w, n, x + at(Y), Y, w, n + (Y + n < y + h ? .6 : 0)); } return true;
  };

  // ---- pictures of things in another shape ----
  const alpha = (a, w, h) => { const q = sheet(w, h), p = q.getContext('2d', {willReadFrequently: true}); p.drawImage(a, 0, 0, w, h); return p.getImageData(0, 0, w, h).data; };
  // The outline of every larger piece as a few straight lines. slack: how far they may be from the true edge.
  function outline(a, slack) {
    const z = Math.min(1, 220 / Math.max(a.width, a.height)), w = Math.ceil(a.width * z) + 2, h = Math.ceil(a.height * z) + 2, q = sheet(w, h), p = q.getContext('2d', {willReadFrequently: true}); p.drawImage(a, 1, 1, w - 2, h - 2); const D = p.getImageData(0, 0, w, h).data, on = (x, y) => x >= 0 && y >= 0 && x < w && y < h && D[(y * w + x) * 4 + 3] > 100, seen = new Uint8Array(w * h), all = [], N = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]];
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      if (!on(x, y) || on(x - 1, y) || seen[y * w + x]) continue; const way = []; let X = x, Y = y, d = 6; // Around the edge, always with the empty side to the left.
      for (let n = 0; n < 5000; n++) { way.push([X, Y]); seen[Y * w + X] = 1; let i = 0; for (; i < 8; i++) { const e = N[(d + 6 + i) % 8]; if (on(X + e[0], Y + e[1])) { d = (d + 6 + i) % 8; X += e[0]; Y += e[1]; break; } } if (i == 8 || X == x && Y == y) break; }
      for (const s = [[x, y]]; s.length;) { const [i, j] = s.pop(); for (const [e, f] of N) { const v = (j + f) * w + i + e; if (on(i + e, j + f) && !seen[v]) { seen[v] = 1; s.push([i + e, j + f]); } } } // The rest of this piece is done.
      if (way.length > 14) all.push(way);
    }
    const thin = (l, e) => { if (l.length < 3) return l; const [a, b] = [l[0], l.at(-1)], n = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; let m = 0, at = 0; l.forEach((q, i) => { const v = n > 1 ? Math.abs((b[0] - a[0]) * (a[1] - q[1]) - (a[0] - q[0]) * (b[1] - a[1])) / n : Math.hypot(q[0] - a[0], q[1] - a[1]); if (v > m) { m = v; at = i; } }); return m > e ? [...thin(l.slice(0, at + 1), e).slice(0, -1), ...thin(l.slice(at), e)] : [a, b]; };
    return all.map(l => { const m = l.reduce((b, q, i) => Math.hypot(q[0] - l[0][0], q[1] - l[0][1]) > Math.hypot(l[b][0] - l[0][0], l[b][1] - l[0][1]) ? i : b, 0); return [...thin(l.slice(0, m + 1), slack * z).slice(0, -1), ...thin([...l.slice(m), l[0]], slack * z).slice(0, -1)].map(([X, Y]) => [(X - .5) / z, (Y - .5) / z]); }).filter(l => l.length > 2);
  }
  const lines = (p, l) => { p.beginPath(); for (const q of l) { q.forEach((v, i) => i ? p.lineTo(...v) : p.moveTo(...v)); p.closePath(); } };
  function rimmed(a, r, col, only) { const b = sheet(a.width, a.height), p = b.getContext('2d'); for (let i = 0; i < 16; i++) p.drawImage(a, r * Math.cos(i * TAU / 16), r * Math.sin(i * TAU / 16)); p.globalCompositeOperation = 'source-in'; p.fillStyle = col; p.fillRect(0, 0, b.width, b.height); if (!only) { p.globalCompositeOperation = 'source-over'; p.drawImage(a, 0, 0); } return b; }
  // Cut out along straight lines. Where the line runs outside of the old edge, the color of the edge goes on.
  function facets(a, slack, b, way) {
    way ||= outline(a, slack); if (!way.length) return a; const q = sheet(a.width, a.height), p = q.getContext('2d'); for (const m of [1, .5]) for (let i = 0; i < 12; i++) p.drawImage(a, m * slack * Math.cos(i * TAU / 12), m * slack * Math.sin(i * TAU / 12)); p.drawImage(a, 0, 0); p.globalCompositeOperation = 'destination-in'; lines(p, way); p.fill();
    p.globalCompositeOperation = 'source-atop'; for (const l of way) { // Each side has a bevel, bright toward the light and dark on the other side.
      const mid = l.reduce((m, v) => [m[0] + v[0] / l.length, m[1] + v[1] / l.length], [0, 0]), wide = Math.max(...l.map(v => Math.hypot(v[0] - mid[0], v[1] - mid[1]))), t = cl(wide * .27, slack * 1.2, slack * 6), inner = l.map(v => { const n = Math.hypot(v[0] - mid[0], v[1] - mid[1]) || 1; return [v[0] - (v[0] - mid[0]) / n * t, v[1] - (v[1] - mid[1]) / n * t]; });
      l.forEach((v, i) => { const j = (i + 1) % l.length, e = l[j], n = Math.hypot(e[0] - v[0], e[1] - v[1]) || 1, up = ((e[1] - v[1]) * -.6 + (e[0] - v[0]) * .8) / n; p.fillStyle = up > 0 ? `rgba(255,250,232,${.5 * b * up})` : `rgba(26,12,44,${-.5 * b * up})`; lines(p, [[v, e, inner[j], inner[i]]]); p.fill(); });
    } return q;
  }
  // Every dot of the new picture asks where() in the old one it comes from; both are measured from -1 to 1.
  function moved(a, where) {
    const w = a.width, h = a.height, D = alpha(a, w, h), q = sheet(w, h), p = q.getContext('2d'), O = p.createImageData(w, h), o = O.data;
    for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i += 4) { const [u, v] = where((x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1), X = (u + 1) / 2 * w - .5, Y = (v + 1) / 2 * h - .5, x0 = Math.floor(X), y0 = Math.floor(Y); if (x0 < 0 || y0 < 0 || x0 > w - 2 || y0 > h - 2) continue;
      const f = X - x0, g = Y - y0, j = (y0 * w + x0) * 4, k = [(1 - f) * (1 - g) * D[j + 3], f * (1 - g) * D[j + 7], (1 - f) * g * D[j + w * 4 + 3], f * g * D[j + w * 4 + 7]], s = k[0] + k[1] + k[2] + k[3]; if (s < 1) continue; for (let n = 0; n < 3; n++) o[i + n] = (k[0] * D[j + n] + k[1] * D[j + 4 + n] + k[2] * D[j + w * 4 + n] + k[3] * D[j + w * 4 + 4 + n]) / s; o[i + 3] = s; }
    p.putImageData(O, 0, 0); return q;
  }
  const WHERE = {
    // Corners come in, more at the top than at the bottom, where it stands, and the middle comes out.
    round: b => (u, v) => { const m = Math.max(Math.abs(u), Math.abs(v)) || 1, r = Math.hypot(u, v), k = mix(1, r / m, b * (v > 0 ? 1 - .75 * v * v : 1) * .85) * Math.pow(cl(m, .05, 1), .3 * b); return [u * k, v * k]; },
    wavy: b => (u, v) => { const foot = cl((1 - v) * 1.6); return [u * (1 + .2 * b) + .17 * b * foot * Math.sin(v * 4.6 + .7), v + .08 * b * foot * Math.sin(u * 4.2)]; },
  };
  // A face is moved and stretched as a whole, because what is painted over it, such as lids and lips, has to fit it.
  const bent = (q, face) => { const f = WHERE[q.form](q.b); if (!face) return f; const [E, e] = [face, .02], [X, Y] = forth(f, ...E), a = f(X, Y), kx = (f(X + e, Y)[0] - f(X - e, Y)[0]) / (2 * e), ky = (f(X, Y + e)[1] - f(X, Y - e)[1]) / (2 * e); return Object.assign((u, v) => { const k = io((Math.hypot(u - X, v - Y) - .42) / .3), n = f(u, v); return [mix(a[0] + (u - X) * kx, n[0], k), mix(a[1] + (v - Y) * ky, n[1], k)]; }, {at: [X, Y], k: [1 / kx, 1 / ky]}); };
  // A picture of something in the shape of this design. The box says where in the picture it is.
  me.warp = (a, d, box = [0, 0, a.width, a.height], face = null) => {
    d = d.b ? d : clean(d, ''); const b = d.b, [x, y, w, h] = box, most = 640 / Math.max(w, h), z = Math.min(1, most), cut = (W, H, m = 0) => { const q = sheet(W + 2 * m, H + 2 * m), p = q.getContext('2d'); p.imageSmoothingQuality = 'high'; p.drawImage(a, x, y, w, h, m, m, W, H); return q; };
    if (d.form == 'tall') return cut(w * z * (1 - .4 * b), h * z * (1 + .16 * b)); if (d.form == 'wide') return cut(w * z * (1 + .24 * b), h * z * (1 - .34 * b));
    if (WHERE[d.form]) return moved(cut(w * z, h * z), bent(d, face)); const n = Math.max(w, h) * z;
    if (d.form == 'angular') return facets(cut(w * z, h * z), n * (.018 + .04 * b), b);
    if (d.form == 'paperdoll') { const r = n * .02, q = rimmed(cut(w * z, h * z, r * 2.6), r, '#fbf5e6'), s = sheet(q.width, q.height), p = s.getContext('2d'); p.shadowColor = 'rgba(24,12,38,.34)'; p.shadowOffsetX = r * .9; p.shadowOffsetY = r * 1.1; p.shadowBlur = r * .5; p.drawImage(q, 0, 0); return s; }
    return a;
  };
  // Where a dot of the old picture is in the new one, both from -1 to 1. The way back is known, so it is found by coming closer.
  const forth = (g, u, v) => { let x = u, y = v; for (let i = 0; i < 24; i++) { const [X, Y] = g(x, y); x += (u - X) * .8; y += (v - Y) * .8; } return [x, y]; };
  // A thing of the film. A living animal gets its face painted over its picture, so that has to go to where the face is now.
  const MADE = new WeakMap();
  me.thing = d => {
    if (!d || !built()) return d; const q = me.now, all = MADE.get(d) || MADE.set(d, {}).get(d); if (all[q.key]) return all[q.key]; let n = d;
    if (d.pic) {
      const eyes = d.animal && typeof ANIMALS != 'undefined' && ANIMALS.eyes(d.animal[0]), E = eyes && [eyes.reduce((m, e) => m + e[0] / eyes.length, 0) * 2 - 1, (eyes.reduce((m, e) => m + e[1] / eyes.length, 0) + .06) * 2 - 1], pic = me.warp(d.pic, q, d.box, E); n = {...d, pic, box: [0, 0, pic.width, pic.height], plain: d}; const [, , w, h] = d.box, k0 = 400 / Math.max(w, h), k1 = 400 / Math.max(pic.width, pic.height), pad = q.form == 'paperdoll' ? .052 * Math.min(640, Math.max(w, h)) : 0, z = Math.min(1, 640 / Math.max(w, h)), W1 = pic.width - 2 * pad, H1 = pic.height - 2 * pad;
      if (E) { const f = WHERE[q.form] ? bent(q, E) : {at: E, k: [1, 1]}, [[X, Y], [sx, sy]] = [f.at, f.k];
        n.face = f => { c.save(); c.translate(X * W1 / 2 * k1, ((Y - 1) * H1 / 2 - pad) * k1); c.scale(sx * W1 * k1 / (w * k0), sy * H1 * k1 / (h * k0)); c.translate(-E[0] * w / 2 * k0, -(E[1] - 1) * h / 2 * k0); f(d); c.restore(); }; }
    } else if (d.length && (q.form == 'tall' || q.form == 'wide')) { const kx = q.form == 'tall' ? 1 - .4 * q.b : 1 + .24 * q.b, ky = q.form == 'tall' ? 1 + .16 * q.b : 1 - .34 * q.b; n = d.map(v => ({...v, x: v.x * kx, w: v.w * kx, y: v.y * ky, h: v.h * ky})); }
    all[q.key] = n; if (typeof feel_out == 'function' && (n.pic || n.length)) feel_out(n); return n;
  };
  // The things of one shot, already in its shape. What is the same for all shots stays as it is.
  me.book = (s, book) => { const q = me.of(s.look); if (s.co || !q || !BUILT[q.form]) return book; const was = me.now, own = {}; me.now = q; try { for (const n of [s.thing, s.also, s.crowd && s.crowd.thing, s.crowd && s.crowd.lead]) if (n && book[n]) own[n] = me.thing(book[n]); } finally { me.now = was; } return own; };

  // ---- a pen that draws every line in another way ----
  // Rooms, furniture and drawn people are made of lines and curves. While a design is on, the pen itself cuts corners, rounds them off, or cannot keep straight.
  const NAMES = ['moveTo', 'lineTo', 'quadraticCurveTo', 'bezierCurveTo', 'arc', 'ellipse', 'rect', 'roundRect', 'closePath', 'beginPath', 'stroke', 'fill', 'clip', 'save', 'restore', 'translate', 'rotate', 'scale', 'transform', 'setTransform'], O = {}; let pen = '', still = 0;
  const point = (p, x, y) => { p.X_ = x; p.Y_ = y; }, cut = b => Math.round(mix(11, 6, b));
  const PENS = {
    angular: b => { const to = (p, x, y) => { O.lineTo.call(p, x, y); point(p, x, y); }, curve = (p, n, f) => { for (let i = 1; i <= n; i++) to(p, ...f(i / n)); }, small = (p, x, y) => Math.hypot(x - (p.X_ ?? x), y - (p.Y_ ?? y));
      const round = (p, x, y, a, e, r = 0, s = 0, z = TAU, back) => { let l = z - s; if (back) { if (l > 0) l -= TAU; if (l < -TAU) l = -TAU; } else { if (l < 0) l = l % TAU + TAU; if (l > TAU) l = TAU; } const n = Math.max(1, Math.round(Math.abs(l) / TAU * (Math.max(a, e) < 9 ? 6 : cut(b)))), C = Math.cos(r), S = Math.sin(r), k = Math.abs(l) > 6.2 ? 1.05 : 1; for (let i = 0; i <= n; i++) { const v = s + l * i / n, X = Math.cos(v) * a * k, Y = Math.sin(v) * e * k; to(p, x + X * C - Y * S, y + X * S + Y * C); } };
      const box = (p, x, y, w, h, r = 0) => { r = Math.abs(Array.isArray(r) ? r[0] : +r || 0); const s = Math.min(Math.abs(w), Math.abs(h)), m = Math.min(s * .42, Math.max(r * .8, s > 60 ? 10 * b : 0)), X = Math.sign(w) * m, Y = Math.sign(h) * m; O.moveTo.call(p, x + X, y); for (const v of [[x + w - X, y], [x + w, y + Y], [x + w, y + h - Y], [x + w - X, y + h], [x + X, y + h], [x, y + h - Y], [x, y + Y]]) O.lineTo.call(p, ...v); O.closePath.call(p); point(p, x, y); };
      return {moveTo(x, y) { O.moveTo.call(this, x, y); point(this, x, y); }, lineTo(x, y) { to(this, x, y); }, arc(x, y, r, s, e, w) { round(this, x, y, r, r, 0, s, e, w); }, ellipse(x, y, a, e, r, s, z, w) { round(this, x, y, a, e, r, s, z, w); }, roundRect(...a) { box(this, ...a); },
        quadraticCurveTo(a, b_, x, y) { const X = this.X_ ?? a, Y = this.Y_ ?? b_, off = Math.abs((x - X) * (Y - b_) - (X - a) * (y - Y)) / (Math.hypot(x - X, y - Y) || 1); curve(this, off < 9 || small(this, x, y) < 44 ? 1 : 2, k => [(1 - k) ** 2 * X + 2 * k * (1 - k) * a + k * k * x, (1 - k) ** 2 * Y + 2 * k * (1 - k) * b_ + k * k * y]); },
        bezierCurveTo(a, b_, d, e, x, y) { const X = this.X_ ?? a, Y = this.Y_ ?? b_, l = Math.hypot(a - X, b_ - Y) + Math.hypot(d - a, e - b_) + Math.hypot(x - d, y - e); curve(this, l < 26 ? 1 : l < 120 ? 2 : 3, k => { const m = 1 - k; return [m ** 3 * X + 3 * m * m * k * a + 3 * m * k * k * d + k ** 3 * x, m ** 3 * Y + 3 * m * m * k * b_ + 3 * m * k * k * e + k ** 3 * y]; }); },
        stroke(...a) { const j = this.lineJoin, e = this.lineCap; this.lineJoin = 'miter'; this.miterLimit = 4; this.lineCap = 'butt'; O.stroke.apply(this, a); this.lineJoin = j; this.lineCap = e; }}; },
    // Corners are rounded off as soon as the next one is known, so straight lines wait until then.
    round: b => { const r0 = 16 + 34 * b, done = (p, shut) => { const l = p.wait_; if (!l) return; p.wait_ = null; const n = l.length; if (n < 3) { l.forEach((v, i) => O[i ? 'lineTo' : p.on_ ? 'lineTo' : 'moveTo'].apply(p, v)); if (shut) O.closePath.call(p); return; }
        const r = i => { const a = l[(i + n - 1) % n], m = l[i], e = l[(i + 1) % n]; const A = Math.hypot(a[0] - m[0], a[1] - m[1]), E = Math.hypot(e[0] - m[0], e[1] - m[1]), turn = Math.acos(cl(((a[0] - m[0]) * (e[0] - m[0]) + (a[1] - m[1]) * (e[1] - m[1])) / (A * E || 1), -1, 1)); return turn < .06 ? 0 : Math.min(r0, Math.min(A, E) * .46 * Math.tan(turn / 2)); }; // In a sharp corner a circle needs more of both sides. Where a line turns back on itself, it would lie far outside of the picture.
        if (shut) { O.moveTo.call(p, (l[0][0] + l[1][0]) / 2, (l[0][1] + l[1][1]) / 2); for (let i = 1; i <= n; i++) O.arcTo.call(p, ...l[i % n], ...l[(i + 1) % n], r(i % n)); O.closePath.call(p); } else { O[p.on_ ? 'lineTo' : 'moveTo'].apply(p, l[0]); for (let i = 1; i < n - 1; i++) O.arcTo.call(p, ...l[i], ...l[i + 1], r(i)); O.lineTo.apply(p, l[n - 1]); } };
      const curve = (p, f) => { const w = p.wait_; done(p); p.on_ = 1; f(); p.last_ = null; }, box = (p, x, y, w, h, r = 0) => curve(p, () => { const s = Math.min(Math.abs(w), Math.abs(h)); O.roundRect.call(p, x, y, w, h, s < 12 || s > 900 ? r : Math.max(Array.isArray(r) ? Math.max(...r) : +r || 0, Math.min(90, s * .5 * b))); p.on_ = 0; });
      const v = {beginPath() { this.wait_ = null; this.on_ = 0; O.beginPath.call(this); }, moveTo(x, y) { done(this); this.on_ = 0; this.wait_ = [[x, y]]; this.last_ = [x, y]; }, lineTo(x, y) { if (!this.wait_) { if (this.on_ && this.last_) this.wait_ = [this.last_]; else { O.lineTo.call(this, x, y); this.on_ = 1; this.last_ = [x, y]; return; } } this.wait_.push([x, y]); this.last_ = [x, y]; },
        closePath() { if (this.wait_ && !this.on_) done(this, 1); else { done(this); O.closePath.call(this); } this.on_ = 0; }, rect(...a) { box(this, ...a); }, roundRect(...a) { box(this, ...a); }, quadraticCurveTo(...a) { curve(this, () => O.quadraticCurveTo.apply(this, a)); this.last_ = a.slice(2); }, bezierCurveTo(...a) { curve(this, () => O.bezierCurveTo.apply(this, a)); this.last_ = a.slice(4); }};
      for (const n of ['arc', 'ellipse']) v[n] = function(...a) { curve(this, () => O[n].apply(this, a)); }; for (const n of ['stroke', 'fill', 'clip', 'save', 'restore', 'translate', 'rotate', 'scale', 'transform', 'setTransform']) v[n] = function(...a) { done(this); if (['translate', 'rotate', 'scale', 'transform', 'setTransform', 'restore'].includes(n)) this.last_ = null; return O[n].apply(this, a); };
      return v; },
    wavy: b => shaky((x, y) => { const A = 11 * b; return [A * Math.sin(y * .0125 + x * .004) + A * .35 * Math.sin(y * .041 + 1), A * .8 * Math.sin(x * .0115 + y * .003 + 2) + A * .3 * Math.sin(x * .037)]; }),
    boil: () => shaky((x, y) => { const n = still ? 0 : me.boil; return [2.4 * Math.sin(y * .043 + n * 2.1) + 1.3 * Math.sin(y * .11 + n * 5.3), 2.4 * Math.sin(x * .039 + n * 3.7) + 1.3 * Math.sin(x * .12 + n * 1.9)]; }),
  };
  // Every line goes over points that are moved by where they are, so that two shapes with the same edge still have the same edge.
  function shaky(off) {
    const put = (p, how, x, y) => { const kx = p.kx_ || 1, ky = p.ky_ || 1, [a, b] = off(x * kx, y * ky); O[how].call(p, x + a / kx, y + b / ky); point(p, x, y); }, run = (p, n, f) => { for (let i = 1; i <= n; i++) put(p, 'lineTo', ...f(i / n)); }, many = (p, l) => Math.min(60, Math.max(1, Math.ceil(l * Math.max(p.kx_ || 1, p.ky_ || 1) / 26)));
    const straight = (p, x, y) => { if (p.X_ == null) return put(p, 'moveTo', x, y); const X = p.X_, Y = p.Y_; run(p, many(p, Math.hypot(x - X, y - Y)), k => [mix(X, x, k), mix(Y, y, k)]); };
    const round = (p, x, y, a, b, r = 0, s = 0, e = TAU, back) => { let l = e - s; if (back) { if (l > 0) l -= TAU; if (l < -TAU) l = -TAU; } else { if (l < 0) l = l % TAU + TAU; if (l > TAU) l = TAU; } const C = Math.cos(r), S = Math.sin(r), f = k => { const v = s + l * k, X = Math.cos(v) * a, Y = Math.sin(v) * b; return [x + X * C - Y * S, y + X * S + Y * C]; }; if (p.X_ == null) put(p, 'moveTo', ...f(0)); else straight(p, ...f(0)); run(p, Math.max(10, many(p, Math.max(a, b) * Math.abs(l))), f); };
    const box = (p, x, y, w, h, r = 0) => { r = Math.min(Math.abs(Array.isArray(r) ? r[0] : +r || 0), Math.abs(w) / 2, Math.abs(h) / 2); const X = Math.sign(w) * r, Y = Math.sign(h) * r; put(p, 'moveTo', x + X, y); for (const [a, b, d, e] of [[x + w - X, y, x + w, y + Y], [x + w, y + h - Y, x + w - X, y + h], [x + X, y + h, x, y + h - Y], [x, y + Y, x + X, y]]) { straight(p, a, b); if (r) { const cx = Math.abs(a - x - w) < 1e-6 || Math.abs(d - x - w) < 1e-6 ? x + w : x, cy = Math.abs(b - y) < 1e-6 || Math.abs(e - y) < 1e-6 ? y : y + h; run(p, 3, k => { const m = 1 - k; return [m * m * a + 2 * m * k * cx + k * k * d, m * m * b + 2 * m * k * cy + k * k * e]; }); } } O.closePath.call(p); p.X_ = null; };
    return {beginPath() { O.beginPath.call(this); const m = this.getTransform(); this.kx_ = Math.hypot(m.a, m.b) || 1; this.ky_ = Math.hypot(m.c, m.d) || 1; this.X_ = null; }, moveTo(x, y) { put(this, 'moveTo', x, y); }, lineTo(x, y) { straight(this, x, y); }, closePath() { O.closePath.call(this); }, rect(...a) { box(this, ...a); }, roundRect(...a) { box(this, ...a); }, arc(x, y, r, s, e, w) { round(this, x, y, r, r, 0, s, e, w); }, ellipse(x, y, a, b, r, s, e, w) { round(this, x, y, a, b, r, s, e, w); },
      quadraticCurveTo(a, b, x, y) { const X = this.X_ ?? a, Y = this.Y_ ?? b; run(this, Math.max(4, many(this, Math.hypot(a - X, b - Y) + Math.hypot(x - a, y - b))), k => { const m = 1 - k; return [m * m * X + 2 * m * k * a + k * k * x, m * m * Y + 2 * m * k * b + k * k * y]; }); },
      bezierCurveTo(a, b, d, e, x, y) { const X = this.X_ ?? a, Y = this.Y_ ?? b; run(this, Math.max(5, many(this, Math.hypot(a - X, b - Y) + Math.hypot(d - a, e - b) + Math.hypot(x - d, y - e))), k => { const m = 1 - k; return [m ** 3 * X + 3 * m * m * k * a + 3 * m * k * k * d + k ** 3 * x, m ** 3 * Y + 3 * m * m * k * b + 3 * m * k * k * e + k ** 3 * y]; }); }};
  }
  // The pen is put back as soon as the picture is drawn: neither paint nor letters are to be bent.
  function take(name) {
    const p = CanvasRenderingContext2D.prototype; if (name == pen) return; for (const n in O) p[n] = O[n]; pen = name; if (!name) return;
    for (const n of NAMES) O[n] = p[n]; O.arcTo = p.arcTo; const q = me.now; Object.assign(p, q.pens ||= (PENS[q.form] || PENS.boil)(q.b));
  }
  me.use = (id, T = 0) => { const q = me.of(id); if (!q && !me.now) return; if (me.now != q) take(''); me.now = q; me.free = true; me.T = T; if (!q) return; me.boil = Math.floor(T * 15 + 1e-6); take(PENS[q.form] || q.motion == 'jitter' ? q.id : ''); };
  // What is painted once and kept, such as a room, is kept for each way of drawing.
  me.tag = () => pen && me.now ? '|' + (PENS[me.now.form] ? me.now.key : 'boil') : '';
  me.fixed = f => { still++; try { f(); } finally { still--; } };

  // ---- from one scene to the next ----
  // These need the picture that was there before. The others cover it, and then uncover the new one.
  const OLDER = new Set(['wipe', 'page', 'tear', 'drip', 'melt']), LONG = {wipe: .6, page: .85, tear: .8, drip: .95, fade: .5, curtain: .6, iris: .55, melt: .6}; let old, held = '';
  // Without a cut, in the middle of a scene, the usual look turns into this one, and the shapes with it.
  me.plan = shots => { held = ''; shots.forEach((s, i) => { const b = shots[i - 1] || {}, now = me.of(s.look), was = me.of(b.look), q = !i ? null : s.cut ? now || was : now != was ? {...now || was, change: 'melt'} : null; s.change = q; b.change_next = q; }); };
  me.before = (s, t, long, draw) => { const q = s.change; if (!q || !OLDER.has(q.change) || t >= Math.min(LONG[q.change], long * .6)) return; const w = Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype, 'width').get.call(cv), key = s.number + ' ' + w; if (held == key) return; draw(); old ||= sheet(1, 1); old.width = w; old.height = Math.round(w * H / W); old.getContext('2d').drawImage(cv, 0, 0, W, H, 0, 0, old.width, old.height); held = key; };
  const cloth = (p, q, x0, x1, side, k) => { const n = 7, w = (x1 - x0) / n, a = q.bright[0], dark = tint(a, '#12081c', .62), lite = tint(a, '#fff4dc', .22); const at = i => x0 + w * (i + (i % n ? .55 * (rnd(i * 2.7) - .5) : 0)); for (let i = 0; i < n; i++) { const X = at(i), w = at(i + 1) - X, g = p.createLinearGradient(X, 0, X + w, 0); g.addColorStop(0, dark); g.addColorStop(.32, a); g.addColorStop(.5, lite); g.addColorStop(.7, a); g.addColorStop(1, dark); p.fillStyle = g; p.beginPath(); p.moveTo(X - 1, -20); p.lineTo(X + w + 1, -20); p.lineTo(X + w + 1, H + 22 - 18 * Math.sin(i * 2 + k * 3)); p.quadraticCurveTo(X + w / 2, H + 60, X - 1, H + 22 - 18 * Math.sin(i * 2 - 2 + k * 3)); p.fill(); }
    const X = side < 0 ? x1 : x0, m = q.bright.find(v => far(v, a) > .25) || q.ground; p.fillStyle = m; p.fillRect(X - 13, 0, 26, H); p.fillStyle = tint(m, '#12081c', .45); for (let y = 0; y < H; y += 26) p.fillRect(X - 13, y, 26, 5); };
  const JAG = Array.from({length: 49}, (_, i) => 540 + 90 * Math.sin(i * .33) + (rnd(i + 3) - .5) * 74);
  const CHANGES = {
    melt(p, q, k) { p.globalAlpha = 1 - io(k); p.drawImage(old, 0, 0, W, H); },
    fade(p, q, k) { p.globalAlpha = 1 - io(k); p.fillStyle = tint(q.palette[0], '#08040f', .35); p.fillRect(0, 0, W, H); },
    curtain(p, q, k) { const w = 566 * (1 - io(k)); if (w < 4) return; p.fillStyle = 'rgba(10,4,16,.35)'; p.fillRect(w, 0, 26, H); p.fillRect(W - w - 26, 0, 26, H); cloth(p, q, w - 566, w, -1, k); cloth(p, q, W - w, W - w + 566, 1, k); },
    iris(p, q, k) { const R = 1180 * io(k) ** 1.2; p.fillStyle = tint(q.palette[0], '#08040f', .35); p.beginPath(); p.rect(0, 0, W, H); p.arc(540, 860, R, 0, TAU, true); p.fill(); if (R > 3) { p.lineWidth = 12 + 18 * q.weight; p.strokeStyle = q.bright[0]; p.beginPath(); p.arc(540, 860, R, 0, TAU); p.stroke(); p.lineWidth = 5; p.strokeStyle = q.ground; p.beginPath(); p.arc(540, 860, R + 14 + 9 * q.weight, 0, TAU); p.stroke(); } },
    wipe(p, q, k) { // A broad brush in the colors of the style runs across, and behind it is the new picture.
      const X = mix(-330, W + 260, io(k)), edge = (d, n) => { for (let y = -20; y <= H + 20; y += 24) p.lineTo(X + d + 34 * Math.sin(y * .006 + 1) + 26 * (rnd(Math.round(y / 24) * 1.7 + n) - .5), y); }; p.save(); p.beginPath(); p.moveTo(W + 9, -20); edge(150, 1); p.lineTo(W + 9, H + 20); p.closePath(); p.clip(); p.drawImage(old, 0, 0, W, H); p.restore();
      [q.bright[0], q.bright[1], q.bright[2] || q.ground].forEach((col, i) => { p.fillStyle = col; p.beginPath(); edge(150 - i * 92, i + 1); for (let y = H + 20; y >= -20; y -= 24) p.lineTo(X + 58 - i * 92 + 34 * Math.sin(y * .006 + 1) + 26 * (rnd(Math.round(y / 24) * 1.7 + i + 2) - .5), y); p.closePath(); p.fill(); }); },
    page(p, q, k) { // The old page is folded over along a line that runs to the left, and its back is seen.
      const v = io(k), x = mix(W + 60, -420, v), a = .2 * Math.sin(v * Math.PI) + .05, d = [Math.sin(a), Math.cos(a)], n = [d[1], -d[0]], o = [x, H * .6], far_ = 4200, side = s => { p.beginPath(); p.moveTo(o[0] - d[0] * far_, o[1] - d[1] * far_); p.lineTo(o[0] + d[0] * far_, o[1] + d[1] * far_); p.lineTo(o[0] + d[0] * far_ + s * n[0] * far_, o[1] + d[1] * far_ + s * n[1] * far_); p.lineTo(o[0] - d[0] * far_ + s * n[0] * far_, o[1] - d[1] * far_ + s * n[1] * far_); p.closePath(); }, slope = (from, to, ...s) => { const g = p.createLinearGradient(o[0] + n[0] * from, o[1] + n[1] * from, o[0] + n[0] * to, o[1] + n[1] * to); s.forEach((c_, i) => g.addColorStop(i / (s.length - 1), c_)); return g; };
      p.save(); side(1); p.clip(); p.fillStyle = slope(0, 170, 'rgba(16,8,26,.5)', 'rgba(16,8,26,0)'); p.fillRect(0, 0, W, H); p.restore(); p.save(); side(-1); p.clip(); p.drawImage(old, 0, 0, W, H); p.fillStyle = slope(-900, 0, 'rgba(16,8,26,0)', 'rgba(16,8,26,.35)'); p.fillRect(0, 0, W, H);
      const t = -2 * (o[0] * n[0] + o[1] * n[1]); p.transform(1 - 2 * n[0] * n[0], -2 * n[0] * n[1], -2 * n[0] * n[1], 1 - 2 * n[1] * n[1], -t * n[0], -t * n[1]); p.shadowColor = 'rgba(16,8,26,.55)'; p.shadowBlur = 50; p.fillStyle = q.ground; p.fillRect(0, 0, W, H); p.shadowColor = 'transparent'; p.globalAlpha = .1; p.drawImage(old, 0, 0, W, H); p.globalAlpha = 1; p.fillStyle = slope(0, 420, 'rgba(16,8,26,.42)', 'rgba(255,252,240,.35)', 'rgba(16,8,26,.05)', 'rgba(16,8,26,.14)'); p.fillRect(0, 0, W, H); p.restore(); },
    tear(p, q, k) { // First a crack from the top, then the two halves fall to the sides.
      const v = cl((k - .22) / .78) ** 1.7, crack = cl(k / .3), n = Math.round(48 * crack), open = i => 26 * cl(crack * 1.2 - i / 48) * 1.5; for (const s of [-1, 1]) { p.save(); p.translate(540 + s * 540, H * 1.05); p.rotate(s * v * .95); p.translate(-540 - s * 540 + s * v * 420, -H * 1.05 + v * v * 260); const way = d => { p.beginPath(); p.moveTo(540 + s * 700, -40); for (let i = 0; i <= 48; i++) p.lineTo(JAG[i] + s * (i <= n || v ? open(i) - d * (10 + 16 * rnd(i * 2.3 + s + 9)) : 0), i * 41 - 24); p.lineTo(540 + s * 700, H + 40); p.closePath(); };
        p.shadowColor = 'rgba(16,8,26,.6)'; p.shadowBlur = 40; if (k > .02) { way(1); p.fillStyle = tint(q.ground, '#ffffff', .55); p.fill(); } p.shadowColor = 'transparent'; way(0); p.clip(); p.drawImage(old, 0, 0, W, H); p.restore(); } },
    drip(p, q, k) { // Paint runs down over the old picture, and what it leaves behind is the new one.
      const n = 9, w = W / n, run = (i, d) => { const s = rnd(i * 3.1 + 5); return mix(-160, H + 960, cl(k * (1.02 + .3 * s) - .02 * (1 - s)) ** 1.25) + d; }, way = d => { p.moveTo(-9, -9); p.lineTo(-9, run(0, d)); for (let i = 0; i < n; i++) { const x = i * w, y = run(i, d), r = w * (.3 + .12 * rnd(i + 2)), m = x + w / 2, up = Math.min(y, run(i + 1, d)) - 150, was = i ? Math.min(y, run(i - 1, d)) - 150 : y - 150; p.lineTo(x, was); p.quadraticCurveTo(m - r, was, m - r, Math.max(was + 40, y - r)); p.bezierCurveTo(m - r, y + r * .5, m + r, y + r * .5, m + r, Math.max(up + 40, y - r)); p.quadraticCurveTo(m + r, up, x + w, up); } p.lineTo(W + 9, -9); p.closePath(); };
      p.save(); p.beginPath(); p.rect(-9, -9, W + 18, H + 18); way(-760); p.clip('evenodd'); p.drawImage(old, 0, 0, W, H); p.beginPath(); way(0); p.shadowColor = 'rgba(16,8,26,.45)'; p.shadowBlur = 24; p.shadowOffsetY = 10; p.fillStyle = q.bright[0]; p.fill(); p.shadowColor = 'transparent'; p.restore();
      p.save(); p.beginPath(); p.rect(-9, -9, W + 18, H + 18); way(-760); p.clip('evenodd'); for (let i = 0; i < n; i++) { const y = run(i, 0); p.fillStyle = 'rgba(255,255,255,.5)'; p.beginPath(); p.ellipse(i * w + w * .37, y - 46, 7, 30, 0, 0, TAU); p.fill(); } p.restore(); },
  };
  // k = 0..1. closing: the old picture goes away; otherwise the new one comes. Says whether it draws anything at all then.
  me.change = (q, k, closing, p = c) => { const f = CHANGES[q.change]; if (!f || k >= 1 && !closing || k <= 0 && closing || OLDER.has(q.change) && (closing || !old)) return false; p.save(); p.setTransform(1, 0, 0, 1, 0, 0); p.globalAlpha = 1; f(p, q, closing ? 1 - cl(k) : cl(k)); p.restore(); return true; };

  // ---- around the picture ----
  const FRAMES = new Map(), rim = (p, m) => { p.beginPath(); p.rect(-9, -9, W + 18, H + 18); p.roundRect(m, m, W - 2 * m, H - 2 * m, 6); p.fill('evenodd'); }, frame = (p, m, w, col, r = 6) => { p.lineWidth = w; p.strokeStyle = col; p.beginPath(); p.roundRect(m, m, W - 2 * m, H - 2 * m, r); p.stroke(); };
  // Once around, always n long: f(x, y, which way it goes, which number)
  const around = (m, n, f) => { let i = 0; for (const [x, y, dx, dy, l] of [[m, m, 1, 0, W - 2 * m], [W - m, m, 0, 1, H - 2 * m], [W - m, H - m, -1, 0, W - 2 * m], [m, H - m, 0, -1, H - 2 * m]]) { const k = Math.round(l / n); for (let j = 0; j < k; j++) f(x + dx * l * (j + .5) / k, y + dy * l * (j + .5) / k, Math.atan2(dy, dx), i++); } };
  const BORDERS = {
    thin(p, q, s) { frame(p, 30, 5 + 5 * s, q.line, 4); frame(p, 44 + 4 * s, 2, q.line, 2); },
    thick(p, q, s) { const m = 40 + 16 * s; p.fillStyle = q.bright[0]; rim(p, m); frame(p, m, 7 + 5 * s, q.line, 6); frame(p, m * .5, 4, q.ground, 4); for (const [x, y] of [[m / 2, m / 2], [W - m / 2, m / 2], [m / 2, H - m / 2], [W - m / 2, H - m / 2]]) { p.save(); p.translate(x, y); p.rotate(TAU / 8); p.fillStyle = q.ground; p.fillRect(-12, -12, 24, 24); p.restore(); } },
    deckle(p, q, s) { // The rough edge of paper that was made by hand.
      const way = (m, a, z) => { p.beginPath(); p.rect(-60, -60, W + 120, H + 120); let first = 1; around(m, 13, (x, y, v, i) => { const d = a * (rnd(i * 1.9 + z) - .5) + a * .9 * Math.sin(i * .21 + z) * Math.sin(i * .083); p[first ? 'moveTo' : 'lineTo'](x - Math.sin(v) * d, y + Math.cos(v) * d); first = 0; }); p.closePath(); };
      p.shadowColor = 'rgba(20,10,30,.5)'; p.shadowBlur = 16; p.shadowOffsetY = 4; p.fillStyle = tint(q.ground, '#ffffff', .35); way(46 + 10 * s, 24, 3); p.fill('evenodd'); p.shadowColor = 'transparent'; p.fillStyle = q.ground; way(33 + 8 * s, 18, 8); p.fill('evenodd'); },
    vine(p, q, s) { const m = 66, green = q.bright[0], bud = q.bright.find(v => far(v, green) > .22 && far(v, q.ground) > .22) || q.line; p.fillStyle = q.ground; rim(p, m); frame(p, m, 4 + 4 * s, q.line, 4); frame(p, m - 11, 2, q.line, 3); const z = 28, off = i => 11 * Math.sin(i * TAU / 4 + .8);
      const spots = []; around(z, 30, (x, y, v, i) => spots.push([x - Math.sin(v) * off(i), y + Math.cos(v) * off(i), v, i])); p.beginPath(); spots.forEach(([x, y], i) => { const n = spots[(i + 1) % spots.length]; i ? p.quadraticCurveTo(x, y, (x + n[0]) / 2, (y + n[1]) / 2) : p.moveTo((x + n[0]) / 2, (y + n[1]) / 2); }); p.closePath(); p.lineWidth = 5 + 3 * s; p.strokeStyle = q.line; p.stroke();
      for (const [x, y, v, i] of spots) { const e = i % 2 ? 1 : -1; p.save(); p.translate(x, y); p.rotate(v + e * .95); if (i % 7 == 3) { p.beginPath(); p.moveTo(0, 0); p.lineTo(13, 0); p.lineWidth = 3; p.strokeStyle = q.line; p.stroke(); p.fillStyle = bud; for (let j = 0; j < 5; j++) { p.beginPath(); p.arc(18 + 7 * Math.cos(j * 1.257), 7 * Math.sin(j * 1.257), 5.4, 0, TAU); p.fill(); } p.fillStyle = q.line; p.beginPath(); p.arc(18, 0, 3.6, 0, TAU); p.fill(); } else { p.beginPath(); p.moveTo(0, 0); p.quadraticCurveTo(12, -13, 31, 0); p.quadraticCurveTo(12, 11, 0, 0); p.fillStyle = i % 3 ? green : tint(green, q.line, .3); p.fill(); p.lineWidth = 2; p.strokeStyle = q.line; p.stroke(); } p.restore(); } },
    stitched(p, q, s) { const m = 60, a = q.bright[0], thread = [...q.palette, q.ground].sort((x, y) => far(y, a) - far(x, a))[0]; p.shadowColor = 'rgba(20,10,30,.55)'; p.shadowBlur = 14; p.shadowOffsetY = 4; p.fillStyle = a; rim(p, m); p.shadowColor = 'transparent'; p.save(); p.beginPath(); p.rect(0, 0, W, H); p.roundRect(m, m, W - 2 * m, H - 2 * m, 6); p.clip('evenodd'); p.lineWidth = 2; for (const [col, d] of [['rgba(255,255,255,.13)', 0], ['rgba(16,8,26,.16)', 3]]) { p.strokeStyle = col; p.beginPath(); for (let x = d; x < W; x += 7) { p.moveTo(x, 0); p.lineTo(x, H); } for (let y = d; y < H; y += 7) { p.moveTo(0, y); p.lineTo(W, y); } p.stroke(); } p.restore();
      around(m - 20, 33, (x, y, v) => { p.save(); p.translate(x, y); p.rotate(v + .09); for (const [d, col] of [[2.5, 'rgba(16,8,26,.45)'], [0, thread]]) { p.lineWidth = 6 + 3 * s; p.lineCap = 'round'; p.strokeStyle = col; p.beginPath(); p.moveTo(-9, d); p.lineTo(9, d); p.stroke(); } p.restore(); }); },
    film(p, q, s) { const m = 74, dark = tint(q.palette[0], '#0a070d', .6); p.fillStyle = dark; for (const x of [0, W - m]) { p.beginPath(); p.rect(x, 0, m, H); for (let i = 0; i < 20; i++) p.roundRect(x + m / 2 - 17, i * 96 + 24, 34, 48, 9); p.fill('evenodd'); } p.fillStyle = tint(q.ground, '#ffffff', .4); p.globalAlpha = .85; for (const x of [0, W - m]) for (let i = 0; i < 20; i++) { p.beginPath(); p.roundRect(x + m / 2 - 17, i * 96 + 24, 34, 48, 9); p.fill(); } p.globalAlpha = 1; p.fillStyle = dark; p.fillRect(0, 0, W, 20); p.fillRect(0, H - 20, W, 20); p.lineWidth = 2 + 2 * s; p.strokeStyle = q.line; p.beginPath(); p.roundRect(m, 20, W - 2 * m, H - 40, 16); p.stroke(); p.fillStyle = q.bright[0]; for (const [x, y, v] of [[12, 700, 1], [W - 12, 1300, -1]]) { p.beginPath(); p.moveTo(x - 6 * v, y); p.lineTo(x + 5 * v, y + 9); p.lineTo(x - 6 * v, y + 18); p.fill(); } },
    arch(p, q, s) { const m = 46, way = d => { const a = m + d, y = 400 - d; p.moveTo(a, H - m - d); p.lineTo(a, y + 80); p.bezierCurveTo(a, y - 150, a + 170, y - 300 + d * .3, 540, 62 + d * 1.2); p.bezierCurveTo(W - a - 170, y - 300 + d * .3, W - a, y - 150, W - a, y + 80); p.lineTo(W - a, H - m - d); p.closePath(); }; p.shadowColor = 'rgba(20,10,30,.55)'; p.shadowBlur = 20; p.fillStyle = q.ground; p.beginPath(); p.rect(-60, -60, W + 120, H + 120); way(0); p.fill('evenodd'); p.shadowColor = 'transparent'; for (const [d, w, col] of [[0, 8 + 6 * s, q.line], [-17, 4, q.bright[0]]]) { p.lineWidth = w; p.strokeStyle = col; p.beginPath(); way(d); p.stroke(); }
      for (const e of [-1, 1]) { p.save(); p.translate(540 + e * 428, 104); p.scale(e, 1); p.fillStyle = q.bright[0]; for (let i = 0; i < 8; i++) { p.save(); p.rotate(i * TAU / 8); p.beginPath(); p.ellipse(0, -30, 10, 20, 0, 0, TAU); p.fill(); p.restore(); } p.fillStyle = q.line; p.beginPath(); p.arc(0, 0, 13, 0, TAU); p.fill(); p.restore(); } p.lineWidth = 5; p.strokeStyle = q.line; p.strokeRect(14, 14, W - 28, H - 28); },
  };
  me.border = (q, p = c, k = 1) => {
    q = typeof q == 'string' ? me.of(q) : q.key ? q : q && clean(q, ''); if (!q || !BORDERS[q.border] || k <= 0) return false; const key = [q.border, q.weight, q.ground, q.line, ...q.palette].join(); let a = FRAMES.get(key); if (!a) { if (FRAMES.size > 5) FRAMES.clear(); a = sheet(W, H); const o = a.getContext('2d'); BORDERS[q.border](o, q, q.weight); FRAMES.set(key, a); }
    p.save(); p.setTransform(1, 0, 0, 1, 0, 0); p.globalAlpha = k; p.drawImage(a, 0, 0, W, H); p.restore(); return true;
  };
  // ---- both stages ----
  // What comes last in a picture of the drawn stage.
  me.over = (s, t, T, long) => { const q = me.of(s.look); if (q) { glimmer(q, T); me.border(q, c); } if (s.change) me.change(s.change, t / Math.min(LONG[s.change.change] || 1, long * .6), 0); if (s.change_next) me.change(s.change_next, (t - long + .32) / .32, 1); };
  const glimmer = (q, T, k = 1, p = c) => { const l = me.step(q, T, 'light').light * k; if (l) { p.save(); p.setTransform(1, 0, 0, 1, 0, 0); p.fillStyle = l > 0 ? `rgba(255,248,226,${l})` : `rgba(12,6,20,${-l})`; p.fillRect(0, 0, W, H); p.restore(); } };
  // The solid stage builds everything in space, so shapes stay as they are there. How it moves, what is around it and how the place changes work the same.
  me.solid = (draw, job, film, pen_) => { const q = me.of(film); if (!q) return draw; let last = -9; return n => {
    const j = job(), N = j.timeline, at = n / j.rate, i = Math.max(0, N.findIndex(l => at < l.end - 1e-6)), s = j.shots[i], b = j.shots[i - 1], t = at - N[i].start, turns = b && (b.place != s.place || s.end), older = OLDER.has(q.change), long = Math.min(LONG[q.change] || 0, (N[i].end - N[i].start) * .6);
    if (turns && older && t < long && held != 'solid' + i) { const first = Math.ceil(N[i].start * j.rate - 1e-6); if (last != first - 1) draw(first - 1); old ||= sheet(W, H); old.width = W; old.height = H; old.getContext('2d').drawImage(cv, 0, 0); held = 'solid' + i; }
    draw(n); last = n; const e = j.shots[i + 1]; if (turns && long) me.change(q, t / long, 0, pen_); if (!older && e && (e.place != s.place || e.end)) me.change(q, (at - N[i].end + .32) / .32, 1, pen_); return undefined; }; };
  me.frame = (id, T, p) => { const q = me.of(id); if (q) { glimmer(q, T, 1, p); me.border(q, p); } };
  return me;
})();
