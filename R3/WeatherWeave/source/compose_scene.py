"""Compose visual and ground modules into original Weather Weave scene."""
import importlib.util,sys,pathlib,bpy
from pathlib import Path
sys.dont_write_bytecode=True
args=sys.argv[sys.argv.index("--")+1:]; modules=Path(args[0]).resolve(); out=Path(args[1]).resolve()
def load(name):
    spec=importlib.util.spec_from_file_location(name,str(modules/(name+'.py')))
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
if not bpy.data.objects.get("Forecast Dial"): raise RuntimeError("First open the generated base scene")
bpy.context.preferences.filepaths.save_version=0
load('ground_response').install(scene=bpy.context.scene)
visual=load('station_detail').build_visual(tune_camera=True)
s=bpy.context.scene;s.frame_set(1);s.render.filepath="//render/frame-"; s.render.use_stamp=False; s.render.fps=30;s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
for screen in bpy.data.screens:
    for area in screen.areas:
        for sp in area.spaces:
            if sp.type=='FILE_BROWSER':
                params=getattr(sp,'params',None)
                if params:
                    try: params.directory=b'/'*998; params.directory=b'//'
                    except (TypeError,AttributeError): pass
for tx in bpy.data.texts:
    if tx.filepath: tx.filepath=""
for img in bpy.data.images:
    if img.source=='FILE' and not img.packed_file: raise RuntimeError("Unexpected unembedded image")
if len(bpy.data.libraries): raise RuntimeError('Unexpected library')
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False)
print("FROZEN SCENE",len(s.objects),"objects",len(bpy.data.materials),"materials",len(bpy.data.node_groups),"node-groups",len(bpy.data.images),"image-data",len(bpy.data.libraries),"external libraries")
