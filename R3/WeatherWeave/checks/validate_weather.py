"""Independent native-GN audit for the original WeatherWeave teaching GT.
Blender 4.5.3: blender --disable-autoexec -b WeatherWeave.blend --python-exit-code 1 -P validate_weather.py -- --json weather-result.json
No generator import. No network. All perturbations are memory-only, and the source .blend SHA is checked before and after.
Analytic reference is the frozen public mathematical/parameter contract, not a meteorological solver.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy

N=192
FRAMES=181
TOL=2.5e-5
CONTROL="Forecast Dial"
FIELD="Precipitation Field"
MOD_FLOW="01 · Native analytic flow"
MOD_GLYPH="02 · Editable weather glyphs"
GROUP_FLOW="WX / 01 · Lagrangian precipitation field"
GROUP_GLYPH="WX / 02 · Crystal + rain glyphs"
KEYS=((1,0.),(31,0.),(91,1.),(121,1.),(181,0.))
PARAMS={"Wind Drift":(-2.,2.,.65),"Snow Mix":(0.,1.,0.),"Density":(0.,1.,1.)}
class ValidationError(RuntimeError): pass

def need(ok,msg):
    if not ok: raise ValidationError(msg)
def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
def near(a,b,msg,tol=TOL):
    av=list(a); bv=list(b)
    need(len(av)==len(bv) and all(math.isfinite(float(q)) for q in av),msg+": invalid shape or nonfinite actual")
    err=max((abs(float(x)-float(y)) for x,y in zip(av,bv)),default=0.)
    need(err<=tol,f"{msg}: {av} != {bv}; err={err:.9g}")
    return err

def roles():
    s=bpy.context.scene
    c=s.objects.get(CONTROL); f=s.objects.get(FIELD)
    need(c and f, "missing Forecast Dial or Precipitation Field")
    need(f.type=="MESH", "field must be independently editable seed mesh")
    need(c.type=="EMPTY", "Forecast Dial must be independent Empty control")
    m1=f.modifiers.get(MOD_FLOW); m2=f.modifiers.get(MOD_GLYPH)
    need(m1 and m2,"missing one of the two live GN stages")
    return c,f,m1,m2

def session():
    need(bpy.app.background and "--disable-autoexec" in sys.argv,"start --disable-autoexec in background")
    need(not bpy.context.preferences.filepaths.use_scripts_auto_execute,"autoexec enabled")
    need(not bpy.app.autoexec_fail,"blocked automatic script execution reported")
    need(tuple(bpy.app.version)==(4,5,3),"expected Blender 4.5.3")
    need(not any(t.use_module for t in bpy.data.texts),"autoloading embedded Python text found")
    s=bpy.context.scene
    need((s.frame_start,s.frame_end,s.render.fps)==(1,181,30) and abs(s.render.fps_base-1)<1e-6,
         "expected frame 1..181 at 30 fps")
    return {"version":bpy.app.version_string,"autoexec_disabled":True,"frames":[1,181],"fps":30}

def point_attr(mesh,name,kind):
    a=mesh.attributes.get(name)
    need(a and a.domain=="POINT" and a.data_type==kind,
         f"{mesh.name}: expected POINT {kind} attribute {name}")
    need(len(a.data)==len(mesh.vertices),f"{name} length mismatch")
    return [v.value for v in a.data]

def source_points():
    _,f,_,_=roles(); mesh=f.data
    need(mesh.library is None and mesh.is_editable,"seed mesh is not locally editable")
    need(len(mesh.vertices)==N,f"expected {N} source vertices")
    ids=point_attr(mesh,"wx_seed","INT")
    need(set(ids)==set(range(N)) and len(ids)==len(set(ids)), "seed IDs are not a unique 0..191 set")
    phase=point_attr(mesh,"wx_phase","FLOAT")
    split=point_attr(mesh,"wx_split","FLOAT")
    order=point_attr(mesh,"wx_order","FLOAT")
    xy={}
    for j,i in enumerate(ids):
        # Exact formula from independently frozen contract; do not trust stored phase/split/order.
        near((phase[j],split[j],order[j]),(((i*101)%N+.5)/N,((i*61)%N+.5)/N,((i*73)%N+.5)/N),f"seed {i} analytic attributes",1e-6)
        vertex=mesh.vertices[j].co
        need(all(math.isfinite(float(v)) for v in vertex),"non-finite source vertex")
        xy[i]=(float(vertex.x),float(vertex.y))
    need(len(set(xy.values()))==N,"seed spatial positions duplicated")
    # Editable seed positions themselves are declared input, not a hidden target solution.
    return xy

def seed_check():
    xy=source_points()
    xs=[v[0] for v in xy.values()]; ys=[v[1] for v in xy.values()]
    need(max(xs)-min(xs)>2 and max(ys)-min(ys)>1,"source points do not cover a weather volume")
    return {"editable_seed_count":len(xy),"xy_bounds":[[min(xs),max(xs)],[min(ys),max(ys)]],
            "declared_phase_split_order_formula_match":True}

def snow_at(frame):
    for (f0,y0),(f1,y1) in zip(KEYS,KEYS[1:]):
        if f0<=frame<=f1:
            return y0+(y1-y0)*(frame-f0)/(f1-f0)
    raise ValueError(frame)

def snow_curve():
    c,_,_,_=roles(); ad=c.animation_data
    need(ad and ad.action,"no native Snow Mix animation action")
    action=ad.action; curves=[]
    if getattr(ad,"action_slot",None):
        for layer in action.layers:
            for strip in layer.strips:
                if getattr(strip,"type",None)=="KEYFRAME":
                    bag=strip.channelbag(ad.action_slot,ensure=False)
                    if bag: curves.extend(list(bag.fcurves))
    if not curves: curves=list(getattr(action,"fcurves",[]))
    curves=list({f.as_pointer():f for f in curves}.values())
    filtered=[f for f in curves if f.data_path=='["Snow Mix"]' and f.array_index==0]
    need(len(filtered)==1,"expected one native Snow Mix custom property fcurve")
    return action,filtered[0]

def graph_check():
    c,f,m1,m2=roles()
    for ob in (c,f):
        need(ob.library is None and ob.is_editable,"control or field linked/noneditable")
    need(not f.hide_render and not f.hide_viewport,"weather field hidden")
    for m,name in ((m1,GROUP_FLOW),(m2,GROUP_GLYPH)):
        need(m.type=="NODES" and m.show_viewport and m.show_render,"missing active native GN "+m.name)
        g=m.node_group
        need(g and g.name==name and g.library is None and g.is_editable and len(g.nodes)>0 and len(g.links)>0,
             "wrong or noneditable node group "+m.name)
    seq=list(f.modifiers)
    need(seq.index(m1)<seq.index(m2),"glyph stage must follow native motion stage")
    need(any(n.bl_idname=="GeometryNodeRealizeInstances" for n in m2.node_group.nodes),
         "second-stage editable GN must explicitly realize glyph instances for reproducible geometry")
    for name,(lo,hi,default) in PARAMS.items():
        need(name in c and isinstance(c[name],float),f"editable float property {name} missing")
        v=c[name]
        need(lo-TOL<=v<=hi+TOL,f"{name} outside published range")
        meta=c.id_properties_ui(name).as_dict()
        near((meta.get("min"),meta.get("max")),(lo,hi),name+" editor parameter limits")
    bpy.context.scene.frame_set(1)
    near((c["Wind Drift"],c["Density"]),(PARAMS["Wind Drift"][2],PARAMS["Density"][2]),"default wind/density")
    ac,curve=snow_curve()
    need(not curve.mute and len(curve.keyframe_points)==5 and not curve.modifiers,"native mode FCurve not intact")
    for (fn,v),k in zip(KEYS,curve.keyframe_points):
        near(k.co,(fn,v),"Snow Mix key")
        need(k.interpolation=="LINEAR","Snow Mix interpolation must be linear")
    need(not any(not t.mute for t in c.animation_data.nla_tracks),"unexpected active Snow Mix NLA")
    sockets={i.name:i.identifier for i in m1.node_group.interface.items_tree
             if i.item_type=="SOCKET" and i.in_out=="INPUT"}
    need(set(PARAMS).issubset(sockets),"native GN stage lacks editable interface inputs")
    ds=list(f.animation_data.drivers) if f.animation_data else []
    drivers=[]
    for name in PARAMS:
        path=f'modifiers["{m1.name}"]["{sockets[name]}"]'
        matching=[d for d in ds if d.data_path==path]
        need(len(matching)==1,f"native GN control link missing/duplicated for {name} ({path})")
        fc=matching[0]; d=fc.driver
        need(not fc.mute and fc.is_valid and d.is_valid and len(d.variables)==1,"invalid/muted weather driver")
        v=d.variables[0]
        need(v.type=="SINGLE_PROP" and v.targets[0].id==c and v.targets[0].data_path==f'["{name}"]',
             f"incorrect Forecast Dial dependency for {name}")
        need(d.type!="SCRIPTED" or d.is_simple_expression,"driver requires custom Python")
        drivers.append({"parameter":name,"socket":sockets[name],"data_path":path,"type":d.type})
    return {"editable_controls":list(PARAMS),"native_Snow_Mix_keys":KEYS,"drivers":drivers,
            "GN_stages":[{"name":m.name,"group":m.node_group.name,
                         "nodes":len(m.node_group.nodes),"links":len(m.node_group.links)}
                        for m in (m1,m2)]}

def expected(i,xy,frame,wind,density):
    ph=((i*101)%N+.5)/N
    split=((i*61)%N+.5)/N
    order=((i*73)%N+.5)/N
    if order>density: return None
    s=split<snow_at(frame)
    period=120 if s else 60
    u=ph+(frame-1)/period
    t=u-math.floor(u)
    x=xy[i][0]+wind*t*(1+.4*int(s))+(0.135*math.sin(2*math.pi*t) if s else 0)
    y=xy[i][1]+(0.075*math.cos(2*math.pi*t) if s else 0)
    z=.36+3.85*(1-t)
    return s,(x,y,z)

def eval_field(frame):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    c,f,_,_=roles()
    ce=c.evaluated_get(dg)
    fe=f.evaluated_get(dg)
    return ce,fe.data

def refresh_controls():
    c,_,_,_=roles()
    c.update_tag()
    bpy.context.view_layer.update()

@contextmanager
def settings(wind,density,flow_only):
    c,f,m1,m2=roles()
    old=(float(c["Wind Drift"]),float(c["Density"]),m2.show_viewport,bpy.context.scene.frame_current)
    try:
        c["Wind Drift"]=float(wind); c["Density"]=float(density)
        m2.show_viewport=not flow_only
        refresh_controls()
        yield
    finally:
        c["Wind Drift"],c["Density"],m2.show_viewport=old[:3]
        refresh_controls()
        bpy.context.scene.frame_set(old[3])

def verify_flow(frames,wind,density):
    xy=source_points()
    rows=[]; max_err=0; count=0
    with settings(wind,density,True):
        for frame in frames:
            c,me=eval_field(frame)
            need(c is not None and me is not None,"evaluated field absent")
            near((c["Snow Mix"],c["Wind Drift"],c["Density"]),(snow_at(frame),wind,density),f"evaluated controls frame{frame}")
            targets={i:exp for i in range(N) if (exp:=expected(i,xy,frame,wind,density)) is not None}
            need(len(me.vertices)==len(targets),f"f{frame} count: actual {len(me.vertices)} expected {len(targets)}")
            if not targets:
                rows.append({"frame":frame,"particles":0,"rain":0,"snow":0,"max_error":0.})
                continue
            ids=point_attr(me,"wx_seed","INT")
            snow=point_attr(me,"wx_snow","BOOLEAN")
            need(len(set(ids))==len(ids) and set(ids)==set(targets),f"f{frame}: retained IDs wrong")
            local_err=0
            for j,i in enumerate(ids):
                s,loc=targets[i]
                need(bool(snow[j])==s,f"f{frame} seed{i}: rain/snow classification mismatch")
                local_err=max(local_err,near(me.vertices[j].co,loc,f"f{frame} seed{i} evaluated XYZ"))
            ns=sum(bool(s) for s in snow); nr=len(ids)-ns
            count+=len(ids); max_err=max(max_err,local_err)
            rows.append({"frame":frame,"particles":len(ids),"rain":nr,"snow":ns,"max_error":local_err,
                         "first_seed_id":min(ids),"first_seed_xyz":list(me.vertices[ids.index(min(ids))].co)})
    return {"frames_checked":len(rows),"sampled_particles":count,"wind":wind,"density":density,
            "max_coordinate_error":max_err,"per_frame":rows}

def flow_check():
    return verify_flow(range(1,FRAMES+1),.65,1.)

def derived_check():
    result=verify_flow([61],-.8,.5)
    row=result["per_frame"][0]
    need((row["particles"],row["rain"],row["snow"])==(96,48,48),"frozen exercise expected 96/48/48")
    return {"task":"Change only Wind Drift to -0.8 and Density to 0.5, retain mode animation; inspect frame61.",
            "source_controls_restored":True,**result}

def parameter_check():
    cases=[(-2.,1.,[1,31,61,91,121,181]),(0.,1.,[1,61,91,121,181]),(2.,1.,[1,31,61,91,121,181]),
           (.65,0.,[1,61,91,181]),(.65,.5,[1,91,181]),(.65,.5/N,[1,91])]
    out=[]
    for wind,density,frames in cases:
        out.append(verify_flow(frames,wind,density))
    return {"cases":out,"inclusive_density_threshold":True,"strict_snow_split":True}

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def glyph_shape(mesh,targets,frame):
    if not targets:
        return {"realized_seed_groups":0,"checked_rain":0,"checked_snow":0}
    ids=point_attr(mesh,"wx_seed","INT"); snow=point_attr(mesh,"wx_snow","BOOLEAN")
    by={i:[] for i in targets}; polygons={i:[] for i in targets}; material_actual={}
    for j,i in enumerate(ids):
        need(i in targets and bool(snow[j])==targets[i][0],f"f{frame} realized weather identity mismatch")
        by[i].append(j)
    for poly in mesh.polygons:
        js=list(poly.vertices)
        k={ids[j] for j in js}
        need(len(k)==1,"polygon crosses independent glyph identities")
        i=k.pop()
        mat=mesh.materials[poly.material_index]
        need(mat is not None and mat.name==("Fresh pearlescent snow" if targets[i][0] else "Luminous rain strokes"),
             f"f{frame} seed{i} incorrect actual glyph material")
        polygons[i].append(js)
    max_center=0.; max_snow_axis_error=0.; rain_ratios=[]; rain_orthogonality=[]
    rx=.4*math.pi
    for i,(is_snow,loc) in targets.items():
        js=by[i]; faces=polygons[i]
        need(len(js)==(24 if is_snow else 12) and len(faces)==(18 if is_snow else 20),
             f"f{frame} seed {i} wrong per-glyph topology")
        expect_arity=4 if is_snow else 3
        need(all(len(face)==expect_arity for face in faces),f"f{frame} seed{i} wrong face type")
        remaining=set(js); adj={j:set() for j in js}
        for face in faces:
            for j in face: adj[j].update(face)
        comps=[]
        while remaining:
            initial=remaining.pop(); comp={initial}; todo=[initial]
            while todo:
                for j in adj[todo.pop()] & remaining:
                    comp.add(j);remaining.remove(j);todo.append(j)
            comps.append(comp)
        want_comps=[8,8,8] if is_snow else [12]
        need(sorted(map(len,comps))==want_comps,f"f{frame} seed{i}: crystal/raindrop connected components incorrect")
        pts={j:tuple(float(mesh.vertices[j].co[k])-loc[k] for k in range(3)) for j in js}
        bounds=[(min(pts[j][k] for j in js),max(pts[j][k] for j in js)) for k in range(3)]
        max_center=max(max_center,near([(lo+hi)/2 for lo,hi in bounds],(0,0,0),f"f{frame} seed{i} centre",3e-5))
        if not is_snow:
            # Icosphere vertices have isotropic covariance before independent
            # declared diagonal scale and local Y rotation. Long axis variance
            # ratio must therefore follow squared scale ratio, not just point count.
            ang=-.14
            along=(math.sin(ang),0.,math.cos(ang)); across=(math.cos(ang),0.,-math.sin(ang)); lateral=(0.,1.,0.)
            vals=[[dot(pts[j],axis) for j in js] for axis in (along,across,lateral)]
            means=[sum(v)/len(v) for v in vals]
            v=[sum((x-m)**2 for x in series)/len(series) for series,m in zip(vals,means)]
            need(v[1]>0 and v[2]>0,"collapsed rain width")
            ratio=v[0]/((v[1]+v[2])*.5)
            expected_ratio=(.115/.018)**2
            need(abs(ratio/expected_ratio-1)<.01,f"f{frame} seed{i} rainfall long-axis ratio {ratio:.5g} differs from {expected_ratio:.5g}")
            need(abs(v[1]/v[2]-1)<.01,f"f{frame} seed{i} rain transverse dimensions differ")
            cross=max(abs(sum((a-m1)*(b-m2) for a,b in zip(vals[0],vv))/len(js))/math.sqrt(v[0]*var)
                      for vv,m1,m2,var in ((vals[1],means[0],means[1],v[1]),(vals[2],means[0],means[2],v[2])))
            need(cross<.01,f"f{frame} seed{i} rain orientation differs from declared Y rotation")
            rain_ratios.append(ratio); rain_orthogonality.append(cross)
        else:
            seen=set()
            for comp in comps:
                need(sum(set(face)<=comp for face in faces)==6,"crystal branch must retain six quadrilateral faces")
                matched=[]
                for branch,ay in enumerate((0.,math.pi/3,2*math.pi/3)):
                    sx,cx,sy,cy=math.sin(rx),math.cos(rx),math.sin(ay),math.cos(ay)
                    axes=((cy,0.,-sy),(sy*sx,cx,cy*sx),(sy*cx,-sx,cy*cx))
                    spans=[max(dot(pts[j],axis) for j in comp)-min(dot(pts[j],axis) for j in comp) for axis in axes]
                    e=max(abs(a-b) for a,b in zip(spans,(.142,.023,.026)))
                    if e<=3e-5: matched.append((branch,e))
                need(len(matched)==1,f"f{frame} seed{i}: one crystal branch not at specified size/orientation")
                index,e=matched[0]
                need(index not in seen,f"f{frame} seed{i}: duplicate crystal branch orientation")
                seen.add(index); max_snow_axis_error=max(max_snow_axis_error,e)
            need(seen=={0,1,2},"incomplete three-branch crystal")
    result={"realized_seed_groups":len(targets),"checked_rain":len(rain_ratios),
            "checked_snow":sum(int(s) for s,_ in targets.values()),
            "max_bbox_center_error":max_center,"max_snow_branch_extent_error":max_snow_axis_error}
    if rain_ratios:
        result["rain_long_to_short_variance_range"]=[min(rain_ratios),max(rain_ratios)]
        result["rain_max_axis_cross_correlation"]=max(rain_orthogonality)
    return result

def glyph_check():
    xy=source_points()
    cases=[(.65,1.,[1,31,61,91,121,181]),(-.8,.5,[61]),(.65,0.,[61])]
    out=[]
    for wind,density,frames in cases:
        with settings(wind,density,False):
            for frame in frames:
                _,me=eval_field(frame)
                targets={i:exp for i in range(N) if (exp:=expected(i,xy,frame,wind,density)) is not None}
                ns=sum(s for s,_ in targets.values()); nr=len(targets)-ns
                verts=12*nr+24*ns; faces=20*nr+18*ns
                need((len(me.vertices),len(me.polygons))==(verts,faces),
                     f"f{frame} glyph topology: got {len(me.vertices)} vertices/{len(me.polygons)} polygons, expected {verts}/{faces}")
                material_faces={}
                for poly in me.polygons:
                    need(poly.material_index<len(me.materials) and me.materials[poly.material_index],
                         "missing native glyph face material")
                    name=me.materials[poly.material_index].name
                    material_faces[name]=material_faces.get(name,0)+1
                if ns and nr:
                    need(len(material_faces)==2 and sorted(material_faces.values())==sorted((20*nr,18*ns)),
                         f"f{frame}: two weather material counts mismatch {material_faces}")
                if (ns or nr) and (not ns or not nr):
                    need(len(material_faces)==1,"single weather mode should use one glyph material")
                per_seed_result=glyph_shape(me,targets,frame)
                out.append({"frame":frame,"wind":wind,"density":density,"particles":len(targets),"rain":nr,"snow":ns,
                            "vertices":verts,"polygons":faces,"material_face_counts":material_faces,"per_seed_geometry":per_seed_result})
    return {"realized_geometry_cases":out,
            "scope":"actual evaluated mesh topology/materials; not an artistic/physical correctness claim"}

def resources():
    need(not bpy.data.libraries,"linked external .blend library")
    need(not bpy.data.cache_files and not bpy.data.movieclips and not bpy.data.volumes,"external cache/clip/volume")
    imgs=[]
    for im in bpy.data.images:
        if im.source in {"FILE","TILED","MOVIE","SEQUENCE"}:
            packed=list(im.packed_files)
            need(packed and all(p.packed_file and p.packed_file.size>0 for p in packed),f"unpacked image {im.name}")
            if im.source=="TILED": need(len(packed)>=len(im.tiles),"unpacked tiled image")
            imgs.append(im.name)
    for font in bpy.data.fonts:
        if font.filepath and font.filepath!="<builtin>":
            need(font.packed_file and font.packed_file.size>0,f"unpacked font {font.name}")
    for snd in bpy.data.sounds:
        need(snd.packed_file and snd.packed_file.size>0,f"unpacked sound {snd.name}")
    builtin=(Path(bpy.app.binary_path).parent/"4.5"/"datafiles"/"assets"/"brushes"/"essentials_brushes-gp_draw.blend").resolve()
    render_path=Path(bpy.path.abspath(bpy.context.scene.render.filepath)).resolve()
    ext=[]; exemptions=[]
    for src in bpy.utils.blend_paths(absolute=True,packed=False,local=True):
        if not src or src=="<builtin>": continue
        p=Path(src).resolve()
        if p==builtin and builtin.exists(): exemptions.append("Blender bundled default brush")
        elif p==render_path: exemptions.append("render output destination")
        else: ext.append(p.name)
    need(not ext,f"unpacked external resource paths {ext}")
    s=bpy.context.scene
    need(s.camera and s.camera.type=="CAMERA","missing native scene camera")
    lights=[o.name for o in s.objects if o.type=="LIGHT" and not o.hide_render and o.data.energy>0]
    need(lights,"missing render lighting")
    return {"linked_libraries":0,"external_input_paths":0,"packed_images":imgs,
            "system_or_non_input_exemptions":sorted(set(exemptions)),
            "camera":s.camera.name,"lights":lights}

def mutate(name):
    c,f,m1,m2=roles()
    if name=="none": return
    if name=="phase-corrupt": f.data.attributes["wx_phase"].data[0].value+=.125
    elif name=="flow-muted": m1.show_viewport=False
    elif name=="glyph-muted": m2.show_viewport=False
    elif name=="snow-key-step":
        ac,fc=snow_curve(); fc.keyframe_points[1].interpolation="CONSTANT"; fc.update(); ac.update_tag()
    elif name=="wrong-driver-link":
        for fc in f.animation_data.drivers:
            if fc.driver.variables and fc.driver.variables[0].targets[0].data_path=='["Wind Drift"]':
                fc.driver.variables[0].targets[0].data_path='["Density"]'; break
        else: raise ValidationError("cannot locate Wind Drift driver for negative control")
    elif name=="wrong-rain-shape":
        candidates=[]
        for node in m2.node_group.nodes:
            socket=node.inputs.get("Scale")
            if node.bl_idname=="GeometryNodeTransform" and socket is not None and not socket.is_linked:
                v=socket.default_value
                if len(v)==3 and max(abs(float(a)-b) for a,b in zip(v,(.018,.018,.115)))<1e-4:
                    candidates.append(socket)
        need(len(candidates)==1,"could not locate uniquely declared rain scale for negative control")
        candidates[0].default_value[2]=.04
    elif name=="out-of-range-wind": c["Wind Drift"]=3.
    elif name=="unpacked-image":
        im=bpy.data.images.new("negative_missing_texture",2,2); im.source="FILE"; im.filepath="//negative_missing_texture.png"
    else: raise ValueError(name)
    f.data.update(); refresh_controls(); bpy.context.scene.frame_set(1)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--json",type=Path)
    ap.add_argument("--negative-control",choices=("none","phase-corrupt","flow-muted","glyph-muted","snow-key-step","wrong-driver-link","wrong-rain-shape","out-of-range-wind","unpacked-image"),default="none")
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    path=Path(bpy.data.filepath)
    need(path.is_file(),"load real .blend file first")
    before=sha(path)
    output={"audit":"Independent analytic native Blender weather prototype; not official/customer acceptance",
            "blend":path.name,"sha256_before":before,"negative_control":args.negative_control,"groups":[]}
    def group(name,fn):
        try:
            val=fn(); output["groups"].append({"group":name,"status":"PASS","actual":val}); print("PASS",name,flush=True)
        except Exception as e:
            output["groups"].append({"group":name,"status":"FAIL","reason":str(e)}); print("FAIL",name,":",e,flush=True)
    group("safe-native-reopen",session)
    mutate(args.negative_control)
    group("editable-seeds-independent-attributes",seed_check)
    group("native-GN-graph-controller-animation",graph_check)
    group("181-frame-full-density-analytic-flow",flow_check)
    group("derived-task-wind-minus08-density-half",derived_check)
    group("wind-density-boundary-replay",parameter_check)
    group("realized-glyph-geometry-and-materials",glyph_check)
    group("resources-scene-editable-inputs",resources)
    after=sha(path); output["sha256_after"]=after
    group("immutable-source",lambda: (need(before==after,"source file changed") or {"sha256":after}))
    output["summary"]={"passed":sum(g["status"]=="PASS" for g in output["groups"]),"total":len(output["groups"])}
    if args.json:
        args.json.parent.mkdir(parents=True,exist_ok=True)
        args.json.write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n","utf-8")
    print("SUMMARY",output["summary"],flush=True)
    need(output["summary"]["passed"]==output["summary"]["total"],"independent validation failed")

if __name__=="__main__":
    main()
