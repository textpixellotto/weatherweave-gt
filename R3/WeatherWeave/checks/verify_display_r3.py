"""Read-only native display validation, separate from the scientific core checks."""
import bpy,sys,json,math
from pathlib import Path
s=bpy.context.scene;core=s.objects['WX Catchment State'];display=s.objects['R3 • Live sampled snow finish (display only)']
assert not core.hide_render and not core.hide_viewport and len(core.modifiers)==1
assert len(core.data.vertices)==351 and len(core.data.polygons)==288
assert len(display.data.vertices)==720 and len(display.data.polygons)==600
node=display.modifiers[0].node_group
assert node.name=='R3 / Display-only live snow finish'
assert any(n.bl_idname=='GeometryNodeObjectInfo' and n.inputs['Object'].default_value==core for n in node.nodes)
rows=[]
for frame in (1,31,61,91,121,151,181):
 s.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get()
 c=core.evaluated_get(dg);m=c.to_mesh();v=display.evaluated_get(dg);z=v.to_mesh()
 assert len(m.vertices)==351 and len(m.polygons)==288
 S=[a.value for a in m.attributes['wx_snowpack'].data];W=[a.value for a in m.attributes['wx_runoff'].data]
 assert all(math.isfinite(q) for p in z.vertices for q in p.co)
 attrs={k:z.attributes[k].data for k in ('r3_probe','r3_descent','r3_bias','r3_delta_xy','wx_snowpack','wx_runoff')}
 error=0.;contacts=0;skirt=0
 for i,p in enumerate(z.vertices):
  if attrs['r3_delta_xy'][i].vector.length<=1e-6:continue
  skirt+=1;j=attrs['r3_probe'][i].value;src=m.vertices[j].co;frac=attrs['r3_descent'][i].value
  delta=attrs['r3_delta_xy'][i].vector;b=attrs['r3_bias'][i].value
  want=(src.x+delta.x,src.y+delta.y,src.z-frac*(src.z-.244)+b*min(S[j]*3,1.))
  error=max(error,max(abs(a-b) for a,b in zip(p.co,want)),abs(attrs['wx_snowpack'][i].value-S[j]),abs(attrs['wx_runoff'][i].value-W[j]))
  if frac>.999:
   contacts+=1;assert abs(p.co.z-.244)<3e-6
 assert skirt>=716 and contacts==120 and error<3e-6,(skirt,contacts,error)
 mi=next(i for i,mat in enumerate(z.materials) if mat and mat.name.startswith('R3 • Powder snow clusters'))
 grain_faces=[p for p in z.polygons if p.material_index==mi]
 area=sum(p.area for p in grain_faces)
 if frame in (1,31):assert area<1e-7,(frame,area)
 if frame in (91,121,151):assert area>1e-4,(frame,area)
 rows.append({'frame':frame,'scientific_vertices':len(m.vertices),'display_vertices':len(z.vertices),'display_faces':len(z.polygons),'live_snowpack_min':min(S),'live_snowpack_max':max(S),'sampled_skirt_points':skirt,'verified_bottom_contacts':contacts,'max_native_sample_error':error,'display_grain_area':area,'grain_faces':len(grain_faces)})
 c.to_mesh_clear();v.to_mesh_clear()
assert len({x['grain_faces'] for x in rows})==1, 'fixed grain layout size changed'
p=Path(sys.argv[sys.argv.index('--')+1]);p.write_text(json.dumps({'display_only':True,'rows':rows,'pass':True},indent=2),encoding='utf8')
print('DISPLAY R3 PASS',rows)
