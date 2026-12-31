// The art styles of the solid stage. styles.json gives each one its title; here is how it is drawn. Every style belongs to one title only.
// The stage draws a film as always. A style then changes three things: what everything is made of (wear), how the finished picture is turned into
// paper, chalk or glass (paint), and the lettering. paint is a piece of GLSL that sets col. It can ask for:
//   C(u) the finished picture    F(u) the plain colour of a thing without light, and in .a which part it is    I(u) the lines, .a how strong
//   edge(u, w) 0 to 1 where one part ends, w wide    shade(u) how much light falls there, about 1    Z(u) how far away
//   hero(u) 1 where somebody or something is that the line is about    face(u) 1 on that person's head    front(u) the same, and half for what else is near    soft(u, r) the plain colour without its pattern
//   n(p) and fbm(p) soft noise, h(p) wild noise    t the time, which stands still between two pictures of a style with hold
const LOOK = {now: null};
const LOOKS = (() => {
  const near = `float hero(vec2 p){ return step(1., textureLod(f, p, 0.).a); }
    float face(vec2 p){ return step(2., textureLod(f, p, 0.).a); }
    float front(vec2 p){ return max(hero(p), .5 * smoothstep(1.5, 1.2, Z(p) / focus)); }
    // The colour of a thing without its small pattern: bricks, grain and print go, the edge stays.
    vec3 soft(vec2 p, float r){ vec4 m = F(p); vec3 s = m.rgb; float k = 1.; for (int i = 0; i < 14; i++) { float a = float(i) * 2.4; vec4 q = F(p + vec2(cos(a), sin(a)) * px * r * sqrt((float(i) + .5) / 14.)); float w = step(abs(q.a - m.a), .001); s += q.rgb * w; k += w; } return s / k; }
    float bump(vec2 p, float s, float o){ vec2 e = vec2(-.6, .8) * o; return fbm(p * s + e) - fbm(p * s - e); }`;
  const L = PAINTS;  // See paints.js.
  const COMMON = `varying vec2 u0; uniform sampler2D c, f, d, ink; uniform vec2 px, ff; uniform float t, focus; ${PAINT_NOISE}
    vec3 C(vec2 p){ return textureLod(c, p, 0.).rgb; }
    vec4 F(vec2 p){ vec4 q = textureLod(f, p, 0.); if (q.a < .001) return vec4(C(p), 0.); return vec4(pow(clamp(q.rgb, 0., 1.), vec3(1. / 2.2)), q.a); }
    float Z(vec2 p){ return NF / (FA - FN * textureLod(d, p, 0.).r); }
    float shade(vec2 p){ return clamp((lum(C(p)) + .02) / (lum(F(p).rgb) + .02), 0., 1.4); }
    vec3 P(vec2 p){ float z = Z(p); return vec3((p * 2. - 1.) * ff * z, -z); }
    vec3 norm(vec2 p){ vec3 o = P(p), a = o - P(p - vec2(px.x, 0.)), b = P(p + vec2(px.x, 0.)) - o, e = o - P(p - vec2(0., px.y)), g = P(p + vec2(0., px.y)) - o; return normalize(cross(abs(a.z) < abs(b.z) ? a : b, abs(e.z) < abs(g.z) ? e : g)); }
    float edge(vec2 p, float w){ float m = textureLod(f, p, 0.).a, s = 0.; for (int i = 0; i < 12; i++) { float a = float(i) * .5236; s += step(.0015, abs(textureLod(f, p + vec2(cos(a), sin(a)) * px * w * (i % 2 == 0 ? .5 : 1.), 0.).a - m)); } return clamp(s / 5., 0., 1.); }
    ${PAINT_POP} ${near} ${PAINT_ROWS}
    const float drawn = 0.; float head(vec2 p){ return face(p); } float edgeOf(vec2 p, float w){ return edge(p, w); }`;
  let gl, w, h_, flat, ink, final_, quad, cam, scene, main, lines; const plains = new Map(); let ids = 0;
  const T = {all: L};
  // What a style does to the material of everything. It is asked once for each material.
  T.wear = (m, o) => {
    const l = LOOK.now; if (!l) return; if (l.wear) l.wear(m, o); if (!l.bend) return;
    const before = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { before.call(m, s, r); T.bend(s); };
    m.customProgramCacheKey = () => l.id + JSON.stringify(m.defines || {});
  };
  T.bend = s => { const l = LOOK.now; if (!l || !l.bend) return; const at = '#include <begin_vertex>'; s.vertexShader = s.vertexShader.replace(at, `${at}\n{ vec3 p = transformed, nn = normal; ${l.bend} transformed = p; }`); };
  T.start = (g, W, H, depth, NF, FA, FN) => {
    if (!LOOK.now) return; gl = g; w = W; h_ = H; const l = LOOK.now, half = {type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter};
    flat = new THREE.WebGLRenderTarget(w, h_, half); final_ = new THREE.WebGLRenderTarget(w, h_, {type: THREE.UnsignedByteType, depthBuffer: false}); ink = l.ink && new THREE.WebGLRenderTarget(w >> 1, h_ >> 1, {type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter}); T.target = final_;
    cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); scene = new THREE.Scene(); const uniforms = {c: {value: final_.texture}, f: {value: flat.texture}, d: {value: depth}, ink: {value: ink ? ink.texture : null}, px: {value: new THREE.Vector2(1 / 1080, 1 / 1920)}, ff: {value: new THREE.Vector2()}, t: {value: 0}, focus: {value: 5}};
    const make = (body, out) => new THREE.ShaderMaterial({uniforms, depthTest: false, depthWrite: false, defines: {NF: NF.toFixed(4), FA: FA.toFixed(3), FN: FN.toFixed(3)}, vertexShader: 'varying vec2 u0; void main(){ u0 = uv; gl_Position = vec4(position.xy, 0., 1.); }', fragmentShader: `${COMMON}\n${l.help || ''}\nvoid main(){ vec2 u = u0, at = u / px; vec3 col = vec3(0.); vec4 col4 = vec4(0.); ${body} gl_FragColor = ${out}; }`});
    main = make(l.paint, 'vec4(clamp(col, 0., 1.), 1.)'); lines = l.ink && make(l.ink, 'col4'); quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), main); quad.frustumCulled = false; scene.add(quad);
  };
  // The same world once more, every part in its own plain colour, and in alpha a number of its own.
  // Folded shapes: the corners of everything round are drawn together, so that large flat faces are left. Small things such as eyes stay as they are.
  const folded = new WeakMap(), fold = o => { const g = o.geometry; let up = o; while (up && !up.userData.face) up = up.parent; if (up || o.userData.folded || o.isSkinnedMesh || !g.attributes.position || g.attributes.position.count < 90) return; o.userData.folded = 1; if (!folded.has(g)) { g.computeBoundingBox(); const b = g.boundingBox.getSize(new THREE.Vector3()), big = Math.max(b.x, b.y, b.z); if (big < .1) { folded.set(g, g); } else { const k = (g.index ? g.toNonIndexed() : g.clone()), v = k.attributes.position, s = [b.x, b.y, b.z].map(q => Math.max(q / Math.max(2, Math.min(6, Math.round(q / big * 5))), 1e-4)), m = g.boundingBox.min, r = (a, c, d) => { const q = Math.sin(a * 12.99 + c * 78.23 + d * 37.7) * 43758.5; return q - Math.floor(q) - .5; };
    for (let i = 0; i < v.count; i++) { const a = Math.round((v.getX(i) - m.x) / s[0]), c = Math.round((v.getY(i) - m.y) / s[1]), d = Math.round((v.getZ(i) - m.z) / s[2]); v.setXYZ(i, mix(v.getX(i), m.x + (a + r(a, c, d) * .55) * s[0], .72), mix(v.getY(i), m.y + (c + r(c, d, a) * .55) * s[1], .72), mix(v.getZ(i), m.z + (d + r(d, a, c) * .55) * s[2], .72)); } k.computeVertexNormals(); folded.set(g, k); } } o.geometry = folded.get(g); };
  const plain = (m, id) => { const key = m.uuid + id; if (plains.has(key)) return plains.get(key); const p = new THREE.MeshBasicMaterial({color: m.color || '#888', map: m.map || null, alphaTest: m.alphaTest || (m.transparent && m.map ? .5 : 0), side: m.side, vertexColors: !!m.vertexColors, toneMapped: false, fog: false}); if (m.emissive && m.emissiveIntensity) p.color = p.color.clone().lerp(m.emissive, .4);
    p.onBeforeCompile = s => { s.uniforms.mine = {value: id / 256}; s.fragmentShader = 'uniform float mine;\n' + s.fragmentShader.replace('#include <opaque_fragment>', 'gl_FragColor = vec4(outgoingLight, mine);'); if (!m.isMeshBasicMaterial) T.bend(s); }; p.customProgramCacheKey = () => 'plain' + (LOOK.now.id) + !!m.isMeshBasicMaterial; plains.set(key, p); return p; };
  T.before = world => { if (LOOK.now && LOOK.now.fold) world.traverse(o => { if (o.isMesh) fold(o); }); };
  T.draw = (world, eye, focus, time) => {
    const was = [], gone = []; world.traverse(o => { if (!o.isMesh && !o.isPoints && !o.isLine && !o.isSprite) return; const m = Array.isArray(o.material) ? o.material[0] : o.material; if (!o.isMesh || !m || m.isShaderMaterial || m.transparent && !o.userData.wing && (m.opacity < .62 || !m.map && m.opacity < .9)) { if (o.visible) { gone.push([o, o.layers.mask]); o.layers.mask = 0; } return; } if (!o.userData.look) o.userData.look = (o.userData.id || ids++ % 250) % 255 + 1; let up = o; while (up && !up.userData.hero) up = up.parent;  // Whoever the line is about counts 256 more.
      if (!o.userData.known) { o.userData.known = 1; if (up) o.userData.look += 256; let head = o; while (head && !head.userData.face) head = head.parent; if (up && head) o.userData.look += 256; } was.push([o, o.material]); o.material = plain(m, o.userData.look); });
    const back = world.background, far = new THREE.Color(); if (back && back.image) { const q = back.image.getContext('2d').getImageData(2, 120, 1, 1).data; far.setRGB(q[0] / 255, q[1] / 255, q[2] / 255, THREE.SRGBColorSpace); } world.background = null; const old = gl.getClearColor(new THREE.Color()), oa = gl.getClearAlpha(); gl.setClearColor(far, 0); const sh = gl.shadowMap.autoUpdate; gl.shadowMap.autoUpdate = false;
    gl.setRenderTarget(flat); gl.clear(); gl.render(world, eye); gl.setClearColor(old, oa); gl.shadowMap.autoUpdate = sh; world.background = back; for (const [o, m] of was) o.material = m; for (const [o, k] of gone) o.layers.mask = k;
    const k = Math.tan(eye.fov * Math.PI / 360), q = main.uniforms; q.ff.value.set(k * eye.aspect, k); q.t.value = time; q.focus.value = focus; if (lines) { quad.material = lines; const c = q.ink.value; q.ink.value = null; gl.setRenderTarget(ink); gl.render(scene, cam); q.ink.value = c; } quad.material = main; gl.setRenderTarget(null); gl.render(scene, cam);
  };
  // What is laid over the finished picture: the painted border of an old book.
  T.over = pen => { if (LOOK.now && LOOK.now.over == 'manuscript') PAINT_BORDER(pen); };
  // The style of a film: {id, font (a file), family}.
  T.choose = async job => { const s = job.style; if (!s || !L[s.id]) return; LOOK.now = {...L[s.id], id: s.id, family: s.family}; if (s.font) try { const f = new FontFace(s.family, `url(${encodeURIComponent(s.font)})`); await f.load(); document.fonts.add(f); } catch (e) { /* The usual lettering is there as well. */ } };
  return T;
})();
