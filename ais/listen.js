// Runs in GitHub Actions. Listens to aisstream.io for boats off New Jersey and writes out/ais.json
// every two minutes. Usage: node ais/listen.js <outDir> <minutes>. Needs AISSTREAM_API_KEY.
const fs = require('fs'), path = require('path'), WebSocket = require('ws');
const { Tracker, BBOX } = require('./core');
const out = process.argv[2] || 'out', mins = +process.argv[3] || 55, KEY = process.env.AISSTREAM_API_KEY;
if (!KEY) { console.error('AISSTREAM_API_KEY is not set'); process.exit(2); }
fs.mkdirSync(out, { recursive: true });
let stat = {}; try { stat = JSON.parse(fs.readFileSync(path.join(out, 'ais-static.json'), 'utf8')); } catch (e) {}
const tr = new Tracker(stat), end = Date.now() + mins * 60000; let ws, back = 2000, status = 'starting';
function write() {
  const s = tr.summary(); s.status = status;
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
connect();
const iv = setInterval(() => { write(); if (Date.now() >= end) { clearInterval(iv); try { ws.close(); } catch (e) {} process.exit(0); } }, 120000);
setTimeout(write, 45000);
