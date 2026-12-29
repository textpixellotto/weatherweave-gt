"""Read the persisted file in fresh disabled-autoexec Blender; do not mutate the reference."""
import bpy,sys,hashlib,json
from pathlib import Path
assert bpy.app.background and '--disable-autoexec' in sys.argv
assert not bpy.context.preferences.filepaths.use_scripts_auto_execute
p=Path(bpy.data.filepath)
h=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
before=h(p);s=bpy.context.scene
mats=sorted((m.name,m.users) for m in bpy.data.materials)
out={'scene_filename':p.name,'file_sha256':before,'blender_version':bpy.app.version_string,'fresh_saved_file_reopen':True,
     'scene_objects':len(s.objects),'all_objects':len(bpy.data.objects),'editable_local_scene_objects':sum(o.library is None and o.is_editable for o in s.objects),
     'objects_by_type':{t:sum(o.type==t for o in s.objects) for t in sorted({o.type for o in s.objects})},
     'materials_on_disk':len(mats),'materials':[{'name':n,'users':u} for n,u in mats],
     'node_groups':len(bpy.data.node_groups),'node_groups_kind':[{'name':n.name,'type':n.bl_idname,'nodes':len(n.nodes),'links':len(n.links)} for n in sorted(bpy.data.node_groups,key=lambda n:n.name)],
     'images':len(bpy.data.images),'libraries':len(bpy.data.libraries),'timeline':[s.frame_start,s.frame_end],'fps':s.render.fps,'source_unchanged':before==h(p)}
dst=Path(sys.argv[sys.argv.index('--')+1]);assert dst.resolve()!=p.resolve()
dst.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n','utf-8')
print('PERSISTED',out['scene_objects'],out['editable_local_scene_objects'],out['materials_on_disk'],out['node_groups'],out['images'],out['libraries'])
