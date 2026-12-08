#!/usr/bin/env node
// Renders the frames of a style-D plan with headless Chromium (Playwright).
// usage: node render.js plan.json OUT_DIR [--workers 3] [--only 10,200,450] [--from 0 --to 300]
// Writes OUT_DIR/00001.jpg ... (1-based, like ffmpeg's %05d).
const fs = require('fs');
const path = require('path');
const http = require('http');
const {chromium} = require('playwright');

const args = process.argv.slice(2);
const planPath = path.resolve(args[0]);
const outDir = path.resolve(args[1]);
const opt = (name, def) => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : def; };
const workers = parseInt(opt('workers', '3'), 10);
const quality = parseFloat(opt('quality', '0.92'));

const plan = JSON.parse(fs.readFileSync(planPath, 'utf8'));
const engineDir = __dirname;
const roots = [path.resolve(plan.frames_dir)];
for (const b of [...(plan.bands || []), ...(plan.fulls || [])]) if (b.img) roots.push(path.dirname(path.resolve(b.img)));
if (plan.logo) roots.push(path.dirname(path.resolve(plan.logo)));

const MIME = {'.html': 'text/html', '.ttf': 'font/ttf', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
              '.png': 'image/png', '.webp': 'image/webp', '.js': 'text/javascript'};

function serve() {
  return new Promise(resolve => {
    const srv = http.createServer((req, res) => {
      const url = decodeURIComponent(req.url.split('?')[0]);
      let file = null;
      if (url.startsWith('/m/')) file = path.join(engineDir, path.normalize(url.slice(3)));
      else if (url.startsWith('/f/')) {
        const p = path.normalize(url.slice(2));
        if (roots.some(r => p === r || p.startsWith(r + path.sep))) file = p;
      }
      if (!file || (url.startsWith('/m/') && !file.startsWith(engineDir)) || !fs.existsSync(file)) {
        res.writeHead(404); res.end(); return;
      }
      res.writeHead(200, {'Content-Type': MIME[path.extname(file).toLowerCase()] || 'application/octet-stream'});
      fs.createReadStream(file).pipe(res);
    });
    srv.listen(0, '127.0.0.1', () => resolve(srv));
  });
}

(async () => {
  fs.mkdirSync(outDir, {recursive: true});
  const srv = await serve();
  const base = `http://127.0.0.1:${srv.address().port}`;
  const toUrl = p => base + '/f' + path.resolve(p);
  const pagePlan = JSON.parse(JSON.stringify(plan));
  pagePlan.frames_url = toUrl(plan.frames_dir) + '/';
  for (const b of [...(pagePlan.bands || []), ...(pagePlan.fulls || [])]) if (b.img) b.img = toUrl(b.img);
  if (pagePlan.logo) pagePlan.logo = toUrl(pagePlan.logo);

  const total = plan.total_frames || plan.n_frames;
  let frames;
  if (opt('only')) frames = opt('only').split(',').map(Number);
  else {
    const a = parseInt(opt('from', '0'), 10), b = Math.min(total, parseInt(opt('to', String(total)), 10));
    frames = []; for (let i = a; i < b; i++) frames.push(i);
  }

  const browser = await chromium.launch();
  const t0 = Date.now();
  let done = 0;
  const work = async w => {
    const page = await browser.newPage({viewport: {width: plan.W, height: plan.H}});
    page.on('pageerror', e => console.error('pageerror', e.message));
    await page.goto(base + '/m/engine.html');
    await page.evaluate(p => window.init(p), pagePlan);
    for (let k = w; k < frames.length; k += workers) {
      const i = frames[k];
      const url = await page.evaluate(([i, q]) => window.renderFrame(i, q), [i, quality]);
      fs.writeFileSync(path.join(outDir, String(i + 1).padStart(5, '0') + '.jpg'),
                       Buffer.from(url.slice(url.indexOf(',') + 1), 'base64'));
      done++;
      if (done % 150 === 0) console.log(`${done}/${frames.length} frames, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
    }
    await page.close();
  };
  await Promise.all(Array.from({length: Math.min(workers, frames.length)}, (_, w) => work(w)));
  await browser.close();
  srv.close();
  console.log(`rendered ${frames.length} frames in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
})().catch(e => { console.error(e); process.exit(1); });
