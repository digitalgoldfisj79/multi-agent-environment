#!/usr/bin/env python3
"""Driver: fetch IIIF manifests, download images (resumable), zip to /data.
Each manuscript is an atomic unit: zip is written to .part then renamed."""
import json, os, subprocess, sys, time, urllib.request, zipfile
HOME = os.path.expanduser('~'); W = os.path.join(HOME, 'work'); OUT = '/data'
MSS = [
 ('Vienna_ONB_Cod5327', 'https://api.onb.ac.at/iiif/presentation/v3/manifest/10027927', 'max'),
 ('Vienna_ONB_Cod5442', 'https://api.onb.ac.at/iiif/presentation/v3/manifest/100273CE', 'max'),
 ('Vatican_BAV_Pal_lat_1446', 'https://digi.vatlib.it/iiif/MSS_Pal.lat.1446/manifest.json', 'full'),
]
def get(url, dest):
    for t in range(10):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'}), timeout=60) as r:
                open(dest, 'wb').write(r.read()); return
        except Exception as e:
            print('retry manifest', t, e, flush=True); time.sleep(3)
    raise SystemExit('manifest failed ' + url)
for name, murl, size in MSS:
    z = os.path.join(OUT, name + '.zip')
    if os.path.exists(z): print('skip', name); continue
    d = os.path.join(W, name); os.makedirs(d, exist_ok=True)
    mf = os.path.join(d, 'manifest.json'); get(murl, mf)
    subprocess.run([sys.executable, os.path.join(W, 'iiif_dl.py'), mf, os.path.join(d, 'images'), '--size', size, '--workers', '3'], check=True)
    log = json.load(open(os.path.join(d, 'images', 'download_log.json')))
    bad = [x for x in log if x['status'] not in ('ok', 'exists')]
    print(name, len(log), 'canvases', len(bad), 'failed', flush=True)
    with zipfile.ZipFile(z + '.part', 'w', zipfile.ZIP_STORED) as zf:
        zf.write(mf, name + '/manifest.json'); zf.write(os.path.join(d, 'images', 'download_log.json'), name + '/download_log.json')
        for f in sorted(os.listdir(os.path.join(d, 'images'))):
            if f.endswith('.jpg'): zf.write(os.path.join(d, 'images', f), name + '/images/' + f)
    os.replace(z + '.part', z); print('zipped', z, os.path.getsize(z), flush=True)
print('ALL DONE')
