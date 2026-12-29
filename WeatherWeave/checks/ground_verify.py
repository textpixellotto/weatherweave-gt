"""Independent pure-Python water balance vs Blender evaluated native topology; no script callbacks.
Usage: blender --disable-autoexec -b PROJECT.blend --python-exit-code 1 -P ground_verify.py -- --json RESULT.json
Optional: --fault lost-storage|no-drain|wrong-basin|frozen-wind in a disposable in-memory scene.
No save, network, external assets or writes other than requested report."""
import argparse, bpy, json, sys, math
from pathlib import Path
def need(b,s):
    if not b: raise AssertionError(s)
FCAST=[(1,0.),(31,0.),(91,1.),(121,1.),(181,0.)]
def old_profile(t):
    for (x,y),(x2,y2) in zip(FCAST,FCAST[1:]):
        if x<=t<=x2: return y+(y2-y)*(t-x)/(x2-x)
    raise ValueError(t)
def oracle(frame,b,d,w,current):
    P=.018*d*(.74,1.,.86)[b]*(1.+.22*w*(b-1))
    S=W=E=0.;k=(.11,.19,.26)[b]
    for t in range(1,frame+1):
        H=current if t==frame else old_profile(t)
        frozen=P*H; liquid=P-frozen
        melt=min(S+frozen,(.002+.006*(1-H))*(1-.18*(b-1)))
        available=W+liquid+melt
        Q=k*available
        W=available-Q; S+=frozen-melt; E+=Q
    return (S,W,E,Q,P*frame)
def run():
    par=argparse.ArgumentParser();par.add_argument("--json",type=Path,required=True);par.add_argument("--fault",choices=["none","lost-storage","no-drain","wrong-basin","frozen-wind"],default="none")
    args=par.parse_args(sys.argv[sys.argv.index("--")+1:]);scene=bpy.context.scene;obj=bpy.data.objects["WX Catchment State"];ribbon=bpy.data.objects["WX Runoff Ribbons"];ctrl=bpy.data.objects["Forecast Dial"]
    result={"source":"Independent numeric QA only; no platform acceptance.","release":bpy.app.version_string,"fault":args.fault,"checks":[],"measurements":{}}
    
    def check(name,fn):
        try:
            info=fn(); result["checks"].append({"name":name,"passed":True,"actual":info})
        except (AssertionError,KeyError,ValueError,RuntimeError,IndexError) as e:
            result["checks"].append({"name":name,"passed":False,"error":str(e)})
    mods=[m for m in obj.modifiers if m.type=="NODES"];g=mods[0].node_group;dg=bpy.context.evaluated_depsgraph_get();saved=(scene.frame_current,float(ctrl["Wind Drift"]),float(ctrl["Density"]))
    if args.fault=="lost-storage":
        out=next(n for n in g.nodes if n.bl_idname=="GeometryNodeStoreNamedAttribute" and n.inputs["Name"].default_value=="wx_snowpack")
        for link in list(out.inputs["Value"].links):g.links.remove(link)
        out.inputs["Value"].default_value=0.;g.update_tag()
    elif args.fault=="no-drain": 
        for e in obj.data.attributes["wx_release"].data:e.value=0.
        obj.data.update()
    elif args.fault=="wrong-basin":
        for e in obj.data.attributes["wx_side"].data:e.value=0.
        obj.data.update()
    elif args.fault=="frozen-wind":
        sid=next(s.identifier for s in g.interface.items_tree if s.name=="Wind Drift" and s.in_out=="INPUT")
        path='modifiers["'+mods[0].name+'"]["'+sid+'"]';f=next(f for f in obj.animation_data.drivers if f.data_path==path);f.mute=True
    def structure():
        need((scene.frame_start,scene.frame_end)==(1,181),"181-frame weather history required")
        need(len(obj.data.vertices)==351 and len(obj.data.polygons)==288,"3 x 13x9 editable observation beds required")
        need(any(n.bl_idname=="GeometryNodeRepeatInput" for n in g.nodes) and any(n.bl_idname=="GeometryNodeRepeatOutput" for n in g.nodes),"Missing native Repeat zone")
        need(len(obj.animation_data.drivers)==3 and all(f.driver.is_valid and (not f.mute) for f in obj.animation_data.drivers),"Surface inputs must use three active native drivers")
        need(any(n.bl_idname=="GeometryNodeSampleIndex" for n in ribbon.modifiers[0].node_group.nodes),"Outflow ribbons must sample actual state")
        return {"vertices":len(obj.data.vertices),"quads":len(obj.data.polygons),"native_replay_nodes":len(g.nodes),"outlet_nodes":len(ribbon.modifiers[0].node_group.nodes)}
    keys=("wx_snowpack","wx_runoff","wx_discharge","wx_outflow","wx_precip")
    def read_state(frame):
        scene.frame_set(frame);bpy.context.view_layer.update()
        ev=obj.evaluated_get(dg);m=ev.to_mesh()
        try:
            need(len(m.vertices)==351,"Expected 351 evaluated state vertices")
            attrs={k:m.attributes[k] for k in keys}
            need(all(a.domain=="POINT" for a in attrs.values()),"States must remain measurable per sample vertex")
            return [[attrs[k].data[i].value for k in keys] for i in (58,175,292)]
        finally:ev.to_mesh_clear()
    def ribbons():
        e=ribbon.evaluated_get(dg); m=e.to_mesh()
        try:return len(m.vertices),len(m.polygons)
        finally:e.to_mesh_clear()
    def set_params(d,w):
        ctrl["Density"]=d;ctrl["Wind Drift"]=w;ctrl.update_tag(refresh={'OBJECT'});bpy.context.view_layer.update()
    def measured(f,d,w):
        v=read_state(f);h=float(ctrl["Snow Mix"]);omega=[];mass=[]
        for b,actual in enumerate(v):
            expected=oracle(f,b,d,w,h);omega.extend(abs(x-y) for x,y in zip(actual,expected));mass.append(abs(sum(actual[:3])-actual[4]));need(all(x>=-2e-6 for x in actual),"Negative state")
        return max(omega),max(mass),v
    def replay():
        set_params(1.,.65); err=balance=0.;key={}
        for f in range(1,182):
            a,b,v=measured(f,1.,.65);err=max(err,a);balance=max(balance,b)
            if f in (1,31,61,91,121,151,181):key[str(f)]=v
        result["measurements"]["default_keyframes"]=key;result["measurements"]["peak_errors"]=[err,balance]
        need(err<3e-5 and balance<3e-5,"Full timeline disagrees with independent numeric truth: "+str((err,balance)))
        return {"frames":181,"basins":3,"state_components":5,"max_state_abs_error":err,"max_mass_error":balance,"dry_or_negative":False}
    def dry():
        set_params(0.,.65);z=read_state(121);r=ribbons();need(max(abs(v) for row in z for v in row)<1e-7 and r==(0,0),"Dry input must empty stores and remove visible runoff")
        return {"samples":z,"ribbon_geometry":r}
    def counter():
        res={}
        for d,w in ((.42,-1.4),(1.,-2.),(1.,2.),(.7,0.)):
            set_params(d,w);a,b,v=measured(103,d,w);need(max(a,b)<3e-5,"Changed wind/density is disconnected or incorrect")
            rc=ribbons();need(rc==(255,192),"Wet conditions must yield all three connected spillway ribbons");res[str((d,w))]={"max_abs_error":max(a,b),"center_state":v[1],"ribbon":rc}
        return res
    def direct():
        set_params(1.,.65); baseline=read_state(102)
        original=ctrl.animation_data.action; ctrl.animation_data.action=None
        try:
            ctrl["Snow Mix"]=0.;ctrl.update_tag(refresh={'OBJECT'});a,b,rain=measured(102,1.,.65)
            ctrl["Snow Mix"]=1.;ctrl.update_tag(refresh={'OBJECT'});c,d,snow=measured(102,1.,.65)
            need(max(a,b,c,d)<3e-5 and snow[1][0]>rain[1][0]+.01 and snow[1][1]<rain[1][1],"Last live phase must redirect rain into ice")
        finally:ctrl.animation_data.action=original
        return {"same_frame":102,"snowpack_under_live_rain":rain[1][0],"snowpack_under_live_snow":snow[1][0],"expected_earlier_history":"unchanged"}
    def jump():
        set_params(1.,.65);seen={};errors=[]
        for f in (142,3,131,20,142,89,3,131,20,89):
            rows=read_state(f)
            if f in seen:errors.append(max(abs(x-y) for r,p in zip(rows,seen[f]) for x,y in zip(r,p)))
            seen[f]=rows
        need(max(errors)<1e-6,"Seeking yielded history-dependent state")
        return {"repeated_frames":len(errors),"max_seek_state_error":max(errors)}
    try:
        check("native-editable-geometry",structure);check("181-frames-three-reservoirs",replay);check("zero-input-removes-all-ribbons",dry);check("wind-and-density-counterfactuals",counter);check("live-snow-mix-replaces-current-tick",direct);check("seek-backwards-no-cache",jump)
    finally:
        set_params(saved[2],saved[1]);scene.frame_set(saved[0])
        n=sum(r["passed"] for r in result["checks"]);result["groups_passed"]=n;result["groups_total"]=len(result["checks"]);result["all_passed"]=n==len(result["checks"])==6
        args.json.parent.mkdir(parents=True,exist_ok=True);args.json.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print("SURFACE",args.fault,str(n)+"/"+str(len(result["checks"])),result.get("measurements",{}).get("peak_errors"),flush=True)
    need(result["all_passed"],"Ground response checks failed")
run()
