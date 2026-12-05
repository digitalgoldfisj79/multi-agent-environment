#!/usr/bin/env python3
"""Resumable IIIF (Presentation v2/v3) manifest image downloader.

Usage: python3 -I iiif_dl.py MANIFEST_JSON OUT_DIR [--size full|max|N] [--workers 4]

- Each image is written atomically (tmp file -> rename), so an interrupted run
  resumes by skipping files already on disk.
- A JSON log (download_log.json) records canvas label, source URL, bytes, status.
"""
import json, os, re, sys, time, argparse, urllib.request, concurrent.futures as cf

def canvases(m):
    if 'sequences' in m:  # v2
        for i, c in enumerate(m['sequences'][0]['canvases'], 1):
            res = c['images'][0]['resource']
            svc = res.get('service')
            if isinstance(svc, list): svc = svc[0]
            sid = (svc or {}).get('@id') or (svc or {}).get('id')
            yield i, str(c.get('label', i)), sid, res.get('@id')
    else:  # v3
        for i, c in enumerate(m['items'], 1):
            lab = c.get('label', i)
            if isinstance(lab, dict): lab = next(iter(lab.values()))[0]
            body = c['items'][0]['items'][0]['body']
            svc = body.get('service')
            if isinstance(svc, list): svc = svc[0]
            sid = (svc or {}).get('@id') or (svc or {}).get('id')
            yield i, str(lab), sid, body.get('id')

def fetch(url, dest, tries=5):
    tmp = dest + '.part'
    for t in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (research IIIF client)'})
            with urllib.request.urlopen(req, timeout=180) as r, open(tmp, 'wb') as f:
                ctype = r.headers.get('Content-Type', '')
                while True:
                    b = r.read(1 << 16)
                    if not b: break
                    f.write(b)
            if 'image' not in ctype:
                raise IOError(f'non-image content-type {ctype}')
            os.replace(tmp, dest)
            return os.path.getsize(dest), 'ok'
        except Exception as e:
            err = repr(e)
            time.sleep(2 * (t + 1))
    if os.path.exists(tmp): os.remove(tmp)
    return 0, err

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('manifest'); ap.add_argument('out')
    ap.add_argument('--size', default='full'); ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--quality', default='default')
    a = ap.parse_args()
    m = json.load(open(a.manifest))
    os.makedirs(a.out, exist_ok=True)
    jobs = []
    for i, lab, sid, direct in canvases(m):
        safe = re.sub(r'[^A-Za-z0-9._-]+', '_', lab)[:60]
        dest = os.path.join(a.out, f'{i:04d}_{safe}.jpg')
        size = a.size if not a.size.isdigit() else f'{a.size},'
        url = (f'{sid}/full/{size}/0/{a.quality}.jpg' if sid else direct).replace(' ', '%20')
        jobs.append((i, lab, url, dest))
    log = []
    def work(j):
        i, lab, url, dest = j
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            return (i, lab, url, os.path.getsize(dest), 'exists')
        n, st = fetch(url, dest)
        return (i, lab, url, n, st)
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for r in ex.map(work, jobs):
            log.append(dict(zip(('n', 'label', 'url', 'bytes', 'status'), r)))
            if r[4] not in ('ok', 'exists'): print('FAIL', r, flush=True)
    log.sort(key=lambda d: d['n'])
    json.dump(log, open(os.path.join(a.out, 'download_log.json'), 'w'), indent=1)
    ok = sum(d['status'] in ('ok', 'exists') for d in log)
    print(f'{ok}/{len(log)} images, {sum(d["bytes"] for d in log)/1e6:.1f} MB')

if __name__ == '__main__':
    main()
