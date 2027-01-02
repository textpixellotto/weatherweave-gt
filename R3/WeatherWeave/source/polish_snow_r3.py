"""R3: display-only rounded snow/water finish for WeatherWeave, Blender 4.5 LTS.
Requires existing R2 native scene. Core mesh, dynamics, GN, source attributes and
material are unmodified. The independent editable display skin samples the
actual live core output. It adds no simulated quantity/collision/physical claim.
"""
import bpy, sys, math, json
from pathlib import Path
if bpy.app.version[:2] != (4,5): raise RuntimeError('Use Blender 4.5 LTS')
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
if out.exists() or out==Path(bpy.data.filepath).resolve():raise RuntimeError('Must save to new file')
s=bpy.context.scene
core=s.objects['WX Catchment State']
assert len(core.data.vertices)==351 and len(core.data.polygons)==288
assert core.matrix_world.is_identity and len(core.modifiers)==1
assert not bpy.data.collections.get('08 · DISPLAY-ONLY SNOW FINISH / R3')
col=bpy.data.collections.new('08 · DISPLAY-ONLY SNOW FINISH / R3');s.collection.children.link(col)
# Rounded perimeter shoulder/skirt with five nested, smooth rings; each vertex
# carries a pointer to a real boundary sample from the existing core.
nx,ny=13,9
perimeter=[(i,0) for i in range(nx)]+[(nx-1,j) for j in range(1,ny)]+[(i,ny-1) for i in range(nx-2,-1,-1)]+[(0,j) for j in range(ny-2,0,-1)]
assert len(perimeter)==40
# Ring values: relative horizontal expansion (inside → soft shoulder → tapered base),
# descent from measured top to sole; extra top offset (scaled by live snowpack).
rings=[(-.014,0,.006),(.002,0,.009),(.011,.035,.001),(.010,.19,-.005),(.003,.55,-.004),(-.010,1,0)]
vertices=[];quads=[];probes=[];deltas=[];descent=[];bias=[]
for basin in range(3):
    start=len(vertices)
    for rid,(expand,f,b) in enumerate(rings):
        for k,(i,j) in enumerate(perimeter):
            idx=basin*nx*ny+j*nx+i;v=core.data.vertices[idx].co
            dx=-1. if i==0 else 1. if i==nx-1 else 0.
            dy=-1. if j==0 else 1. if j==ny-1 else 0.
            # Slight irregularity only along the shoulder, within basin clearance.
            wave=.0022*math.sin(k*1.87+basin*2.31)+.0013*math.sin(k*.61+basin)
            a=expand+(wave if rid in (1,2,3) else 0)
            vertices.append(tuple(v));probes.append(idx);deltas.append((dx*a,dy*a,0.0));descent.append(f)
            bias.append(b*(.82+.18*math.sin(k*.84+basin)))
    for rid in range(len(rings)-1):
        off=start+rid*len(perimeter)
        for k in range(len(perimeter)):
            n=(k+1)%len(perimeter)
            quads.append((off+k,off+n,off+n+len(perimeter),off+k+len(perimeter)))
mesh=bpy.data.meshes.new('R3 boundary sampler rings');mesh.from_pydata(vertices,[],quads);mesh.update()
for p in mesh.polygons:p.use_smooth=True
for name,typ,vals in [('r3_probe','INT',probes),('r3_delta_xy','FLOAT_VECTOR',deltas),('r3_descent','FLOAT',descent),('r3_bias','FLOAT',bias)]:
    a=mesh.attributes.new(name,typ,'POINT')
    for row,v in zip(a.data,vals):
        if typ=='FLOAT_VECTOR':row.vector=v
        else:row.value=v
ob=bpy.data.objects.new('R3 • Live sampled snow finish (display only)',mesh);col.objects.link(ob)
ob['Display role']='Nonphysical display skin and contact skirt sampled from unchanged live native WX Catchment State, with decorative micro-relief. Hide this collection to inspect only the exact original core.'
ob['Source core']='WX Catchment State';ob['Scientific constraint']='Core outputs are not replaced, hidden, or altered; presentation skin has no contribution to model state.'
# New material is a copy of current live wet/snow attribute shader, never modifies source.
mat=core.data.materials[0].copy();mat.name='R3 • Granular snow and wet finish / display only';nt=mat.node_tree;ns=nt.nodes;lk=nt.links
p=ns.get('Principled BSDF')
# Two scales: subtle soft clusters and fine snow granules. Existing live snowpack/
# wet color & roughness inputs retained. Extra material never applied to core.
n1=ns.new('ShaderNodeTexNoise');n1.name='R3 snow crystal clusters';n1.inputs['Scale'].default_value=8;n1.inputs['Detail'].default_value=4;n1.inputs['Roughness'].default_value=.7
n2=ns.new('ShaderNodeTexNoise');n2.name='R3 fine crystal grain';n2.inputs['Scale'].default_value=55;n2.inputs['Detail'].default_value=2
tc=ns.new('ShaderNodeTexCoord')
for n in (n1,n2):lk.new(tc.outputs['Object'],n.inputs['Vector'])
nm=ns.new('ShaderNodeMath');nm.operation='MULTIPLY_ADD';lk.new(n1.outputs['Fac'],nm.inputs[0]);nm.inputs[1].default_value=.7;lk.new(n2.outputs['Fac'],nm.inputs[2])
sn=next(n for n in ns if n.bl_idname=='ShaderNodeAttribute' and n.attribute_name=='wx_snowpack')
f=ns.new('ShaderNodeMath');f.operation='MULTIPLY_ADD';f.use_clamp=True;lk.new(sn.outputs['Fac'],f.inputs[0]);f.inputs[1].default_value=3;f.inputs[2].default_value=.06
b=ns.new('ShaderNodeBump');b.inputs['Distance'].default_value=.035;lk.new(f.outputs[0],b.inputs['Strength']);lk.new(nm.outputs[0],b.inputs['Height']);lk.new(b.outputs['Normal'],p.inputs['Normal'])
# The original wet/snow color response is still used, with modest texture modulation.
old=list(p.inputs['Base Color'].links); assert old
oldout=old[0].from_socket
mix=ns.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.54
lk.new(oldout,mix.inputs[1])
r=ns.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(.42,.62,.76,1);r.color_ramp.elements[1].color=(1,1,1,1);lk.new(n1.outputs['Fac'],r.inputs[0]);lk.new(r.outputs[0],mix.inputs[2]);lk.new(mix.outputs[0],p.inputs['Base Color'])
if p.inputs.get('Subsurface Weight'):
    ss=ns.new('ShaderNodeMath');ss.operation='MULTIPLY';ss.inputs[1].default_value=.07;lk.new(f.outputs[0],ss.inputs[0]);lk.new(ss.outputs[0],p.inputs['Subsurface Weight'])
mesh.materials.append(mat)
# Separate native editable GN graph which reads evaluated core output, never feeds it back.
g=bpy.data.node_groups.new('R3 / Display-only live snow finish','GeometryNodeTree');g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
nodes=g.nodes;links=g.links
def n(typ,label):
    q=nodes.new(typ);q.label=label;q.name=label;return q
def w(sock,v):
    if hasattr(v,'is_output'):links.new(v,sock)
    else:sock.default_value=v
def mathop(op,a,b=None,label=''):
    q=n('ShaderNodeMath',label or op);q.operation=op;w(q.inputs[0],a)
    if b is not None:w(q.inputs[1],b)
    return q.outputs[0]
def named(key,typ):
    q=n('GeometryNodeInputNamedAttribute',key);q.data_type=typ;q.inputs['Name'].default_value=key;return q.outputs['Attribute']
def store(geom,key,val):
    q=n('GeometryNodeStoreNamedAttribute','Store '+key);q.domain='POINT';q.data_type='FLOAT';w(q.inputs['Geometry'],geom);w(q.inputs['Name'],key);w(q.inputs['Value'],val);return q.outputs['Geometry']
def sample(src,val,typ,idx,label):
    q=n('GeometryNodeSampleIndex',label);q.data_type=typ;q.domain='POINT';w(q.inputs['Geometry'],src);w(q.inputs['Value'],val);w(q.inputs['Index'],idx);return q.outputs['Value']
def vec(op,a,b,label):
    q=n('ShaderNodeVectorMath',label);q.operation=op;w(q.inputs[0],a);w(q.inputs[1] if op!='SCALE' else q.inputs['Scale'],b);return q.outputs['Vector']
def xyz(x=0.,y=0.,z=0.,label='XYZ'):
    q=n('ShaderNodeCombineXYZ',label);w(q.inputs[0],x);w(q.inputs[1],y);w(q.inputs[2],z);return q.outputs[0]
def material(geo):
    q=n('GeometryNodeSetMaterial','Apply display material');w(q.inputs['Geometry'],geo);w(q.inputs['Material'],mat);return q.outputs['Geometry']
gi=n('NodeGroupInput','Native editable ring mesh');go=n('NodeGroupOutput','Independent display-only geometry')
oi=n('GeometryNodeObjectInfo','Read exact live 351-point core output');oi.inputs['Object'].default_value=core;oi.inputs['As Instance'].default_value=False
src=oi.outputs['Geometry'];pos=n('GeometryNodeInputPosition','Original evaluated position').outputs[0]
idx=named('r3_probe','INT');sp=sample(src,pos,'FLOAT_VECTOR',idx,'Exact evaluated perimeter positions')
sv=sample(src,named('wx_snowpack','FLOAT'),'FLOAT',idx,'Exact sampled snowpack')
wv=sample(src,named('wx_runoff','FLOAT'),'FLOAT',idx,'Exact sampled retained liquid')
se=n('ShaderNodeSeparateXYZ','Measured height');w(se.inputs[0],sp)
# Display descent explicitly anchored to existing sole top .247.
h=mathop('SUBTRACT',se.outputs['Z'],.244,'Measured height above sole')
drop=mathop('MULTIPLY',h,named('r3_descent','FLOAT'),'Continuous skirt descent')
snowfactor=mathop('MINIMUM',mathop('MULTIPLY',sv,3,'Snow art strength'),1.,'Max visual intensity')
biasval=mathop('MULTIPLY',named('r3_bias','FLOAT'),snowfactor,'Snow-dependent shoulder art')
zoffset=mathop('SUBTRACT',biasval,drop,'Rounded edge height offset')
delta=vec('ADD',named('r3_delta_xy','FLOAT_VECTOR'),xyz(z=zoffset,label='Vertical skirt offset'),'Rounded contact offset')
pout=vec('ADD',sp,delta,'Sample + display offset')
st=store(gi.outputs['Geometry'],'wx_snowpack',sv);st=store(st,'wx_runoff',wv)
setp=n('GeometryNodeSetPosition','Move separate skirt from true core');w(setp.inputs['Geometry'],st);w(setp.inputs['Position'],pout)
skirt=material(setp.outputs['Geometry'])
# Thin separate top skin from actual surface topology, subdivided for visual
# microrelief (not passed into measurement/simulation); independent cap only.
sub=n('GeometryNodeSubdivideMesh','Subdivide DISPLAY copy (not core)');w(sub.inputs['Mesh'],src);sub.inputs['Level'].default_value=2
noise=n('ShaderNodeTexNoise','Snow drift microrelief');w(noise.inputs['Vector'],pos);noise.inputs['Scale'].default_value=4.4;noise.inputs['Detail'].default_value=3
snow=named('wx_snowpack','FLOAT')
amp=mathop('MINIMUM',mathop('MULTIPLY',snow,4.,'Visual snow factor'),1.,'Clamped art only')
# Keep the original measured edge height visible under a softly rolled rim;
# the illustrative drift microrelief fades to zero at every basin boundary.
xy=n('ShaderNodeSeparateXYZ','Cap local XY');w(xy.inputs[0],pos)
basin_id=named('wx_basin','INT')
cx=mathop('MULTIPLY',mathop('SUBTRACT',basin_id,1.,'Basin center ordinal'),1.78,'Basin center X')
ux=mathop('ABSOLUTE',mathop('DIVIDE',mathop('SUBTRACT',xy.outputs['X'],cx,'Relative X'),.768,'Normalized X'))
uy=mathop('ABSOLUTE',mathop('DIVIDE',mathop('ADD',xy.outputs['Y'],.13,'Relative Y'),.48,'Normalized Y'))
rad=mathop('MAXIMUM',ux,uy,'Distance to rectangular measured rim')
fall=mathop('MAXIMUM',mathop('MINIMUM',mathop('MULTIPLY',mathop('SUBTRACT',1.,rad,'Rim taper'),4.,'Soft internal taper'),1.),0.)
fine=n('ShaderNodeTexNoise','Fine irregular snow mounds');w(fine.inputs['Vector'],pos);fine.inputs['Scale'].default_value=15.;fine.inputs['Detail'].default_value=2.
grain=mathop('ADD',mathop('MULTIPLY',noise.outputs['Fac'],.067,'Fine natural thickness variation'),mathop('MULTIPLY',fine.outputs['Fac'],.015,'Granular microrelief'),'Layered snow relief')
dz=mathop('ADD',.003,mathop('MULTIPLY',mathop('MULTIPLY',amp,fall,'Snow-only interior roll'),grain,'Microrelief from normalized snow display'),'Noncoincident cap offset')
cap=n('GeometryNodeSetPosition','Only display cap microrelief');w(cap.inputs['Geometry'],sub.outputs['Mesh']);w(cap.inputs['Offset'],xyz(z=dz,label='Microrelief vertical only'))
capgeo=material(cap.outputs['Geometry'])
# Heavily embedded snow grains emphasize the natural texture at close-up. They
# are decorative visual clusters, not extra stores or collision particles.
clumpmat=bpy.data.materials.new('R3 • Powder snow clusters / display only');clumpmat.use_nodes=True
pp=clumpmat.node_tree.nodes.get('Principled BSDF')
pp.inputs['Base Color'].default_value=(.77,.88,.96,1);pp.inputs['Roughness'].default_value=.82
if pp.inputs.get('Subsurface Weight'):pp.inputs['Subsurface Weight'].default_value=.09
clumpmat.diffuse_color=(.77,.88,.96,1)
sel=mathop('GREATER_THAN',fall,.25,'Fixed display positions inside measured rim')
scatter=n('GeometryNodeDistributePointsOnFaces','Stable fixed-seed display samples from core');scatter.distribute_method='RANDOM';w(scatter.inputs['Mesh'],src);w(scatter.inputs['Selection'],sel);scatter.inputs['Density'].default_value=22.;scatter.inputs['Seed'].default_value=217
ps=n('GeometryNodeSetPosition','Follow smooth decorative top height');w(ps.inputs['Geometry'],scatter.outputs['Points']);w(ps.inputs['Offset'],xyz(z=dz,label='Same cap offset for grains'))
ico=n('GeometryNodeMeshIcoSphere','Small rounded snow grain');ico.inputs['Radius'].default_value=.043;ico.inputs['Subdivisions'].default_value=2
sm=n('GeometryNodeSetShadeSmooth','Soft sculpted clump normals');sm.domain='FACE';w(sm.inputs['Geometry'],ico.outputs['Mesh'])
cm=n('GeometryNodeSetMaterial','Powder snow grain material');w(cm.inputs['Geometry'],sm.outputs['Geometry']);w(cm.inputs['Material'],clumpmat)
rnd=n('FunctionNodeRandomValue','Fixed seed irregular grain size');rnd.data_type='FLOAT';rnd.inputs['Min'].default_value=.55;rnd.inputs['Max'].default_value=1.28;rnd.inputs['Seed'].default_value=247
fade=mathop('MAXIMUM',mathop('MINIMUM',mathop('DIVIDE',mathop('SUBTRACT',snow,.025,'Rain-only grains fully hidden'),.46,'Continuous growth'),1.),0.)
v=mathop('MULTIPLY',rnd.outputs['Value'],fade,'Fixed-seed size with continuous live snow fade');scale=xyz(x=v,y=v,z=mathop('MULTIPLY',v,.52,'Embedded soft thickness'),label='Round embedded grain profile')
inst=n('GeometryNodeInstanceOnPoints','Embedded display grains');w(inst.inputs['Points'],ps.outputs['Geometry']);w(inst.inputs['Instance'],cm.outputs['Geometry']);w(inst.inputs['Scale'],scale)
real=n('GeometryNodeRealizeInstances','Realized editable display mesh');w(real.inputs['Geometry'],inst.outputs['Instances'])
join=n('GeometryNodeJoinGeometry','Join display skirt, skin and embedded grains')
w(join.inputs['Geometry'],skirt);w(join.inputs['Geometry'],capgeo);w(join.inputs['Geometry'],real.outputs['Geometry']);w(go.inputs[0],join.outputs[0])
# Neat editable nodes; graph is separate and can be disabled for exact model inspection.
for j,q in enumerate(nodes):q.location=((j%8)*260,-(j//8)*240);q.width=210
mod=ob.modifiers.new('R3 display skin — live actual core sampler','NODES');mod.node_group=g
s['R3 finish scope']='Display-only granular top skin and curved contact skirt on existing basins, sampled from evaluated native output; no change to core inputs, physics or evaluated 351-point geometry.'
s.frame_set(1);bpy.context.preferences.filepaths.save_version=0;out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
print('R3 saved',out,'display seed verts',len(vertices),'skirt quads',len(quads),'scene objects',len(s.objects),'nodes',len(g.nodes),flush=True)



