"""Render requested range of actual scene frames to a separate directory."""
import bpy,sys,argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("out",type=Path);p.add_argument("--from-frame",type=int,default=1);p.add_argument("--to-frame",type=int,default=180);p.add_argument("--percentage",type=int,default=100);p.add_argument("--samples",type=int,default=12);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
s=bpy.context.scene;a.out.mkdir(parents=True,exist_ok=True)
if not (1 <= a.from_frame <= a.to_frame <= 181 and 1<=a.percentage<=100 and 1<=a.samples<=1024): raise ValueError("Illegal range")
s.render.image_settings.file_format='PNG';s.render.resolution_percentage=a.percentage;s.cycles.samples=a.samples
s.render.use_stamp=False
for f in range(a.from_frame,a.to_frame+1):
    s.frame_set(f);s.render.filepath=str(a.out/("frame-%04d.png"%f));bpy.ops.render.render(write_still=True)
print("RENDERED",a.from_frame,a.to_frame,s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)
