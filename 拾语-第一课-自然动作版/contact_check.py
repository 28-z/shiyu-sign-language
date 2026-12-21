import json,sys,bpy,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from lib import *
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
tasks={'爱你':('hands',range(33,90)),'没关系':('hands',list(range(20,69))+list(range(91,141))),'回家':('hands',range(98,166,2)),'认识':('hands',[55,61,65,110,117]),'想你':('face',range(86,118)),'早上好':('face',range(37,95)),'不客气':('face',range(181,218)),'吃饭':('face',list(range(51,77,2))+list(range(111,141,2))),'我':('shirt',range(56,90)),'对不起':('face',range(35,70))}
names={'hands':'拾语 · 手与前臂.001','face':'面部 · 眼睑、眉弓、颌骨和唇形','shirt':'针织上衣 · 领口与衣褶'}
def read(w,version):
 typ,frames=tasks[w]
 bpy.ops.wm.open_mainfile(filepath=str((old if version=='原' else new)(w,'blend')),load_ui=False)
 sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
 def geo(n):
  obj=bpy.data.objects[n].evaluated_get(dg)
  m=obj.matrix_world
  vv=[m@p.co for p in obj.data.vertices]
  faces=[p.vertices[:] for p in obj.data.polygons]
  return BVHTree.FromPolygons(vv,faces),vv,faces
 overlap=[];stats=[]
 for fr in frames:
  sc.frame_set(fr)
  a,av,af=geo('拾语 · 手与前臂')
  b,bv,bf=geo(names[typ])
  hits=a.overlap(b);depth=0.
  if hits:
   V={vi for k,_ in hits for vi in af[k]}
   for j in V:
    p=av[j]
    h,n,_,d=b.find_nearest(p)
    if n.dot(p-h)*(-1 if typ=='hands' else 1)<0:depth=max(depth,d)
   if w=='我' and all(av[i].y<-18 for i in V):continue
   overlap.append([fr,len(hits),round(depth,4)])
  stats.append([fr,len(hits),depth])
 print('BVT',w,version,len(overlap),'max',max(overlap,key=lambda t:t[2],default=[]),'first',overlap[:2],flush=True)
 (D/'work'/(w+version+'交界.json')).write_text(json.dumps(stats))
 offs=sc.get('fit_offsets_cm',sc.get('contact_fit_cm','{}'))
 (D/'work'/(w+version+'贴合.json')).write_text(offs)
for w in sys.argv[sys.argv.index('--')+1:]:
 read(w.rstrip('原'),'原' if w.endswith('原') else '新')
