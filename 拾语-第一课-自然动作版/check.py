import numpy as np
from lib import *
def stat(w,phase):
 p=np.load(D/'work'/(w+phase+'.npy'))
 q=p[:,0,1:6]
 v=np.linalg.norm(np.diff(q,axis=0),axis=2)
 j=np.linalg.norm(np.diff(q,n=3,axis=0),axis=2)
 peak=int(np.argmax(j.max(1)))+2
 jmean=np.sqrt((j**2).mean())
 stop=np.count_nonzero(v.max(1)<.002)
 return v.max(),jmean,stop,peak,np.max(j),p
def report():
 before=[];after=[]
 for w in words:
  if not (D/'work'/(w+'新.npy')).exists():continue
  a=stat(w,'原');b=stat(w,'新')
  before.append(a[:3]);after.append(b[:3])
  print(w,'peak',round(a[0],2),round(b[0],2),'jerk',round(100*(b[1]/a[1]-1)),'stop',a[2],b[2],'max',b[3],round(b[4],3),'diff',round(np.max(np.linalg.norm(a[5][:,0,:6]-b[5][:,0,:6],axis=2)),2))
 print('Total',len(before),np.sum(before,axis=0),np.sum(after,axis=0))
if __name__=='__main__':report()
