// Usage: node grab.js <outDir> <camId> <url> [frames]
// Opens one cam's own public page or player in a browser, waits for its live video to play,
// and saves one frame as <outDir>/<camId>.jpg. Prints "ok" or a short reason. One cam per process.
const { chromium } = require('playwright');
const [out, id, url, nfr] = process.argv.slice(2);
const NF = Math.max(1, Math.min(4, +nfr || 1));
const AD = /doubleclick|googlesyndication|adservice|google-analytics|googletagmanager|imasdk|adnxs|pubmatic|rubiconproject|amazon-adsystem|criteo|taboola|fsrv\.io|wishpond/;
const grab = async () => {
  const vs = [...document.querySelectorAll('video')];
  for (const v of vs) { v.muted = true; try { v.play().catch(() => {}); } catch (e) {} }
  const v = vs.filter(v => v.videoWidth > 0 && v.currentTime > 0.3).sort((a, b) => b.videoWidth - a.videoWidth)[0];
  if (!v) return null;
  const w = Math.min(1920, v.videoWidth), h = Math.round(w * v.videoHeight / v.videoWidth);
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  c.getContext('2d').drawImage(v, 0, 0, w, h);
  try { return { w: v.videoWidth, d: c.toDataURL('image/jpeg', 0.85) }; } catch (e) { return { taint: 1 }; }
};
const PLAY = ['.brid-big-play-button', '.vjs-big-play-button', '.jw-icon-display', '.plyr__control--overlaid', 'button[aria-label*="Play" i]', '[class*="play-button"]', '[class*="playButton"]', 'video'];
(async () => {
  const timer = setTimeout(() => { console.log('timeout'); process.exit(0); }, 50000);
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required', '--disable-dev-shm-usage'] });
  let best = null, why = 'no live video found', p = null;
  try {
    const ctx = await b.newContext({ viewport: { width: 1280, height: 800 } });
    p = await ctx.newPage();
    await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 25000 });
    for (let t = 0; t < 14; t++) {
      await p.waitForTimeout(2000);
      for (const f of p.frames()) {
        let r = null; try { r = await f.evaluate(grab); } catch (e) {}
        if (r && r.d && (!best || r.w >= best.w)) best = r;
        if (r && r.taint) why = 'video is protected from capture';
      }
      if (best && (best.w >= 640 || t >= 8)) break;
      if (!best && (t === 2 || t === 6)) for (const f of p.frames()) for (const s of PLAY) {
        try { const e = await f.$(s); if (e && await e.isVisible()) { await e.click({ timeout: 1000, force: true }); break; } } catch (e) {}
      }
    }
  } catch (e) { why = 'page did not load'; }
  const fs = require('fs'), path = require('path');
  let n = 0;
  if (best) {
    fs.writeFileSync(path.join(out, id + '.jpg'), Buffer.from(best.d.split(',')[1], 'base64')); n = 1;
    // extra frames about 2.5 s apart, from whichever frame holds the playing video
    for (let k = 1; k < NF; k++) {
      await p.waitForTimeout(2500); let r2 = null;
      for (const f of p.frames()) { let r = null; try { r = await f.evaluate(grab); } catch (e) {} if (r && r.d && (!r2 || r.w >= r2.w)) r2 = r; }
      if (r2) { fs.writeFileSync(path.join(out, id + '_' + 'abcd'[k] + '.jpg'), Buffer.from(r2.d.split(',')[1], 'base64')); n++; }
    }
  }
  console.log(best ? 'ok ' + best.w + ' ' + n : why);
  clearTimeout(timer); await b.close().catch(() => {}); process.exit(0);
})();
