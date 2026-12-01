"""Inter-coder agreement for the blinded covariate coding (protocol v1, frozen in RESULTS_RUNNING.md).

Input (either):
  --csv  rouge_covariate_codes_v1.csv   (admin export from the coding artifact)
  --json DIR                            (ArtifactData dump: DIR/codes/<uid>/images/<CODE>.json)
Only rows with the chosen --protocol (v1 default, or v2_fast) are used; one row per (coder, code) (latest coded_at wins).

Per field (faces, codable_face, technique, support_visual, quality):
  - category prevalence over all codings;
  - per coder pair on overlapping images: n, observed agreement Po, Cohen's kappa, 95% bootstrap CI
    (2000 resamples of images, seed 20261201), PABAK = 2*Po-1 (reported because kappa is depressed
    when one category dominates; PABAK is NOT the decision statistic);
  - Krippendorff's alpha (nominal) over all coders, missing allowed.
Pre-registered decision rule (protocol v1): if the pooled kappa (mean over pairs, weighted by n) for
technique OR codable_face is < 0.60, the rubric is revised before any further use; the covariate codes
are then not used for matching.

Unblinding: --join-key attaches cell/source/register_id from the local blinding key and writes per-cell
covariate summaries. It refuses to run unless pilot/blinding/CODING_CLOSED exists (create that file
only after all coders have finished), so agreement is computed blind.
Checkpoints: checkpoints/c05_codes.pkl (parsed input), checkpoints/c05_agreement.pkl (results).
Self-test: --selftest checks kappa and alpha against textbook values.
"""
import argparse
import csv
import glob
import itertools
import json
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import save_pickle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROTOCOLS = {  # protocol -> (fields, decision fields)
    "v1": (["faces", "codable_face", "technique", "support_visual", "quality"], ["technique", "codable_face"]),
    # v2_fast (2026-12-01): face yes/no/unclear; cheek_red only on face == yes (null otherwise, so the
    # cheek_red kappa is computed on images where BOTH coders said face == yes)
    "v2_fast": (["face", "cheek_red"], ["face", "cheek_red"]),
}
PROTOCOL = "v1"
FIELDS, DECISION_FIELDS = PROTOCOLS[PROTOCOL]
THRESH = 0.60
OUT = os.path.join(ROOT, "out")


def cohen_kappa(a, b):
    n = len(a)
    if n == 0:
        return float("nan"), float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb.get(k, 0) for k in ca) / (n * n)
    # kappa is undefined when chance agreement is 1 (both coders used one category): report NaN, not 1.0
    k = (po - pe) / (1 - pe) if pe < 1 else float("nan")
    return k, po


def kripp_alpha_nominal(units):
    """units: list of lists of values (one list per image, values from coders who coded it)."""
    units = [u for u in units if len(u) >= 2]
    if not units:
        return float("nan")
    o = defaultdict(float)
    for u in units:
        m = len(u)
        for i, j in itertools.permutations(range(m), 2):
            o[(u[i], u[j])] += 1 / (m - 1)
    nc = defaultdict(float)
    for (c, _), v in o.items():
        nc[c] += v
    n = sum(nc.values())
    do = sum(v for (c, k), v in o.items() if c != k)
    de = sum(nc[c] * nc[k] for c in nc for k in nc if c != k) / (n - 1)
    return 1 - do / de if de > 0 else float("nan")


def boot_ci(a, b, reps=2000, seed=20261201):
    rng = random.Random(seed)
    n = len(a)
    ks = []
    for _ in range(reps):
        ix = [rng.randrange(n) for _ in range(n)]
        k, _ = cohen_kappa([a[i] for i in ix], [b[i] for i in ix])
        if k == k:
            ks.append(k)
    ks.sort()
    if not ks:
        return float("nan"), float("nan")
    return ks[int(0.025 * len(ks))], ks[min(len(ks) - 1, int(0.975 * len(ks)))]


def load_rows(args):
    rows = []
    if args.csv:
        rows = list(csv.DictReader(open(args.csv, encoding="utf-8")))
    else:
        for p in glob.glob(os.path.join(args.json, "codes", "*", "images", "*.json")):
            d = json.load(open(p, encoding="utf-8"))
            d = d.get("data", d)
            d.setdefault("coder", p.split(os.sep)[-3])
            d.setdefault("code", os.path.splitext(os.path.basename(p))[0])
            rows.append(d)
    latest = {}
    for r in rows:
        if r.get("protocol") != PROTOCOL:
            continue
        k = (r["coder"], r["code"])
        if k not in latest or str(r.get("coded_at", "")) > str(latest[k].get("coded_at", "")):
            latest[k] = r
    return list(latest.values())


def analyse(rows):
    by = defaultdict(dict)  # code -> coder -> row
    for r in rows:
        by[r["code"]][r["coder"]] = r
    coders = sorted({r["coder"] for r in rows})
    res = {"n_rows": len(rows), "n_images": len(by), "coders": coders,
           "images_per_coder": dict(Counter(r["coder"] for r in rows)), "fields": {}}
    for f in FIELDS:
        prev = Counter(r.get(f) or "MISSING" for r in rows)
        pairs = []
        for c1, c2 in itertools.combinations(coders, 2):
            common = [c for c in by if c1 in by[c] and c2 in by[c] and by[c][c1].get(f) and by[c][c2].get(f)]
            a = [by[c][c1][f] for c in common]
            b = [by[c][c2][f] for c in common]
            k, po = cohen_kappa(a, b)
            lo, hi = boot_ci(a, b) if len(common) >= 10 else (float("nan"), float("nan"))
            pairs.append({"pair": f"{c1}|{c2}", "n": len(common), "kappa": k, "ci95": [lo, hi], "po": po,
                          "pabak": 2 * po - 1 if po == po else float("nan")})
        alpha = kripp_alpha_nominal([[by[c][x][f] for x in by[c] if by[c][x].get(f)] for c in by])
        wn = sum(p["n"] for p in pairs if p["kappa"] == p["kappa"])
        pooled = sum(p["kappa"] * p["n"] for p in pairs if p["kappa"] == p["kappa"]) / wn if wn else float("nan")
        res["fields"][f] = {"prevalence": dict(prev), "pairs": pairs, "pooled_kappa": pooled,
                            "kripp_alpha": alpha}
    dec = {f: res["fields"][f]["pooled_kappa"] for f in DECISION_FIELDS}
    if any(v != v for v in dec.values()):
        verdict = "UNDETERMINED (fewer than 2 coders overlap on a decision field)"
    elif any(v < THRESH for v in dec.values()):
        verdict = "FAIL: revise rubric before use (pooled kappa < 0.60 on " + ", ".join(
            f for f, v in dec.items() if v < THRESH) + ")"
    else:
        verdict = "PASS: decision fields meet pooled kappa >= 0.60"
    res["decision"] = {"pooled": dec, "threshold": THRESH, "verdict": verdict}
    return res, by


def write_outputs(res):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "covariate_agreement_pairs.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["field", "pair", "n", "kappa", "ci95_lo", "ci95_hi", "po", "pabak"])
        for f, v in res["fields"].items():
            for p in v["pairs"]:
                w.writerow([f, p["pair"], p["n"], round(p["kappa"], 4), round(p["ci95"][0], 4),
                            round(p["ci95"][1], 4), round(p["po"], 4), round(p["pabak"], 4)])
    with open(os.path.join(OUT, "covariate_prevalence.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["field", "category", "n"])
        for f, v in res["fields"].items():
            for c, n in sorted(v["prevalence"].items()):
                w.writerow([f, c, n])
    json.dump(res, open(os.path.join(OUT, "covariate_agreement_summary.json"), "w"), indent=1, default=str)


def join_key(by):
    if not os.path.exists(os.path.join(ROOT, "pilot", "blinding", "CODING_CLOSED")):
        sys.exit("refusing to unblind: create pilot/blinding/CODING_CLOSED only after coding is finished")
    key = json.load(open(os.path.join(ROOT, "pilot", "blinding", "KEY_DO_NOT_SHARE.json")))["images"]
    with open(os.path.join(OUT, "covariate_codes_unblinded.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["code", "coder", "cell", "source", "register_id", "repair_status"] + FIELDS)
        for code, cs in sorted(by.items()):
            k = key.get(code, {})
            for coder, r in sorted(cs.items()):
                w.writerow([code, coder, k.get("cell"), k.get("source"), k.get("register_id"),
                            k.get("repair_status", "")] + [r.get(f) for f in FIELDS])


def selftest():
    # Cohen 1960-style check: 2x2 table [[20,5],[10,15]] -> po=0.70, pe=0.50, kappa=0.40
    a = ["y"] * 25 + ["n"] * 25
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    k, po = cohen_kappa(a, b)
    assert abs(po - 0.70) < 1e-9 and abs(k - 0.40) < 1e-9, (k, po)
    # Krippendorff (2011) nominal example: 4 coders x 12 units with missing values -> alpha = 0.743
    data = [[1, 2, 3, 3, 2, 1, 4, 1, 2, None, None, None],
            [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, None, 3],
            [None, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, None],
            [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, None]]
    units = [[row[j] for row in data if row[j] is not None] for j in range(12)]
    al = kripp_alpha_nominal(units)
    assert abs(al - 0.743) < 0.001, al
    print(f"selftest ok: kappa={k:.3f} (expect 0.400), alpha={al:.3f} (expect 0.743)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv")
    ap.add_argument("--json")
    ap.add_argument("--join-key", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--protocol", default="v1", choices=sorted(PROTOCOLS))
    a = ap.parse_args()
    global PROTOCOL, FIELDS, DECISION_FIELDS
    PROTOCOL = a.protocol
    FIELDS, DECISION_FIELDS = PROTOCOLS[PROTOCOL]
    if a.selftest:
        selftest()
        return
    if not (a.csv or a.json):
        ap.error("give --csv or --json")
    rows = load_rows(a)
    save_pickle(os.path.join(ROOT, "checkpoints", "c05_codes.pkl"), rows)
    res, by = analyse(rows)
    save_pickle(os.path.join(ROOT, "checkpoints", "c05_agreement.pkl"), res)
    write_outputs(res)
    print(json.dumps(res["decision"], indent=1))
    for f, v in res["fields"].items():
        print(f"{f:15s} pooled kappa={v['pooled_kappa']:.3f} alpha={v['kripp_alpha']:.3f}")
    if a.join_key:
        join_key(by)


if __name__ == "__main__":
    main()
