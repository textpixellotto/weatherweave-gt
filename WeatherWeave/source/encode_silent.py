"""Pack the actual 1..180 original render frames, no audio, using Blender VSE."""
import argparse,bpy,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("frames",type=Path);p.add_argument("output",type=Path);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
frames=[a.frames/("frame-%04d.png"%i) for i in range(1,181)]
if not all(f.is_file() for f in frames): raise ValueError("Need all 180 real PNGs")
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;seq=s.sequence_editor_create();ss=seq.strips
strip=ss.new_image("Original rendered frames",str(frames[0]),channel=1,frame_start=1)
for f in frames[1:]: strip.elements.append(f.name)
strip.frame_final_duration=180;s.frame_start=1;s.frame_end=180;s.render.fps=30;s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100;s.view_settings.view_transform='Standard'
s.render.filepath=str(a.output.resolve());s.render.image_settings.file_format='FFMPEG';s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='HIGH';s.render.ffmpeg.audio_codec='NONE';s.render.use_sequencer=True
bpy.ops.render.render(animation=True)
if not a.output.is_file(): raise RuntimeError("No output")
print("ENCODED",len(strip.elements),s.frame_end,s.render.fps,a.output.stat().st_size,"H264","NO SOUND")
