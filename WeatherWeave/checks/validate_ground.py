"""Independent snow storage, melt, surface runoff and discharge recurrence audit.
Blender 4.5.3, no autoexec. The independent reference equations are the frozen
public teaching contract, not generator code. No external writes or saved changes.
"""
import argparse, hashlib, json, math, sys
from contextlib import contextmanager
from pathlib import Path
import bpy

BASINS=3
PER=117
TOTAL=351
GATE=(.74,1.,.86)
RELEASE=(.11,.19,.26)
XC=(-1.78,0.,1.78)
CENTER=(58,175,292)
FIELDS=("wx_snowpack","wx_runoff","wx_discharge","wx_outflow","wx_precip")
GMOD="03 • Accumulation, melt and runoff"
RMOD="04 • Sample drainage and ripple"
GNAME="WX / 03 • Surface water balance replay"
RNAME="WX / 04 • Read outflow at three spillways"
CT="Forecast Dial"
class Fail(RuntimeError): pass
def need(ok,msg):
    if not ok: raise Fail(msg)
def sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def near(a,b,label,tol=7.5e-5):
    a=list(a); b=list(b)
    need(len(a)==len(b) and all(math.isfinite(float(x)) for x in a),label+" invalid shape or non-finite")
    e=max((abs(float(x)-float(y)) for x,y in zip(a,b)),default=0.)
    need(e<=tol,f"{label}: actual {a} expected {b}; error {e:.9g}")
    return e

def roles():
    scene=bpy.context.scene
    c=scene.objects.get(CT); g=scene.objects.get("WX Catchment State"); r=scene.objects.get("WX Runoff Ribbons")
    need(c and g and r and g.type=="MESH" and r.type=="MESH","missing separately editable native ground/ribbon roles")
    gm=g.modifiers.get(GMOD); rm=r.modifiers.get(RMOD)
    need(gm and rm,"missing native ground/ribbon modifiers")
    return c,g,r,gm,rm

def attr(mesh,name,typ):
    a=mesh.attributes.get(name)
    need(a and a.data_type==typ and a.domain=="POINT",f"missing POINT {typ} {name}")
    need(len(a.data)==len(mesh.vertices),f"{name} attribute length mismatch")
    return [i.value for i in a.data]

def hist(t):
    return max(0.,min(1.,(t-31)/60,(181-t)/60))

def state_oracle(frame,b,wind,density,last_snow=None):
    # Independent reference recurrence: discrete teaching units, not hydrology or atmospheric prediction.
    h=0.; w=0.; discharge=0.; q=0.
    precip=.018*density*GATE[b]*(1+.22*wind*(b-1))
    for tick in range(1,frame+1):
        snow=hist(tick) if tick!=frame or last_snow is None else last_snow
        melt=min(h+precip*snow,(.002+.006*(1-snow))*(1-.18*(b-1)))
        h=h+precip*snow-melt
        temp=w+precip*(1-snow)+melt
        q=RELEASE[b]*temp
        w=temp-q
        discharge+=q
    return (h,w,discharge,q,frame*precip)

def source_check():
    c,g,r,gm,rm=roles()
    need(g.library is None and g.data.library is None and g.is_editable and g.data.is_editable,"catchment not editable")
    need(r.library is None and r.data.library is None and r.is_editable and r.data.is_editable,"ribbons not editable")
    need(len(g.data.vertices)==TOTAL,"expected 3x117 catchment source vertices")
    bs=attr(g.data,"wx_basin","INT"); sides=attr(g.data,"wx_side","FLOAT")
    cap=attr(g.data,"wx_capture","FLOAT"); rel=attr(g.data,"wx_release","FLOAT")
    for i,b in enumerate(bs):
        need(b==i//PER,f"catchment source basin index {i}")
        near((sides[i],cap[i],rel[i]),(b-1,GATE[b],RELEASE[b]),f"catchment source {i} teaching inputs",1e-6)
    for b,i in enumerate(CENTER):
        near(g.data.vertices[i].co[:2],(XC[b],-.13),f"catchment center {b} source XY")
    need(len(r.data.vertices)==255 and len(r.data.polygons)==192,"expected three editable 17x5 ribbon grids")
    probe=attr(r.data,"wx_probe","INT"); u=attr(r.data,"wx_unit_x","FLOAT"); v=attr(r.data,"wx_length","FLOAT")
    for j,i in enumerate(probe):
        need(i==CENTER[j//85],f"ribbon source probe {j} incorrect")
        need(-1.00001<=u[j]<=1.00001 and -1e-5<=v[j]<=1.00001,"ribbon source parametric coordinates out of range")
    return {"catchment_source_vertices":TOTAL,"ribbon_source_vertices":255,"ribbon_source_polygons":192,
            "basins":list(range(BASINS)),"center_vertex_indices":CENTER}

def graph_check():
    c,g,r,gm,rm=roles()
    records=[]
    for ob,m,name in ((g,gm,GNAME),(r,rm,RNAME)):
        need(m.type=="NODES" and m.show_viewport and m.show_render and m.node_group and m.node_group.name==name,
             f"native GN stage is missing or disabled: {m.name}")
        group=m.node_group
        need(group.is_editable and group.library is None and len(group.nodes)>0 and len(group.links)>0,"native node group not editable")
        records.append({"name":m.name,"group":name,"nodes":len(group.nodes),"links":len(group.links)})
    need(any(n.bl_idname=="GeometryNodeRepeatOutput" for n in gm.node_group.nodes),"ground lacks editable native Repeat Zone")
    need(any(n.bl_idname=="GeometryNodeSampleIndex" for n in rm.node_group.nodes),"ribbons lack live native sampled response")
    # Strong actual numeric graph dependency: the three drivers must each target the exact Forecast Dial input.
    sockets={i.name:i.identifier for i in gm.node_group.interface.items_tree if i.item_type=="SOCKET" and i.in_out=="INPUT"}
    ds=list(g.animation_data.drivers) if g.animation_data else []
    for name in ("Wind Drift","Density","Snow Mix"):
        need(name in sockets,f"ground GN input missing {name}")
        path=f'modifiers["{gm.name}"]["{sockets[name]}"]'
        found=[fc for fc in ds if fc.data_path==path]
        need(len(found)==1,f"missing linked controller input {name}")
        fc=found[0]; d=fc.driver
        need(not fc.mute and fc.is_valid and d.is_valid and len(d.variables)==1,f"invalid ground driver {name}")
        v=d.variables[0]
        need(v.type=="SINGLE_PROP" and v.targets[0].id==c and v.targets[0].data_path==f'["{name}"]',
             f"wrong ground driver source {name}")
        need(d.type!="SCRIPTED" or d.is_simple_expression,"controller requires Python execution")
    return {"node_stages":records,"controllers":["Wind Drift","Density","Snow Mix"],"native_repeat_zone":True,
            "native_ribbon_sample_index":True}

def controller_curve():
    c,*_=roles(); ad=c.animation_data
    need(ad and ad.action,"native mode action missing")
    fs=[]
    if getattr(ad,"action_slot",None):
        for layer in ad.action.layers:
            for strip in layer.strips:
                if getattr(strip,"type",None)=="KEYFRAME":
                    bag=strip.channelbag(ad.action_slot,ensure=False)
                    if bag: fs.extend(list(bag.fcurves))
    if not fs: fs=list(getattr(ad.action,"fcurves",[]))
    found=[f for f in fs if f.data_path=='["Snow Mix"]' and f.array_index==0]
    need(len(found)==1,"unique animated Snow Mix FCurve not found")
    return ad.action,found[0]

@contextmanager
def controls(wind,density,snow_override=None):
    c,*_=roles()
    ac,fc=controller_curve()
    saved=(float(c["Wind Drift"]),float(c["Density"]),float(c["Snow Mix"]),fc.mute,bpy.context.scene.frame_current)
    try:
        c["Wind Drift"]=float(wind); c["Density"]=float(density)
        if snow_override is not None:
            fc.mute=True; ac.update_tag(); c["Snow Mix"]=float(snow_override)
        c.update_tag()
        bpy.context.view_layer.update()
        yield
    finally:
        c["Wind Drift"],c["Density"],c["Snow Mix"]=saved[:3]
        fc.mute=saved[3]; ac.update_tag(); c.update_tag(); bpy.context.scene.frame_set(saved[4])
        bpy.context.view_layer.update()

def eval_meshes(frame,override):
    scene=bpy.context.scene
    scene.frame_set(frame)
    c,g,r,gm,rm=roles()
    if override is not None:
        c["Snow Mix"]=float(override); c.update_tag()
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    return c.evaluated_get(deps),g.evaluated_get(deps).data,r.evaluated_get(deps).data

def ground_replay(frames,wind,density,last_snow=None,check_ribbons=True):
    rows=[]; max_err=0.; max_balance=0.; max_ribbon=0.; sample_count=0; ribbon_count=0
    with controls(wind,density,last_snow):
        for frame in frames:
            c,me,r=eval_meshes(frame,last_snow)
            actual_h=hist(frame) if last_snow is None else last_snow
            near((c["Wind Drift"],c["Density"],c["Snow Mix"]),(wind,density,actual_h),f"frame {frame} controls")
            need(len(me.vertices)==TOTAL,f"frame {frame} missing editable catchment samples")
            basin_ids=attr(me,"wx_basin","INT")
            columns=[attr(me,n,"FLOAT") for n in FIELDS]
            expected=[state_oracle(frame,b,wind,density,last_snow) for b in range(BASINS)]
            errs=0.; balance=0.
            for j,b in enumerate(basin_ids):
                need(b==j//PER,f"frame {frame} wrong basin identity {j}")
                actual=tuple(col[j] for col in columns)
                need(min(actual)>=-1e-6,"negative conceptual water state")
                want=expected[b]
                errs=max(errs,near(actual,want,f"frame {frame} basin {b} sample {j} state"))
                balance=max(balance,near((sum(actual[:3]),),(actual[4],),f"frame {frame} basin{b} water conservation"))
                need(all(math.isfinite(float(x)) for x in me.vertices[j].co),"non-finite ground geometry")
            max_err=max(max_err,errs);max_balance=max(max_balance,balance);sample_count+=TOTAL
            ribbon_result=None
            if check_ribbons:
                active={b for b in range(BASINS) if expected[b][3]>1e-6}
                need((len(r.vertices),len(r.polygons))==(85*len(active),64*len(active)),f"frame {frame} ribbons actual geometry counts")
                if active:
                    probe=attr(r,"wx_probe","INT"); u=attr(r,"wx_unit_x","FLOAT"); v=attr(r,"wx_length","FLOAT")
                    counts={b:0 for b in active}; e=0.
                    for j,idx in enumerate(probe):
                        need(idx in CENTER,"invalid ribbon source catchment center index")
                        b=CENTER.index(idx)
                        need(b in active,"ribbon present despite zero/thresholded outflow")
                        counts[b]+=1
                        Q=expected[b][3]; f=min(1.,44*Q)
                        xyz=(XC[b]+.115*u[j]*f,-.65-.70*v[j],.248-.009*v[j]+.009*f*math.sin(17*v[j]-.34*frame))
                        e=max(e,near(r.vertices[j].co,xyz,f"frame {frame} basin{b} runoff ribbon point"))
                    need(all(vv==85 for vv in counts.values()),"ribbon count per basin wrong")
                    max_ribbon=max(max_ribbon,e)
                else: e=0.
                ribbon_count+=len(r.vertices)
                ribbon_result={"vertices":len(r.vertices),"faces":len(r.polygons),"max_coordinate_error":e}
            rows.append({"frame":frame,"mode":actual_h,"centers":[[c[j] for c in columns] for j in CENTER],
                         "max_state_error":errs,"max_conservation_error":balance,"ribbon":ribbon_result})
    return {"frames_checked":len(rows),"ground_samples":sample_count,"ribbon_points_checked":ribbon_count,"wind":wind,
            "density":density,"last_tick_override":last_snow,"max_state_error":max_err,
            "max_balance_error":max_balance,"max_ribbon_coordinate_error":max_ribbon,"per_frame":rows}

def all_frames():
    return ground_replay(range(1,182),.65,1.)

def parameter_cases():
    cases=[(-2.,1.,[1,61,91,121,181]),(-.8,.5,[61,91,121,181]),(0.,1.,[31,61,91,181]),
           (2.,1.,[1,61,91,121,181]),(.65,0.,[1,61,91,181]),(.65,.001,[1,61,181])]
    return {"cases":[ground_replay(fr,w,d) for w,d,fr in cases]}

def seek_check():
    replay=ground_replay([181,1,121,61,181,91,1],.65,1.)
    data={}
    for r in replay["per_frame"]:
        fr=r["frame"]
        if fr in data:
            need(data[fr]==r["centers"],"jumped frame depends on evaluation history")
        data[fr]=r["centers"]
    return {"order":[181,1,121,61,181,91,1],"repeat_exact":True,**replay}

def last_tick():
    return ground_replay([61,91,121,181],.65,1.,.25)

def mutation(name):
    c,g,r,gm,rm=roles()
    if name=="none": return
    if name=="changed-capture": g.data.attributes["wx_capture"].data[0].value=.01
    elif name=="ground-muted": gm.show_viewport=False
    elif name=="ribbon-muted": rm.show_viewport=False
    elif name=="wrong-ground-driver":
        for fc in g.animation_data.drivers:
            if fc.driver.variables and fc.driver.variables[0].targets[0].data_path=='["Density"]':
                fc.driver.variables[0].targets[0].data_path='["Wind Drift"]'; break
        else: raise Fail("density driver not found")
    else: raise ValueError(name)
    g.data.update(); r.data.update(); g.update_tag(); r.update_tag(); bpy.context.scene.frame_set(1)

def session():
    need(bpy.app.background and "--disable-autoexec" in sys.argv,"must run background disabled autoexec")
    need(tuple(bpy.app.version)==(4,5,3) and not bpy.context.preferences.filepaths.use_scripts_auto_execute and not bpy.app.autoexec_fail,
         "expected safe Blender 4.5.3 reopen")
    return {"version":bpy.app.version_string,"autoexec_disabled":True}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--json",type=Path)
    ap.add_argument("--negative-control",choices=("none","changed-capture","ground-muted","ribbon-muted","wrong-ground-driver"),default="none")
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    path=Path(bpy.data.filepath); need(path.is_file(),"load real .blend")
    before=sha(path); report={"audit":"independent discrete teaching ground QA; not meteorological or hydrological simulation validation",
                             "blend":path.name,"sha256_before":before,"negative_control":args.negative_control,"groups":[]}
    def grp(name,fn):
        try:
            val=fn();report["groups"].append({"group":name,"status":"PASS","actual":val});print("PASS",name,flush=True)
        except Exception as e:
            report["groups"].append({"group":name,"status":"FAIL","reason":str(e)});print("FAIL",name,e,flush=True)
    grp("safe-native-reopen",session)
    mutation(args.negative_control)
    grp("editable-catchment-ribbon-source",source_check)
    grp("native-repeat-zone-and-sampler-graph",graph_check)
    grp("181-frame-all-samples-water-balance-and-ribbon-geometry",all_frames)
    grp("wind-density-boundary-cases",parameter_cases)
    grp("nonsequential-frame-replay-no-history-leak",seek_check)
    grp("last-tick-custom-snow-only",last_tick)
    after=sha(path);report["sha256_after"]=after
    grp("immutable-source",lambda:(need(before==after,"source changed") or {"sha256":after}))
    report["summary"]={"passed":sum(g["status"]=="PASS" for g in report["groups"]),"total":len(report["groups"])}
    if args.json:
        args.json.parent.mkdir(parents=True,exist_ok=True)
        args.json.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n","utf-8")
    print("SUMMARY",report["summary"],flush=True)
    need(report["summary"]["passed"]==report["summary"]["total"],"independent ground validation failed")
if __name__=="__main__": main()
