"""Phase A step 3: generic OAI-PMH ListRecords harvester (resumptionToken paging).

Usage: python -I a03_oai_harvest.py <provider> <base_url> <metadataPrefix> [set]
Every response page saved raw to raw/<provider>/oai/<set>_<prefix>/page_NNNNN.xml.
Checkpoint after every page: checkpoints/oai_<provider>_<set>_<prefix>.pkl (token, page count,
identifiers, completeListSize). Re-running resumes from the last saved token.
Completeness: number of unique <identifier>s vs completeListSize (when the server reports it),
plus deleted-record and duplicate counts.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rcommon import CKPT, RAW, atomic_write_bytes, fetch, load_pickle, log, log_failure, save_pickle


def main():
    provider, base, prefix = sys.argv[1:4]
    oset = sys.argv[4] if len(sys.argv) > 4 else ""
    tag = f"{oset or 'all'}_{prefix}"
    d = os.path.join(RAW, provider, "oai", tag)
    os.makedirs(d, exist_ok=True)
    ck = os.path.join(CKPT, f"oai_{provider}_{tag}.pkl")
    st = load_pickle(ck, {"pages": 0, "token": None, "done": False, "ids": [], "deleted": 0,
                          "complete_list_size": None})
    while not st["done"]:
        if st["token"]:
            params = {"verb": "ListRecords", "resumptionToken": st["token"]}
        else:
            params = {"verb": "ListRecords", "metadataPrefix": prefix}
            if oset:
                params["set"] = oset
        r, tries, err = fetch(base, params=params, timeout=180, max_tries=6, context=f"{provider} p{st['pages']}")
        if r is None or r.status_code != 200:
            log_failure({"provider": provider, "step": "oai", "page": st["pages"], "error": err,
                         "token": st["token"]})
            log(f"oai {provider}/{tag}: STOP at page {st['pages']} ({err})")
            break
        body = r.content
        st["pages"] += 1
        atomic_write_bytes(os.path.join(d, f"page_{st['pages']:05d}.xml"), body)
        t = r.text
        if "<error" in t and "noRecordsMatch" not in t:
            log_failure({"provider": provider, "step": "oai", "page": st["pages"],
                         "error": re.search(r"<error[^>]*>.*?</error>", t, re.S).group(0)[:300]})
        st["ids"] += re.findall(r"<header[^>]*>\s*<identifier>(.*?)</identifier>", t, re.S)
        st["deleted"] += len(re.findall(r'<header status="deleted"', t))
        m = re.search(r"<resumptionToken([^>]*)>(.*?)</resumptionToken>", t, re.S)
        if m:
            cls = re.search(r'completeListSize="(\d+)"', m.group(1))
            if cls:
                st["complete_list_size"] = int(cls.group(1))
        tok = m.group(2).strip() if m else ""
        st["token"] = tok or None
        st["done"] = not tok
        save_pickle(ck, st)
        if st["pages"] % 10 == 0 or st["done"]:
            log(f"oai {provider}/{tag}: page {st['pages']} ids {len(st['ids'])} "
                f"(unique {len(set(st['ids']))}) cls={st['complete_list_size']}")
    log(f"oai {provider}/{tag}: {'DONE' if st['done'] else 'INCOMPLETE'} pages={st['pages']} "
        f"records={len(st['ids'])} unique={len(set(st['ids']))} deleted={st['deleted']} "
        f"completeListSize={st['complete_list_size']}")


if __name__ == "__main__":
    main()
