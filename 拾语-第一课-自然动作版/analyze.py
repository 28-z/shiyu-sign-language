import bpy,numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from lib import *
def measure(w,version,sc):
 rigs=[bpy.data.objects[i] for i in ('拾语 · 手指骨架','拾语 · 手指骨架.001')]
 trajectories=[]
 for fr in range(1,sc.frame_end+1):
  sc.frame_set(fr)
  hands=[]
  for rig in rigs:
   b=rig.pose.bones
   hands.append([tuple(rig.matrix_world@p) for p in [b['wrist.R'].head]+[b['finger%d-3.R'%j].tail for j in range(1,6)]+[b['lowerarm01.R'].head]])
  trajectories.append(hands)
 P=np.array(trajectories)
 np.save(D/'work'/(w+version),P)
 V=np.linalg.norm(np.diff(P[:,0,1:6],axis=0),axis=2)
 J=np.linalg.norm(np.diff(P[:,0,1:6],n=3,axis=0),axis=2)
 print('MEASURE',w,version,'v,frame',round(V.max(),2),int(V.max(1).argmax()+2),'jerk',round(np.sqrt(np.mean(J**2)),4),'stop',np.sum(V.max(1)<.002),'wristRest',np.sum(np.linalg.norm(np.diff(P[:,0,0],axis=0),axis=1)<.001),flush=True)
if __name__=='__main__':
 for w in words:
  bpy.ops.wm.open_mainfile(filepath=str(old(w,'blend')),load_ui=False)
  measure(w,'原',bpy.context.scene)
