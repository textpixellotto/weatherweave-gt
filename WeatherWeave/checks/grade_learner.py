"""Check that the student preserved the fixed input layout, then grade actual saved output without writing Python cache files."""
import bpy,hashlib,json,runpy,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
# Teacher-controlled reference file: a layout fingerprint, calculated from the reference file's source mesh.
expected='efb285b022ede3be4614691a597e0cd63c4618207e541852154b01ffe7a612c8'
def verify_input():
 field=bpy.data.objects.get('Precipitation Field')
 if not field or field.type!='MESH': return False,'missing source seed mesh'
 mesh=field.data;ids=mesh.attributes.get('wx_seed')
 if not ids or ids.domain!='POINT' or len(mesh.vertices)!=192 or len(ids.data)!=192:return False,'missing 192 original source points/IDs'
 rows=sorted((a.value,tuple(map(float,mesh.vertices[j].co))) for j,a in enumerate(ids.data))
 h=hashlib.sha256(b''.join(struct.pack('<i3f',i,*pos) for i,pos in rows)).hexdigest()
 ident=all(abs(field.matrix_world[r][c]-float(r==c))<1e-7 for r in range(4) for c in range(4))
 return h==expected and ident,{'original_layout_sha256':expected,'observed_layout_sha256':h,'original_object_transform':ident}
ok,detail=verify_input()
if not ok:
 if '--json' in sys.argv:
  p=Path(sys.argv[sys.argv.index('--json')+1]);p.parent.mkdir(parents=True,exist_ok=True)
  p.write_text(json.dumps({'status':'FAIL','stage':'fixed-input-layout-precondition','observation':detail},indent=2)+'\n','utf8')
 raise RuntimeError('Fixed input layout changed: '+str(detail))
print('FIXED INPUT LAYOUT PASS',expected)
runpy.run_path(str(Path(__file__).resolve().with_name('verify_learner.py')),run_name='__main__')
