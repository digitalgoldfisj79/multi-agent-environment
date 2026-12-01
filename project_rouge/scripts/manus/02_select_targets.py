"""Step 2: build id lists from the list checkpoints.

  mode 'initial'  -> out/target_ids.json   (main ∪ deco)
                     out/screen_ids.json   (le1450 \\ main: candidates for envelope screening)
  mode 'envelope' -> reads screened TEI, finds records with any origDate range that
                     ENCLOSES 1400-1450 or otherwise overlaps it but was not returned by
                     the server query; writes out/envelope_ids.json and appends them to
                     out/target_ids.json.

Overlap rule used for the corpus: a record is in scope if ANY manuscript-date range
[from,to] in its TEI satisfies from <= 1450 AND to >= 1400 (inclusive overlap).
TEI origDate elements of type="decorazione" / legatura are NOT used for scoping.
"""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CKPT, OUT, RAW, atomic_write_text, load_pickle, log

NS = {"t": "http://www.tei-c.org/ns/1.0"}


def ids_of(q):
    st = load_pickle(os.path.join(CKPT, f"lists_{q}.pkl"))
    return [i for p in sorted(st["pages"]) for i in st["pages"][p]["ids"]], st


def ms_date_ranges(tei_path):
    """Return list of (from,to) for manuscript datings (excludes decoration/binding)."""
    out = []
    try:
        root = ET.parse(tei_path).getroot()
    except ET.ParseError:
        return None
    for od in root.iter("{http://www.tei-c.org/ns/1.0}origDate"):
        typ = (od.get("type") or "").lower()
        if typ in ("anno", "decorazione") or "legatura" in typ:
            continue
        f, t = od.get("from"), od.get("to")
        when = od.get("when")
        try:
            if f or t:
                fi = int(re.sub(r"\D", "", f)[:4]) if f else None
                ti = int(re.sub(r"\D", "", t)[:4]) if t else None
                out.append((fi if fi is not None else ti, ti if ti is not None else fi))
            elif when:
                w = int(re.sub(r"\D", "", when)[:4])
                out.append((w, w))
            else:
                # fallback: years only in child <origDate type="anno"> (may be 3-digit)
                ys = [int(re.sub(r"\D", "", c.text or "")[:4]) for c in od
                      if c.tag.endswith("origDate") and c.get("type") == "anno"
                      and re.sub(r"\D", "", c.text or "")]
                if ys:
                    out.append((min(ys), max(ys)))
        except ValueError:
            continue
    return out


def overlaps(r, lo=int(__import__("common").DATE_LO), hi=int(__import__("common").DATE_HI)):
    return r[0] is not None and r[1] is not None and r[0] <= hi and r[1] >= lo


def main(mode):
    if mode == "initial":
        main_ids, stm = ids_of("main")
        deco_ids, std = ids_of("deco")
        le_ids, stl = ids_of("le1450")
        tgt = list(dict.fromkeys(main_ids + deco_ids))
        screen = sorted(set(le_ids) - set(main_ids))
        atomic_write_text(os.path.join(OUT, "target_ids.json"), json.dumps(
            {"ids": tgt, "n_main": len(set(main_ids)), "n_deco": len(set(deco_ids)),
             "deco_not_in_main": sorted(set(deco_ids) - set(main_ids))}, indent=1))
        atomic_write_text(os.path.join(OUT, "screen_ids.json"), json.dumps(
            {"ids": screen, "n_le1450": len(set(le_ids))}, indent=1))
        atomic_write_text(os.path.join(OUT, "main_ids.json"), json.dumps({"ids": sorted(set(main_ids))}))
        atomic_write_text(os.path.join(OUT, "deco_ids.json"), json.dumps({"ids": sorted(set(deco_ids))}))
        summaries = {}
        for st in (stl, std, stm):  # main last so its summary wins
            for p in st["pages"].values():
                for res in p["results"]:
                    summaries[res["id"]] = res
        from common import save_pickle
        save_pickle(os.path.join(CKPT, "summaries.pkl"), summaries)
        log(f"targets: main={len(set(main_ids))} deco={len(set(deco_ids))} "
            f"union={len(tgt)} | screen (le1450 minus main)={len(screen)}")
    elif mode == "envelope":
        screen = json.load(open(os.path.join(OUT, "screen_ids.json")))["ids"]
        env, no_tei, no_dates, outside = [], [], [], 0
        detail = {}
        for bid in screen:
            p = os.path.join(RAW, "tei", f"{bid}.xml")
            if not os.path.exists(p):
                no_tei.append(bid)
                continue
            rr = ms_date_ranges(p)
            detail[bid] = rr
            if not rr:
                no_dates.append(bid)
            elif any(overlaps(r) for r in rr):
                env.append(bid)
            else:
                outside += 1
        atomic_write_text(os.path.join(OUT, "envelope_ids.json"), json.dumps(
            {"ids": env, "screened": len(screen), "no_tei": no_tei,
             "no_parseable_dates": no_dates, "outside_window": outside,
             "ranges": {b: detail[b] for b in env}}, indent=1))
        t = json.load(open(os.path.join(OUT, "target_ids.json")))
        t["ids"] = list(dict.fromkeys(t["ids"] + env))
        t["n_envelope"] = len(env)
        atomic_write_text(os.path.join(OUT, "target_ids.json"), json.dumps(t, indent=1))
        log(f"envelope screen: screened={len(screen)} in-window(overlap, not returned by server)="
            f"{len(env)} outside={outside} no_tei={len(no_tei)} no_dates={len(no_dates)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "initial")
