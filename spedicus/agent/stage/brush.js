// An art style over the drawn stage: a dream in watercolor, a memory like an old film, a whole story in crayon. The styles are those of the solid stage, see paints.js.
// That one knows of every point how far away it is and which part it belongs to. Here there is only the finished picture, and the place without the actors.
// So a part is where one colour is, and an actor is where the picture differs from the empty place.
//   brush.behind()          the place is drawn, and the actors come next
//   brush.over(id, t, key, k)   turn what is drawn into the style, k = 0..1 how much of it. Nothing is painted twice for the same key.
const brush = (() => {
  const me = {off: false, now: '', heads: []}, place = document.createElement('canvas'), sheet = document.createElement('canvas'), made = new Map();
  let gl, size = 0, tex = {}, half, wide, last = '';
  const VERTEX = `#version 300 es
in vec2 p; out vec2 u0; void main(){ u0 = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }`;
  const HEAD = `#version 300 es
precision highp float; precision highp int; in vec2 u0; out vec4 done; uniform sampler2D c, b, f, ink; uniform vec2 px; uniform float t; uniform vec4 heads[4]; const float focus = 4.; ${PAINT_NOISE}
vec3 C(vec2 p){ return textureLod(c, p, 0.).rgb; }\n`;
  // First pass: the colour of each point, and in alpha which part it is. 1 more for the actors.
  // For the styles of studio.js the shadow at his feet, which lies lower than own, does not count as a part of him: it is the floor in a darker tone.
  const PARTS = `uniform float own; void main(){ vec3 k = C(u0), v = floor(k * 5. + .5); float s = 0.; for (int i = 0; i < 9; i++) { vec2 q = u0 + (vec2(i % 3, i / 3) - 1.) * px * 2.5; vec3 x = C(q), y = textureLod(b, q, 0.).rgb; float d = step(.035, distance(x, y)); if (d > .5 && q.y < own) { float r = dot(x, y) / max(dot(y, y), .001); if (r < .98 && r > .2 && distance(x, y * r) < .035 && lum(y) > .06) d = 0.; } s += d; } done = vec4(k, dot(v, vec3(1., 6., 36.)) / 240. + .02 + step(4.5, s)); }`;
  const BODY = `vec4 F(vec2 p){ return textureLod(f, p, 0.); }
float hero(vec2 p){ return step(1., F(p).a); }
float face(vec2 p){ return 0.; }
// Where a head is, the stage knows exactly. The styles of studio.js ask for it; those in paints.js were made without.
const float drawn = 1.; float head(vec2 p){ float s = 0.; for (int i = 0; i < 4; i++) if (heads[i].z > 0.) { vec2 v = (p - heads[i].xy) / heads[i].zw; s = max(s, smoothstep(1.15, .85, dot(v, v))); } return s * hero(p); }
// Only where an actor ends, line or not.
float edgeOf(vec2 p, float w){ float m = hero(p), s = 0.; if (m < .5) return 0.; for (int i = 0; i < 8; i++) { float a = float(i) * .7854; s += abs(hero(p + vec2(cos(a), sin(a)) * px * w) - m); } return s * m / 4.; }
float front(vec2 p){ return max(hero(p), .45); }
float Z(vec2 p){ return mix(6., 3.4, hero(p)); }
vec3 soft(vec2 p, float r){ vec3 m = C(p), s = m; float k = 1.; for (int i = 0; i < 14; i++) { float a = float(i) * 2.4; vec3 q = C(p + vec2(cos(a), sin(a)) * px * r * .7 * sqrt((float(i) + .5) / 14.)); float w = smoothstep(.2, .1, distance(q, m)); s += q * w; k += w; } return s / k; }
float bump(vec2 p, float s, float o){ vec2 e = vec2(-.6, .8) * o; return fbm(p * s + e) - fbm(p * s - e); }
float near(vec2 p, float r){ float s = 0.; for (int i = 0; i < 8; i++) { float a = float(i) * .785; s += hero(p + vec2(cos(a), sin(a)) * px * r) / 8.; } return s; }
// Light: an actor is a little darker at the lower right, and everything else as it was painted.
float shade(vec2 p){ return hero(p) < .5 ? 1. : mix(.62, 1.02, smoothstep(.3, .75, near(p + vec2(.5, -.6) * px * 26., 20.))); }
vec3 norm(vec2 p){ float o = 14.; vec2 g = vec2(near(p + vec2(o, 0.) * px, o) - near(p - vec2(o, 0.) * px, o), near(p + vec2(0., o) * px, o) - near(p - vec2(0., o) * px, o)); g += vec2(lum(C(p + vec2(3., 0.) * px)) - lum(C(p - vec2(3., 0.) * px)), lum(C(p + vec2(0., 3.) * px)) - lum(C(p - vec2(0., 3.) * px))) * .6; return normalize(vec3(-g * 1.6, 1.)); }
// Most things have a dark line around them already, and what is wanted is that line, or else where the colour changes.
float edge(vec2 p, float w){ vec3 m = C(p); float s = 0., d = 0.; for (int i = 0; i < 12; i++) { float a = float(i) * .5236; vec3 q = C(p + vec2(cos(a), sin(a)) * px * w * (i % 2 == 0 ? .5 : 1.)); s += smoothstep(.12, .34, distance(q, m)); d += smoothstep(.05, .3, lum(q) - lum(m)); } return clamp(max(s / 5., smoothstep(.2, .08, lum(m)) * d / 2.), 0., 1.); }
${PAINT_POP} ${PAINT_ROWS}
`, MAIN = `
void main(){ vec2 u = u0, at = u / px; vec3 col = vec3(0.); vec4 col4 = vec4(0.); `;
  function program(text) {
    const p = gl.createProgram();
    for (const [kind, s] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, HEAD + text]]) { const x = gl.createShader(kind); gl.shaderSource(x, s); gl.compileShader(x); gl.attachShader(p, x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS) && !gl.isContextLost()) throw Error('an art style cannot be painted: ' + gl.getShaderInfoLog(x)); }
    gl.bindAttribLocation(p, 0, 'p'); gl.linkProgram(p); gl.useProgram(p); ['c', 'b', 'f', 'ink'].forEach((n, i) => gl.uniform1i(gl.getUniformLocation(p, n), i)); return p;
  }
  const texture = (unit, mips) => { const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, x); for (const [k, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MAG_FILTER, unit == 2 ? gl.NEAREST : gl.LINEAR], [gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : unit == 2 ? gl.NEAREST : gl.LINEAR]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return x; };
  function begin(w) {
    if (!gl) {
      gl = sheet.getContext('webgl2', {preserveDrawingBuffer: true, antialias: false, alpha: false}); if (!gl || !gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) throw Error('this browser cannot paint art styles');
      gl.getExtension('OES_texture_float_linear'); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
      tex = {c: texture(0), b: texture(1), f: texture(2), ink: texture(3, true)}; half = gl.createFramebuffer(); wide = gl.createFramebuffer();
    }
    if (size == w) return; size = w; last = ''; sheet.width = w; sheet.height = Math.round(w * H / W);
    for (const [unit, frame, x, k] of [[2, half, tex.f, 1], [3, wide, tex.ink, 2]]) { gl.activeTexture(gl.TEXTURE0 + unit); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, sheet.width / k | 0, sheet.height / k | 0, 0, gl.RGBA, gl.HALF_FLOAT, null); gl.bindFramebuffer(gl.FRAMEBUFFER, frame); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, x, 0); }
  }
  const tell = (p, time) => { gl.uniform2f(gl.getUniformLocation(p, 'px'), 1 / W, 1 / H); gl.uniform1f(gl.getUniformLocation(p, 't'), time); const x = gl.getUniformLocation(p, 'heads'); if (x) gl.uniform4fv(x, new Float32Array(16).map((_, i) => me.heads.at(-1 - (i >> 2))?.[i & 3] || 0)); };
  // A texture cannot be read while it is painted on, so the pass that paints it has nothing in its place.
  function pass(p, frame, k, unit, x, time, own = 0) {
    gl.useProgram(p); gl.uniform1f(gl.getUniformLocation(p, 'own'), own); gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, null); gl.bindFramebuffer(gl.FRAMEBUFFER, frame); gl.viewport(0, 0, sheet.width / k | 0, sheet.height / k | 0);
    tell(p, time); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindTexture(gl.TEXTURE_2D, x);
  }
  // The stage may be drawn smaller than it says, see live.js. What counts is how large it really is.
  const true_ = Object.getOwnPropertyDescriptor(HTMLCanvasElement.prototype, 'width').get;
  me.can = id => !me.off && Object.hasOwn(PAINTS, id);
  // Fewer pictures a second belong to most of the styles: paper and clay are moved by hand, and a drawn film has 15 of them.
  me.hold = id => me.can(id) ? Math.min(3, PAINTS[id].hold || 2) : 1;
  const copy = to => { const w = true_.call(cv), h = Math.round(w * H / W); if (to.width != w) to.width = w, to.height = h; const p = to.getContext('2d'); p.globalCompositeOperation = 'copy'; p.drawImage(cv, 0, 0, W, H, 0, 0, w, h); };
  me.behind = () => { me.heads = []; copy(me.place = place); };
  me.over = (id, t, key, k = 1) => {
    if (me.keep) copy(me.plain = document.createElement('canvas')); // For critic.js: the picture as it was before.
    if (!me.can(id) || k <= 0) return;
    const w = true_.call(cv); key = [id, key, w].join();
    try {
      begin(w);
      if (key != last) {
        const s = PAINTS[id]; if (made.get(id)?.of != s) made.set(id, {of: s, parts: made.get('parts') || program(PARTS), ink: s.ink && program(BODY + (s.help || '') + MAIN + s.ink + ' done = col4; }'), paint: program(BODY + (s.help || '') + MAIN + s.paint + ' done = vec4(clamp(col, 0., 1.), 1.); }')}); const m = made.get(id); made.set('parts', m.parts);
        for (const [unit, x, from] of [[0, tex.c, cv], [1, tex.b, place]]) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, x); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, from); }
        pass(m.parts, half, 1, 2, tex.f, t, s.help ? me.heads.length ? Math.min(...me.heads.slice(-4).map(h => h[1] - 3 * h[3])) : .3 : 0);
        if (m.ink) { pass(m.ink, wide, 2, 3, tex.ink, t); gl.generateMipmap(gl.TEXTURE_2D); }
        gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.useProgram(m.paint); gl.viewport(0, 0, sheet.width, sheet.height); tell(m.paint, t); gl.drawArrays(gl.TRIANGLES, 0, 3); if (gl.isContextLost()) throw Error('the graphics card lost the picture'); last = key;
      }
    } catch (e) { if (me.must) throw e; console.error(e); me.off = true; return; } // In the chat the film goes on in its usual look.
    c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = k; c.globalCompositeOperation = 'source-over'; c.drawImage(sheet, 0, 0, W, H); if (PAINTS[id].over == 'manuscript') PAINT_BORDER(c); c.restore();
  };
  // Whoever draws a face says so: its middle, and half of how wide and high it is, wherever the camera is. The last four count.
  me.face = (x, y, a, b) => { if (c.canvas != cv) return; const m = c.getTransform(), k = Math.sqrt(Math.abs(m.a * m.d - m.b * m.c)); me.heads.push([(m.a * x + m.c * y + m.e) / W, 1 - (m.b * x + m.d * y + m.f) / H, a * k / W, b * k / H]); if (me.heads.length > 40) me.heads.splice(0, 20); };
  const was = head; head = (x, y, s, ...more) => { me.face(x, y, 146 * s, 158 * s); return was(x, y, s, ...more); };
  const over = ANIMALS.over; ANIMALS.over = (pen, d, o) => { const [name] = d.animal, [a, b, w, h] = d.box, [wide_, high_] = ANIMALS.size(name), k = 400 / Math.max(w, h), s = d.real ? 1 : 720 / Math.max(wide_, high_), e = n => d.real ? 0 : 24 + (720 - n * s) / 2, all = ANIMALS.eyes(name), n = all.length, x = all.reduce((q, i) => q + i[0], 0) / n * wide_, y = all.reduce((q, i) => q + i[1], 0) / n * high_, r = Math.max(...all.map(i => i[2])) * wide_, far = Math.max(...all.map(i => Math.abs(i[0] * wide_ - x)));
    if (pen == c) me.face((e(wide_) - a - w / 2 + s * x) * k, (e(high_) - b - h + s * (y + r * .8)) * k, (far + r * 1.7) * s * k, r * 3 * s * k); return over(pen, d, o); };
  return me;
})();
