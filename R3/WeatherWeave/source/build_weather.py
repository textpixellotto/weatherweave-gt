"""Weather Weave: original analytic visual GT. Blender 4.5.3; all units illustrative."""
import bpy, math, sys, random
from pathlib import Path
from mathutils import Vector
from math import pi, sin, cos
P=Path(sys.argv[sys.argv.index("--")+1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; S.render.engine='CYCLES'; S.cycles.samples=12; S.cycles.use_denoising=True
S.frame_start=1; S.frame_end=181; S.render.fps=30
S.render.resolution_x=1280; S.render.resolution_y=720; S.render.resolution_percentage=100
S.view_settings.view_transform='AgX'; S.render.image_settings.file_format='PNG'
W=bpy.data.worlds.new('Blue hour • studio sky'); W.use_nodes=True
W.node_tree.nodes['Background'].inputs[0].default_value=(.12,.19,.28,1); W.node_tree.nodes['Background'].inputs[1].default_value=.44; S.world=W
def coll(name):
    c=bpy.data.collections.new(name); S.collection.children.link(c); return c
C=coll('01 · WEATHER ENGINE'); A=coll('02 · RAIN TERRACE'); B=coll('03 · INSTRUMENT BAY'); L=coll('04 · STUDIO & CAMERA')
def put(o,c):
    for oc in list(o.users_collection): oc.objects.unlink(o)
    c.objects.link(o); return o
def mat(name,rgb,metal=0,rough=.42,glow=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*rgb,1); m.use_nodes=True
    n=m.node_tree.nodes.get('Principled BSDF'); n.inputs['Base Color'].default_value=(*rgb,1); n.inputs['Metallic'].default_value=metal; n.inputs['Roughness'].default_value=rough
    n.inputs['Emission Color'].default_value=(*rgb,1); n.inputs['Emission Strength'].default_value=glow
    return m
slate=mat('Stratified midnight basalt',(.047,.104,.139),.25); ink=mat('Deep enamel',(.018,.054,.072),.28); sea=mat('Glazed sea mosaic',(.033,.36,.36),.38)
brass=mat('Champagne anodized aluminium',(.70,.38,.16),.72,.3); coral=mat('Signal persimmon',(.97,.23,.09),.22)
stainless=mat('Satin nickel',(.38,.52,.55),.77); ice=mat('Fresh pearlescent snow',(.79,.91,1),.18,.46,.11)
rain=mat('Luminous rain strokes',(.14,.70,.94),.45,.23,.58); white=mat('Mint instrument lettering',(.66,.96,.94),.06,.42,.32); amber=mat('Honey window',(.99,.55,.13),.02,.34,2)
water=mat('Shallow teal runoff',(.036,.24,.31),.46,.18); gravel=mat('Slate paving',(.15,.25,.27),.14); red=mat('Gauge red',(.93,.21,.17)); teal=mat('Shelter lacquer',(.08,.38,.40),.31)
def cube(name,loc,dim,m,c=A,b=.06):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(m); put(o,c)
    if b:
        mod=o.modifiers.new('Soft folded edges','BEVEL'); mod.width=min(b,min(dim)*.42); mod.segments=3
        mod=o.modifiers.new('Independent surface normals','WEIGHTED_NORMAL')
    return o
def cyl(name,loc,r,d,m,c=A,vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=d,location=loc); o=bpy.context.object; o.name=name; o.data.materials.append(m); put(o,c); return o
def txt(name,body,loc,size,m,c=B):
    v=bpy.data.curves.new(name+' lettering','FONT'); v.body=body; v.size=size; v.extrude=.002; v.align_x='CENTER'; v.align_y='CENTER'; v.bevel_depth=.0008
    ob=bpy.data.objects.new(name,v); c.objects.link(ob); ob.location=loc; ob.rotation_euler.x=pi/2; v.materials.append(m); return ob
def aim(o,at): o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,pos,power,col,size):
    d=bpy.data.lights.new(name,'AREA'); d.energy=power; d.color=col; d.shape='DISK'; d.size=size; o=bpy.data.objects.new(name,d); L.objects.link(o); o.location=pos; aim(o,(0,0,1.3))
# Small field station: open precipitation bay and separated shelter/instruments.
cube('Bedrock plinth',(0,0,-.31),(9.7,6.7,.64),slate,b=.23); cube('Brass reveal',(0,0,-.018),(9.45,6.45,.065),brass)
cube('Drainage bed',(0,0,.048),(9.23,6.23,.12),ink,b=.12)
for i in range(9):
    for j in range(5):
        cube('Permeable tile %02d-%02d'%(i,j),(-4.04+i*1.01,-2.26+j*1.07,.139),(.96,1.017,.108),gravel if (i+j)%4 else slate,b=.032)
cube('Front channel',(0,-2.91,.13),(8.9,.27,.085),water,b=.03)
for i in range(34): cube('Slot grate %02d'%i,(-4.21+i*.255,-2.91,.20),(.052,.27,.065),stainless,b=.009)
for x in [-4.08,-2.0]:
    for y in [1.08,2.45]: cube('Shelter column',(x,y,1.16),(.12,.12,2.0),brass,B,.02)
cube('Shelter hip roof',(-3,1.76,2.25),(2.64,2.11,.19),teal,B,.075); cap=cube('Roof snow gauge',(-3,1.76,2.37),(2.54,2.02,.145),ice,B,.065)
for j in range(6): cube('Louvre fin %02d'%j,(-3,2.46,.47+.237*j),(1.96,.10,.117),stainless,B,.022)
cube('Archive bench',(-3,1.85,.67),(1.91,.55,.12),sea,B); 
for x in [-3.75,-2.23]: cube('Bench foot',(x,1.85,.435),(.12,.38,.37),brass,B)
cube('Instrument case',(3.57,1.83,1.11),(.91,.71,1.81),teal,B,.10); cube('Amber station window',(3.57,1.45,1.38),(.65,.055,.46),amber,B,.045)
for j in range(4): cube('Case vent %02d'%j,(3.57,1.438,.87-j*.09),(.60,.046,.035),ink,B,.009)
cyl('Wind pole',(2.53,1.70,1.67),.058,2.96,stainless,B); cube('Vane arm',(2.53,1.70,3.18),(1.14,.059,.048),brass,B)
vane=cube('Tail pennant',(2.96,1.70,3.32),(.36,.046,.29),coral,B,.02)
for i in range(3):
    x=-.64+i*1.19; cyl('Collector rim %d'%i,(x,-1.93,.275),.43,.16,brass,B); cyl('Collector water %d'%i,(x,-1.93,.366),.39,.032,water,B)
    for j in range(1,4):
        bpy.ops.mesh.primitive_torus_add(major_segments=44,minor_segments=6,location=(x,-1.93,.391),major_radius=.099*j,minor_radius=.009)
        o=bpy.context.object; o.name='Collector concentric ring %d.%d'%(i,j); o.data.materials.append(rain); put(o,B)
cube('Weather station front plaque',(-1.55,-3.31,-.28),(5.58,.068,.40),ink,B)
txt('Title','W E A T H E R   /   W E A V E',(-1.55,-3.353,-.255),.20,white)
cube('Station number plaque',(3.0,-3.31,-.28),(2.41,.072,.40),coral,B)
txt('Number','FIELD STATION   07',(3,-3.354,-.255),.16,ink)
for j in range(8): cube('Gauge band %02d'%j,(3.09,-1.5,.36+j*.25),(.125,.14,.235),ice if j%2 else red,B,.015)
# Native controller. Density/wind remain free; snowfall is a reversible native F-curve.
ctrl=bpy.data.objects.new('Forecast Dial',None); C.objects.link(ctrl); ctrl.empty_display_type='CIRCLE'; ctrl.empty_display_size=.4; ctrl.location=(0,0,0)
for k,val,lo,hi in [('Snow Mix',0.0,0,1),('Wind Drift',.65,-2,2),('Density',1.0,0,1)]:
    ctrl[k]=val; ctrl.id_properties_ui(k).update(min=lo,max=hi,soft_min=lo,soft_max=hi)
for f,v in ((1,0.),(31,0.),(91,1.),(121,1.),(181,0.)):
    ctrl['Snow Mix']=v; ctrl.keyframe_insert(data_path='["Snow Mix"]',frame=f,group='Forecast evolution')
for fc in ctrl.animation_data.action.fcurve_ensure_for_datablock(ctrl,'["Snow Mix"]').keyframe_points: fc.interpolation='LINEAR'
def driver(o,path,k,idx=-1,exp='v'):
    fc=o.driver_add(path,idx) if idx>=0 else o.driver_add(path); v=fc.driver.variables.new(); v.name='v'; v.type='SINGLE_PROP'; v.targets[0].id=ctrl; v.targets[0].data_path='["'+k+'"]'; fc.driver.expression=exp; return fc
driver(cap,'scale','Snow Mix',2,'.04+.96*v')
# Original seeds have decoupled permutation ranks; no random noise dependence at validation time.
N=192; rng=random.Random(24370); coords=[]; attrs={k:[] for k in ('wx_phase','wx_split','wx_order','wx_seed')}
for i in range(N):
    x=-3.98+(i%16+.2+.60*rng.random())*.496; y=-2.46+(i//16+.2+.60*rng.random())*.409
    coords.append((x,y,0)); attrs['wx_phase'].append(((i*101)%N+.5)/N); attrs['wx_split'].append(((i*61)%N+.5)/N); attrs['wx_order'].append(((i*73)%N+.5)/N); attrs['wx_seed'].append(i)
mesh=bpy.data.meshes.new('Editable stratified field seeds'); mesh.from_pydata(coords,[],[]); mesh.update()
for key,values in attrs.items():
    at=mesh.attributes.new(key,'INT' if key=='wx_seed' else 'FLOAT','POINT')
    for row,val in zip(at.data, values): row.value=val
field=bpy.data.objects.new('Precipitation Field',mesh); C.objects.link(field)
def geo(name,params=()):
    g=bpy.data.node_groups.new(name,'GeometryNodeTree'); g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    for name,default,lo,hi in params:
        sk=g.interface.new_socket(name=name,in_out='INPUT',socket_type='NodeSocketFloat');sk.default_value=default;sk.min_value=lo;sk.max_value=hi
    g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    return g
def builder(g):
    seq=[0]
    def node(t,label=None):
        n=g.nodes.new(t); n.label=label or ''; k=seq[0];seq[0]+=1; n.location=((k//5)*230,360-(k%5)*205); return n
    def wire(sock, value):
        if isinstance(value,bpy.types.NodeSocket): g.links.new(value,sock)
        else: sock.default_value=value
    def mathop(op,a,b=None,lab=''):
        n=node('ShaderNodeMath',lab); n.operation=op; wire(n.inputs[0],a)
        if b is not None: wire(n.inputs[1],b)
        return n.outputs[0]
    def attr(name,typ='FLOAT'):
        n=node('GeometryNodeInputNamedAttribute',name); n.data_type=typ; n.inputs['Name'].default_value=name; return n.outputs['Attribute']
    return node,wire,mathop,attr
G=geo('WX / 01 · Lagrangian precipitation field',[('Wind Drift',.65,-2,2),('Snow Mix',0,0,1),('Density',1,0,1)])
node,wire,M,att=builder(G); gi=node('NodeGroupInput');go=node('NodeGroupOutput');time=node('GeometryNodeInputSceneTime').outputs['Frame']; pos=node('GeometryNodeInputPosition').outputs[0]
snow=M('LESS_THAN',att('wx_split'),gi.outputs['Snow Mix'],'Frozen fraction / exact rank')
period=M('ADD',60,M('MULTIPLY',60,snow),'Rain 60 frames / snow 120')
ph=M('FRACT',M('ADD',att('wx_phase'),M('DIVIDE',M('SUBTRACT',time,1),period)) ,lab='Unit fall cycle')
z=M('ADD',.36,M('MULTIPLY',3.85,M('SUBTRACT',1,ph)))
drift=M('MULTIPLY',gi.outputs['Wind Drift'],M('MULTIPLY',ph,M('ADD',1,M('MULTIPLY',.4,snow))))
wave=M('MULTIPLY',ph,2*pi)
flutter=M('MULTIPLY',snow,M('MULTIPLY',.135,M('SINE',wave)))
side=M('MULTIPLY',snow,M('MULTIPLY',.075,M('COSINE',wave)))
xyz=node('ShaderNodeCombineXYZ','Wind, flutter, height'); wire(xyz.inputs['X'],M('ADD',drift,flutter)); wire(xyz.inputs['Y'],side);wire(xyz.inputs['Z'],z)
mv=node('GeometryNodeSetPosition','Keep source XY; displace analytically');wire(mv.inputs['Geometry'],gi.outputs['Geometry']);wire(mv.inputs['Offset'],xyz.outputs[0])
save=node('GeometryNodeStoreNamedAttribute','Label editable liquid / frozen phase');save.data_type='BOOLEAN';save.domain='POINT';save.inputs['Name'].default_value='wx_snow';wire(save.inputs['Geometry'],mv.outputs[0]);wire(save.inputs['Value'],snow)
d=node('GeometryNodeDeleteGeometry','Exact stable density cutoff'); d.domain='POINT'; wire(d.inputs['Geometry'],save.outputs['Geometry']);wire(d.inputs['Selection'],M('GREATER_THAN',att('wx_order'),gi.outputs['Density']));wire(go.inputs['Geometry'],d.outputs[0])
m=field.modifiers.new('01 · Native analytic flow', 'NODES');m.node_group=G
for it in G.interface.items_tree:
    if it.item_type=='SOCKET' and it.in_out=='INPUT' and it.name in ('Wind Drift','Snow Mix','Density'):
        m[it.identifier]=ctrl[it.name]; driver(field,'modifiers["'+m.name+'"]["'+it.identifier+'"]',it.name)
# Native geometry for each particle is generated within GN and never loaded externally.
H=geo('WX / 02 · Crystal + rain glyphs'); node,wire,M,att=builder(H); gi=node('NodeGroupInput');go=node('NodeGroupOutput'); cls=att('wx_snow','BOOLEAN')
r=node('GeometryNodeMeshIcoSphere','Liquid droplet source');r.inputs['Radius'].default_value=1;r.inputs['Subdivisions'].default_value=1
def transform(geom,scale,angle=(0,0,0),lab=''):
    n=node('GeometryNodeTransform',lab);wire(n.inputs['Geometry'],geom);n.inputs['Scale'].default_value=scale;n.inputs['Rotation'].default_value=angle;return n.outputs[0]
def coat(g,m):
    n=node('GeometryNodeSetMaterial',m.name);wire(n.inputs['Geometry'],g);n.inputs['Material'].default_value=m;return n.outputs[0]
rainG=coat(transform(r.outputs['Mesh'],(.018,.018,.115),(0,-.14,0),'Long raindrop'),rain)
bar=node('GeometryNodeMeshCube','Crystal bar');bar.inputs['Size'].default_value=(.142,.023,.026)
join=node('GeometryNodeJoinGeometry','6-spoke crystal')
for theta in (0,pi/3,2*pi/3): wire(join.inputs['Geometry'],transform(bar.outputs['Mesh'],(1,1,1),(pi*.40,theta,0),'Crystal spoke'))
snowG=coat(join.outputs[0],ice)
def inst(shape,sel,lab):
    n=node('GeometryNodeInstanceOnPoints',lab);wire(n.inputs['Points'],gi.outputs[0]);wire(n.inputs['Selection'],sel);wire(n.inputs['Instance'],shape);return n.outputs['Instances']
rs=inst(rainG,M('SUBTRACT',1,cls),'Rain branch');ss=inst(snowG,cls,'Snow branch');jj=node('GeometryNodeJoinGeometry');wire(jj.inputs[0],rs);wire(jj.inputs[0],ss);real=node('GeometryNodeRealizeInstances','Exportable demonstration mesh; upstream intact');wire(real.inputs[0],jj.outputs[0]);wire(go.inputs[0],real.outputs[0])
m2=field.modifiers.new('02 · Editable weather glyphs','NODES');m2.node_group=H
light('Sunset softbox',(-2,-4,8),1000,(1,.78,.54),5);light('Arctic rim',(3,5,7),1650,(.51,.75,1),4);light('Frontal fill',(1,-7,4),590,(.57,.80,1),5)
cam=bpy.data.cameras.new('Exhibit camera');o=bpy.data.objects.new('Field station / camera',cam);L.objects.link(o);o.location=(6.2,-13,7.9);aim(o,(0,0,1.45));cam.type='ORTHO';cam.ortho_scale=12.9;S.camera=o
# Provide a clean neutral start; no external images, sound, custom fonts, paths or caches.
S.frame_set(1); S.render.filepath='//render/frame-'; bpy.context.view_layer.objects.active=ctrl; ctrl.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'WeatherWeave.blend'),compress=True)
print('BUILD OK',len(S.objects),len(bpy.data.materials),'materials',len(G.nodes),len(H.nodes),'GN nodes')
