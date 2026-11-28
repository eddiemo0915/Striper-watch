// Striper Watch boat tracking: turns AIS messages into a small summary of party, charter and
// fishing boats from New Jersey to Virginia Beach, Delaware Bay and the Chesapeake, and finds boats gathering in one spot.
const BBOX = [[36.50, -77.50], [40.62, -73.40]];
// Known NJ party (head) boats and well known charter names; matched on the AIS ship name.
const PARTY = /\b(GOLDEN EAGLE|MISS BELMAR|ROYAL MISS BELMAR|BIG MOHAWK|OCEAN EXPLORER|JAMAICA|QUEEN MARY|DAUNTLESS|NORMA[ -]?K|GAMBLER|PARAMOUNT|CAPT(AIN)? ?CAL|SEA HUNTER|FISHERMEN|ATLANTIC STAR|MISS BARNEGAT LIGHT|CAROLYN ANN|DORIS MAE|STARFISH|SUZIE GIRL|SKYLARKER|ELAINE B|CAPT(AIN)? ROBBINS|PORGY|MISS CHRIS|CAPE MAY LADY|SEA STAR|DUKE O ?FLUKE|NORTH STAR|BINGO|MI[- ]?JO|SEA TIGER|ANGLER|PRIDE OF BELMAR|TEAL|PURPLE JET|HYPER STRIPER|CAPT(AIN)? JOHN|SEA FOX|TWIN LIGHTS|LADY FLASH|MIMI|SUPER CHIC|VOYAGER|HIGH ROLLER|OSPREY|ROYAL FLUSH|CANYON CLIPPER|MISS AVALON|STARLIGHT FLEET|ATLANTIC CAT|ADVENTURER|JERSEY GIRL|FIN[- ]?TASTIC|LADY CHRIS|RIPTIDE|BOUNTY HUNTER|ISLAND GIRL|HEAVY METAL|TUNA[- ]?TIC|CAPT(AIN)? COLLET|RAZZLE DAZZLE|MISS OCEAN CITY|NAUTI[- ]?GAL)\b/;
// Ferries, tour and commuter boats that report as passenger vessels but are not fishing.
const NOTFISH = /SEASTREAK|SEA STREAK|NAVESINK QUEEN|FERRY|NY WATERWAY|CAPE HENLOPEN|DELAWARE|NEW JERSEY|TWIN CAPES|CAPE MAY$|WHALE|DOLPHIN|SPIRIT OF|CIRCLE LINE|WATER TAXI|PILOT|TOW ?BOAT|SEA TOW|USCG|COAST GUARD|POLICE|DREDGE/;
// Ocean beach line, north to south: [lat, lon of the beach, town].
const COAST = [[40.478, -74.000, 'Sandy Hook'], [40.36, -73.972, 'Sea Bright'], [40.30, -73.977, 'Long Branch'], [40.22, -73.998, 'Asbury Park'], [40.18, -74.008, 'Belmar'], [40.10, -74.030, 'Manasquan'], [40.05, -74.045, 'Bay Head'], [39.94, -74.070, 'Seaside'], [39.85, -74.085, 'Island Beach'], [39.76, -74.095, 'Barnegat Light'], [39.65, -74.165, 'Ship Bottom'], [39.56, -74.225, 'Beach Haven'], [39.45, -74.320, 'Brigantine'], [39.355, -74.410, 'Atlantic City'], [39.31, -74.500, 'Margate'], [39.27, -74.570, 'Ocean City'], [39.15, -74.690, 'Sea Isle'], [39.05, -74.755, 'Stone Harbor'], [38.98, -74.810, 'Wildwood'], [38.93, -74.910, 'Cape May']];
// Harbors and inlets: a slow boat this close is docked or idling in, not fishing.
const PORTS = [[38.983, -76.333, 'Bay Bridge Marina'], [36.92, -76.18, 'Little Creek'], [36.96, -76.29, 'Willoughby marinas'], [38.73, -76.545, 'Herrington Harbour South'], [38.765, -76.545, 'Herrington Harbour North'], [38.84, -76.54, 'Galesville'], [39.17, -76.43, 'Bodkin / Rock Creek'], [38.99, -76.40, 'Annapolis harbor mouth'], [37.30, -76.02, 'Kings Creek'], [38.787, -75.16, 'Lewes / Roosevelt Inlet'], [38.61, -75.075, 'Indian River Inlet marina'], [38.335, -75.09, 'Ocean City MD harbor'], [38.32, -75.115, 'West Ocean City'], [37.93, -75.38, 'Chincoteague'], [37.60, -75.69, 'Wachapreague'], [36.83, -75.98, 'Rudee Inlet'], [36.905, -76.09, 'Lynnhaven Inlet'], [38.975, -76.48, 'Annapolis'], [38.975, -76.25, 'Kent Narrows'], [38.325, -76.455, 'Solomons'], [37.98, -75.86, 'Crisfield'], [37.265, -76.02, 'Cape Charles harbor'], [36.955, -76.33, 'Norfolk'], [37.02, -76.34, 'Hampton'], [38.78, -76.555, 'Deale'], [39.14, -76.245, 'Rock Hall'], [39.54, -76.09, 'Havre de Grace'], [39.27, -76.59, 'Baltimore'], [38.785, -76.22, 'St Michaels'], [38.71, -76.535, 'Chesapeake Beach'], [38.93, -74.96, 'Cape May canal'], [40.418, -74.035, 'Atlantic Highlands'], [40.397, -73.983, 'Highlands'], [40.445, -74.13, 'Keyport'], [40.433, -74.081, 'Belford'], [40.54, -74.135, 'Great Kills NY'], [40.583, -73.94, 'Sheepshead Bay NY'], [40.60, -73.73, 'Long Island NY'], [40.335, -73.98, 'Shrewsbury River'], [40.33, -74.015, 'Navesink River'], [40.455, -74.25, 'Perth Amboy'], [40.185, -74.02, 'Belmar marina'], [40.103, -74.045, 'Brielle'], [40.095, -74.06, 'Point Pleasant'], [39.762, -74.11, 'Barnegat Light'], [39.38, -74.42, 'Atlantic City marina'], [39.33, -74.51, 'Margate'], [39.285, -74.58, 'Ocean City bay'], [39.155, -74.70, 'Sea Isle bay'], [38.985, -74.83, 'Wildwood'], [38.95, -74.90, 'Cape May harbor']];
// Delaware/Maryland/Virginia ocean beach, north to south (used below Cape May).
const SCOAST = [[38.78, -75.09, 'Cape Henlopen'], [38.72, -75.075, 'Rehoboth'], [38.69, -75.07, 'Dewey'], [38.61, -75.06, 'Indian River Inlet'], [38.54, -75.055, 'Bethany'], [38.46, -75.05, 'Fenwick'], [38.40, -75.06, 'Ocean City MD'], [38.325, -75.085, 'Ocean City Inlet'], [38.10, -75.20, 'Assateague'], [37.90, -75.34, 'Chincoteague'], [37.84, -75.48, 'Wallops'], [37.60, -75.60, 'Wachapreague'], [37.40, -75.72, 'Hog Island'], [37.12, -75.93, 'Fisherman Island'], [36.93, -76.01, 'Cape Henry'], [36.85, -75.97, 'Virginia Beach'], [36.72, -75.92, 'Sandbridge'], [36.55, -75.87, 'False Cape']];
// Named spots inside Delaware Bay and the Chesapeake, for saying where a bay boat is.
const BAYS = [[38.86, -75.10, 'Delaware Bay mouth'], [38.91, -75.25, 'Slaughter Beach'], [39.06, -75.35, 'Bowers'], [39.20, -75.25, 'Fortescue'], [39.35, -75.45, 'upper Delaware Bay'], [39.48, -76.05, 'Susquehanna Flats'], [39.25, -76.35, 'Middle River'], [39.14, -76.30, 'Rock Hall'], [39.01, -76.40, 'Bay Bridge'], [38.95, -76.42, 'Annapolis'], [38.85, -76.40, 'Eastern Bay'], [38.75, -76.45, 'Chesapeake Beach'], [38.65, -76.40, 'Tilghman'], [38.50, -76.38, 'Cove Point'], [38.35, -76.40, 'Solomons'], [38.20, -76.25, 'Point No Point'], [38.03, -76.25, 'Point Lookout'], [38.00, -76.00, 'Tangier Sound'], [37.85, -76.12, 'Smith Point'], [37.60, -76.15, 'Windmill Point'], [37.40, -76.10, 'Wolf Trap'], [37.20, -76.10, 'Cape Charles'], [37.05, -76.10, 'Bay Bridge-Tunnel'], [36.98, -76.28, 'Hampton Roads']];
// Open water of Delaware Bay and the Chesapeake main stem (rough outlines, lat/lon). Boats in the bays
// but outside these (rivers, creeks, marinas) count as "inside", like a back bay.
const DEB = [[38.93,-74.91],[39.0,-74.96],[39.18,-74.97],[39.25,-75.03],[39.23,-75.17],[39.42,-75.38],[39.55,-75.52],[39.45,-75.58],[39.30,-75.42],[39.06,-75.40],[38.91,-75.30],[38.80,-75.16],[38.78,-75.09]];
const CHB = [[37.12,-75.95],[37.27,-76.02],[37.55,-75.93],[37.80,-75.82],[37.98,-75.87],[38.15,-75.95],[38.30,-76.05],[38.45,-76.25],[38.60,-76.35],[38.73,-76.33],[38.85,-76.35],[38.98,-76.33],[39.10,-76.28],[39.20,-76.22],[39.38,-76.10],[39.52,-76.03],[39.55,-76.08],[39.40,-76.25],[39.25,-76.40],[39.10,-76.43],[38.97,-76.46],[38.80,-76.52],[38.60,-76.50],[38.40,-76.42],[38.32,-76.42],[38.15,-76.33],[38.03,-76.32],[37.90,-76.25],[37.70,-76.30],[37.45,-76.28],[37.25,-76.30],[37.08,-76.28],[36.97,-76.28],[36.94,-76.17],[36.93,-76.01]];
function inPoly(lat, lon, P) { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const a = P[i], b = P[j]; if ((a[0] > lat) !== (b[0] > lat) && lon < (b[1] - a[1]) * (lat - a[0]) / (b[0] - a[0]) + a[1]) c = !c; } return c; }
const NM = 1852;
function dist(a, b, c, d) { const R = 6371000, r = Math.PI / 180, x = (d - b) * r * Math.cos((a + c) / 2 * r), y = (c - a) * r; return Math.sqrt(x * x + y * y) * R / NM; }
function beach(lat, south) { // beach longitude and nearest town at this latitude
  const COAST_ = south ? SCOAST : COAST; if (lat >= COAST_[0][0]) return { lon: COAST_[0][1], town: COAST_[0][2] };
  for (let i = 0; i < COAST_.length - 1; i++) { const a = COAST_[i], b = COAST_[i + 1]; if (lat <= a[0] && lat >= b[0]) { const f = (a[0] - lat) / (a[0] - b[0]); return { lon: a[1] + f * (b[1] - a[1]), town: f < 0.5 ? a[2] : b[2] }; } }
  const z = COAST_[COAST_.length - 1]; return { lon: z[1], town: z[2] };
}
function place(lat, lon) {
  for (const p of PORTS) if (dist(lat, lon, p[0], p[1]) < (p[1] < -75.9 ? 1.0 : 0.6)) return { zone: 'port', near: p[2], off: 0 };
  if (lat > 40.40 && lat < 40.56 && lon < -74.0 && lon > -74.27) return { zone: 'bay', near: 'Raritan Bay', off: 0 };
  // Chesapeake (west of the Delmarva spine, or inside the bay mouth) and Delaware Bay
  const chesEdge = lat < 37.0 ? -76.0 : lat < 37.95 ? -75.80 : lat < 38.85 ? -75.55 : -75.75;
  const westOfShore = lat > 36.9 && lon < chesEdge && !(lat < 37.0 && lon > -76.02);
  const delArea = lat > 38.80 && lat < 39.6 && lon < -74.93 && lon > -75.75 && !(lat < 38.93 && lon > -75.02 && lat > 38.90) && (lat > 38.86 || lon < -75.0);
  const inChes = westOfShore && inPoly(lat, lon, CHB), inDel = delArea && inPoly(lat, lon, DEB);
  if ((westOfShore || delArea) && !inChes && !inDel) { let best = null, bd = 1e9; for (const p of BAYS) { const d = dist(lat, lon, p[0], p[1]); if (d < bd) { bd = d; best = p; } } return { zone: 'inside', near: (best ? best[2] : 'the bay') + ' (river or creek)', off: 0 }; }
  if (inChes || inDel) { let best = null, bd = 1e9; for (const p of BAYS) { if (inDel !== (p[1] > -75.6)) continue; const d = dist(lat, lon, p[0], p[1]); if (d < bd) { bd = d; best = p; } } return { zone: 'bay', near: best ? best[2] : (inDel ? 'Delaware Bay' : 'Chesapeake Bay'), off: 0 }; }
  if (lat < 38.93) { const b2 = beach(lat, true), off2 = (lon - b2.lon) * 60 * Math.cos(lat * Math.PI / 180);
    if (off2 < 0.05) return { zone: 'inside', near: b2.town, off: 0 };
    return { zone: 'ocean', near: b2.town, off: +off2.toFixed(1) }; }
  const b = beach(lat), off = (lon - b.lon) * 60 * Math.cos(lat * Math.PI / 180); // nautical miles east of the beach
  if (lat > 40.50 && lon > -73.99) return { zone: 'ocean', near: 'Rockaway NY', off: Math.max(0, +((40.57 - lat) * 60).toFixed(1)) };
  if (lat > 40.478 && lon > -74.0) return { zone: 'ocean', near: 'Sandy Hook', off: Math.max(0, +off.toFixed(1)) };
  if (off < 0.05) return { zone: 'inside', near: b.town, off: 0 };
  return { zone: 'ocean', near: b.town, off: +off.toFixed(1) };
}
function kindOf(v) {
  const n = (v.name || '').toUpperCase().trim(), t = v.type || 0, len = v.len || 0;
  if (n && NOTFISH.test(n)) return null;
  if (n && PARTY.test(n)) return 'party';
  if (t >= 60 && t <= 69) return len && len > 40 ? null : 'charter';
  if (t === 30) return 'fishing';
  if (t === 37) return 'pleasure';
  if (t === 36 || (t >= 31 && t <= 35) || (t >= 40 && t <= 59) || t >= 70) return null;
  return v.classB ? 'small' : null; // small craft with no type broadcast yet
}
function compass(c) { return ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest'][Math.round(c / 45) % 8]; }
class Tracker {
  constructor(stat) { this.v = new Map(); this.stat = stat || {}; this.msgs = 0; }
  feed(m) {
    const md = m && m.MetaData, body = m && m.Message && m.Message[m.MessageType]; if (!md || !body) return; this.msgs++;
    const id = String(md.MMSI || body.UserID || ''); if (!id) return;
    const v = this.v.get(id) || { id, tr: [] }; this.v.set(id, v);
    const s = this.stat[id] || (this.stat[id] = {});
    const nm = String(md.ShipName || '').trim(); if (nm) s.n = nm;
    const T = m.MessageType;
    if (T === 'ShipStaticData') { if (body.Type) s.t = body.Type; if (body.Name && String(body.Name).trim()) s.n = String(body.Name).trim(); const d = body.Dimension; if (d && d.A + d.B > 0) s.l = d.A + d.B; }
    else if (T === 'StaticDataReport') { const a = body.ReportA, b = body.ReportB; if (a && a.Valid !== false && String(a.Name || '').trim()) s.n = String(a.Name).trim(); if (b && b.ShipType) s.t = b.ShipType; if (b && b.Dimension && b.Dimension.A + b.Dimension.B > 0) s.l = b.Dimension.A + b.Dimension.B; s.b = 1; }
    else if (T === 'PositionReport' || T === 'StandardClassBPositionReport' || T === 'ExtendedClassBPositionReport') {
      const lat = body.Latitude != null ? body.Latitude : (md.Latitude != null ? md.Latitude : md.latitude), lon = body.Longitude != null ? body.Longitude : (md.Longitude != null ? md.Longitude : md.longitude);
      if (typeof lat !== 'number' || typeof lon !== 'number' || Math.abs(lat) > 90 || lat < BBOX[0][0] || lat > BBOX[1][0] || lon < BBOX[0][1] || lon > BBOX[1][1]) return;
      if (T !== 'PositionReport') s.b = 1;
      if (T === 'ExtendedClassBPositionReport') { if (body.Type) s.t = body.Type; if (String(body.Name || '').trim()) s.n = String(body.Name).trim(); }
      const now = Date.now(); v.lat = lat; v.lon = lon; v.sog = typeof body.Sog === 'number' && body.Sog < 102 ? body.Sog : null; v.cog = typeof body.Cog === 'number' && body.Cog < 360 ? body.Cog : null; v.at = now;
      const last = v.tr[v.tr.length - 1]; if (!last || now - last[2] > 120000) { v.tr.push([+lat.toFixed(4), +lon.toFixed(4), now]); if (v.tr.length > 10) v.tr.shift(); }
    }
  }
  // One GeoJSON feature from the Open Waters AIS snapshot (https://ais.openwaters.io/v1/vessels).
  feedOW(f) {
    const p = f && f.properties, g = f && f.geometry && f.geometry.coordinates; if (!p || !g || !p.mmsi) return; this.msgs++;
    const id = String(p.mmsi), t = Date.parse(p.seen); if (isNaN(t)) return;
    const s = this.stat[id] || (this.stat[id] = {});
    if (String(p.name || '').trim()) s.n = String(p.name).trim(); if (p.type) s.t = p.type; if (p.length) s.l = p.length;
    if (/ClassB|StaticDataReport/.test(p.msg_type || '')) s.b = 1;
    const lon = g[0], lat = g[1]; if (typeof lat !== 'number' || typeof lon !== 'number' || lat < BBOX[0][0] || lat > BBOX[1][0] || lon < BBOX[0][1] || lon > BBOX[1][1]) return;
    const v = this.v.get(id) || { id, tr: [] }; this.v.set(id, v);
    if (v.at && v.at >= t) return;
    v.lat = lat; v.lon = lon; v.sog = typeof p.sog === 'number' && p.sog < 102 ? p.sog : null; v.cog = typeof p.cog === 'number' && p.cog < 360 ? p.cog : null; v.at = t;
    const last = v.tr[v.tr.length - 1]; if (!last || t - last[2] > 120000) { v.tr.push([+lat.toFixed(4), +lon.toFixed(4), t]); if (v.tr.length > 10) v.tr.shift(); }
  }
  summary(now) {
    now = now || Date.now(); const out = [];
    for (const v of this.v.values()) {
      if (v.lat == null || now - v.at > 20 * 60000) continue;
      const s = this.stat[v.id] || {}, k = kindOf({ name: s.n, type: s.t, len: s.l, classB: !!s.b }); if (!k) continue;
      const p = place(v.lat, v.lon); let sog = v.sog;
      if (sog == null && v.tr.length > 1) { const a = v.tr[0], b = v.tr[v.tr.length - 1]; sog = dist(a[0], a[1], b[0], b[1]) / Math.max(1 / 60, (b[2] - a[2]) / 3600000); }
      const st = p.zone === 'port' || p.zone === 'inside' ? 'in' : sog != null && sog < 2.5 ? 'sit' : sog != null && sog >= 2.5 ? 'move' : 'unk';
      out.push({ m: v.id, n: s.n || '', k, lat: +v.lat.toFixed(4), lon: +v.lon.toFixed(4), sog: sog == null ? null : +sog.toFixed(1), cog: v.cog == null ? null : Math.round(v.cog), st, dir: st === 'move' && v.cog != null ? compass(v.cog) : null, z: p.zone, near: p.near, off: p.off, age: Math.round((now - v.at) / 60000), len: s.l || null });
    }
    // Gatherings: boats sitting (or barely moving) at sea within 0.75 nautical miles of each other.
    const sit = out.filter(o => (o.z === 'ocean' || o.z === 'bay') && o.st === 'sit' && o.age <= 12), seen = new Set(), clusters = [];
    for (const a of sit) { if (seen.has(a.m)) continue; const grp = [a], q = [a]; seen.add(a.m);
      while (q.length) { const c = q.pop(); for (const b of sit) if (!seen.has(b.m) && dist(c.lat, c.lon, b.lat, b.lon) <= 0.75) { seen.add(b.m); grp.push(b); q.push(b); } }
      if (grp.length >= 3) { const lat = grp.reduce((s, o) => s + o.lat, 0) / grp.length, lon = grp.reduce((s, o) => s + o.lon, 0) / grp.length, p = place(lat, lon), pc = grp.filter(o => o.k === 'party' || o.k === 'charter').length;
        clusters.push({ id: lat.toFixed(2) + ',' + lon.toFixed(2), n: grp.length, party: pc, lat: +lat.toFixed(4), lon: +lon.toFixed(4), near: p.near, off: p.off, z: p.zone, names: grp.filter(o => o.n).sort((x, y) => (y.k === 'party') - (x.k === 'party')).slice(0, 6).map(o => o.n), striper: p.zone === 'bay' || p.off <= 3 }); } }
    clusters.sort((a, b) => (b.striper - a.striper) || b.n - a.n);
    // Fleet movement: boats under way at sea, grouped by heading north or south along the beach.
    const mv = out.filter(o => o.z === 'ocean' && o.st === 'move' && o.cog != null && o.sog >= 5 && o.age <= 12), nb = mv.filter(o => o.cog >= 315 || o.cog <= 75).length, sb = mv.filter(o => o.cog >= 135 && o.cog <= 255).length;
    const pri = { party: 0, charter: 1, fishing: 2, small: 3, pleasure: 4 }, ord = { sit: 0, move: 1, unk: 2, in: 3 };
    out.sort((a, b) => (ord[a.st] - ord[b.st]) || (pri[a.k] - pri[b.k]) || a.off - b.off);
    const sea = out.filter(o => o.z === 'ocean' || o.z === 'bay');
    return { at: new Date(now).toISOString(), msgs: this.msgs, counts: { tracked: out.length, atSea: sea.length, party: sea.filter(o => o.k === 'party').length, charter: sea.filter(o => o.k === 'charter').length, sitting: sea.filter(o => o.st === 'sit').length, moving: sea.filter(o => o.st === 'move').length, inPort: out.length - sea.length },
      fleet: { north: nb, south: sb, note: mv.length >= 3 && Math.max(nb, sb) >= 3 && Math.max(nb, sb) >= 2 * Math.min(nb, sb) ? Math.max(nb, sb) + ' boats running ' + (nb > sb ? 'north' : 'south') : null },
      clusters, vessels: out.slice(0, 300) };
  }
}
module.exports = { Tracker, BBOX, place, dist, kindOf };
