"""WeatherWeave R2: native editable exhibit finish only, for Blender 4.5 LTS.
Open the original scene; run with -- <new-output.blend>. Does not alter GN,
seed layouts or native simulation controls, topology, timelines or drivers.
"""
import bpy,sys,math,random
from pathlib import Path
from mathutils import Vector
from math import pi,sin,cos
if bpy.app.version[:2]!=(4,5): raise RuntimeError("Use Blender 4.5.x LTS; downgrade prohibited")
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
if out.exists() or Path(bpy.data.filepath).resolve()==out: raise RuntimeError("Output must be a new file")
s=bpy.context.scene
assert s.objects.get('Forecast Dial') and s.objects.get('Precipitation Field')
assert s.objects.get('WX Catchment State') and s.objects.get('WX Runoff Ribbons')
assert (s.frame_start,s.frame_end,s.render.fps)==(1,181,30)
baseobjs=len(s.objects)
c=bpy.data.collections.new("07 · EXHIBIT FINISH / R2");s.collection.children.link(c)
def coat(name,color,metal=0.0,rough=.45):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*color,1)
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    return m
def texture(m,scale,amount=.22,dist=.012,mix_color=True):
    t=m.node_tree;p=t.nodes.get('Principled BSDF');n=t.nodes.new('ShaderNodeTexNoise');n.label="Original fine material texture";n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=3;n.inputs['Roughness'].default_value=.7
    tc=t.nodes.new('ShaderNodeTexCoord');t.links.new(tc.outputs['Object'],n.inputs['Vector'])
    b=t.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=amount;b.inputs['Distance'].default_value=dist
    t.links.new(n.outputs['Fac'],b.inputs['Height']);t.links.new(b.outputs['Normal'],p.inputs['Normal'])
    if mix_color:
        color=p.inputs['Base Color']; old=list(color.links)
        mix=t.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.30
        if old: t.links.new(old[0].from_socket,mix.inputs[1])
        else: mix.inputs[1].default_value=color.default_value
        ramp=t.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.56,.64,.67,1);ramp.color_ramp.elements[1].color=(1,1,1,1)
        t.links.new(n.outputs['Fac'],ramp.inputs[0]);t.links.new(ramp.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],color)
def mesh(name,verts,faces,mat):
    me=bpy.data.meshes.new(name+" mesh");me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new("R2 / "+name,me);c.objects.link(ob);ob.data.materials.append(mat);ob["detail_role"]="Display finish only; no weather or ground simulation change";return ob
def box(name,loc,d,m,b=.012):
    x,y,z=[q/2 for q in d];vs=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    o=mesh(name,vs,[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],m);o.location=loc
    if b:
        mod=o.modifiers.new("Machined edge","BEVEL");mod.width=min(min(d)*.3,b);mod.segments=3
        o.modifiers.new("Surface normals","WEIGHTED_NORMAL")
    return o
def tube(name,pts,r,m):
    cv=bpy.data.curves.new(name+" section","CURVE");cv.dimensions="3D";cv.bevel_depth=r;cv.bevel_resolution=3;cv.use_fill_caps=True
    sp=cv.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,v in zip(sp.points,pts):p.co=(*v,1)
    o=bpy.data.objects.new("R2 / "+name,cv);c.objects.link(o);cv.materials.append(m);o["detail_role"]="Static architectural finishing detail";return o
def text(name,value,pos,size,m,rotation=(pi/2,0,0)):
    d=bpy.data.curves.new(name+" font","FONT");d.body=value;d.align_x='CENTER';d.align_y='CENTER';d.size=size;d.extrude=.001;d.materials.append(m)
    o=bpy.data.objects.new("R2 / "+name,d);c.objects.link(o);o.location=pos;o.rotation_euler=rotation;return o
silver=coat("R2 • brushed stainless",(.52,.58,.57),.75,.28)
coal=coat("R2 • textured graphite",(.026,.039,.049),.25,.40)
glass=coat("R2 • warm signal glass",(.45,.17,.055),.32,.24)
p=glass.node_tree.nodes.get('Principled BSDF');p.inputs['Emission Color'].default_value=(.90,.34,.10,1);p.inputs['Emission Strength'].default_value=.35
concrete=coat("R2 • dark aggregate",(.095,.105,.115),.0,.69)
ivory=coat("R2 • porcelain printing",(.82,.87,.78),.12,.43)
bronze=coat("R2 • satin bronze",(.50,.29,.136),.57,.32)
for m in (concrete,silver,coal):texture(m,40,.23,.012)
for name,scale,am,d in [('Slate paving',17,.35,.022),('Stratified midnight basalt',13,.32,.025),('Shelter lacquer',34,.17,.008),('Fresh pearlescent snow',45,.29,.013),('WX porcelain / wet slate to frost',37,.23,.007)]:
    texture(bpy.data.materials[name],scale,am,d)
# Real physical detailing at the existing structure only: precision column boots,
# small soffit rib supports inside existing shelter footprint, instrument bezel.
for i,(x,y) in enumerate(((-4.08,1.08),(-2,1.08),(-4.08,2.45),(-2,2.45))):
    box("Column boot %d"%i,(x,y,.244),(.25,.25,.085),coal)
    box("Column collar %d"%i,(x,y,2.123),(.21,.21,.085),silver)
    for dx in (-.085,.085):
        for dy in (-.085,.085): box("Foot fixing %d %.2f %.2f"%(i,dx,dy),(x+dx,y+dy,.292),(.035,.035,.014),bronze,.004)
for j,y in enumerate((.98,1.39,1.82,2.23,2.52)):
    box("Roof soffit beam %d"%j,(-3.03,y,2.137),(2.31,.058,.075),coal)
# Distinct eave fascia around existing flat roof; roof gauge surface is untouched.
box("Shelter fascia front",(-3, .681,2.204),(2.60,.035,.115),silver)
box("Shelter fascia rear",(-3,2.839,2.204),(2.60,.035,.115),silver)
for x in (-4.327,-1.673): box("Shelter side fascia %.3f"%x,(x,1.76,2.205),(.045,2.11,.11),silver)
# Instrument screen frame (existing emissive lens remains visible) and side conduits.
for x in (3.218,3.922):box("Screen side frame %.2f"%x,(x,1.408,1.38),(.052,.037,.55),coal)
for z in (1.117,1.645):box("Screen bezel %.2f"%z,(3.57,1.408,z),(.74,.037,.046),coal)
for j in range(4):
    x=3.32+.16*j
    box("Screen signal %.2f"%x,(x,1.413,1.30),(.094,.020,.028+j*.046),glass,.005)
for z in (.42,.8,1.2,1.7):
    box("Side service rib "+str(z),(4.047,1.82,z),(.035,.56,.037),silver)
tube("Instrument conduit",[(4.02,2.12,1.8),(4.14,2.12,1.8),(4.14,2.12,.42),(4.18,2.12,.27)],.028,coal)
# Recessed base hardware and honest physical exhibit labeling, outside catchments.
for x in (-4.45,4.45):
    for y in (-2.94,2.94):box("Plinth corner fastener %.2f %.2f"%(x,y),(x,y,.017),(.22,.19,.043),silver)
# Long front-wall labels complement existing title and remain separate from native read-out.
for x,body in ((-3.5,"01 / WEATHER"),(-1.7,"02 / TRANSITION"),(.2,"03 / RUNOFF")):
    text("Base label "+body,body,(x,-3.358,-.49),.087,ivory)
# New seamless dark studio ground beyond the plinth, not an asset/physical response.
box("Studio cyclorama ground",(0,0,-.635),(200,200,.1),concrete,0)
# Camera untouched structurally; tighter low-oblique composed full exhibit within 16:9.
cam=s.camera
cam.location=(6.0,-15.2,10.4);cam.rotation_euler=(Vector((0,0,1.35))-cam.location).to_track_quat('-Z','Y').to_euler()
if cam.data.type=='ORTHO':cam.data.ortho_scale=14.9
# Balanced lighting: stronger highlight to reveal real water and snow material surfaces.
settings={"Sunset softbox":(1250,(1,.84,.69),5.5),"Arctic rim":(2100,(.57,.78,1),4.0),"Frontal fill":(850,(.73,.88,1),6.0)}
for n,(e,col,size) in settings.items():
    l=s.objects.get(n);l.data.energy=e;l.data.color=col;l.data.size=size
s.view_settings.exposure=.05
s.render.filepath="//render/frame-";s.frame_set(1)
for k in ("Density","Wind Drift"):
    assert k in s.objects['Forecast Dial']
s["R2 finish scope"]="Original static architectural detailing and procedural surface shading; underlying native rain/snow/ground response untouched."
s["R2 added editable objects"]=len(s.objects)-baseobjs
bpy.context.preferences.filepaths.save_version=0
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
print("R2 saved",out,"objects",len(s.objects),"added",len(s.objects)-baseobjs,"Blender",bpy.app.version_string)
