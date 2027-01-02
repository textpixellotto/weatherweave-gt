"""Compare native source inputs and weather GN structure between two fresh opens.
Run on each .blend, with -- output.json. Compare produced "invariants" dictionaries.
Existing independent numeric validators execute separately.
"""
import bpy,sys,json,hashlib
from pathlib import Path
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
s=bpy.context.scene
out={"version":bpy.app.version_string,"file":Path(bpy.data.filepath).name,"invariants":{}}
inv=out['invariants']; inv['timeline']=[s.frame_start,s.frame_end,s.render.fps,s.render.fps_base]
for name in ('Precipitation Field','WX Catchment State','WX Runoff Ribbons'):
    o=s.objects[name];m=o.data
    attrs={}
    for a in m.attributes:
        if a.name.startswith('wx_'):
            attrs[a.name]={"type":a.data_type,"domain":a.domain,"values":[getattr(x,'value',None) for x in a.data]}
    inv[name]={"vertices":[list(v.co) for v in m.vertices],"polygons":[list(p.vertices) for p in m.polygons],"attrs":attrs,
      "transform":[list(row) for row in o.matrix_world],"modifiers":[[mod.name,mod.type,mod.show_render,mod.show_viewport,mod.node_group.name if mod.type=='NODES' else None] for mod in o.modifiers]}
for n in bpy.data.node_groups:
    if n.type!='GEOMETRY':continue
    inv[n.name]={"nodes":[[nd.name,nd.bl_idname] for nd in n.nodes],"links":[[link.from_node.name,link.from_socket.identifier,link.to_node.name,link.to_socket.identifier] for link in n.links]}
ctrl=s.objects['Forecast Dial'];inv['native_controls']={k:ctrl[k] for k in ('Wind Drift','Density')}
inv['driven_snow_samples']=[]
for f in (1,31,61,91,121,151,181):
    s.frame_set(f);inv['driven_snow_samples'].append([f,ctrl['Snow Mix']])
out['invariant_digest']=digest(inv)
Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf-8')
