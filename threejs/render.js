// node threejs/render.js [first] [last] [samples] : draw pictures with Three.js into work/film/threejs/ as linear light (.npy), ready for work/video.py
// set GPU=1 to use the graphics card; without it the processor draws (SwiftShader). CHROMIUM=/path to use another browser
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const R = path.resolve(__dirname, '..');
const OUT = path.join(R, 'work/film/threejs'), SCENE = path.join(R, 'work/film/scene');
const roots = {
  '/three/': path.join(__dirname, 'node_modules/three/'),
  '/scene/': SCENE + '/',
  '/index.html': path.join(__dirname, 'index.html'),
};
const meta = JSON.parse(fs.readFileSync(path.join(SCENE, 'scene.json')));
const end = meta.first + meta.frames.length - 1;
const [from = meta.first, to = end, samples = 8] = process.argv.slice(2).map(Number);
if (from < meta.first || to > end) throw new Error(`the exported scene holds pictures ${meta.first} to ${end}`);
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const args = process.env.GPU ? ['--ignore-gpu-blocklist'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
  const b = await chromium.launch({ args, executablePath: process.env.CHROMIUM || undefined });
  const pg = await b.newPage();
  pg.on('console', m => { if (m.type() === 'error') console.log(m.text().slice(0, 900)); });
  pg.on('pageerror', e => console.log(e.message));
  await pg.route('**/*', r => {
    const p = new URL(r.request().url()).pathname;
    const k = Object.keys(roots).find(k => p.startsWith(k));
    if (!k) return r.abort();
    const f = path.normalize(roots[k] + p.slice(k.length));
    const type = f.endsWith('.js') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : f.endsWith('.png') ? 'image/png' : 'application/octet-stream';
    r.fulfill({ body: fs.readFileSync(f), contentType: type });
  });
  await pg.goto('http://local.test/index.html');
  await pg.waitForFunction('window.ready', null, { timeout: 180000 });
  for (let n = from; n <= to; n++) {
    const t = Date.now();
    const u = await pg.evaluate(([i, s]) => window.render(i, s), [n - meta.first, samples]);
    let h = "{'descr': '<f4', 'fortran_order': False, 'shape': (540, 432, 3), }";
    h += ' '.repeat(63 - (10 + h.length) % 64) + '\n';
    const pre = Buffer.from([0x93, 78, 85, 77, 80, 89, 1, 0, h.length & 255, h.length >> 8]);
    fs.writeFileSync(path.join(OUT, `f${String(n).padStart(4, '0')}.npy`), Buffer.concat([pre, Buffer.from(h), Buffer.from(u, 'base64')]));
    console.log('picture', n, (Date.now() - t) / 1000, 's');
  }
  await b.close();
})();
