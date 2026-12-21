"""Time in 30 Hz source ticks. World-space offsets in centimetres.
Use one coherent timing curve for coupled digits, wrists and contact pairs."""
import numpy as np
from math import sin,cos,pi,exp

def smooth(t):
 x=np.clip(t,0.,1.)
 return x*x*x*(10+x*(6*x-15))
def gauss(y,s):
 r=round(s*7);g=np.exp(-.5*(np.arange(-r,r+1)/(2*s))**2);g/=g.sum()
 p=np.pad(y,((r,r),(0,0)),mode='edge')
 return np.stack([np.convolve(col,g,'valid') for col in p.T],1)
def pulse(t,at,width):
 return np.exp(-.5*((t-at)/width)**2)

# Beat times differ slightly on the two strokes. The forehead and face
# contacts keep their original sound cues and their own depth fitting.
beats={
 '高兴':[(0,0),(14,16),(28,28),(31,32),(43,42),(57,56),(63,64),(85,82),(106,99)],
 '认识':[(0,0),(16,18),(29,30),(32,34),(44,44),(58,57),(66,67),(87,81),(106,98)],
 '你':[(0,0),(18,18),(32,32),(45,48),(70,65),(103,88)],
 '我':[(0,0),(24,24),(33,33),(40,40),(55,52),(74,76),(104,94)],
 '你好':[(0,0),(25,26),(31,31),(44,43),(61,60),(65,63),(108,108)],
 '谢谢':[(0,0),(20,18),(23,23),(33,33),(46,44),(52,53),(62,63),(77,75),(108,108)],
 '再见':[(0,0),(22,23.5),(34,34),(48,47.5),(59.5,58),(72,70),(82,81.5),(108,108)],
 '回家':[(0,0),(13,15),(17,19),(35,34),(38,39),(57,57),(73,75),(105,102)],
 '早上好':[(0,0),(24,24),(43,43),(46,47),(66,64),(77,80),(105,100)],
 '想你':[(0,0),(17,19),(36,39),(50,50),(53,53),(69,69),(79,80),(106,101)],
 '爱你':[(0,0),(20,20),(26,26),(41,41),(62,61),(74,76),(105,98)],
 '晚安':[(0,0),(16,18),(22,23),(35,35),(40,41),(55,54),(57,58),(71,70),(79,79),(105,99)],
 '不客气':[(0,0),(14,15),(33,35),(46,46),(69,69),(84,87),(96,96),(104,104),(125,121)],
 '没关系':[(0,0),(13,14),(20,20),(24,26),(39,39),(42,43),(50,50),(56,56),(59,60),(75,74),(80,80),(105,99)],
 '对不起':[(0,0),(23,23),(30,30),(52,52),(73,73),(83,80.5),(105,91)],
 '吃饭':[(0,0),(21,22),(33,33),(47,46),(62,63),(76,74),(104,96)]
}
# Poses at which handshape encodes contact. Close the timing offset
# gradually on either side. No random noise or frame blending.
anchors={
 '我':[(32,41)],'没关系':[(14,26),(50,61)],'回家':[(57,73)],
 '想你':[(49,53)],'爱你':[(20,41)],'不客气':[(96,104)],'早上好':[(24,42)],
 '对不起':[(22,30),(51,53),(62,63),(72,74)],'吃饭':[(31,35),(60,64)],
 '晚安':[(34,41)],'你好':[(64,108)]
}
# Arc controls: time, falloff, sideways, lift, approach, wrist bank, tilt, roll
arcs={
 '高兴':[(8,5,-.85,-.3,.7,-3,3,0),(21,4,-1.15,.2,1.4,-3,1,0),(30,5,.60,.44,.32,1,1,1),(37,4,1.18,0,-1,2,-3,1),(45,5,-.62,.48,.1,1,0,-1),(51,5,-.89,.13,1.02,-3,1,0),(60,6,.62,-.42,.2,1,0,-1),(74,7,1.18,.24,-1.1,2,-3,0),(90,7,-.7,-.9,-.4,1,-1,4)],
 '认识':[(9,5,-.65,.24,1.21,3,0,0),(22,4,-.46,1.05,.64,-1,3,-2),(31,4,.30,.25,-.44,1,-1,0),(38,4,.12,-.68,.45,2,0,1),(45,4,1.0,.2,.39,0,1,0),(52,4,-.62,.67,1.08,-1.4,1,0),(62,5,.12,-.05,-.27,0,-2,2),(82,9,-1.95,-.47,1.30,2.2,4,0)],
 '你':[(11,6,-1.38,.34,.48,-3,1,2),(24,5,-.34,1,1,-1.8,0,0),(32,6,.55,.25,.64,1,0,-1),(46,7,.22,-.28,-.27,1.2,-1,1),(68,10,-1.25,.18,1.22,-3,3,5),(91,7,.47,-.85,-.25,2,-3,-1)],
 '我':[(12,6,-1.72,.44,1.44,-3,0,-3),(23,4,-.42,.55,1,-1,1,0),(47,4,.42,.22,.8,1,2,1),(62,8,-1.03,-.43,.85,-3,2,-2),(88,8,-.62,-.35,-.65,1,-2,1)],
 '你好':[(12,6,-1.08,.52,1.3,-2,1,0),(26,5,.36,.26,.58,1,-1,0),(38,5,-.41,-.45,.94,2,2,1),(47,5,-1.28,-.95,.36,-4,2,2),(56,4,-.36,.37,.24,-1,0,1)],
 '谢谢':[(9,5,-.79,.43,.64,-3,1,-2),(22,5,.14,.45,.22,-1,0,-1),(34,4,.4,-.47,.29,1.6,0,1),(46,6,-.16,.30,-.14,-1.1,0,-1),(54,5,.06,.09,.23,0,0,1),(64,4,.26,-.35,.37,1.35,0,0),(78,6,-.26,.17,-.17,-.85,0,-1),(99,12,-.6,-.74,-.62,-1.5,1,2)],
 '再见':[(10,5,-1.5,.3,1.6,-3,0,1),(23,4,-.45,.22,.7,0,1,0),(30,4,0,.68,-.4,1,1,1),(41,4,.23,.81,.5,-1,0,-1),(54,4,-.21,.70,-.67,0,1,2),(65,4,.17,.65,.43,1,-1,-1),(78,4,.22,.39,-.3,0,1,0),(96,8,.48,-.32,-.16,1,-1,-1)],
 '回家':[(9,5,-.84,.55,.6,2,1,1),(24,5,-1.5,.06,2.02,-2,3,1),(34,5,-.46,.56,.07,-2,-2,-1),(45,5,.46,-.32,1.4,3,4,2),(88,7,-2.23,.08,.77,-4,3,-3)],
 '想你':[(9,4,-.96,1.04,1.52,-3,-1,0),(23,4,.35,.4,.15,-2,0,1),(31,4,-.3,-.32,.2,1,0,-1),(42,3,-.86,.52,1.48,1,3,2),(61,4,-1.8,.27,2.46,-2,4,3),(72,5,.28,.12,.65,0,-1,0),(92,7,-1.32,.39,.68,-3,2,3)],
 '不客气':[(10,4,-1.31,.33,1.37,-3,2,2),(23,4,-.22,.72,.5,0,0,0),(31,3,.11,.48,.4,-1,0,1),(39,4,-1.2,-.5,1.55,-3,0,2),(57,5,.45,.14,.18,1,2,0),(77,5,-1.68,.35,1.35,-3,1,-2),(87,4,-.27,-.21,.84,0,0,1),(113,5,-1.84,.65,1.68,-2,3,2)],
 '没关系':[(8,3,-.35,.5,1.2,-2,0,3),(33,4,.24,.89,1.06,-2,3,0),(40,4,-.52,-.08,.14,1,-1,-1),(46,3,-.46,-.64,.5,1,2,1),(68,4,-.43,.74,1.26,-1,1,-1),(78,5,.47,-.26,.24,2,-1,2),(93,7,-1.4,-.48,.52,1,1,-1)],
 '早上好':[(10,6,-1.59,.27,1.32,-3,2,-2),(50,4,-1.41,-.34,1.71,-3,2,0),(61,5,-.55,-.85,1.1,-2,1,-2),(69,5,.35,.21,-.21,1,0,-1),(92,7,-1.48,-.31,1.21,-2,3,3)],
 '爱你':[(9,5,-1.1,1,1,0,2,2),(50,4,-1.32,.59,1.49,-4,2,-2),(63,5,.29,.39,.51,1,0,1),(90,7,-1.63,-.08,1.36,-3,2,4)],
 '晚安':[(9,5,-1.68,.13,1.18,-3,1,-1),(23,6,.46,.23,0,1,0,1),(48,4,-1.35,-.3,1.44,-4,1,-2),(56,4,.5,.28,0,1,0,0),(65,5,.36,.25,.81,1,1,0),(76,6,-.33,-.07,-.52,1,-1,0),(94,8,-1.41,-.74,1.04,1,4,1)],
 '对不起':[(10,4,-1.28,-.3,1.21,-3,0,-1),(37,4,-1.34,.15,1.55,-2,3,0),(46,3,.25,.54,1,1,1,0),(88,8,-2.2,-.14,1.07,-1,2,-3)],
 '吃饭':[(9,5,-1.29,.28,1.22,-2,2,0),(24,4,-.19,.37,.01,-1,0,0),(41,4,.27,-.36,0,1,0,0),(48,4,-.6,-.56,.32,0,1,1),(55,4,-.47,.33,.05,-1,0,0),(84,6,-1.1,-.3,1.4,1,2,2)]
}

def curves(w,n,left,src):
 t=np.arange(2*n+1)/2
 two=w in ('高兴','认识','爱你','不客气','没关系','回家')
 other=left and not two
 bt=np.array(beats[w])
 x=gauss(np.interp(t,*bt.T)[:,None],2.1)[:,0]
 original=np.array([src(u) for u in t])
 a=np.array([src(u) for u in x])
 sig={'再见':1.6,'吃饭':1.45,'对不起':1.93,'没关系':1.5,'不客气':1.65,'谢谢':1.22,'回家':2.25,'想你':1.95}.get(w,2.05)
 f=gauss(a,sig)
 # allow shoulders, fingers and wrist rotation to settle in sequence
 delay=np.zeros(f.shape[1])
 delay[20:23]=[.74,.6,.51]
 delay[26]=1.06
 if w=='再见':delay[26]=.44
 for i in range(4):
  onset=[-.77,-.26,.17,.58][i]
  delay[4+i*4:8+i*4]=[onset-.33,onset+.1,onset+.53,onset-.20]
 delay[:4]=[-.36,.05,.56,.32]
 if len(delay)>27:delay[27:]=np.repeat([-.37,.27,.72],3)
 if w in ('谢谢','你好'):delay[:4]=[-.32,.05,.48,.25]
 if left and two:delay+=.84
 for j,dt in enumerate(delay):f[:,j]=np.interp(t-dt,t,f[:,j])
 # Preserve the path through the precise teaching targets.
 free=np.ones(len(t))
 for lo,hi in anchors.get(w,[]):
  if other:continue
  margin=5 if w in ('没关系','吃饭','对不起') else 7.25
  free=np.minimum(free,smooth(np.maximum(lo-t,t-hi)/margin))
 if w=='没关系':
  # Both index fingers follow one shared path as their rings interlock.
  coupled=gauss(a,.94)
  lock=np.zeros(len(t))
  for lo,hi in [(13,27),(48,62)]:lock=np.maximum(lock,1-smooth(np.maximum(lo-t,t-hi)/6.5))
  f=f*(1-lock[:,None])+lock[:,None]*coupled
  free=1-lock
 else:
  raw=original if w not in ('想你','回家','吃饭','晚安') else a
  if w in ('对不起','吃饭','爱你','想你','早上好','不客气','我','晚安','回家'):raw=gauss(raw,1.17 if w in ("想你","晚安","我","对不起","早上好") else .78)
  f=free[:,None]*f+(1-free[:,None])*raw
 d=np.zeros((len(t),6))
 if other:
  # The passive hand rests on the abdomen and follows one breath.
  d[:,0]=-.31*pulse(t,34,19)+.23*pulse(t,78,20)
  d[:,1]=.56*pulse(t,39,21)-.32*pulse(t,91,17)
  d[:,2]=.23*pulse(t,47,21)
  d[:,3]=-.85*pulse(t,36,20)+.44*pulse(t,85,16)
  for i in range(4):f[:,i*4+4]+=((i+1)*.39)*pulse(t,63+2*i,20)
 else:
  for c,r,*p in arcs[w]:
   if left and w in ('爱你','不客气','回家') and c<45:continue
   if left and w=='不客气' and c>69:continue
   if left and w=='爱你' and c>51:continue
   d+=np.outer(pulse(t,c+int(left),r),p)*(.74 if left else 1)
  if left:
   d[:,1]+=.35*pulse(t,22,14)-.58*pulse(t,52,12)+.39*pulse(t,83,11)
   d[:,0]+=.47*pulse(t,22,16)-.15*pulse(t,51,18)
   d[:,3]+=1.33*pulse(t,29,17)-1.1*pulse(t,76,22)
  else:
   d[:,1]+=.23*pulse(t,33,14)-.18*pulse(t,68,14)
  if w not in ('你好','谢谢','再见'):
   d[:,1]-=.4*pulse(t,n-3,8.5)
   d[:,0]+=.29*pulse(t,n,8.)
  # Relaxed finger pads continue to flex a little as the wrist slows.
  if w in ('再见','高兴','我','你','认识','想你','爱你','不客气','晚安','早上好','回家'):
   for i in range(4):
    j=4+i*4
    phase=(1.45+i*.64)
    settle=np.interp(t-phase,t,np.gradient(f[:,25],.5)/9.5)
    angle=np.clip(-settle*1.05,-2.35,2.35)
    f[:,j]+=angle*free*min(1,(i+1)*.35)
    f[:,j+1]+=angle*free*.42
  d*=free[:,None]
 # Additional recovery for the second lift, no independent digit noise.
 for c,j,scale in zip(range(6),(24,25,23,26,20,22),(9.5,9.5,8,1,1,1)):
  f[:,j]+=d[:,c]*scale
 if w=='回家':
  f[:,25]+=9.5*(.37*pulse(t,57,6)-.35*pulse(t,74,7))
  f[:,23]+=8*(.33*pulse(t,57,8)-.15*pulse(t,70,6))
 if w in ('我','想你','不客气','爱你','回家','晚安','早上好','对不起','吃饭','没关系'):
  # Keep the endpoints at rest while approaching the first gesture.
  f=gauss(f,1.0 if w!='没关系' else .65)
 return f

def envelope(offset,word):
 """Lowest-curvature nonpenetrating contact trajectory.
 Solve a small banded quadratic with bounds on contact frames only.
 Units of constraint, gap and resulting translation are centimetres.
 """
 start=min(offset)-14
 end=max(offset)+14
 if word=='爱你':
  offset.update({36:.09,37:.13,38:.16,39:.16,40:.095,84:.025,85:.02})
 grid=np.arange(start,end+1)
 raw=np.array([offset.get(int(i),0.) for i in grid])
 bound=np.array([i in offset for i in grid])
 weights=np.where(bound,1.,.08)
 eye=np.eye(len(grid))
 d2=np.diff(eye,n=2,axis=0);d3=np.diff(eye,n=3,axis=0)
 fidelity=np.diag(weights); rho=3.
 K=fidelity+23*d2.T@d2+85*d3.T@d3+rho*eye
 solve=np.linalg.inv(K)
 target=fidelity@raw
 z=raw.copy();mult=np.zeros_like(z)
 for i in range(128):
  fit=solve@(target+rho*(z-mult))
  z=fit+mult;z[bound]=np.maximum(z[bound],raw[bound])
  z[:3]=0;z[-3:]=0
  mult+=fit-z
 return {int(f):float(v) for f,v in zip(grid,z)}
