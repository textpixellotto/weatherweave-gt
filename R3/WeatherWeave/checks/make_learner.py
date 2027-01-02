"""Create a NEW scratch learner variant. Does not touch the reference .blend.
blender --disable-autoexec -b WeatherWeave.blend --python-exit-code 1 -P make_learner.py -- --out Learner.blend
Optional wind/density overrides are for deliberate negative tests only.
"""
import argparse, hashlib, json, math, sys
from pathlib import Path
import bpy
def sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
ap=argparse.ArgumentParser()
ap.add_argument("--out",type=Path,required=True)
ap.add_argument("--wind",type=float,default=-.8)
ap.add_argument("--density",type=float,default=.5)
ap.add_argument("--json",type=Path)
a=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
src=Path(bpy.data.filepath).resolve(); dst=a.out.resolve()
if not src.is_file() or dst==src or dst.exists() or dst.suffix.lower()!=".blend":
    raise RuntimeError("Specify a different NEW .blend scratch output; never overwrite source")
if not bpy.app.background or "--disable-autoexec" not in sys.argv or bpy.context.preferences.filepaths.use_scripts_auto_execute:
    raise RuntimeError("Use disabled autoexec in background")
if not (-2<=a.wind<=2 and 0<=a.density<=1 and math.isfinite(a.wind) and math.isfinite(a.density)):
    raise ValueError("Out-of-range editable values")
before=sha(src)
c=bpy.context.scene.objects.get("Forecast Dial")
if not c or not all(k in c for k in ("Wind Drift","Density","Snow Mix")): raise RuntimeError("missing native controls")
c["Wind Drift"]=a.wind; c["Density"]=a.density
c.update_tag(); bpy.context.scene.frame_set(61); bpy.context.view_layer.update()
dst.parent.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dst))
after=sha(src)
if after!=before or not dst.is_file(): raise RuntimeError("reference changed or new output missing")
result={"source":src.name,"source_sha256_before":before,"source_sha256_after":after,
        "learner":dst.name,"learner_sha256":sha(dst),"Wind Drift":a.wind,"Density":a.density,"frame":61}
if a.json:
    a.json.parent.mkdir(parents=True,exist_ok=True); a.json.write_text(json.dumps(result,indent=2)+"\n","utf-8")
print("SAVED_NEW_LEARNER",json.dumps(result),flush=True)
