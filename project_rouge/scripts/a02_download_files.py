"""Phase A step 2: resumable bulk-file downloader for documented dataset links.

Usage: python -I a02_download_files.py <provider> <listfile|url ...>
Each URL is HEAD-resolved for its filename (Content-Disposition), streamed to
raw/<provider>/files/<filename>.part and atomically renamed; a sidecar .meta.json holds
url, headers, size, sha256, timestamp. Checkpoint: checkpoints/files_<provider>.pkl after every file.
Files already complete (size matches Content-Length) are skipped.
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import CKPT, RAW, atomic_write_text, fetch, load_pickle, log, log_failure, now, save_pickle


def fname_from(r, url):
    cd = r.headers.get("Content-Disposition", "")
    m = re.search(r"filename\*=UTF-8''([^;]+)", cd) or re.search(r'filename="?([^";]+)"?', cd)
    if m:
        from urllib.parse import unquote
        return unquote(m.group(1))
    return re.sub(r"[^\w.-]", "_", url.rstrip("/").split("/")[-1])


def download(provider, url, st):
    if st.get(url, {}).get("status") == "ok":
        return st[url]
    h, _, err = fetch(url, method="HEAD", max_tries=4, timeout=60)
    if h is None or h.status_code != 200:
        rec = {"url": url, "status": "fail_head", "error": err or getattr(h, "status_code", None)}
        log_failure(dict(rec, provider=provider))
        return rec
    fn = fname_from(h, url)
    size = int(h.headers.get("Content-Length", "0") or 0)
    d = os.path.join(RAW, provider, "files")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, fn)
    if os.path.exists(path) and size and os.path.getsize(path) == size:
        sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
        return {"url": url, "file": fn, "bytes": size, "sha256": sha, "status": "ok", "note": "already on disk"}
    r, tries, err = fetch(url, stream=True, max_tries=5, timeout=600)
    if r is None or r.status_code != 200:
        rec = {"url": url, "file": fn, "status": "fail_get", "error": err}
        log_failure(dict(rec, provider=provider))
        return rec
    hsh = hashlib.sha256()
    n = 0
    with open(path + ".part", "wb") as f:
        for chunk in r.iter_content(1 << 20):
            f.write(chunk)
            hsh.update(chunk)
            n += len(chunk)
    if size and n != size:
        rec = {"url": url, "file": fn, "status": "fail_incomplete", "bytes": n, "expected": size}
        log_failure(dict(rec, provider=provider))
        return rec
    os.replace(path + ".part", path)
    rec = {"url": url, "file": fn, "bytes": n, "sha256": hsh.hexdigest(), "status": "ok",
           "retrieved": now(), "content_type": r.headers.get("Content-Type"),
           "headers": dict(r.headers)}
    atomic_write_text(path + ".meta.json", json.dumps(rec, indent=1, ensure_ascii=False))
    return rec


def main():
    provider = sys.argv[1]
    urls = []
    for a in sys.argv[2:]:
        urls += [l.strip() for l in open(a)] if os.path.exists(a) else [a]
    urls = [u for u in dict.fromkeys(urls) if u]
    ck = os.path.join(CKPT, f"files_{provider}.pkl")
    st = load_pickle(ck, {})
    for u in urls:
        st[u] = download(provider, u, st)
        save_pickle(ck, st)
        log(f"files {provider}: {st[u].get('status')} {st[u].get('file')} {st[u].get('bytes')}")
    ok = sum(v.get("status") == "ok" for k, v in st.items() if k in urls)
    log(f"files {provider}: DONE {ok}/{len(urls)} ok")


if __name__ == "__main__":
    main()
