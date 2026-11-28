// Runs in GitHub Actions. Listens to aisstream.io for boats off New Jersey and writes out/ais.json
// every two minutes. Usage: node ais/listen.js <outDir> <minutes>. Needs AISSTREAM_API_KEY.
const fs = require('fs'), path = require('path'), WebSocket = require('ws');
const { Tracker, BBOX } = require('./core');
const out = process.argv[2] || 'out', mins = +process.argv[3] || 55, KEY = process.env.AISSTREAM_API_KEY;
fs.mkdirSync(out, { recursive: true });
let stat = {}; try { stat = JSON.parse(fs.readFileSync(path.join(out, 'ais-static.json'), 'utf8')); } catch (e) {}
const tr = new Tracker(stat), end = Date.now() + mins * 60000; let ws, back = 2000, status = 'starting';
function write() {
  const s = tr.summary(); s.status = status; s.sources = [KEY && status === 'listening' ? 'aisstream.io' : null, Date.now() - owOk < 180000 ? 'Open Waters AIS (aisstream.io and AISHub contributors)' : null].filter(Boolean);
  fs.writeFileSync(path.join(out, 'ais.json'), JSON.stringify(s));
  fs.writeFileSync(path.join(out, 'ais-static.json'), JSON.stringify(tr.stat));
  console.log(new Date().toISOString(), status, 'msgs', s.msgs, 'tracked', s.counts.tracked, 'at sea', s.counts.atSea, 'gatherings', s.clusters.length);
}
function connect() {
  ws = new WebSocket('wss://stream.aisstream.io/v0/stream', { perMessageDeflate: true });
  ws.on('open', () => { back = 2000; status = 'listening'; ws.send(JSON.stringify({ APIKey: KEY, BoundingBoxes: [BBOX], FilterMessageTypes: ['PositionReport', 'StandardClassBPositionReport', 'ExtendedClassBPositionReport', 'ShipStaticData', 'StaticDataReport'] })); });
  ws.on('message', d => { try { const m = JSON.parse(d.toString()); if (m.error) { status = 'feed error: ' + String(m.error).slice(0, 80); console.error(status); } else tr.feed(m); } catch (e) {} });
  ws.on('error', e => { status = 'connection error'; console.error('ws error', e.message); });
  ws.on('close', () => { if (Date.now() < end) { setTimeout(connect, back); back = Math.min(back * 2, 60000); } });
}
if (KEY) connect(); else status = 'snapshot only';
// Second source: the Open Waters AIS snapshot (free for personal use; combines aisstream.io and AISHub receivers).
let owOk = 0;
async function pollOW() {
  try { const r = await fetch('https://ais.openwaters.io/v1/vessels?bbox=' + [BBOX[0][0], BBOX[0][1], BBOX[1][0], BBOX[1][1]].join(','), { signal: AbortSignal.timeout(25000) });
    if (!r.ok) throw new Error('HTTP ' + r.status); const d = await r.json(); (d.features || []).forEach(f => tr.feedOW(f)); owOk = Date.now(); }
  catch (e) { console.error('openwaters', e.message); }
}
pollOW(); setInterval(pollOW, 60000);
const iv = setInterval(() => { write(); if (Date.now() >= end) { clearInterval(iv); try { ws.close(); } catch (e) {} process.exit(0); } }, 120000);
setTimeout(write, 45000);
