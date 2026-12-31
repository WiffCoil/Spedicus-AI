// What can be measured in a finished picture without a model that has eyes. critic.py makes scores and sentences from these numbers, and says there what they mean.
//   CRITIC.watch()     from now on it is written down where the heads are, and what the place looks like without the actors
//   CRITIC.note()      what was written down for the picture that has just been drawn, with that picture before its style was painted over it
//   CRITIC.look(job)   {styled: how many, plain: how many, notes: [note or null], pairs: [[i, j]]} -> the numbers of each picture and of each pair of neighbors
// Colors are measured as people see them (Lab: L is light 0..100, a and b are the color), and a difference of 2 can just be seen.
const CRITIC = (() => {
  const me = {}; let heads = [];
  me.watch = () => {
    // Where the eyes and the mouth are on the canvas, from 0 to 1. One that is drawn on a sheet of its own first has the same places there.
    const point = (m, x, y) => [(m.a * x + m.c * y + m.e) / 1080, (m.b * x + m.d * y + m.f) / 1920], was = head, over = ANIMALS.over;
    head = (x, y, s, f, q) => { const u = (f && f.yaw || 0) * 27, k = c.getTransform().translate(x, y).rotate((f && f.tilt || 0) * 57.3).scale(s); heads.push({eyes: [point(k, u - 60, 10), point(k, u + 60, 10)], mouth: point(k, u, 102), size: Math.hypot(k.a, k.b) / 1080}); return was(x, y, s, f, q); };
    ANIMALS.over = (ctx, d, o) => {
      const [name] = d.animal, [a, b, w, h] = d.box, [X, Y] = ANIMALS.size(name), k = 400 / Math.max(w, h), s = d.real ? 1 : 720 / Math.max(X, Y), e = n => d.real ? 0 : 24 + (720 - n * s) / 2, m = ctx.getTransform().translate((e(X) - a - w / 2) * k, (e(Y) - b - h) * k).scale(s * k), eyes = ANIMALS.eyes(name);
      if (eyes.length) heads.push({eyes: eyes.map(([x, y]) => point(m, x * X, y * Y)), mouth: null, size: Math.hypot(m.a, m.b) * eyes[0][2] * X / 40 / 1080}); return over(ctx, d, o); };
    brush.keep = true;
  };
  me.begin = () => { heads = []; brush.place = brush.plain = null; };
  const small = (from, w) => { if (!from) return null; const q = Object.assign(document.createElement('canvas'), {width: w, height: w * 16 / 9}), g = q.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(from, 0, 0, w, w * 16 / 9); return q.toDataURL('image/jpeg', .9); };
  me.note = () => JSON.stringify({heads, place: small(brush.place, 270), plain: small(brush.plain, 540)});

  // ---- a picture as numbers ----
  const LINEAR = Float32Array.from({length: 256}, (_, i) => (i /= 255) <= .04045 ? i / 12.92 : ((i + .055) / 1.055) ** 2.4), ROOT = Float32Array.from({length: 4097}, (_, i) => (i /= 4096) > .008856 ? Math.cbrt(i) : 7.787 * i + 16 / 116);
  const sheet = document.createElement('canvas'), pen = sheet.getContext('2d', {willReadFrequently: true});
  async function open(src, w) {
    const i = new Image(); i.src = src; await i.decode(); const h = Math.round(w * i.height / i.width / 16) * 16 || 16; sheet.width = w; sheet.height = h; pen.imageSmoothingQuality = 'high'; pen.drawImage(i, 0, 0, w, h); const d = pen.getImageData(0, 0, w, h).data, L = new Float32Array(w * h), a = new Float32Array(w * h), b = new Float32Array(w * h);
    for (let n = 0, p = 0; n < w * h; n++, p += 4) { const r = LINEAR[d[p]], g = LINEAR[d[p + 1]], v = LINEAR[d[p + 2]], y = ROOT[(.2126 * r + .7152 * g + .0722 * v) * 4096 | 0]; L[n] = 116 * y - 16; a[n] = 500 * (ROOT[Math.min(1, (.4124 * r + .3576 * g + .1805 * v) / .9505) * 4096 | 0] - y); b[n] = 200 * (y - ROOT[Math.min(1, (.0193 * r + .1192 * g + .9505 * v) / 1.089) * 4096 | 0]); }
    return {w, h, L, a, b};
  }
  const half = q => { const w = q.w >> 1, h = q.h >> 1, o = {w, h}; for (const k of ['L', 'a', 'b']) { const s = q[k], t = o[k] = new Float32Array(w * h); for (let y = 0, n = 0; y < h; y++) for (let x = 0, p = y * 2 * q.w; x < w; x++, n++, p += 2) t[n] = (s[p] + s[p + 1] + s[p + q.w] + s[p + q.w + 1]) / 4; } return o; };
  const tower = q => { const all = [q]; while (all.length < 6) all.push(half(all.at(-1))); return all; };
  const far = (p, i, q, j) => Math.hypot(p.L[i] - q.L[j], p.a[i] - q.a[j], p.b[i] - q.b[j]), mean = l => l.length ? l.reduce((a, v) => a + v, 0) / l.length : 0;
  const share = (list, k) => list[Math.min(list.length - 1, Math.floor(list.length * k))];
  // How much happens at each size: what is lost when the picture is made half as large, and once more, and so on.
  const grain = t => t.slice(0, 5).map((q, k) => { const s = t[k + 1]; let sum = 0; for (let y = 0; y < s.h * 2; y++) for (let x = 0; x < s.w * 2; x++) sum += Math.abs(q.L[y * q.w + x] - s.L[(y >> 1) * s.w + (x >> 1)]); return sum / (s.w * s.h * 4); });
  // Which way the marks run: how much of the finest change goes in each of 8 directions.
  function ways(q) { const out = new Array(8).fill(0); let all = 1e-6; for (let y = 1; y < q.h - 1; y++) for (let x = 1; x < q.w - 1; x++) { const n = y * q.w + x, u = q.L[n + 1] - q.L[n - 1], v = q.L[n + q.w] - q.L[n - q.w], m = Math.hypot(u, v); if (m > 2) { out[Math.floor((Math.atan2(v, u) / Math.PI + 2) * 8 + .5) % 8] += m; all += m; } } return out.map(v => v / all); }
  // Whether the marks come again and again at the same distance, 0..1: a knitted cloth is calm to look at, and as many marks without any order are not.
  // In 24 squares the fine marks are compared with themselves, moved further and further in 12 directions. Where they match again after they did not, there is a pattern.
  function order(q, s) {
    const N = 64, found = [], v = new Float32Array(N * N); for (let r = 0; r < 6; r++) for (let k = 0; k < 4; k++) {
      const X = Math.floor((q.w - N) * (k + .5) / 4), Y = Math.floor((q.h - N) * (r + .5) / 6); let m = 0, sum = 0; for (let y = 0, i = 0; y < N; y++) for (let x = 0; x < N; x++, i++) { const p = Y + y, o = X + x; v[i] = q.L[p * q.w + o] - s.L[Math.min(s.h - 1, p >> 3) * s.w + Math.min(s.w - 1, o >> 3)]; m += v[i]; }
      m /= N * N; for (let i = 0; i < N * N; i++) { v[i] -= m; sum += v[i] * v[i]; } if (sum < N * N) { continue; } let best = 0;
      for (let a = 0; a < 12; a++) { let low = 1; for (let d = 2; d < 26; d++) { const u = Math.round(Math.cos(a * Math.PI / 12) * d), w = Math.round(Math.sin(a * Math.PI / 12) * d); let c = 0, e = 0, f = 0; for (let y = 0; y < N - w; y++) for (let x = Math.max(0, -u); x < N - Math.max(0, u); x++) { const i = y * N + x, g = v[i], h = v[i + w * N + u]; c += g * h; e += g * g; f += h * h; } c /= Math.sqrt(e * f) + 1; low = Math.min(low, c); best = Math.max(best, Math.min(c, c - low)); } } found.push(best); }
    return mean(found); }
  // Thin marks that are darker, or lighter, than both sides of them.
  function lines(q) { let dark = 0, light = 0; for (let y = 3; y < q.h - 3; y++) for (let x = 3; x < q.w - 3; x++) { const n = y * q.w + x, m = q.L[n]; let d = 0, l = 0; for (const o of [3, 3 * q.w]) { const p = q.L[n - o], r = q.L[n + o]; d = Math.max(d, Math.min(p, r) - m); l = Math.max(l, m - Math.max(p, r)); } if (d > 9) dark++; if (l > 9) light++; } return [dark / (q.w * q.h), light / (q.w * q.h)]; }

  function colors(q, whole) {
    const n = q.w * q.h, L = Float32Array.from(q.L).sort(), bins = new Map(); let chroma = 0, A = 0, B = 0, spread = 0, gaudy = 0;
    for (let i = 0; i < n; i++) { const k = Math.hypot(q.a[i], q.b[i]); chroma += k; A += q.a[i]; B += q.b[i]; if (k > 60) gaudy++; const name = [q.L[i] / 14, q.a[i] / 16, q.b[i] / 16].map(Math.round).join(); bins.set(name, (bins.get(name) || 0) + 1); }
    A /= n; B /= n; for (let i = 0; i < n; i++) spread += Math.hypot(q.a[i] - A, q.b[i] - B);
    // Two strong colors that are equally light and meet each other seem to tremble: red letters on green.
    let shrill = 0; for (let y = 0; y < q.h - 2; y++) for (let x = 0; x < q.w - 2; x++) { const i = y * q.w + x; for (const j of [i + 2, i + 2 * q.w]) { const k = Math.hypot(q.a[i], q.b[i]), m = Math.hypot(q.a[j], q.b[j]); if (k > 42 && m > 42 && Math.abs(q.L[i] - q.L[j]) < 14 && (q.a[i] * q.a[j] + q.b[i] * q.b[j]) / k / m < .1) { shrill++; break; } } }
    return {light: mean(whole.L), low: share(L, .05), high: share(L, .95), chroma: chroma / n, a: A, b: B, spread: spread / n, gaudy: gaudy / n, shrill: shrill / n, /* how many different ones there are */ colors: [...bins.values()].filter(v => v > n * .01).length};
  }

  // The actors are where the plain picture differs from the empty place. At their outline, how different are the colors on both sides, or is there a line between them?
  function mask(plain, place) { const m = new Uint8Array(plain.w * plain.h); let n = 0; for (let i = 0; i < m.length; i++) if (far(plain, i, place, i) > 14) { m[i] = 1; n++; } return n / m.length > .004 && n / m.length < .8 ? m : null; }
  function stand(q, m) {
    const R = 5, all = []; for (let y = R; y < q.h - R; y += 2) for (let x = R; x < q.w - R; x++) {
      const i = y * q.w + x; if (!m[i] || m[i - 1] && m[i + 1] && m[i - q.w] && m[i + q.w]) continue;
      const s = [[0, 0, 0, 0], [0, 0, 0, 0]], rim = [0, 0]; let square = 0; for (let v = -R; v <= R; v++) for (let u = -R; u <= R; u++) { const j = i + v * q.w + u, k = Math.abs(u) < 2 && Math.abs(v) < 2; if (k) { rim[0] += q.L[j]; rim[1]++; continue; } const t = s[m[j]]; t[0]++; t[1] += q.L[j]; t[2] += q.a[j]; t[3] += q.b[j]; square += q.L[j] ** 2; }
      if (s[0][0] < 12 || s[1][0] < 12) continue; const [o, w] = s.map(t => t.slice(1).map(v => v / t[0])), d = Math.hypot(...o.map((v, k) => v - w[k])), r = rim[0] / rim[1], edge = Math.max(0, Math.min(o[0], w[0]) - r, r - Math.max(o[0], w[0])), rough = Math.sqrt(Math.max(0, square / (s[0][0] + s[1][0]) - (s[0][0] * o[0] ** 2 + s[1][0] * w[0] ** 2) / (s[0][0] + s[1][0])));
      all.push(Math.max(d, edge * 1.5) / (1 + rough / 40));
    } all.sort((a, b) => a - b); return all.length < 20 ? null : {middle: share(all, .5), low: share(all, .2), lost: all.filter(v => v < 7).length / all.length}; }

  // ---- faces ----
  // Sums from the upper left corner, so that the mean of any rectangle takes four numbers.
  function sums(q) { const w = q.w + 1, o = {w, W: q.w, H: q.h}; for (const k of ['L', 'a', 'b']) { const t = o[k] = new Float64Array(w * (q.h + 1)); for (let y = 0; y < q.h; y++) for (let x = 0, r = 0; x < q.w; x++) { r += q[k][y * q.w + x]; t[(y + 1) * w + x + 1] = t[y * w + x + 1] + r; } } return o; }
  const box = (s, k, x, y, d) => { const l = Math.round(Math.min(s.W - 1, Math.max(0, x))), t = Math.round(Math.min(s.H - 1, Math.max(0, y))), r = Math.min(s.W, Math.max(l + 1, Math.round(x + d))), u = Math.min(s.H, Math.max(t + 1, Math.round(y + d))), q = s[k], w = s.w; return (q[u * w + r] - q[t * w + r] - q[u * w + l] + q[t * w + l]) / (r - l) / (u - t); };
  // One part of a face as a small grid of colors.
  function part(s, [x, y], size, [u, v], dx = 0, dy = 0) { const n = 12, d = u * 2 * size * s.W / n, out = {L: [], a: [], b: []}, m = Math.round(v / u * n); x = x * s.W - u * size * s.W + dx * d; y = y * s.H - v * size * s.W + dy * d; for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) for (const k of ['L', 'a', 'b']) out[k].push(box(s, k, x + i * d, y + j * d, d)); out.n = n; return out; }
  const edges = ({L, n}) => L.map((v, i) => Math.max(...[i % n ? i - 1 : i, i % n < n - 1 ? i + 1 : i, i >= n ? i - n : i, i < L.length - n ? i + n : i].map(j => Math.abs(L[j] - v))));
  // How much of the styled part can be told from the plain one, whatever the style does with its colors: it may be turned to its opposite, or only its lines may be left.
  // The middle counts most, or the hair above an eye that is gone would be taken for the eye.
  const heavy = (N, n) => { const m = N / n, w = Array.from({length: N}, (_, i) => Math.exp(-(((i % n + .5) / n * 2 - 1) ** 2 + ((Math.floor(i / n) + .5) / m * 2 - 1) ** 2) * 2)), s = w.reduce((a, v) => a + v, 0); return w.map(v => v / s); };
  const level = (row, w) => { const m = row.reduce((s, v, i) => s + v * w[i], 0); return row.map((v, i) => (v - m) * Math.sqrt(w[i])); }, dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
  function known(base, q, w) {
    let good = 0, all = 0; const N = q.L.length * .6, F = base.length;
    for (const k of ['L', 'a', 'b']) { const left = level(q[k], w), was = dot(left, left); for (const f of base) { const d = dot(f, left); for (let i = 0; i < left.length; i++) left[i] -= d * f[i]; } good += Math.max(0, was - dot(left, left) * (N - 1) / (N - 1 - F)); all += was; }
    return {sign: Math.sqrt(good), sure: good / (all + 4)};
  }
  function basis(p, w) { const out = []; for (const row of [p.L, p.a, p.b, edges(p)]) { const f = level(row, w); for (const o of out) { const d = dot(f, o); f.forEach((v, i) => f[i] -= d * o[i]); } const s = Math.sqrt(dot(f, f)); if (s > .5) out.push(f.map(v => v / s)); } return out; }
  function face(P, S, h) {
    const out = {size: h.size * 280};
    for (const [name, spots, reach] of [['eyes', h.eyes, [50, 50]], ['mouth', h.mouth ? [h.mouth] : [], [66, 44]]]) {
      const seen = []; for (const at of spots) {
        if (at[0] < .03 || at[0] > .97 || at[1] < .02 || at[1] > .98) continue; const p = part(P, at, h.size, reach), m = mean(p.L); if (Math.sqrt(mean(p.L.map(v => (v - m) ** 2))) < 3) continue; // Something is in front of it, or it is no more than a line.
        const w = heavy(p.L.length, p.n), f = basis(p, w), at_ = (x, y) => ({...known(f, part(S, at, h.size, reach, x, y), w), x, y}), worth = q => q.sign * q.sure * (1 - .06 * Math.hypot(q.x, q.y)), better = (a, b) => worth(b) > worth(a) ? b : a; let best = at_(0, 0); // The style may have bent the picture, so it is looked for around its place as well.
        for (let y = -6; y <= 6; y += 2) for (let x = -6; x <= 6; x += 2) best = better(best, at_(x, y)); const {x, y} = best; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) best = better(best, at_(x + i, y + j)); seen.push(best);
      }
      if (seen.length) out[name] = {sign: mean(seen.map(b => b.sign)), sure: mean(seen.map(b => b.sure)), shift: Math.max(...seen.map(b => Math.hypot(b.x, b.y)))};
    }
    return out; }

  // Where the words stand, see captions in shorts.py: how light each spot is there, in ten steps.
  function words(q) { const out = new Array(10).fill(0); let n = 0; for (let y = Math.floor(q.h * .56); y < q.h * .68; y++) for (let x = Math.floor(q.w * .1); x < q.w * .9; x++, n++) out[Math.min(9, Math.max(0, Math.floor(q.L[y * q.w + x] / 10)))]++; return out.map(v => v / n); }
  function change(S, P) { let sum = 0; for (let i = 0; i < S.L.length; i++) sum += far(S, i, P, i); return sum / S.L.length; }
  // How the light of the plain picture comes back: the same way round, turned to its opposite, or not at all.
  function same(S, P, k) { const m = mean(S[k]), n = mean(P[k]); let a = 0, b = 0, d = 0; for (let i = 0; i < S.L.length; i++) { const u = S[k][i] - m, v = P[k][i] - n; a += u * v; b += u * u; d += v * v; } return a / Math.sqrt(b * d + 1); }
  // Two neighbors: only where nothing moves in the plain pictures.
  function flicker(a, b, p, q) { let n = 0, sum = 0, much = 0, L = 0; for (let i = 0; i < a.L.length; i++) { if (p && q && far(p, i, q, i) > 2.5) continue; const d = far(a, i, b, i); n++; sum += d; L += a.L[i] - b.L[i]; if (d > 10) much++; } return n < a.L.length * .1 ? null : {change: sum / n, much: much / n, light: Math.abs(L / n)}; }

  me.look = async job => {
    const S = [], P = [], W = 540, out = [];
    for (let i = 0; i < job.styled; i++) S.push(tower(await open('critic/styled/' + i, W))); 
    // The picture before the style was painted over it is better than one that was drawn without a style: many styles hold their pictures longer, and so another eye may just blink there.
    for (let i = 0; i < job.styled; i++) { const from = job.notes[i] && job.notes[i].plain || i < job.plain && 'critic/plain/' + i; P.push(from ? tower(await open(from, W)) : null); }
    for (let i = 0; i < S.length; i++) {
      const s = S[i], p = P[i] && P[i][0].h == s[0].h ? P[i] : null, note = job.notes[i], q = s[2], one = {...colors(q, s[3]), grain: grain(s), ways: ways(s[0]), order: order(s[0], s[3]), lines: lines(s[1]), words: words(s[1])};
      if (p) { Object.assign(one, {change: change(s[2], p[2]), change_fine: change(s[0], p[0]), same: ['L', 'a', 'b'].map(k => same(s[3], p[3], k)), plain: {grain: grain(p), ways: ways(p[0]), lines: lines(p[1]), ...(({light, low, high, chroma, a, b, spread}) => ({light, low, high, chroma, a, b, spread}))(colors(p[2], p[3]))}}); }
      if (p && note) {
        const place = note.place && half(await open(note.place, 270)), m = place && place.h == p[2].h && mask(p[2], place); if (m) { one.actors = stand(q, m); one.actors_plain = stand(p[2], m); }
        const A = sums(p[0]), B = sums(s[0]); one.faces = (note.heads || []).filter(h => h.size * 280 > .07).map(h => face(A, B, h)).filter(f => f.eyes || f.mouth);
      }
      out.push(one);
    }
    return {pictures: out, pairs: (job.pairs || []).map(([i, j]) => flicker(S[i][2], S[j][2], P[i] && P[i][2], P[j] && P[j][2]))};
  };
  return me;
})();
