"""Project Rouge shared utilities: per-host rate-limited HTTP with backoff, atomic writes,
pickle checkpoints, raw-response preservation, logging."""
import hashlib
import json
import os
import pickle
import random
import threading
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
CKPT = os.path.join(ROOT, "checkpoints")
LOGS = os.path.join(ROOT, "logs")
OUT = os.path.join(ROOT, "out")
for d in (RAW, CKPT, LOGS, OUT):
    os.makedirs(d, exist_ok=True)

# bne.es serves only its leaf certificate; this bundle = proxy CA bundle + the issuer's published
# intermediate (HARICA GEANT TLS RSA 1, from the AIA URL in the leaf). Verification stays ON.
BNE_BUNDLE = os.path.join(ROOT, "docs", "tls", "bne_bundle.pem")
UA = "ProjectRouge-research-harvest/0.1 (academic manuscript-illustration study; conservative rate)"
# conservative minimum seconds between requests per host
HOST_DELAY = {"default": 1.0}
_last = {}
_lock = threading.Lock()
_loglock = threading.Lock()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(msg, fname="execution.log"):
    line = f"{now()} {msg}"
    with _loglock:
        with open(os.path.join(LOGS, fname), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    print(line, flush=True)


def log_failure(rec):
    rec = dict(rec, ts=now())
    with _loglock:
        with open(os.path.join(LOGS, "failed_requests.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def atomic_write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def atomic_write_text(path, text):
    atomic_write_bytes(path, text.encode("utf-8"))


def save_pickle(path, obj):
    atomic_write_bytes(path, pickle.dumps(obj, protocol=4))


def load_pickle(path, default=None):
    if os.path.exists(path):
        with open(path, "rb") as f:
            return pickle.load(f)
    return default


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def _throttle(host):
    delay = HOST_DELAY.get(host, HOST_DELAY["default"])
    with _lock:
        t = time.time()
        wait = _last.get(host, 0) + delay - t
        _last[host] = max(t, _last.get(host, 0) + delay)
    if wait > 0:
        time.sleep(wait)


_tls = threading.local()


def session():
    s = getattr(_tls, "s", None)
    if s is None:
        s = requests.Session()
        s.headers.update({"User-Agent": UA})
        _tls.s = s
    return s


def fetch(url, *, method="GET", params=None, data=None, headers=None, max_tries=5, timeout=120,
          stream=False, context=None, ok=(200,)):
    """Rate-limited request with exponential backoff; honours Retry-After.
    Returns (response|None, attempts, error)."""
    host = urlparse(url).netloc
    err = None
    for attempt in range(1, max_tries + 1):
        _throttle(host)
        try:
            verify = BNE_BUNDLE if host.endswith("bne.es") else True
            r = session().request(method, url, params=params, data=data, headers=headers,
                                  timeout=timeout, stream=stream, allow_redirects=True, verify=verify)
            if r.status_code in ok:
                return r, attempt, None
            err = f"HTTP {r.status_code}"
            if r.status_code in (429, 500, 502, 503, 504):
                ra = r.headers.get("Retry-After")
                wait = float(ra) if ra and ra.replace(".", "").isdigit() else min(300, 5 * 2 ** attempt)
                log(f"backoff {r.status_code} {url} {context or ''} sleep {wait}s")
                time.sleep(wait + random.random())
                continue
            return r, attempt, err  # 4xx other than 429: do not retry
        except requests.RequestException as e:
            err = f"{type(e).__name__}: {str(e)[:200]}"
            time.sleep(min(120, 3 * 2 ** attempt) + random.random())
    return None, max_tries, err


def save_raw(provider, name, r, url):
    """Save response body + metadata sidecar under raw/<provider>/."""
    body = r.content if r is not None else b""
    p = os.path.join(RAW, provider, name)
    atomic_write_bytes(p, body)
    meta = {"url": url, "final_url": getattr(r, "url", None), "status": getattr(r, "status_code", None),
            "headers": dict(getattr(r, "headers", {}) or {}), "retrieved": now(),
            "sha256": sha256_bytes(body), "bytes": len(body)}
    atomic_write_text(p + ".meta.json", json.dumps(meta, indent=1, ensure_ascii=False))
    return meta
