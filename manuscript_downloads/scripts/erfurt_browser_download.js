// Erfurt, Dep. Erf. CA 8° 89 — browser-console downloader (DHB, ufb_derivate_00016593).
//
// HOW TO USE
// 1. In a normal desktop browser, open
//    https://dhb.thulb.uni-jena.de/api/iiif/presentation/v2/ufb_derivate_00016593/manifest
//    and let the "Security Check" finish (the JSON manifest should then display).
// 2. Open the developer console on that tab (F12 → Console), paste this whole file, press Enter.
// 3. Leave the tab open. Progress prints in the console; at the end the browser saves
//    Erfurt_CA_8_89.zip (manifest + log + one JPEG per page, uncompressed ZIP).
//
// Settings: SIZE 'full' = full resolution (~3114×3952 px). Use e.g. '2000,' for smaller files.
// DELAY_MS is a polite pause between requests; failed pages are retried 4 times and listed in the log.
(async () => {
  const MANIFEST = 'https://dhb.thulb.uni-jena.de/api/iiif/presentation/v2/ufb_derivate_00016593/manifest';
  const SIZE = 'full', DELAY_MS = 500, NAME = 'Erfurt_CA_8_89';

  // --- minimal ZIP (STORE) writer ---
  const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
  const crc32 = (u8) => { let c = 0xFFFFFFFF; for (let i = 0; i < u8.length; i++) c = CRC[(c ^ u8[i]) & 0xFF] ^ (c >>> 8); return (c ^ 0xFFFFFFFF) >>> 0; };
  const parts = [], central = []; let offset = 0;
  const enc = new TextEncoder();
  function addFile(name, data) {
    const nm = enc.encode(name), crc = crc32(data), sz = data.length;
    const lh = new DataView(new ArrayBuffer(30));
    lh.setUint32(0, 0x04034b50, true); lh.setUint16(4, 20, true); lh.setUint16(6, 0x0800, true);
    lh.setUint16(8, 0, true); lh.setUint32(14, crc, true); lh.setUint32(18, sz, true); lh.setUint32(22, sz, true);
    lh.setUint16(26, nm.length, true);
    parts.push(new Uint8Array(lh.buffer), nm, data);
    const ch = new DataView(new ArrayBuffer(46));
    ch.setUint32(0, 0x02014b50, true); ch.setUint16(4, 20, true); ch.setUint16(6, 20, true); ch.setUint16(8, 0x0800, true);
    ch.setUint32(16, crc, true); ch.setUint32(20, sz, true); ch.setUint32(24, sz, true); ch.setUint16(28, nm.length, true);
    ch.setUint32(42, offset, true);
    central.push(new Uint8Array(ch.buffer), nm);
    offset += 30 + nm.length + sz;
  }
  function finish() {
    const cdSize = central.reduce((a, b) => a + b.length, 0), n = central.length / 2;
    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true); end.setUint16(8, n, true); end.setUint16(10, n, true);
    end.setUint32(12, cdSize, true); end.setUint32(16, offset, true);
    return new Blob([...parts, ...central, new Uint8Array(end.buffer)], { type: 'application/zip' });
  }

  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  const mResp = await fetch(MANIFEST, { credentials: 'include' });
  const mText = await mResp.text();
  let m; try { m = JSON.parse(mText); } catch (e) { console.error('Manifest did not load as JSON — finish the Security Check first.'); return; }
  addFile(`${NAME}/manifest.json`, enc.encode(mText));
  const canvases = m.sequences[0].canvases, log = [];
  console.log(`${canvases.length} pages`);
  for (let i = 0; i < canvases.length; i++) {
    const svc = canvases[i].images[0].resource.service['@id'];
    const url = `${svc}/full/${SIZE}/0/default.jpg`;
    const fname = decodeURIComponent(svc.split('/').pop()).split('/').pop().replace(/\.tif$/, '.jpg');
    let ok = false, err = '';
    for (let t = 0; t < 4 && !ok; t++) {
      try {
        const r = await fetch(url, { credentials: 'include' });
        const ct = r.headers.get('content-type') || '';
        if (!r.ok || !ct.startsWith('image/')) throw new Error(`HTTP ${r.status} ${ct}`);
        const u8 = new Uint8Array(await r.arrayBuffer());
        addFile(`${NAME}/images/${String(i + 1).padStart(4, '0')}_${fname}`, u8);
        log.push({ n: i + 1, label: canvases[i].label, url, bytes: u8.length, status: 'ok' }); ok = true;
      } catch (e) { err = String(e); await sleep(2000 * (t + 1)); }
    }
    if (!ok) { log.push({ n: i + 1, label: canvases[i].label, url, bytes: 0, status: err }); console.warn('FAILED', i + 1, err); }
    if ((i + 1) % 10 === 0) console.log(`${i + 1}/${canvases.length}`);
    await sleep(DELAY_MS);
  }
  addFile(`${NAME}/download_log.json`, enc.encode(JSON.stringify(log, null, 1)));
  const okN = log.filter(x => x.status === 'ok').length;
  console.log(`${okN}/${canvases.length} pages ok — saving zip`);
  const a = document.createElement('a'); a.href = URL.createObjectURL(finish()); a.download = `${NAME}.zip`;
  document.body.appendChild(a); a.click();
})();
