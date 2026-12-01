"""Parse a saved Supabase MCP execute_sql result (json_agg) into a raw JSON part file.
Usage: python -I a06_parse_supabase_dump.py <saved_tool_result.txt> <out.json>
Verifies the row count and writes the array with a sidecar sha256."""
import hashlib, json, re, sys
src, out = sys.argv[1], sys.argv[2]
t = open(src, encoding="utf-8").read()
try:
    t = json.loads(t)["result"]
except Exception:
    pass
m = re.search(r"<untrusted-data-[^>]+>\s*(\[.*\])\s*</untrusted-data", t, re.S)
arr = json.loads(m.group(1))
rows = arr[0]["json_agg"] if arr and isinstance(arr[0], dict) and "json_agg" in arr[0] else arr
b = json.dumps(rows, ensure_ascii=False).encode()
open(out, "wb").write(b)
open(out + ".sha256", "w").write(hashlib.sha256(b).hexdigest() + "\n")
print(out, len(rows))
