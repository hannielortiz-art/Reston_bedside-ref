// Bedside Ref offline support. Changing VERSION is what tells installed copies to fetch the new book.
const VERSION = '2026-12-21.1825-r2026-12-21-2';
const CACHE = 'bedside-ref-' + VERSION;
const FILES = [
 "./",
 "index.html",
 "manifest.webmanifest",
 "icon-192.png",
 "icon-512.png",
 "apple-touch-icon.png",
 "favicon-32.png",
 "atkinson-hyperlegible-latin-400-italic.woff2",
 "atkinson-hyperlegible-latin-400-normal.woff2",
 "atkinson-hyperlegible-latin-700-italic.woff2",
 "atkinson-hyperlegible-latin-700-normal.woff2",
 "bitter-latin-400-italic.woff2",
 "bitter-latin-400-normal.woff2",
 "bitter-latin-700-italic.woff2",
 "bitter-latin-700-normal.woff2",
 "caveat-latin-600-normal.woff2",
 "caveat-latin-700-normal.woff2",
 "caveat-latin-ext-600-normal.woff2",
 "caveat-latin-ext-700-normal.woff2",
 "fredoka-latin-500-normal.woff2",
 "fredoka-latin-600-normal.woff2",
 "fredoka-latin-700-normal.woff2",
 "fredoka-latin-ext-500-normal.woff2",
 "fredoka-latin-ext-600-normal.woff2",
 "fredoka-latin-ext-700-normal.woff2",
 "gelasio-latin-400-italic.woff2",
 "gelasio-latin-400-normal.woff2",
 "gelasio-latin-700-italic.woff2",
 "gelasio-latin-700-normal.woff2",
 "libre-baskerville-latin-400-italic.woff2",
 "libre-baskerville-latin-400-normal.woff2",
 "libre-baskerville-latin-700-italic.woff2",
 "libre-baskerville-latin-700-normal.woff2",
 "literata-latin-400-italic.woff2",
 "literata-latin-400-normal.woff2",
 "literata-latin-700-italic.woff2",
 "literata-latin-700-normal.woff2",
 "nunito-latin-400-italic.woff2",
 "nunito-latin-400-normal.woff2",
 "nunito-latin-700-italic.woff2",
 "nunito-latin-700-normal.woff2",
 "nunito-latin-800-italic.woff2",
 "nunito-latin-800-normal.woff2",
 "nunito-latin-ext-400-italic.woff2",
 "nunito-latin-ext-400-normal.woff2",
 "nunito-latin-ext-700-italic.woff2",
 "nunito-latin-ext-700-normal.woff2",
 "nunito-latin-ext-800-italic.woff2",
 "nunito-latin-ext-800-normal.woff2",
 "opendyslexic-latin-400-italic.woff2",
 "opendyslexic-latin-400-normal.woff2",
 "opendyslexic-latin-700-italic.woff2",
 "opendyslexic-latin-700-normal.woff2",
 "tex-gyre-pagella-latin-400-italic.woff2",
 "tex-gyre-pagella-latin-400-normal.woff2",
 "tex-gyre-pagella-latin-700-italic.woff2",
 "tex-gyre-pagella-latin-700-normal.woff2",
 "aorta.jpg",
 "ards.jpg",
 "armarteries.jpg",
 "balloontamponade.jpg",
 "bladderpressure.jpg",
 "bleeds.jpg",
 "bstpl1.jpg",
 "bstpl2.jpg",
 "chesttube.jpg",
 "conduction.jpg",
 "cordsyndromes.jpg",
 "cvc.jpg",
 "cvcremoval.jpg",
 "defibpads.jpg",
 "dermatomes.jpg",
 "dissection.jpg",
 "effusion.jpg",
 "ett.jpg",
 "extravasation.jpg",
 "fivelead.jpg",
 "freshheart.jpg",
 "hdcath.jpg",
 "hf.jpg",
 "iabp.jpg",
 "icuroom.jpg",
 "impella.jpg",
 "lobes.jpg",
 "logroll.jpg",
 "lungpoints.jpg",
 "lvad.jpg",
 "mi.jpg",
 "nephron.jpg",
 "neurogenic.jpg",
 "picc.jpg",
 "plr.jpg",
 "port.jpg",
 "posturing.jpg",
 "ppe.jpg",
 "pressure.jpg",
 "prone.jpg",
 "pulsegrid.jpg",
 "stroke.jpg",
 "swanports.jpg",
 "tamponade.jpg",
 "team.jpg",
 "territories.jpg",
 "tof.jpg",
 "traceline.jpg",
 "trach.jpg",
 "vaecmo.jpg",
 "ventilator.jpg",
 "ventricles.jpg",
 "ICU-Brain-Sheet-Template.pdf"
];

// A short fingerprint of each file's contents. On an update, a file whose fingerprint has not changed is copied from the
// saved copy instead of downloaded again, so a new build only downloads the files that changed (usually just the page).
const HASHES = {
 "ICU-Brain-Sheet-Template.pdf": "112b57ca5792",
 "aorta.jpg": "d2abf6f9c43a",
 "apple-touch-icon.png": "100b05294b72",
 "ards.jpg": "98b5d0cd9a5f",
 "armarteries.jpg": "4887fad81ec5",
 "atkinson-hyperlegible-latin-400-italic.woff2": "de4c0c22fd4e",
 "atkinson-hyperlegible-latin-400-normal.woff2": "f1f8a8210104",
 "atkinson-hyperlegible-latin-700-italic.woff2": "4a631a0a40b7",
 "atkinson-hyperlegible-latin-700-normal.woff2": "13a58e05dfd2",
 "balloontamponade.jpg": "d781fc5888f0",
 "bitter-latin-400-italic.woff2": "b2d0179fc9bc",
 "bitter-latin-400-normal.woff2": "083177cc3889",
 "bitter-latin-700-italic.woff2": "d30c64af14a5",
 "bitter-latin-700-normal.woff2": "bf4a94f54426",
 "bladderpressure.jpg": "d1ba6ec04000",
 "bleeds.jpg": "089e1c6c988b",
 "bstpl1.jpg": "0f746b05138b",
 "bstpl2.jpg": "1bd9fe828f48",
 "caveat-latin-600-normal.woff2": "018947f2ec96",
 "caveat-latin-700-normal.woff2": "9700119a3654",
 "caveat-latin-ext-600-normal.woff2": "ffc350bd6873",
 "caveat-latin-ext-700-normal.woff2": "6d52f323b0d9",
 "chesttube.jpg": "20582e316021",
 "conduction.jpg": "9689a960f508",
 "cordsyndromes.jpg": "539b983f662c",
 "cvc.jpg": "30b205392ce0",
 "cvcremoval.jpg": "e8e98f5205bf",
 "defibpads.jpg": "450c186877d2",
 "dermatomes.jpg": "0b28ae734b06",
 "dissection.jpg": "752d9b20b3f8",
 "effusion.jpg": "b5173e888c60",
 "ett.jpg": "dbc39a4b3b46",
 "extravasation.jpg": "03e483f49fde",
 "favicon-32.png": "03b270150f0f",
 "fivelead.jpg": "3a4c47cc3393",
 "fredoka-latin-500-normal.woff2": "d0feaff862a7",
 "fredoka-latin-600-normal.woff2": "f56ba4069e24",
 "fredoka-latin-700-normal.woff2": "f67eddbc391c",
 "fredoka-latin-ext-500-normal.woff2": "a8dd2ecc263b",
 "fredoka-latin-ext-600-normal.woff2": "abd04433096d",
 "fredoka-latin-ext-700-normal.woff2": "d7f1d391a7bb",
 "freshheart.jpg": "152f655e5af3",
 "gelasio-latin-400-italic.woff2": "58348226e893",
 "gelasio-latin-400-normal.woff2": "401c9febb51d",
 "gelasio-latin-700-italic.woff2": "4b15b3f554c9",
 "gelasio-latin-700-normal.woff2": "f80cad781937",
 "hdcath.jpg": "74a6ae3c6006",
 "hf.jpg": "d803c7e5ae2d",
 "iabp.jpg": "44c309d86dc9",
 "icon-192.png": "88427321266d",
 "icon-512.png": "830d06854670",
 "icuroom.jpg": "6b758408ef25",
 "impella.jpg": "1af9cc576dd4",
 "libre-baskerville-latin-400-italic.woff2": "8c81de4cdf14",
 "libre-baskerville-latin-400-normal.woff2": "054afe25df5f",
 "libre-baskerville-latin-700-italic.woff2": "d108c42e06cc",
 "libre-baskerville-latin-700-normal.woff2": "60f20b9c60e0",
 "literata-latin-400-italic.woff2": "eec593fa1065",
 "literata-latin-400-normal.woff2": "a1e47c1196a7",
 "literata-latin-700-italic.woff2": "f5d32a24fd50",
 "literata-latin-700-normal.woff2": "8d83af4a6b4f",
 "lobes.jpg": "0360fc6f587f",
 "logroll.jpg": "3d6bba3521f9",
 "lungpoints.jpg": "589219e9a11b",
 "lvad.jpg": "bbe3e85ec94e",
 "manifest.webmanifest": "ca204a38632a",
 "mi.jpg": "f5d1a1a42914",
 "nephron.jpg": "e89591fd7b5b",
 "neurogenic.jpg": "1a07a6e371e1",
 "nunito-latin-400-italic.woff2": "4c2d0a606f05",
 "nunito-latin-400-normal.woff2": "54ef89211626",
 "nunito-latin-700-italic.woff2": "8eeaad1032a2",
 "nunito-latin-700-normal.woff2": "28a2cf182b19",
 "nunito-latin-800-italic.woff2": "f5b0d9491420",
 "nunito-latin-800-normal.woff2": "a28521c77f4a",
 "nunito-latin-ext-400-italic.woff2": "6cc8be6e66a1",
 "nunito-latin-ext-400-normal.woff2": "5cc4f1008b26",
 "nunito-latin-ext-700-italic.woff2": "fc1cef98d87a",
 "nunito-latin-ext-700-normal.woff2": "762995b2bad6",
 "nunito-latin-ext-800-italic.woff2": "d2a140c380b0",
 "nunito-latin-ext-800-normal.woff2": "211c43d44d95",
 "opendyslexic-latin-400-italic.woff2": "7415ea4fda98",
 "opendyslexic-latin-400-normal.woff2": "209dda5cb267",
 "opendyslexic-latin-700-italic.woff2": "b08af0d2539d",
 "opendyslexic-latin-700-normal.woff2": "df553171a66f",
 "picc.jpg": "4f9b7487f4ac",
 "plr.jpg": "e4d59e1b3006",
 "port.jpg": "af8775ffc679",
 "posturing.jpg": "62188b1ee2de",
 "ppe.jpg": "78728a1c76fe",
 "pressure.jpg": "20e94192e5aa",
 "prone.jpg": "6b52ae1f9c6b",
 "pulsegrid.jpg": "bfd996aa75a3",
 "stroke.jpg": "a0f2b87f3f3e",
 "swanports.jpg": "992be3d611be",
 "tamponade.jpg": "90368bfb091b",
 "team.jpg": "017e6a02da96",
 "territories.jpg": "09370bfe8c70",
 "tex-gyre-pagella-latin-400-italic.woff2": "ec774d3c2ef5",
 "tex-gyre-pagella-latin-400-normal.woff2": "fefaf85ec642",
 "tex-gyre-pagella-latin-700-italic.woff2": "ba2c17a3baa8",
 "tex-gyre-pagella-latin-700-normal.woff2": "b5a2cdfb875c",
 "tof.jpg": "9246d81066fd",
 "traceline.jpg": "d94a2fe5db28",
 "trach.jpg": "d756fe38a484",
 "vaecmo.jpg": "9e0d7f34b50b",
 "ventilator.jpg": "2958dc81d55d",
 "ventricles.jpg": "2ba380207b62"
};
const HKEY = './__hashes.json';

self.addEventListener('install', (e) => {
  e.waitUntil((async () => {
    const c = await caches.open(CACHE);
    let prev = null, from = null;
    for (const k of (await caches.keys()).filter((k) => k.startsWith('bedside-ref-') && k !== CACHE)) {
      try { const r = await caches.match(HKEY, { cacheName: k }); if (r) { prev = await r.json(); from = k; } } catch (err) { /* no fingerprints in that copy */ }
    }
    const need = [];
    await Promise.all(FILES.map(async (f) => {
      if (from && HASHES[f] && prev[f] === HASHES[f]) {
        const r = await caches.match(f, { cacheName: from });
        if (r) { await c.put(f, r); return; }
      }
      need.push(f);
    }));
    await c.addAll(need.map((f) => new Request(f, { cache: 'reload' })));
    await c.put(HKEY, new Response(JSON.stringify(HASHES), { headers: { 'Content-Type': 'application/json' } }));
  })());
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k.startsWith('bedside-ref-') && k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('message', (e) => { if (e.data === 'skip') self.skipWaiting(); });
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  if (/\/scans\/[^/]+\.pdf$/.test(new URL(req.url).pathname)) return;   // Reston: scanned policies load from the network
  // The page itself: newest copy when online (so updates show on the next open), saved copy when offline.
  if (req.mode === 'navigate' || /\/index\.html$/.test(new URL(req.url).pathname)) {
    e.respondWith((async () => {
      try {
        const ctl = new AbortController(); const t = setTimeout(() => ctl.abort(), 4000);
        const net = await fetch(req.url.split('#')[0], { cache: 'no-cache', signal: ctl.signal }); clearTimeout(t);
        if (net.ok) { const c = await caches.open(CACHE); c.put('./index.html', net.clone()); return net; }
        throw new Error('status ' + net.status);
      } catch (err) {
        return (await caches.match('./index.html', { cacheName: CACHE })) || fetch(req);
      }
    })());
    return;
  }
  e.respondWith(caches.match(req, { cacheName: CACHE, ignoreSearch: true }).then((r) => r || fetch(req)));
});
