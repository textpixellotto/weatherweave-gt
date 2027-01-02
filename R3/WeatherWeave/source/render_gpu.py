"""Render continuous R2 frames from native 4.5.x scene with user-authorized GPU.
Does not edit the .blend saved on disk. Outputs PNGs in the separate new directory.
"""
import bpy,sys,argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--first',type=int,default=1);p.add_argument('--last',type=int,default=180);p.add_argument('--samples',type=int,default=16);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.version[:2]==(4,5)
prefs=bpy.context.preferences.addons['cycles'].preferences
gpu=False
for backend in ('OPTIX','CUDA'):
    try:
        prefs.compute_device_type=backend;prefs.get_devices()
        active=[]
        for d in prefs.devices:
            d.use=d.type==backend
            if d.use:active.append(d.name)
        if active:gpu=True;print('GPU backend',backend,active,flush=True);break
    except Exception as e:print(backend,e,flush=True)
if not gpu:raise RuntimeError('No enabled CUDA/OPTIX GPU; decline CPU fallback')
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='GPU';s.cycles.samples=a.samples;s.cycles.use_denoising=True;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.use_stamp=False
a.out.mkdir(parents=True,exist_ok=True)
assert 1<=a.first<=a.last<=180
for f in range(a.first,a.last+1):
    name=a.out/('frame-%04d.png'%f)
    if name.exists():raise RuntimeError('Refusing to overwrite '+str(name))
    s.frame_set(f);s.render.filepath=str(name);bpy.ops.render.render(write_still=True);print('R2 frame',f,name.stat().st_size,flush=True)
