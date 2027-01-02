"""Read-only audit of a SAVED learner answer. This verifier does not set or fix
the learner's Wind Drift, Density, or Snow Mix values.
blender --disable-autoexec -b Learner.blend --python-exit-code 1 -P verify_learner.py -- --json learner-verdict.json
Requires independent validate_weather.py and validate_ground.py in same folder.
"""
import argparse, json, math, sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import validate_weather as wx
import validate_ground as gr
PERSIST=(-.8,.5)
ap=argparse.ArgumentParser()
ap.add_argument("--json",type=Path)
a=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
path=Path(bpy.data.filepath)
wx.need(path.is_file(),"load saved .blend first")
before=wx.sha(path)
report={"audit":"saved learner variant; read-only test of persistent answer","blend":path.name,"sha256_before":before,"groups":[]}
def group(name,fn):
    try:
        out=fn();report["groups"].append({"group":name,"status":"PASS","actual":out});print("PASS",name,flush=True)
    except Exception as e:
        report["groups"].append({"group":name,"status":"FAIL","reason":str(e)});print("FAIL",name,":",e,flush=True)
def persisted():
    c,f,m1,m2=wx.roles()
    # Tested before any evaluation toggling. Strictly read native saved numbers.
    wx.near((c["Wind Drift"],c["Density"]),PERSIST,"persisted learner controls",1e-7)
    wx.need(m1.show_viewport and m2.show_viewport and m1.show_render and m2.show_render,"learner removed native weather chain")
    ac,fc=wx.snow_curve()
    wx.need(not fc.mute and len(fc.keyframe_points)==5,"learner changed mode action")
    for k,(f,y) in zip(fc.keyframe_points,wx.KEYS):
        wx.near(k.co,(f,y),"retained Snow Mix key",1e-7)
        wx.need(k.interpolation=="LINEAR","mode animation interpolation changed")
    wx.need(not fc.modifiers,"mode animation modifier added")
    return {"Wind Drift":c["Wind Drift"],"Density":c["Density"],"original_mode_keys":wx.KEYS}
def stage_one():
    c,f,m1,m2=wx.roles(); xy=wx.source_points()
    prior=m2.show_viewport
    try:
        # In-memory inspection only, never set the answer controls.
        m2.show_viewport=False
        bpy.context.view_layer.update()
        ce,me=wx.eval_field(61)
        wx.near((ce["Wind Drift"],ce["Density"],ce["Snow Mix"]),(-.8,.5,.5),"saved learner evaluated controls",1e-7)
        target={i:q for i in range(wx.N) if (q:=wx.expected(i,xy,61,-.8,.5)) is not None}
        ids=wx.point_attr(me,"wx_seed","INT"); snow=wx.point_attr(me,"wx_snow","BOOLEAN")
        wx.need(len(ids)==96 and len(set(ids))==96 and set(ids)==set(target),"learner retained point identity/count mismatch")
        err=0.
        for j,i in enumerate(ids):
            s,loc=target[i]; wx.need(bool(snow[j])==s,"learner mode incorrect")
            err=max(err,wx.near(me.vertices[j].co,loc,f"learner sample {i}"))
        ns=sum(map(bool,snow));wx.need(ns==48,"learner snow mode count not 48")
        return {"frame":61,"particles":96,"rain":48,"snow":48,"max_coordinate_error":err}
    finally:
        m2.show_viewport=prior;bpy.context.view_layer.update()
def stage_two():
    xy=wx.source_points(); c,f,m1,m2=wx.roles()
    wx.need(m2.show_viewport,"learner final glyph stage disabled")
    ce,mesh=wx.eval_field(61)
    target={i:q for i in range(wx.N) if (q:=wx.expected(i,xy,61,-.8,.5)) is not None}
    wx.need(len(mesh.vertices)==1728 and len(mesh.polygons)==1824,"learner full glyph output must be 1728 vertices/1824 polygons")
    actual=wx.glyph_shape(mesh,target,61)
    return {"vertices":len(mesh.vertices),"polygons":len(mesh.polygons),"glyphs":actual}
def ground():
    # Same saved control values, but the independent ground recurrence is
    # evaluated without altering them. No answer repairs.
    c,g,r,gm,rm=gr.roles(); ce,me,ribbon=gr.eval_meshes(61,None)
    gr.near((ce["Wind Drift"],ce["Density"],ce["Snow Mix"]),(-.8,.5,.5),"saved learner actual ground controls",1e-7)
    gr.need(len(me.vertices)==351,"missing learner surface samples")
    bs=gr.attr(me,"wx_basin","INT"); cols=[gr.attr(me,k,"FLOAT") for k in gr.FIELDS]
    expect=[gr.state_oracle(61,b,-.8,.5) for b in range(3)]
    err=0.; balance=0.
    for j,b in enumerate(bs):
        gr.need(b==j//117,"learner basin index mismatch")
        actual=tuple(col[j] for col in cols)
        err=max(err,gr.near(actual,expect[b],f"learner ground sample {j}"))
        balance=max(balance,gr.near((sum(actual[:3]),),(actual[4],),f"learner water balance {j}"))
    return {"ground_samples":351,"max_state_error":err,"max_balance_error":balance,
            "center_states":[[col[i] for col in cols] for i in gr.CENTER]}
group("safe-background-reopen",wx.session)
group("saved-answer-controls-and-original-animation",persisted)
group("saved-derived-frame-61-actual-points",stage_one)
group("saved-realized-glyph-geometry",stage_two)
group("saved-ground-derivation",ground)
after=wx.sha(path); report["sha256_after"]=after
group("immutable-saved-learner",lambda:(wx.need(before==after,"saved learner file changed") or {"sha256":after}))
report["summary"]={"passed":sum(g["status"]=="PASS" for g in report["groups"]),"total":len(report["groups"])}
if a.json:
    a.json.parent.mkdir(parents=True,exist_ok=True); a.json.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n","utf-8")
print("SUMMARY",report["summary"],flush=True)
wx.need(report["summary"]["passed"]==report["summary"]["total"],"saved learner answer rejected")
