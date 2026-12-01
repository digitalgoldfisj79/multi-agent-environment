"""Shared HTTP + checkpoint utilities for the Manus Online (ICCU) harvest.

All writes are atomic (write to tmp file, fsync, os.replace) so an interrupted
run never leaves a half-written checkpoint or raw file.
"""
import json
import os
import pickle
import random
import threading
import time
from datetime import datetime, timezone

import requests

BASE = "https://manus.iccu.sbn.it"
SEARCH_URL = BASE + "/o/manus-api/titles-search-post"
DETAIL_URL = BASE + "/o/manus-api/title"          # ?id=<bid>
TEI_URL = "https://mol.iccu.sbn.it/rest/schedacatalografica/xmltei/{id}"

# Project Rouge: data live under project_rouge/raw/manus_1201_1500 (window configurable via env)
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "raw", "manus_1201_1500")
DATE_LO = os.environ.get("MANUS_LO", "1201")
DATE_HI = os.environ.get("MANUS_HI", "1500")
# files already downloaded by the 2026-11-30 1400-1450 harvest are re-used (hard-linked), not re-fetched
CACHE_RAW = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "manus_harvest", "data", "raw")
DATA = os.path.join(ROOT, "data")
RAW = os.path.join(DATA, "raw")
CKPT = os.path.join(DATA, "checkpoints")
LOGS = os.path.join(DATA, "logs")
OUT = os.path.join(DATA, "out")
for d in (RAW, CKPT, LOGS, OUT):
    os.makedirs(d, exist_ok=True)

UA = "Mozilla/5.0 (X11; Linux x86_64) research-harvest (manuscript catalogue study)"
_log_lock = threading.Lock()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(msg, fname="execution.log"):
    line = f"{now()} {msg}"
    with _log_lock:
        with open(os.path.join(LOGS, fname), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    print(line, flush=True)


def log_failure(rec):
    rec = dict(rec, ts=now())
    with _log_lock:
        with open(os.path.join(LOGS, "failed_requests.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def atomic_write_bytes(path, data):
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


_tls = threading.local()


def session():
    s = getattr(_tls, "s", None)
    if s is None:
        s = requests.Session()
        s.headers.update({"User-Agent": UA, "X-Requested-With": "XMLHttpRequest"})
        _tls.s = s
    return s


def request(method, url, *, data=None, params=None, max_tries=6, timeout=90,
            min_interval=0.0, context=None):
    """HTTP with retry/backoff. Honours Retry-After on 429/503.
    Returns (response or None, attempts, last_error)."""
    last_err = None
    for attempt in range(1, max_tries + 1):
        try:
            r = session().request(method, url, data=data, params=params, timeout=timeout)
            if r.status_code == 200:
                if min_interval:
                    time.sleep(min_interval)
                return r, attempt, None
            last_err = f"HTTP {r.status_code}"
            if r.status_code in (429, 502, 503, 504):
                ra = r.headers.get("Retry-After")
                wait = float(ra) if ra and ra.isdigit() else min(120, 5 * 2 ** attempt)
                log(f"rate/server limit {r.status_code} on {url} {context}; sleeping {wait}s")
                time.sleep(wait)
                continue
            if r.status_code == 404:
                return r, attempt, last_err
            time.sleep(min(60, 2 * 2 ** attempt))
        except requests.RequestException as e:
            last_err = f"{type(e).__name__}: {e}"
            time.sleep(min(60, 2 * 2 ** attempt) + random.random())
    return None, max_tries, last_err
