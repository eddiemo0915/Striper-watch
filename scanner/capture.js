// Usage: node capture.js <outDir> [camId ...]   Captures one frame per cam by opening the cam's own public page.
// Tries, in order: a playing <video> in any frame (canvas grab), clicking the player to start it,
// then a screenshot of the largest video or embedded player on the page.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const out = process.argv[2] || 'frames';
const only = process.argv.slice(3);
fs.mkdirSync(out, { recursive: true });
const cams = JSON.parse(fs.readFileSync(path.join(__dirname, 'cams.json'), 'utf8')).filter(c => !only.length || only.includes(c.id));
const AD = /doubleclick|googlesyndication|adservice|demdex|mailerlite|google-analytics|googletagmanager|imasdk|adnxs|pubmatic|rubiconproject|lijit|amazon-adsystem|criteo|taboola|adtrafficquality|prebid/;
const grab = async () => {
  const vs = [...document.querySelectorAll('video')];
  for (const v of vs) { v.muted = true; try { await v.play(); } catch (e) {} }
  const v = vs.filter(v => v.videoWidth > 0 && v.currentTime > 0.3).sort((a, b) => b.videoWidth - a.videoWidth)[0];
  if (!v) return null;
  if (isFinite(v.duration) && v.duration < 120) return 'AD';
  const w = Math.min(1280, v.videoWidth), h = Math.round(w * v.videoHeight / v.videoWidth);
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  c.getContext('2d').drawImage(v, 0, 0, w, h);
  try { return c.toDataURL('image/jpeg', 0.8); } catch (e) { return 'TAINT'; }
};
const PLAY = ['.brid-big-play-button', '.vjs-big-play-button', '.jw-icon-display', '.ytp-large-play-button', 'button[aria-label*="Play" i]', '[class*="play-button"]', 'video'];
const PLAYER = ['video', 'iframe[src*="youtube"]', 'iframe[src*="angelcam"]', 'iframe[src*="ipcamlive"]', 'iframe[src*="hdontap"]', 'iframe[src*="earthcam"]', 'iframe[src*="player"]', 'iframe[src*="cam"]', 'img[src*="snapshot"]'];
(async () => {
  const res = {}; let i = 0;
  async function one(c, ctx) {
    let p, how = '';
    try {
      p = await ctx.newPage();
      await p.goto(c.url, { waitUntil: 'domcontentloaded', timeout: 45000 });
      let data = null, taint = false;
      for (let t = 0; t < 12 && !data; t++) {
        await p.waitForTimeout(2500);
        for (const f of p.frames()) {
          let d = null; try { d = await f.evaluate(grab); } catch (e) {}
          if (d === 'TAINT') { taint = true; continue; }
          if (d && d !== 'AD') { data = d; how = 'video'; break; }
        }
        if (!data && (t === 2 || t === 6)) {
          for (const f of p.frames()) {
            for (const sel of PLAY) {
              try { const e = await f.$(sel); if (e && await e.isVisible()) { await e.click({ timeout: 1500, force: true }); break; } } catch (e) {}
            }
          }
        }
        if (taint && t >= 5) break;
      }
      if (data) {
        fs.writeFileSync(path.join(out, c.id + '.jpg'), Buffer.from(data.split(',')[1], 'base64'));
        res[c.id] = 'ok ' + how;
      } else {
        let best = null, area = 0;
        for (const f of p.frames()) {
          for (const sel of PLAYER) {
            let els = []; try { els = await f.$$(sel); } catch (e) {}
            for (const e of els) {
              try { const bb = await e.boundingBox(); if (bb && bb.width > 300 && bb.height > 150 && bb.width * bb.height > area) { best = e; area = bb.width * bb.height; } } catch (e) {}
            }
          }
        }
        if (best) {
          await best.scrollIntoViewIfNeeded().catch(() => {});
          await p.waitForTimeout(800);
          await best.screenshot({ path: path.join(out, c.id + '.jpg'), type: 'jpeg', quality: 80 });
          res[c.id] = 'ok shot' + (taint ? ' (cross-origin video)' : '');
        } else res[c.id] = 'no-player';
      }
    } catch (e) { res[c.id] = 'fail: ' + e.message.slice(0, 80); }
    if (p) await p.close().catch(() => {});
  }
  // one browser per worker, restarted every few cams so a heavy page cannot take the rest down
  async function worker() {
    while (i < cams.length) {
      const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required', '--disable-dev-shm-usage'] });
      try {
        const ctx = await b.newContext({ viewport: { width: 1280, height: 900 }, userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36' });
        await ctx.route(AD, r => r.abort());
        for (let n = 0; n < 5 && i < cams.length; n++) { const c = cams[i++]; await Promise.race([one(c, ctx), new Promise(r => setTimeout(() => { if (!res[c.id]) res[c.id] = 'timeout'; r(); }, 75000))]); }
      } catch (e) {}
      await b.close().catch(() => {});
    }
  }
  await Promise.all([1, 2, 3, 4].map(worker));
  fs.writeFileSync(path.join(out, 'result.json'), JSON.stringify({ at: new Date().toISOString(), res }, null, 1));
  console.log(JSON.stringify(res));
})();
