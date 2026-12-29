"""Verify exact listed files in one unpacked private/public delivery package."""
from pathlib import Path
import hashlib,json,sys
root=Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve(); mf="MANIFEST_SHA256.json"
def h(p): return hashlib.sha256(p.read_bytes()).hexdigest()
try:
    entries=json.loads((root/mf).read_text(encoding="utf-8"))["files"]
    actual={p.relative_to(root).as_posix():p for p in root.rglob("*") if p.is_file() and p.relative_to(root).as_posix()!=mf}
    errors=["missing: "+k for k in sorted(set(entries)-set(actual))]+["extra: "+k for k in sorted(set(actual)-set(entries))]
    errors += ["digest/size: "+k for k in sorted(set(actual)&set(entries)) if h(actual[k])!=entries[k]["sha256"] or actual[k].stat().st_size!=entries[k]["bytes"]]
    print(json.dumps({"pass":not errors,"file_count":len(entries),"errors":errors},ensure_ascii=False)); sys.exit(1 if errors else 0)
except (KeyError,ValueError,OSError) as exc:
    print(json.dumps({"pass":False,"error":str(exc)}));sys.exit(1)
