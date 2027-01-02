"""Run actual in-memory fault variants, one Blender background process at a time.
Python run_negative.py BLENDER_EXE CANDIDATE.blend NEW_OUTPUT_DIR
Purely local: no source edits, no network. Negative variants intentionally fail.
"""
import argparse, hashlib, json, subprocess
from pathlib import Path

def sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
ap=argparse.ArgumentParser()
ap.add_argument("blender",type=Path)
ap.add_argument("blend",type=Path)
ap.add_argument("out",type=Path)
a=ap.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
script=Path(__file__).with_name("validate_weather.py")
controls={
 "phase-corrupt":"editable-seeds-independent-attributes",
 "flow-muted":"native-GN-graph-controller-animation",
 "glyph-muted":"native-GN-graph-controller-animation",
 "snow-key-step":"native-GN-graph-controller-animation",
 "wrong-driver-link":"native-GN-graph-controller-animation",
 "wrong-rain-shape":"realized-glyph-geometry-and-materials",
 "out-of-range-wind":"native-GN-graph-controller-animation",
 "unpacked-image":"resources-scene-editable-inputs",
}
before=sha(a.blend)
reports={}
for name,want in controls.items():
    output=a.out/(name+".json")
    p=subprocess.run([str(a.blender),"--disable-autoexec","-b",str(a.blend),"-t","2","--python-exit-code","1","-P",str(script),
                      "--","--json",str(output),"--negative-control",name],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    text=p.stdout.decode("utf-8",errors="replace")
    for private,label in ((str(a.blend),a.blend.name),(str(script),script.name),(str(output),output.name),(str(a.blender),"<blender>")):
        text=text.replace(private,label)
    (a.out/(name+".log")).write_text(text,encoding="utf-8")
    data=json.loads(output.read_text("utf-8")) if output.is_file() else {}
    results=[g for g in data.get("groups",[]) if g["group"]==want]
    got=results[0] if len(results)==1 else {}
    caught=p.returncode!=0 and got.get("status")=="FAIL"
    reports[name]={"expected_group":want,"actual":got.get("status"),"reason":got.get("reason"),"exit":p.returncode,
                   "caught":caught,"log":name+".log","json":name+".json"}
    print(f"{name}: {want} expected FAIL -> {got.get('status')} exit={p.returncode} caught={caught}",flush=True)
summary={"blend":a.blend.name,"sha256_before":before,"sha256_after":sha(a.blend),"validator_sha256":sha(script),
         "results":reports,"caught":sum(v["caught"] for v in reports.values()),"total":len(reports)}
summary["source_unchanged"]=summary["sha256_before"]==summary["sha256_after"]
(a.out/"NEGATIVE_SUMMARY.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n","utf-8")
print("SUMMARY",summary["caught"],"/",summary["total"],"source unchanged",summary["source_unchanged"])
raise SystemExit(0 if summary["caught"]==summary["total"] and summary["source_unchanged"] else 1)
