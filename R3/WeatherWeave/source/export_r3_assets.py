"""Package independent R3 asset collection without duplicating the R2 core.
Append or link to existing R2 scene and reconnect node 'Read exact live 351-point core output'
Object input to WX Catchment State, or run polish_snow_r3.py for automatic setup.
"""
import bpy,sys
from pathlib import Path
col=bpy.data.collections['08 · DISPLAY-ONLY SNOW FINISH / R3']
g=bpy.data.node_groups['R3 / Display-only live snow finish']
o=next(n for n in g.nodes if n.bl_idname=='GeometryNodeObjectInfo')
target=o.inputs['Object'].default_value
assert target.name=='WX Catchment State'
o.inputs['Object'].default_value=None
p=Path(sys.argv[sys.argv.index('--')+1]);assert not p.exists()
bpy.data.libraries.write(str(p),{col},fake_user=True,compress=True)
o.inputs['Object'].default_value=target
print('R3 original asset collection written without unchanged scientific core',p)
