// The director of the solid stage. It turns the choices for a line (see explain.py) into an acted-out picture, with the same words as play.js:
// {place, night, who, does, feels, thing, thing_does, size, alive, camera, when, shout, also, label, cover}
const cv = document.createElement('canvas'), pen = (cv.width = 1080, cv.height = 1920, cv.getContext('2d')), actGL = document.createElement('canvas');
const actShots = [], actBook = {}, HELD = new Set(['holds', 'eats', 'throws', 'gives', 'looks closely', 'hugs']);
const wob = (T, f, a = 0) => Math.sin(T * f * TAU_ + a), later = (t, E, d = .35) => ease((t - E) / d), hop = k => k <= 0 || k >= 1 ? 0 : 4 * k * (1 - k);

// How somebody stands there with a feeling: it is seen from far away, before the face is.
const STANCE = {
  calm(p, T) { p.reach(0, -.3, -.02 + .01 * wob(T, .5), .12); p.reach(1, .4, .4 + .03 * wob(T, .7), .38, 'open'); p.palm(1, -.3, 1, .4); },
  happy(p, T) { const w = .03 * wob(T, 1.1); p.reach(0, -.4, .34 + w, .32, 'open'); p.reach(1, .42, .5 - w, .3, 'open'); p.palm(0, .2, .6, 1); p.palm(1, -.2, .6, 1); p.position.y += .012 * Math.abs(wob(T, 1.1)); },
  scared(p, T) { const w = .006 * wob(T, 9); p.reach(0, -.07 + w, .55, .3, 'fist'); p.reach(1, .07 + w, .53, .3, 'fist'); p.legs.forEach((l, i) => { l.rotation.z = (i ? -1 : 1) * .1; l.rotation.x = -.16; l.k.rotation.x = .3; }); p.hips.position.y -= .02; p.position.x += w * .6; },
  angry(p, T) { p.reach(0, -.27, .03, .05, 'fist'); p.reach(1, .34, .46 + .05 * Math.abs(wob(T, 2.2)), .34, 'fist'); p.legs.forEach((l, i) => l.rotation.z = (i ? 1 : -1) * .13); p.hips.position.y -= .006; },
  sad(p, T) { p.reach(0, -.2, -.16, .12); p.reach(1, .2, -.16, .12); p.legs.forEach((l, i) => l.rotation.z = (i ? -1 : 1) * .04); },
  surprised(p, T) { const w = .012 * wob(T, 3); p.reach(0, -.4, .52 + w, .26, 'open'); p.reach(1, .4, .56 - w, .26, 'open'); p.palm(0, .2, 0, 1); p.palm(1, -.2, 0, 1); },
  tired(p, T) { const w = .03 * wob(T, .35); p.reach(0, -.16 + w, -.15, .24); p.reach(1, .16 + w, -.15, .24); p.chest.rotation.z = w; p.legs.forEach(l => { l.rotation.x = -.14; l.k.rotation.x = .28; }); p.hips.position.y -= .012; },
  disgusted(p, T) { p.chest.rotation.y = -.28; p.reach(0, -.05, .36, .3, 'open'); p.reach(1, .34, .42 + .02 * wob(T, 1.4), .42, 'open'); p.palm(0, .3, 0, 1); p.palm(1, .3, 0, 1); },
  proud(p, T) { p.reach(0, -.24, .05, .05, 'fist'); p.reach(1, .24, .05, .05, 'fist'); p.legs.forEach((l, i) => l.rotation.z = (i ? 1 : -1) * .1); },
  embarrassed(p, T) { p.reach(0, .06, .1, .24); p.reach(1, .3, .8 + .015 * wob(T, 2), -.14); p.legs[1].rotation.z = -.09; p.chest.rotation.y = -.12; }};
// How far the feeling bends the back, whatever somebody does. How far from a thing somebody stands who touches it. Deeds that have a face of their own.
const BENT = {scared: -.06, angry: .1, sad: .17, surprised: -.1, tired: .24, disgusted: -.13, proud: -.11, embarrassed: .09, happy: -.03}, TOUCH = {pushes: .6, pulls: .4, knocks: .6}, FACES = {laughs: 'laughing', cries: 'crying'};
const both = (p, x, y, z, k) => { p.reach(0, -x, y, z, k); p.reach(1, x, y, z, k); p.palm(0, 1, 0, 0); p.palm(1, -1, 0, 0); };  // Two hands at the sides of a thing.

// How a person moves. t is the time in this picture, E when it happens, h the height at which the hands meet a thing beside them.
const POSES = {
  stands(p, t, T, E, o) { (STANCE[o.feels] || STANCE.calm)(p, T); },
  walks(p, t, T, E, o, w = 1.5, big = .55) { const s = wob(T, w); p.legs.forEach((l, i) => { const q = i ? s : -s; l.rotation.x = q * big; l.k.rotation.x = Math.max(0, -wob(T, w, i ? .9 : .9 + Math.PI)) * big * 1.5; }); p.reach(0, -.26, .02 + .1 * Math.max(0, s), .06 + .3 * s); p.reach(1, .26, .02 + .1 * Math.max(0, -s), .06 - .3 * s); p.hips.position.y += Math.abs(wob(T, w)) * .04; p.position.x += (t / o.long - .5) * .7; p.rotation.y = 1.05; },
  runs(p, t, T, E, o) { POSES.walks(p, t, T, E, o, 2.5, .95); p.chest.rotation.x = .25; p.position.x += (t / o.long - .5) * .7; const s = wob(T, 2.5); p.reach(0, -.24, .2 + .15 * Math.max(0, s), .1 + .32 * s, 'fist'); p.reach(1, .24, .2 + .15 * Math.max(0, -s), .1 - .32 * s, 'fist'); },
  jumps(p, t, T, E) { const k = hop((t - E) / .6) + .6 * hop((t - E - .7) / .5); p.position.y += k * .55; p.reach(0, -.5, .3 + k * .6, .1, 'open'); p.reach(1, .5, .3 + k * .6, .1, 'open'); p.legs.forEach(l => { l.rotation.x = -k * .7; l.k.rotation.x = k * 1.2; }); },
  falls(p, t, T, E) { const k = later(t, E, .4); p.rotation.x = -k * 1.5; p.position.y += Math.sin(k * 3.1) * .35 + k * .16; p.reach(0, -.55, .5, .25 + .1 * wob(T, 2), 'open'); p.reach(1, .55, .5, .25 - .1 * wob(T, 2), 'open'); p.legs.forEach((l, i) => l.rotation.x = -k * (.5 + i * .4)); },
  points(p, t, T, E, o) { const k = later(t, E - .15, .25); p.reach(0, -.3, 0, .1); p.reach(1, mix(.35, .62, k), mix(.1, o.h, k), mix(.2, .45, k), k > .4 ? 'point' : 'rest'); p.palm(1, 0, -1, .2); p.head.rotation.y += .25 * k; },
  holds(p, t, T, E, o) { both(p, o.w, .24 + .01 * wob(T, .6), .43, 'grip'); },
  eats(p, t, T, E, o) { const k = hop((t - E + .2) % 1.1 / 1.1); both(p, o.w, .24 + k * .3, .44 - k * .02, 'grip'); p.head.rotation.x += k * .1; p.chews = k > .55 ? 1 : .5 * Math.abs(wob(T, 3)); },
  throws(p, t, T, E) { const a = later(t, E - .45, .35), b = later(t, E, .12); p.reach(0, -.3, .1 + a * .2, .3, 'open'); p.reach(1, .4, .3 + a * .55 - b * .35, .2 - a * .45 + b * .85, b > .3 ? 'open' : 'grip'); p.chest.rotation.y = -a * .5 + b * .8; },
  gives(p, t, T, E, o) { const k = later(t, E, .3), x = Math.min(.15, o.w * .7); p.reach(0, -x, .16, .36 + k * .16, 'flat'); p.reach(1, x, .16, .36 + k * .16, 'flat'); p.palm(0, 0, 1, 0); p.palm(1, 0, 1, 0); p.chest.rotation.x = k * .15; },
  'looks closely'(p, t, T, E, o) { both(p, o.w, .34, .46, 'grip'); p.gaze = [0, -.8]; p.head.rotation.x += .1; p.head.rotation.z = .1 * wob(T, .4); },
  hugs(p, t, T) { p.reach(0, .06, .3, .4, 'open'); p.reach(1, -.04, .2, .42, 'open'); p.palm(0, 0, 0, -1); p.palm(1, 0, 0, -1); p.head.rotation.z = .16; p.chest.rotation.z = .06 * wob(T, .6); },
  sleeps(p, t, T, E, o) { p.rotation.set(-1.5, o.lie ? o.lie[3] || 0 : 0, 0, 'YXZ'); if (o.lie) { p.position.set(o.lie[0], o.lie[1] + .16, o.lie[2]).add(new THREE.Vector3(0, 0, .82 * p.tall).applyAxisAngle(new THREE.Vector3(0, 1, 0), p.rotation.y)); } else p.position.y += .22; p.reach(0, -.12, .3, .2); p.reach(1, .1, .34, .2); p.chest.scale.setScalar(1 + .02 * wob(T, .3)); p.shut = 1; },
  shakes(p, t, T) { p.position.x += .012 * wob(T, 13); p.reach(0, .1, .34, .24, 'grip'); p.reach(1, -.1, .27, .27, 'grip'); p.head.rotation.z = .04 * wob(T, 11); p.legs.forEach((l, i) => l.rotation.z = (i ? -1 : 1) * .1); },
  dances(p, t, T) { const q = wob(T, 1.05), h = Math.abs(wob(T, 1.05, 1.57)); p.position.y += h * .09; p.position.x += .06 * wob(T, .52); p.rotation.y += .5 * wob(T, .26); p.reach(0, -.4, .62 + .34 * q, .16, 'open'); p.reach(1, .4, .62 - .34 * q, .16, 'open'); p.legs[0].rotation.x = -.75 * Math.max(0, q); p.legs[0].k.rotation.x = .95 * Math.max(0, q); p.legs[1].rotation.x = -.75 * Math.max(0, -q); p.legs[1].k.rotation.x = .95 * Math.max(0, -q); p.chest.rotation.z = .1 * q; p.head.rotation.z = -.1 * q; },
  cheers(p, t, T, E) { const k = Math.abs(wob(T, 1.4)); p.position.y += k * .12; p.reach(0, -.42, .95 + .06 * wob(T, 2.8), .12, 'fist'); p.reach(1, .42, .95 - .06 * wob(T, 2.8), .12, 'fist'); },
  cries(p, t, T) { p.reach(0, -.13, .72, .3 + .02 * wob(T, 2), 'fist'); p.reach(1, .13, .72, .3 - .02 * wob(T, 2), 'fist'); p.head.rotation.x += .12; p.chest.position.y += .008 * wob(T, 2.4); },
  thinks(p, t, T) { p.reach(0, .12, .22, .28); p.reach(1, .06, .6, .3 + .01 * wob(T, 1), 'point'); p.palm(1, 0, 0, -1); p.head.rotation.z = -.12; p.gaze = [.5, .9]; },
  panics(p, t, T) { p.reach(0, -.3 + .03 * wob(T, 5), .98, .14, 'open'); p.reach(1, .3 - .03 * wob(T, 5), .98, .14, 'open'); p.head.rotation.y += .4 * wob(T, 1.3); p.position.x += .03 * wob(T, 3); p.legs.forEach((l, i) => l.rotation.x = .25 * wob(T, 3, i * 3)); },
  pushes(p, t, T, E, o) { p.rotation.y = 1.25; p.chest.rotation.x = mix(.45, .85, o.low); for (const i of [0, 1]) { p.reach(i, i ? .18 : -.18, o.edge - .2 * o.low, .55, 'open'); p.palm(i, 0, 0, 1); } p.legs[0].rotation.x = -.5; p.legs[0].k.rotation.x = .5; p.legs[1].rotation.x = .5 + .05 * wob(T, 2); p.hips.position.y -= .05; p.position.x += .03 * wob(T, 1); },
  pulls(p, t, T, E, o) { p.rotation.y = 1.1; p.chest.rotation.x = mix(-.3, .8, o.low) + .08 * wob(T, 1); p.reach(0, -.1, o.edge - .02 - .2 * o.low, .55, 'grip'); p.reach(1, .1, o.edge - .2 * o.low, .55, 'grip'); p.hips.position.y -= .04; p.legs[0].rotation.x = o.on || o.low > .5 ? -.12 : -.45; p.legs[1].rotation.x = .15; },
  knocks(p, t, T, E, o) { p.rotation.y = o.flat ? 1.25 : .9; p.reach(0, -.3, 0, .1); p.reach(1, .2, Math.max(.3, o.h), .5 + .06 * wob(T, 3.4), 'fist'); },
  climbs(p, t, T) { p.rotation.y = Math.PI * .85; p.position.y += t * .22; const s = wob(T, .9); p.reach(0, -.24, .78 + .2 * s, .36, 'grip'); p.reach(1, .24, .78 - .2 * s, .36, 'grip'); p.legs.forEach((l, i) => { l.rotation.x = -.7 + (i ? .4 : -.4) * s; l.k.rotation.x = 1.1 - (i ? .4 : -.4) * s; }); },
  laughs(p, t, T) { p.chest.rotation.x = -.12 + .07 * wob(T, 2.6); p.head.rotation.x -= .15; p.reach(0, -.08, .14, .26, 'open'); p.reach(1, .08, .2, .28, 'open'); p.palm(0, 0, 0, -1); p.palm(1, 0, 0, -1); p.position.y += Math.abs(wob(T, 2.6)) * .02; },
  digs(p, t, T) { const s = wob(T, .8); p.chest.rotation.x = .35 + .15 * s; p.reach(0, .0, .06 + .1 * s, .44, 'grip'); p.reach(1, .13, .4 + .1 * s, .27, 'grip'); p.legs[0].rotation.x = -.3; p.gaze = [0, -.9]; },
  calls(p, t, T) { p.reach(0, -.28, .02, .14); p.reach(1, .3, .72, .08, 'grip'); p.palm(1, -1, 0, 0); p.head.rotation.z = -.1 + .03 * wob(T, .8); p.says = 1; },
  'sits down'(p, t, T, E) { const k = later(t, E - .2, .4); p.hips.position.y -= .32 * k; p.legs.forEach(l => { l.rotation.x = -1.5 * k; l.k.rotation.x = 1.4 * k; }); p.reach(0, -.16, .02, .34); p.reach(1, .16, .02, .34); },
  'is stuck'(p, t, T) { POSES.panics(p, t, T); p.position.y -= .5; }, 'locks the door'(p, t, T, E, o) { POSES.points(p, t, T, E, o); },
  hides(p, t, T, E) { const k = later(t, E - .2, .3); p.hips.position.y -= .4 * k; p.legs.forEach(l => { l.rotation.x = -1.2 * k; l.k.rotation.x = 2 * k; }); p.reach(0, -.16, .94, .14, 'open'); p.reach(1, .16, .94, .14, 'open'); p.head.rotation.x += .24 * k; }};

// ---- what flies about when something happens ----
function actBits(n, make) { const g = group(); g.bits = Array.from({length: n}, (_, i) => { const m = make(i); g.add(m); return m; }); return g; }
const actBurst = (color, n = 16, r = .05) => { const g = actBits(n, i => i % 2 ? ball(r * (.6 + i % 5 * .16), color) : box(r * 1.4, r, r, color)); g.go = k => g.bits.forEach((m, i) => { const a = i * 2.4, u = .4 + i % 4 * .22; m.visible = k > 0 && k < 1; m.position.set(Math.cos(a) * u * k * 1.5, .3 + (1.9 * k - 2.5 * k * k) * (.7 + i % 3 * .25), Math.sin(a) * u * k * .9); m.rotation.set(k * 9 + i, k * 7, 0); m.scale.setScalar(Math.max(.01, 1 - k * .5)); }); return g; };
const actFire = h => { const g = actBits(13, i => mesh(new THREE.ConeGeometry(.13, .5, 10), i % 3 ? '#ff8a2b' : '#ffd23f', {glow: i % 3 ? '#ff5a1b' : '#ffb01f', light: 1})); g.go = T => g.bits.forEach((m, i) => { const a = i * 2.4, r = .1 + (i % 4) * .08; m.position.set(Math.cos(a) * r * h, .18 * h + h * .55 * (i % 3) / 3, Math.sin(a) * r * h * .6 + .1); m.scale.set(h, h * (.8 + .35 * wob(T, 2.2, i)), h); m.rotation.z = .12 * wob(T, 1.7, i); }); return g; };
const actLines = () => { const g = actBits(9, () => box(.02, .3, .02, '#ffd23f', {glow: '#ffb01f', light: 1})); g.go = (T, k) => g.bits.forEach((m, i) => { const a = -.2 + i / 8 * 3.54; m.visible = k > 0; m.position.set(Math.cos(a) * (.72 + .05 * wob(T, 1.6, i)), .5 + Math.sin(a) * (.72 + .05 * wob(T, 1.6, i)), 0); m.rotation.z = a + 1.57; m.scale.y = .6 + .4 * (i % 2); }); return g; };

// How a thing moves: it changes the thing g, whose place is o.home and whose size is o.big.
const DEEDS = {
  sits(g, t, T, E) { const k = hop((t - E) / .4); g.scale.multiplyScalar(1 + k * .06); }, falls(g, t, T, E) { const k = clamp((t - E + .45) / .45); g.position.y += 3.2 * (1 - k * k) + .16 * hop((t - E) / .3); g.rotation.z = (1 - k) * .7; g.visible = k > 0; },
  'flies in'(g, t, T, E) { const k = ease((t - E + .5) / .5); g.position.x += 2.6 * (1 - k); g.position.y += 1.1 * (1 - k) + .15 * hop((t - E) / .3); g.rotation.y += (1 - k) * 4; }, grows(g, t, T, E) { const k = later(t, E - .1, .5); g.scale.multiplyScalar(mix(.3, 1.35, k) + .12 * hop((t - E - .3) / .35)); },
  shrinks(g, t, T, E) { g.scale.multiplyScalar(mix(1.25, .32, later(t, E - .1, .5))); }, shakes(g, t, T, E) { if (t > E - .1) { g.position.x += .025 * wob(T, 12); g.rotation.z = .05 * wob(T, 10); } }, spins(g, t, T, E, o) { if (g.thing.turns || o.stands) DEEDS.sits(g, t, T, E); /* Its blades turn, not the mast. */ else g.rotation.y += T * 1.2 + Math.max(0, t - E) * 5; },
  hangs(g, t, T) { if (!g.rope) { g.rope = box(.022, 4, .022, '#b98a4a'); g.rope.position.y = g.high * .95 + 2; g.add(g.rope); } g.position.y += .8; g.rotation.z = .05 * wob(T, .32); },
  'floats away'(g, t, T, E) { const k = Math.max(0, t - E); g.position.y += .5 * k * k + .06 * wob(T, .7); g.rotation.z = .16 * wob(T, .5); }, melts(g, t, T, E, o) { const k = later(t, E - .1, 1.3); g.scale.set(g.scale.x * (1 + k * .6), g.scale.y * (1 - k * .8), g.scale.z * (1 + k * .6)); o.pool(k); },
  hides(g, t, T, E) { const k = later(t, E, .4); g.scale.multiplyScalar(1 - k * .9); g.visible = k < .98; }, multiplies(g, t, T, E, o) { o.more.forEach((m, i) => { const k = later(t, E + i * .09, .22); m.visible = k > 0; m.scale.setScalar(m.big * k * (1 + .2 * hop((t - E - i * .09) / .35))); }); },
  explodes(g, t, T, E, o) { const k = clamp((t - E) / .9); g.scale.multiplyScalar(t < E ? 1 + .1 * clamp(1 - (E - t) / .5) * (1 + wob(T, 12)) : .01); g.visible = t < E; o.burst.go(k); /* Small ones lie around afterwards, or nothing would be left to see. */ o.more.forEach((m, i) => { const u = clamp((t - E) / .6), at = m.lies = m.lies || m.position.clone(); m.visible = t >= E; m.scale.setScalar(m.big * .42); m.position.lerpVectors(g.position, at, u); m.position.y += 1.1 * Math.sin(Math.PI * u) * (.6 + i % 3 * .3); m.rotation.z = (1 - u) * 6 + (i % 2 ? 1.2 : -.9); }); }, breaks(g, t, T, E, o) { const k = clamp((t - E) / .8); g.rotation.z = k ? .5 * ease(k * 3) : .03 * wob(T, 9) * clamp(1 - (E - t) / .4); g.position.y -= .08 * ease(k * 3); o.burst.go(k); if (g.thing.open) g.thing.open(ease(k * 3)); },
  burns(g, t, T, E, o) { o.fire.visible = t > E - .2; o.fire.go(T); }, splashes(g, t, T, E, o) { g.position.y += .2 * hop((t - E) / .4); o.burst.go(((t - E) % 1.1) / 1.1); }, jumps(g, t, T, E) { g.position.y += .75 * hop((t - E) / .55) + .35 * hop((t - E - .6) / .4); g.rotation.z = .2 * hop((t - E) / .55); },
  runs(g, t, T, E, o) { g.position.x += o.alone ? mix(-.45, .35, t / o.long) : mix(-.1, .7, t / o.long); g.rotation.y = g.thing.flat ? .2 : 1.4; /* A picture looks to the right as it is, and from the edge it is nothing. */ if (!g.thing.beast) g.position.y += Math.abs(wob(T, 2.4)) * .06; }, glows(g, t, T, E, o) { g.scale.multiplyScalar(1 + .04 * wob(T, 1.2)); o.rays.go(T, later(t, E, .2)); }, 'climbs on'(g, t, T, E) { g.position.y += .2 * later(t, E, .5); },
  'cracks open'(g, t, T, E, o) { const k = later(t, E, .7); g.rotation.z += .05 * wob(T, 10) * hop((t - E + .45) / .5); if (g.thing.open) g.thing.open(k); o.burst.go(clamp((t - E) / .8)); g.scale.multiplyScalar(1 + .1 * hop((t - E) / .35)); },
  rolls(g, t, T, E, o) { const k = ease((t - Math.max(0, E - .5)) / 1.5), r = g.high * g.big / 2; g.position.x += .95 * (k - .75); g.rotation.y = 0; g.rotation.z = -(k - 1) * 6.283; g.position.x += Math.sin(g.rotation.z) * r; g.position.y += r - Math.cos(g.rotation.z) * r; },
  slides(g, t, T, E) { const k = later(t, E - .15, .9); g.position.x += mix(-.25, .45, k); g.rotation.z = .06 * hop((t - E + .15) / .9); }, 'goes dark'(g, t, T, E, o) { o.dark(later(t, E, .25)); }, 'heats up'(g, t, T, E, o) { o.hot(later(t, E - .2, 1.1), T); }, freezes(g, t, T, E, o) { o.ice(later(t, E - .1, .7)); },
  'is built'(g, t, T, E, o) { const k = clamp((t - Math.max(.1, E - .4)) / 1.3), n = Math.ceil(k * 5) / 5; g.scale.multiplyScalar(mix(.35, 1, n) * (1 + .12 * hop((k * 5) % 1))); g.scale.y *= mix(.3, 1, n); g.visible = k > 0; o.burst.go(k < 1 ? 1 - (k * 5) % 1 : 0); },
  'goes in'(g, t, T, E, o) { const k = later(t, E - .1, 1), a = o.also ? o.also.position : new THREE.Vector3(g.position.x - 1.2, g.position.y, g.position.z); g.position.lerp(a, k); g.position.y += .5 * Math.sin(k * 3.14); g.scale.multiplyScalar(1 - .8 * k); g.visible = k < .98; },
  'comes out'(g, t, T, E, o) { const k = later(t, E - .2, 1), a = o.also ? o.also.position : new THREE.Vector3(g.position.x - 1.2, g.position.y, g.position.z); g.position.lerp(a, 1 - k); g.position.y += .5 * Math.sin(k * 3.14); g.scale.multiplyScalar(.2 + .8 * k); g.visible = k > .02; },
  'is cut open'(g, t, T, E) { if (g.thing.open) g.thing.open(later(t, E - .15, .7)); g.scale.multiplyScalar(1.12); }};

// The young look like the grown ones. How small they are comes with the shot.
const YOUNG = {piglet: 'pig', kitten: 'cat', puppy: 'dog', puppie: 'dog', calf: 'cow', calve: 'cow', lamb: 'sheep', foal: 'horse', cub: 'bear', fawn: 'deer', duckling: 'duck'};
const grownUp = name => name.split(' ').map(w => YOUNG[w] || YOUNG[w.replace(/s$/, '')] || w).join(' ');
function actThing(name) {
  if (!actBook[name]) name = grownUp(name);
  let g = actBook[name] ? actBook[name]() : typeof solidThing == 'function' ? solidThing(name) : null;  // What he drew himself comes first.
  if (!g) { const w = name.split(/[ -]/), k = w.find(q => BEASTS[q]) || w.find(q => BIRDS[q]) || w.find(q => FISH[q]); g = k ? BEASTS[k] ? beast(k) : BIRDS[k] ? bird(k) : fish(k) : null; }
  if (!g) return null;
  const wrap = group(g), beastly = !!g.beast; wrap.thing = g; wrap.high = g.high || 1; if (beastly) { const k = 1 / Math.max(1, g.high); g.scale.multiplyScalar(k); wrap.high = g.high * k; }
  wrap.live = (T, going) => { if (g.act) g.act(T, going); if (g.tick) g.tick(T); }; return wrap;
}
// A place that was designed for this film comes first, then the fixed one of that name.
let actSets = {};
const actPlace = (s) => { const set = s.set || actSets[s.place]; const twin = p => p.h >= .9 && !['row', 'far'].includes(p.at) && [p.part, p.picture, p.thing].some(n => n && (n == s.thing || n == s.also)); if (set && !set.own) return buildPlace({...set, weather: s.weather, pieces: set.pieces.filter(p => !twin(p))}, {night: !!s.night});  // What the line is about does not stand there a second time.
  const make = typeof WORLD == 'object' && (WORLD[s.place] || WORLD.nowhere); if (make) return make({night: !!s.night, set: set && set.outside ? set : null});  // In the sea and in space the plan only says what is there.
  const w = TOON.scene({night: s.night}); w.add(mesh(new THREE.BoxGeometry(30, .2, 30), meadow('#8ccb5e', '#5e9c3c', [12, 12]), {at: [0, -.1, 0]})); return {tick: null, stand: [-.5, 0], thing: [.55, 0, .1], cam: {at: [0, 1.5, 6], look: [0, 1.05, 0]}}; };

// What nobody can carry stands on the floor, in front of the furniture, as high as it really is. People are about 1.9 high here.
const FIXED = new Set(['runs', 'hangs', 'jumps', 'flies in', 'floats away', 'grows', 'shrinks', 'spins', 'multiplies', 'splashes', 'rolls', 'slides', 'goes in', 'comes out']);  // What no fridge does.
const REAL = {refrigerator: 1.8, 'wind turbine': 4.2, 'washing machine': 1.05, toilet: 1, bathtub: .85, shower: 2.1, door: 2.1, bed: .95, 'couch and lamp': 1.35, chair: 1.1, ladder: 2, 'fuel pump': 1.7, 'traffic light': 2.4, 'oil drum': 1.05, engine: 1};

// Two things are never in the same place, and nothing hangs in the air. What stands in the room is taken as the triangles it is made of, but for grass, which gives way.
function actRoom(w) {
  const out = [], a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(); w.updateMatrixWorld(true);
  w.traverseVisible(m => { if (!m.isMesh || m.userData.grass || [m.material].flat()[0].transparent) return; const v = m.geometry.attributes.position, i = m.geometry.index, n = i ? i.count : v.count;
    for (let k = 0; k < n; k += 3) { [a, b, c].forEach((q, j) => q.fromBufferAttribute(v, i ? i.getX(k + j) : k + j).applyMatrix4(m.matrixWorld)); const box = new THREE.Box3().setFromPoints([a, b, c]);
      if (box.max.x > -2.4 && box.min.x < 2.8 && box.max.z > -5 && box.min.z < 2.6 && box.min.y < 4.6 && box.max.y > -.3) out.push({t: new THREE.Triangle(a.clone(), b.clone(), c.clone()), box}); } });
  // Sorted by where they are, because every place that is tried asks for what is near it.
  const cells = Array.from({length: 1200}, () => []), X = x => clamp((x + 2.6) / 5.6) * 27 | 0, Z = z => clamp((z + 5) / 7.8) * 39 | 0; let asked = 0;
  for (const q of out) for (let i = X(q.box.min.x); i <= X(q.box.max.x); i++) for (let k = Z(q.box.min.z); k <= Z(q.box.max.z); k++) cells[i * 40 + k].push(q);
  out.near = (x0, x1, z0, z1, f) => { asked++; for (let i = X(x0); i <= X(x1); i++) for (let k = Z(z0); k <= Z(z1); k++) for (const q of cells[i * 40 + k]) if (q.asked != asked) { q.asked = asked; if (f(q)) return true; } return false; };
  return out;
}
const actOver = (t, x, z) => { const {a, b, c} = t, d = (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z); if (Math.abs(d) < 1e-9) return null; const u = ((b.z - c.z) * (x - c.x) + (c.x - b.x) * (z - c.z)) / d, v = ((c.z - a.z) * (x - c.x) + (a.x - c.x) * (z - c.z)) / d; return u < 0 || v < 0 || u + v > 1 ? null : u * a.y + v * b.y + (1 - u - v) * c.y; };
// The free place nearest to `want` where g fits as big as it gets, and which carries it. `taken` are the boxes of what else is there.
function actSpot(g, want, turn, big, most, room, taken) {
  const door = most.open && g.thing.open; g.position.set(0, 0, 0); g.rotation.set(0, 0, 0); if (door) g.thing.open(1);
  g.scale.setScalar(1); g.updateMatrixWorld(true); const own = new THREE.Box3().setFromObject(g, true); if (door) g.thing.open(0);
  const spots = []; for (let i = -8; i <= 8; i++) for (let j = -7; j <= 17; j++) spots.push([want[0] + i * .1, want[2] + j * .1, Math.hypot(i, j > 0 ? j * 2.5 : j)]);  // Rather beside somebody than in front of them.
  spots.sort((p, q) => p[2] - q[2]); const under = (x, z, y) => { let top = -9; room.near(x, x, z, z, ({t, box}) => { if (box.min.x > x || box.max.x < x || box.min.z > z || box.max.z < z || box.min.y > y || box.max.y <= top) return; const h = actOver(t, x, z); if (h !== null && h <= y && h > top) top = h; }); return top; };
  const c = Math.cos(turn), s = Math.sin(turn), tri = new THREE.Triangle(), box = new THREE.Box3(), round = new THREE.Box3();
  // [how big, only as high up as wanted, whole in the picture, how far away at most]: rather a little smaller in its own place than big in front of everything.
  const eye = !!most.eye, fits = [1, .85, .7, .55], tries = [...(want[1] > .3 ? (g.thing.flat ? [.85, .7, .55, .45] : fits).map(k => [k, true, eye, 9]) : []), ...(eye ? fits.map(k => [k, false, true, 7]) : []), ...(eye ? [...fits, .4].map(k => [k, false, true, 99]) : []), ...[...fits, .4].map(k => [k, false, false, 99])];
  const edge = new THREE.Vector3(), seen = () => [round.min.x, round.max.x].every(q => [round.min.z, round.max.z].every(h => Math.abs(edge.set(q, round.max.y, h).project(most.eye).x) < .97));
  for (const [less, up, whole, reach] of tries) for (const [x, z, away] of spots) {
    if (away > reach || x < -1.3 || x > 1.35 || z > 1.5) continue; const k = big * less, y = under(x, z, want[1] + .3); if (y < -.2 || up && y < want[1] - .15) continue;
    const half = [(own.max.x - own.min.x) * k * .3, (own.max.z - own.min.z) * k * .3]; if ([[1, 1], [1, -1], [-1, 1], [-1, -1]].some(([p, q]) => Math.abs(under(x + c * half[0] * p + s * half[1] * q, z - s * half[0] * p + c * half[1] * q, y + .1) - y) > .06)) continue;
    const m = k * most.size; box.copy(own); box.min.multiplyScalar(m); box.max.multiplyScalar(m); box.min.y = .05; box.expandByVector(new THREE.Vector3(-.015, 0, -.015));
    round.makeEmpty(); for (const p of [box.min.x, box.max.x]) for (const q of [box.min.z, box.max.z]) for (const h of [box.min.y, box.max.y]) round.expandByPoint(new THREE.Vector3(x + c * p + s * q, y + h, z - s * p + c * q));
    if (whole && !seen()) continue;  // Rather smaller than half outside the picture.
    if (taken.some(q => q.intersectsBox(round))) continue;
    const local = (q, to) => to.set(c * (q.x - x) - s * (q.z - z), q.y - y, s * (q.x - x) + c * (q.z - z));
    if (room.near(round.min.x, round.max.x, round.min.z, round.max.z, ({t, box: b}) => b.intersectsBox(round) && (local(t.a, tri.a), local(t.b, tri.b), local(t.c, tri.c), box.intersectsTriangle(tri)))) continue;
    return {at: [x, y, z], big: k, round: round.clone()};
  }
  return null;
}

// Where somebody stands who touches the thing: right at it, or in front of it when it is as flat as a door, but never in the furniture. Without such a place they stay where they are.
function actBy({s, p, g, home, wide, deep, room = []}) {
  const low = s.does == 'pushes' ? .3 * clamp((1.29 - (home[1] + g.high * g.big * .8) / p.tall) / .3 - 1) : 0, flat = s.does == 'knocks' && deep < wide * .4, k = p.tall, x = home[0] - (flat ? (deep + .305 * k - .04) / .52 : Math.max(wide, deep) + (TOUCH[s.does] - low) * k), z = home[2] + (flat ? .12 : 0);
  for (const d of [0, .1, .2, -.1, .3]) { const b = new THREE.Box3(new THREE.Vector3(x - .13, .08, z + d - .13), new THREE.Vector3(x + .13, 1.3 * k, z + d + .13)); if (!room.some(q => q.box.intersectsBox(b) && b.intersectsTriangle(q.t))) return {at: [x, 0, z + d], flat}; }
  return null;
}

// Everything that is needed for one picture of the film. It is built when its line begins and thrown away after it.
function actBuild(s) {
  TOON.clear(); const r = actPlace(s), w = TOON.world, below = r.thing[1] < -.3, alone = s.who == 'nobody' || !s.who, a = {s, r, below};
  const name = s.thing, tall = n => REAL[n] || s.tall && Math.min(s.tall[n] || 0, 3.4) || 0, real = tall(name);  /* A castle is taller than the one in front of it. */
  if (real && HELD.has(s.does)) s.does = 'points';
  const hold = !alone && HELD.has(s.does) && s.thing_does != 'is cut open', big = {small: .62, big: 1, giant: 1.75}[s.size] || 1;
  if (!alone) { const p = a.p = person(s.who); w.add(p); a.stand = [r.stand[0], 0, r.stand[1]]; a.turn = s.thing && !hold ? .5 : .12; if (r.helmet) p.head.add(ball(.47, '#bfe6ff', {see: .22, at: [0, .28, 0]}), ring(.3, .05, '#e8ecf2', {turn: [1.57, 0, 0], at: [0, -.05, 0]})); }
  if (name && (a.g = actThing(name))) {
    const g = a.g; let size = real ? Math.min(real, below ? .8 : 9) / g.high : hold ? .46 / Math.max(.6, g.high) : below ? Math.min(.8, big) : big; g.big = size; a.home = hold ? null : [...r.thing];
    if (a.home && s.does == 'sleeps' && r.lie && !alone) { const k = new THREE.Vector3(0, 0, .95 * a.p.tall).applyAxisAngle(new THREE.Vector3(0, 1, 0), r.lie[3] || 0); a.home = [r.lie[0] + k.x, r.lie[1], r.lie[2] + k.z]; g.big = Math.min(size, .5 / Math.max(.6, g.high)); }  // At the foot of the bed.
    if (real && a.home && !below) { a.home = [r.thing[0] + .12, 0, r.thing[2] + (real > 3 ? -2.6 : r.thing[1] > .3 ? 1 : 0)]; }  // What is higher than a house door stands behind.
    else if (a.home && s.size == 'giant' && r.thing[1] > .3 && g.high * size < 1.9) g.big = size = Math.min(size, 1.15 / g.high);  // It is on the table, as big as that can carry.
    else if (a.home && s.size == 'giant' && !below) { a.home[1] = 0; a.home[0] += .45; a.home[2] -= .5; } if (g.thing.swims && a.home && !below) a.home[1] += .5; const turn = g.thing.flat ? .12 : a.p ? -.55 : -.4, loose = a.home && !below && !r.sits && !g.thing.swims && s.does != 'sleeps';
    if (loose) {
      let eye = null; if (a.p && !(real > 3)) { eye = TOON.cam.clone(); eye.position.set(...r.cam.at); eye.lookAt(...r.cam.look); eye.updateMatrixWorld(); }  // With nobody there, the camera goes to the thing.
      // Until the first picture, who acts and what moves by itself stand in the middle, which is really free.
      if (r.tick) r.tick(0); if (a.p) a.p.visible = false; a.room = actRoom(w); if (a.p) a.p.visible = true; a.taken = a.p ? [new THREE.Box3(new THREE.Vector3(a.stand[0] - .3, .05, a.stand[2] - .26), new THREE.Vector3(a.stand[0] + (['hugs', 'climbs'].includes(s.does) ? .2 : ['pushes', 'pulls'].includes(s.does) ? .38 : .3), 1.9, a.stand[2] + .26))] : [];
      if (r.busy) a.taken.push(new THREE.Box3(new THREE.Vector3(-9, 0, r.busy[0]), new THREE.Vector3(9, 1.7, r.busy[1])));
      const spot = actSpot(g, a.home, turn, size, {size: {grows: 1.35, 'is cut open': 1.12}[s.thing_does] || 1.06, open: s.thing_does == 'is cut open', eye}, a.room, a.taken); if (spot && !(real > 3 && spot.big < size)) { a.home = spot.at; g.big = size = spot.big; a.taken.push(spot.round); }
    } w.add(g); { const v = new THREE.Box3().setFromObject(g).getSize(new THREE.Vector3()); a.wide = clamp(v.x * size / 2, .05, 1.5); a.deep = clamp(v.z * size / 2, .05, 1.5); }  // How far apart the hands are that hold it.
    if (a.p && a.home && TOUCH[s.does] && !below && !r.sits && !r.swims && s.size != 'giant') a.by = actBy(a);
    if ((['multiplies', 'explodes'].includes(s.thing_does) || s.many > 1) && a.home) a.more = [[-.62, .1], [.62, .05], [-.3, .62], [.36, .6], [0, -.7], [-.8, -.6], [.85, -.65]].slice(0, ['multiplies', 'explodes'].includes(s.thing_does) ? 7 : s.many - 1).map(([x, z], i) => { const m = actThing(name); m.big = size * .62; m.position.set(a.home[0] + x, a.home[1] > .3 ? 0 : a.home[1], a.home[2] + z); const spot = loose && actSpot(m, m.position.toArray(), i * 1.3, m.big, {size: 1.2}, a.room, a.taken); if (spot) { m.position.set(...spot.at); m.big = spot.big; a.taken.push(spot.round); } m.rotation.y = i * 1.3; m.visible = false; w.add(m); return m; });
    a.burst = actBurst(s.thing_does == 'splashes' ? '#6fc6ff' : s.thing_does == 'explodes' ? '#ff9a2b' : '#c9b79c'); a.burst.go(0); w.add(a.burst); a.fire = actFire(g.high * size); a.fire.visible = false; w.add(a.fire); a.rays = actLines(); a.rays.go(0, 0); w.add(a.rays);
    if (s.thing_does == 'heats up') {  // It turns red, in colors of its own, and the air above it trembles.
      const own = new Map(), red = new THREE.Color('#ff4a14'), waves = [-1, 0, 1].map(x => tube(Array.from({length: 9}, (_, i) => [.035 * Math.sin(i * 1.1), i * .05, 0]), .012, '#ff8a3c', {see: .9, at: [x * .13, 0, 0]}));
      g.traverse(m => { if (!m.isMesh) return; const one = q => { if (!q || !q.color) return q; if (!own.has(q)) { const n = q.clone(); own.set(q, [n, q.color.clone()]); } return own.get(q)[0]; }; m.material = Array.isArray(m.material) ? m.material.map(one) : one(m.material); }); for (const v of waves) w.add(v);
      a.hot = (k, T) => { for (const [m, c] of own.values()) m.color.copy(c).lerp(red, .62 * k); const v = new THREE.Box3().setFromObject(g), m = v.getCenter(new THREE.Vector3()); waves.forEach((q, i) => { const u = (T * .5 + i * .31) % 1; q.visible = k > .1; q.position.set(m.x + (i - 1) * Math.max(.1, (v.max.x - v.min.x) * .26), v.max.y + .04 + u * .12, m.z); q.scale.set(1 + .5 * Math.sin(T * 5 + i), k * Math.sin(u * 3.14), 1); }); };
    }
    if (s.thing_does == 'freezes') { const v = new THREE.Box3().setFromObject(g).getSize(new THREE.Vector3()), m = box(v.x * 1.15 + .04, g.high * 1.08, v.z * 1.15 + .04, '#bfeaff', {see: .45, at: [0, g.high * .52, 0], r: .03}); a.ice = group(m); g.add(a.ice); }
    const pool = can(.6, .6, .02, '#9fd8ff', {see: .75}); pool.visible = false; w.add(pool); a.pool = k => { pool.visible = k > .05; pool.scale.set(k * size, 1, k * size); if (a.home) pool.position.set(a.home[0], a.home[1] + .012, a.home[2]); };
  }
  if (a.p && s.does == 'calls') a.p.arms[1].hand.add(box(.05, .13, .014, '#1c1d22', {at: [-.034, -.05, .0], turn: [0, 1.57, 0], rough: .2}));
  if (a.p && s.does == 'digs') w.add(a.spade = group(can(.015, .015, .95, '#b07a45', {at: [0, -.4, 0]}), can(.014, .014, .13, '#2b2d33', {at: [0, .07, 0], turn: [0, 0, 1.57]}), box(.17, .24, .014, '#b9c4cf', {at: [0, -.97, 0], r: .006})));
  if (a.p && s.does == 'sits down' && !r.sits) w.add(at(group(can(.2, .2, .05, '#b07a45', {at: [0, .385, 0]}), [0, 1, 2, 3].map(i => can(.017, .022, .37, '#b07a45', {at: [Math.cos(i * 1.57 + .78) * .14, .185, Math.sin(i * 1.57 + .78) * .14]}))), a.stand[0], 0, a.stand[2], 0, a.p.tall));
  if (s.also && s.also != name && (a.also = actThing(s.also))) { const h = a.home || r.thing; a.also.position.set(h[0] - (real ? alone ? .7 : .42 : alone ? .75 : -.1), h[1], h[2] + (real ? .85 : .35)); let k = real ? .55 : .7; const into = ['goes in', 'comes out'].includes(s.thing_does) && !a.p && a.home && !real && !REAL[s.also]; if (into) { const g = a.g; a.also.position.set(h[0] - .34, h[1], h[2]); k = .95; g.big *= .55; a.home[0] += .34; } const high = !into && a.p && a.home && tall(s.also); if (high) { a.also.position.set(h[0] - .5, 0, h[2] - (high > 2.5 ? 2.2 : .9)); k = high / a.also.high; } const spot = !into && a.room && actSpot(a.also, a.also.position.toArray(), 0, k, {size: 1}, a.room, a.taken); if (spot && !(high && spot.big < k * .8)) { a.also.position.set(...spot.at); k = spot.big; } a.also.scale.setScalar(k); w.add(a.also); }
  if (a.p && (s.folk || []).length && !r.sits && !below && s.does != 'sleeps') {  // The others stand around, where there is room for them.
    a.p.visible = false; const room = actRoom(w); a.p.visible = true; const q0 = a.stand, spots = [[-.85, -.5], [.85, -.55], [-.45, -1.15], [.5, -1.2], [1.35, -1.1], [-1.35, -1.2], [0, -1.75], [.95, -1.9], [-.95, -1.9]].map(([x, z]) => [q0[0] + x, q0[2] + z]), taken = [];
    const free = ([x, z]) => { const b = new THREE.Box3(new THREE.Vector3(x - .2, .08, z - .2), new THREE.Vector3(x + .2, 1.6, z + .2)); return !(a.taken || []).some(v => v.min.x > -5 && v.intersectsBox(b)) && !room.near(x - .2, x + .2, z - .2, z + .2, v => v.box.intersectsBox(b) && b.intersectsTriangle(v.t)); };
    a.folk = []; for (const who of s.folk) { const at_ = spots.find(v => !taken.includes(v) && free(v)); if (!at_) break; taken.push(at_); const m = person(who); m.stand = [at_[0], 0, at_[1]]; m.turn = clamp((q0[0] - at_[0]) * .35, -.5, .5); w.add(m); a.folk.push(m); }
  }
  for (const m of [a.p, a.g, a.also, ...(a.more || []), ...(a.folk || [])]) if (m) m.userData.hero = 1;  // An art style shows them stronger than the room.
  return a;
}

function actCamera(a, t, T, E) {
  const {s, r, p, g} = a, from = new THREE.Vector3(...r.cam.at), look = new THREE.Vector3(...r.cam.look), focus = g && a.home ? new THREE.Vector3(a.home[0], a.home[1] + g.high * g.big * .5, a.home[2]) : p ? new THREE.Vector3(a.stand[0], 1.35 * p.tall, a.stand[2]) : look.clone(), size = g && a.home ? Math.max(.75, g.high * g.big, a.wide * 1.9) : .8;  // The picture is narrow, so what is wide needs a camera that is further away.
  const near = (v, d, turn, up) => { const q = from.clone().sub(look).normalize().multiplyScalar(d); q.applyAxisAngle(new THREE.Vector3(0, 1, 0), turn); return [v.clone().add(q).add(new THREE.Vector3(0, up, 0)), v.clone()]; };
  if (p && s.does == 'sleeps' && r.lie) { const m = new THREE.Vector3(...r.lie); from.set(m.x + 1.9 * (a.n % 2 ? 1 : -1), m.y + 2.1, m.z + 2.6); look.copy(m).add(new THREE.Vector3(0, .1, -.1)); }  // From above, or only the soles are seen.
  else if (p && !g && !a.below) { const d = (a.stand[0] - look.x) * .75; from.x += d; look.x += d; }  // Whoever is alone stands in the middle.
  if (!p && !a.below) { from.x += (focus.x - look.x) * .8; look.lerp(focus, .8); }  // Nobody stands beside it, so it may fill the picture.
  const far = from.distanceTo(look), wide = !p && !a.below ? Math.min(far, Math.max(2.6, size * 3.3)) : far, late = a.long > 3.6 && t > a.long * .56, half_ = late ? (t - a.long * .56) / (a.long * .44) : a.long > 3.6 ? t / (a.long * .56) : t / a.long;
  let half = half_, kind = s.camera; if (late) kind = {'close on thing': 'push in', 'close on face': 'zoom out', 'push in': g ? 'close on thing' : 'close on face', 'zoom in': 'zoom out', 'zoom out': g ? 'close on thing' : 'close on face', shake: 'close on face'}[kind] || kind;  // Nothing is looked at from one side for long.
  if (((a.folk || []).length || s.does == 'dances') && /^close/.test(kind)) kind = late ? 'zoom out' : 'push in';  // Who dances is seen from head to foot, and a crowd as well.
  if (s.many > 1 && g && a.home && kind != 'close on face') kind = 'the herd'; if (kind == 'close on face' && !p) kind = s.many > 1 ? 'the herd' : 'close on thing'; if (kind == 'close on thing' && (!g || !a.home)) kind = p ? 'close on face' : 'push in';
  const inside = s.thing_does == 'is cut open' && g && a.home && t > E + .15; if (inside) { kind = 'close on thing'; half = clamp((t - E) / Math.max(1, a.long - E)); }  // What is inside fills the picture.
  const side = (a.n % 2 ? 1 : -1) * (late ? -1 : 1), turn = side * mix(.2, -.06, half);
  let c, l; if (kind == 'close on face') { p.updateMatrixWorld(true); const f = p.head.localToWorld(new THREE.Vector3(0, .27, 0)); [c, l] = near(f, mix(2.5, 2.15, half), turn * .8, .05); } else if (kind == 'close on thing') [c, l] = near(focus, Math.max(inside ? 1.2 : 1.5, size * (inside ? 2.65 : 2.5)) * mix(1.06, .92, half), inside ? side * mix(.12, -.06, half) : turn * 1.7, size * .22);
  else if (kind == 'the herd') [c, l] = near(focus, Math.max(3.4, size * 4.2) * mix(1.04, .92, half), turn, size * .5 + .5);  // All of them are to be seen.
  else { const k = kind == 'zoom in' ? mix(1, .62, late ? 1 : later(t, E - .1, .3)) : kind == 'zoom out' ? mix(.6, 1.06, late ? 1 : later(t, E - .1, .55)) : mix(1.04, .88, half); [c, l] = near(look.clone().lerp(focus, clamp(1.05 - k) * (a.below ? .5 : .9)), wide * k, turn, 0); }
  if (kind == 'shake' || ['explodes', 'falls', 'breaks'].includes(s.thing_does) && !late) { const k = t > E ? Math.exp(-(t - E) * 5) * .07 : 0; c.x += k * wob(T, 11); c.y += k * wob(T, 13, 1); }
  if (LOOK.now && LOOK.now.tiny && !a.below) { const v = c.clone().sub(l), d = v.length(); v.y = 0; v.normalize().multiplyScalar(d * 1.12); c = l.clone().add(v); c.y = l.y + d * .62; }  // Looked down at, like into a doll's house.
  c.y = Math.max(a.below ? -9 : .25, c.y); TOON.cam.position.copy(c); TOON.cam.lookAt(l); TOON.focus = c.distanceTo(l); TOON.cam.updateMatrixWorld();
}

function actText(text, x, y, size, fill, line = '#111', width = 940) { const look = LOOK.now; if (look && line == '#111') [fill, line] = look.text; pen.save(); pen.font = look && look.family ? `${size}px "${look.family}", "Arial Black", sans-serif` : `900 ${size}px "Arial Black", "Archivo Black", Arial, sans-serif`; pen.textAlign = 'center'; pen.textBaseline = 'middle'; const w = pen.measureText(text).width, k = Math.min(1, width / w); pen.translate(x, y); pen.scale(k, k); pen.lineJoin = 'round'; pen.lineWidth = size * .2; pen.strokeStyle = line; pen.strokeText(text, 0, 0); pen.fillStyle = fill; pen.fillText(text, 0, 0); pen.restore(); }

let actNow = null;
function actFrame(n) {
  const i = Math.max(0, actJob.timeline.findIndex(q => n / actJob.rate < q.end - 1e-6)), at_ = actJob.timeline[i], hold = LOOK.now && LOOK.now.hold || 1, T = Math.max(at_.start, (n - n % hold) / actJob.rate), s = actShots[i], t = T - at_.start, long = at_.end - at_.start;
  if (!actNow || actNow.n != i) { actNow = actBuild(s); actNow.n = i; actNow.long = long; }
  const a = actNow, word = (s.when && at_.words.find(([w]) => w.toLowerCase().replace(/[^\w ']/g, '').startsWith(s.when)) || [0, at_.start + long * .35])[1] - at_.start, E = i ? Math.max(.12, Math.min(word, long * .75)) : .12, {p, g} = a;
  if (a.r.tick) a.r.tick(T);
  if (p) {
    p.position.set(...a.stand); p.rotation.set(0, a.turn, 0, 'XYZ'); p.hips.position.y = .82; p.chest.rotation.set(0, 0, 0); p.chest.position.y = .02 + .0035 * wob(T, .33); p.says = p.chews = 0; [0, 1].forEach(j => { p.grip(j, 'rest'); p.arms[j].hand.rotation.y = 0; }); p.head.rotation.set(.03 * wob(T, .4), 0, 0); p.legs.forEach(l => { l.rotation.set(0, 0, 0); l.k.rotation.set(0, 0, 0); }); p.shut = 0; p.gaze = null;
    if (g && a.home) p.head.rotation.y = .18; if (a.r.swims) { p.position.y += .35 + .06 * wob(T, .35); p.legs.forEach((l, j) => l.rotation.x = .3 * wob(T, .7, j * 3)); }
    const before = t < E - .15 && ['scared', 'surprised'].includes(s.feels), feels = before ? 'calm' : s.feels;
    if (a.by) p.position.set(a.by.at[0], p.position.y, a.by.at[2]);  // Whoever pushes something stands right at it.
    (POSES[s.does] || POSES.stands)(p, t, T, E, {long, feels, flat: a.by && a.by.flat, on: g && a.home && a.home[1] > .25, low: g && a.home ? clamp((1.29 - (a.home[1] + g.high * g.big * .8) / p.tall) / .6 - .5) : 0, edge: g && a.home ? clamp((a.home[1] + g.high * g.big * .8) / p.tall - .84, .14, .5) : .3, lie: a.r.lie, w: clamp((a.wide || .15) + .012, .07, .3), h: clamp(a.home ? a.home[1] - .5 : .35, .05, .6)});
    if (!TOUCH[s.does] && !['sleeps', 'falls', 'digs', 'points'].includes(s.does)) p.chest.rotation.x += BENT[feels] || 0;
    if (a.r.sits) { p.hips.position.y = .82; p.rotation.y = 0; p.legs.forEach(l => { l.rotation.x = -1.45; l.k.rotation.x = 1.2; }); if (!g || a.home) { p.reach(0, -.2, .3, .42); p.reach(1, .2, .3, .42); } }
    const mood = p.shut ? 'asleep' : FACES[s.does] || feels, shock = !before && ['scared', 'surprised'].includes(feels), says = p.says || s.speaker && s.speaker == s.who, said = !says ? 0 : at_.words.length ? at_.words.some(([w, q], j) => T >= q && T < Math.min(q + .12 + w.length * .045, (at_.words[j + 1] || [0, 1e9])[1])) : 1;
    p.face(mood, T, p.gaze || (g && a.home ? [.7, a.home[1] < .4 ? -.7 : -.2] : [0, 0]), Math.max(p.chews, said * (.35 + .65 * Math.abs(wob(T, 3.3)))), 'calm', p.shut ? 1 : shock ? (t - E + .15) / .14 : t / .25);
    if (a.spade) { p.updateMatrixWorld(true); const l = p.arms[0].hand.getWorldPosition(new THREE.Vector3()), q = p.arms[1].hand.getWorldPosition(new THREE.Vector3()); a.spade.position.copy(q); a.spade.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), l.sub(q).normalize()); a.spade.scale.setScalar(p.tall); }
  }
  (a.folk || []).forEach((m, i) => { const T_ = T + (i + 1) * .29; m.position.set(...m.stand); m.rotation.set(0, m.turn, 0, 'XYZ'); m.hips.position.y = .82; m.chest.rotation.set(0, 0, 0); m.chest.position.y = .02 + .0035 * wob(T_, .33); m.says = m.chews = 0; [0, 1].forEach(j => { m.grip(j, 'rest'); m.arms[j].hand.rotation.y = 0; }); m.head.rotation.set(.03 * wob(T_, .4), 0, 0); m.legs.forEach(l => { l.rotation.set(0, 0, 0); l.k.rotation.set(0, 0, 0); }); m.shut = 0; m.gaze = null;
    const does = s.folk_does || 'stands'; (POSES[does] || POSES.stands)(m, t, T_, E, {long, feels: s.feels, w: .15, h: .35, edge: .3, low: 0}); m.face(FACES[does] || s.feels, T_, [0, 0], 0, 'calm', t / .25); });
  if (g) {
    const o = {long, alone: !a.p, stands: REAL[s.thing], burst: a.burst, fire: a.fire, rays: a.rays, more: a.more || [], pool: a.pool, also: a.also, dark: k => { a.dark = k; }, hot: (k, T) => { if (a.hot) a.hot(k, T); }, ice: k => { if (a.ice) { a.ice.visible = k > .02; a.ice.scale.set(1, Math.max(.01, k), 1); } }}, deed = s.thing_does == 'multiplies' && !a.more || REAL[s.thing] && FIXED.has(s.thing_does) ? 'sits' : s.thing_does; g.visible = true; g.scale.setScalar(g.big);
    if (a.home) { g.position.set(...a.home); g.rotation.set(0, g.thing.flat ? .12 : p ? -.55 : -.4, 0); }
    else { p.updateMatrixWorld(true); const l = p.arms[0].hand.getWorldPosition(new THREE.Vector3()), q = p.arms[1].hand.getWorldPosition(new THREE.Vector3()), one = s.does == 'throws'; g.position.copy(one ? q : l.add(q).multiplyScalar(.5)); g.position.y += s.does == 'gives' ? .035 : -g.high * g.big * .42; g.position.z += s.does == 'gives' ? .05 : s.does == 'hugs' ? -.1 : .05; g.rotation.set(0, a.turn, 0); if (one && t > E) { const k = t - E; g.position.x += k * 2.6; g.position.y += k * 1.9 - k * k * 2.2; g.rotation.z = -k * 7; } if (s.does == 'eats') g.scale.multiplyScalar(1 - .45 * clamp((t - E) / 2)); }
    for (const m of [a.burst, a.fire, a.rays]) m.position.copy(g.position); a.rays.position.z -= .3; if (s.many > 1 && deed != 'multiplies') DEEDS.multiplies(g, t, T, -.6, o); (DEEDS[deed] || DEEDS.sits)(g, t, T, E, o); g.live(T, ['runs', 'flies in', 'jumps'].includes(deed)); (a.more || []).forEach(m => m.live(T, false));
  }
  if (a.also) a.also.live(T, false);
  actCamera(a, t, T, E); TOON.time = T; TOON.draw(); pen.imageSmoothingQuality = 'high'; pen.drawImage(actGL, 0, 0, 1080, 1920); LOOKS.over(pen); if (a.dark) { pen.fillStyle = `rgba(6,7,24,${.66 * a.dark})`; pen.fillRect(0, 0, 1080, 1920); }
  if (s.end) { const k = later(t, .1, .3), y = 470; if (s.im) { pen.save(); pen.beginPath(); pen.arc(540, y - 90, 170 * k, 0, TAU_); pen.lineWidth = 22; pen.strokeStyle = '#111'; pen.stroke(); pen.clip(); pen.drawImage(s.im, 540 - 170 * k, y - 90 - 170 * k, 340 * k, 340 * k); pen.restore(); } actText(s.end.toUpperCase(), 540, y + 160, 92 * k + 1, '#ffffff'); pen.save(); pen.translate(540, y + 310); pen.scale(k, k); const q = 1 - .08 * hop((t - .9) / .3); pen.scale(q, q); pen.fillStyle = '#e02f2f'; pen.strokeStyle = '#111'; pen.lineWidth = 12; pen.beginPath(); pen.roundRect(-260, -62, 520, 124, 62); pen.stroke(); pen.fill(); pen.restore(); actText('SUBSCRIBE', 540, y + 314, 58 * k + 1, '#ffffff', '#e02f2f'); return; }
  if (s.cover && t < 1.7) { const k = Math.min(later(t, -.3, .3), 1 - later(t, 1.45, .25)); if (k > .02) { actText(s.cover[0], 540, 430, 118 * k, '#ffffff'); if (s.cover[1]) actText(s.cover[1], 540, 570, 118 * k, '#ffc62e'); } }
  else { const text = s.shout || s.label; if (text && t > E - .05 && t < long - .08) { const k = later(t, E - .05, .16); let x = 540, y = 400; if (!s.shout && g) { const v = g.position.clone().add(new THREE.Vector3(0, g.high * g.big, 0)).project(TOON.cam); x = clamp((v.x + 1) * 540, 260, 820); y = clamp((1 - v.y) * 960 - 80, 240, 1150); }  // A name stands above its thing.
    actText(text, x, y, (s.shout ? 128 : 88) * (k + .12 * hop((t - E) / .3)), s.shout ? '#ffc62e' : '#ffffff'); } }
}
let actJob = null;
async function actOpen(job) {
  actJob = job; await LOOKS.choose(job); TOON.start(actGL); actShots.length = 0; actShots.push(...job.shots);
  for (const [name, d] of Object.entries(job.book || {})) if (d.art && (d.own || [...(job.painted || []), ...(job.wild || [])].includes(name) || !(typeof solidThing == 'function' && solidThing(grownUp(name))))) { try { actBook[name] = (job.wild || []).includes(name) ? await cushion(d.art, name, job.eyes[name]) : await cushion(d.art); } catch (e) { /* It is left out, which is better than no film. */ } }
  for (const s of job.shots) if (s.picture) { const im = new Image(); await new Promise(k => { im.onload = im.onerror = k; im.src = s.picture; }); if (im.width) s.im = im; }
}
window.open_ = async job => { actSets = job.sets || {}; return actOpen(job); }; window.frame = actFrame;
