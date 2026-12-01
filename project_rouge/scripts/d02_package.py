"""Phase D: SHA256 manifest over every file in project_rouge (excluding *.tmp, .part, __pycache__).

Usage: python -I d02_package.py [--zip]
Writes SHA256_MANIFEST.txt ("<sha256>  <relative path>"). With --zip also writes
../PROJECT_ROUGE_PILOT.zip containing everything except raw/bodleian/git/*/.git (git internals).
"""
import hashlib
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import atomic_write_text, log

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def files():
    for base, dirs, fs in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git")]
        for f in fs:
            if f.endswith((".tmp", ".part")) or f == "SHA256_MANIFEST.txt":
                continue
            yield os.path.join(base, f)


def sha(p):
    hh = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            hh.update(b)
    return hh.hexdigest()


def main():
    fl = sorted(files())
    lines = [f"{sha(p)}  {os.path.relpath(p, ROOT)}" for p in fl]
    atomic_write_text(os.path.join(ROOT, "SHA256_MANIFEST.txt"), "\n".join(lines) + "\n")
    log(f"package: manifest of {len(lines)} files")
    if "--zip" in sys.argv:
        zp = os.path.join(os.path.dirname(ROOT), "PROJECT_ROUGE_PILOT.zip")
        with zipfile.ZipFile(zp + ".tmp", "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for p in fl + [os.path.join(ROOT, "SHA256_MANIFEST.txt")]:
                z.write(p, os.path.join("PROJECT_ROUGE_PILOT", os.path.relpath(p, ROOT)))
        os.replace(zp + ".tmp", zp)
        log(f"package: zip {os.path.getsize(zp) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
