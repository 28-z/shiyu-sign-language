from pathlib import Path
import wave,json
import numpy as np
root=Path(__file__).resolve().parent
source={'不客气':([0,16,35],[17,47,83]),'没关系':([0,20,41],[18,40,62]),'我':([0],[26]),'你':([0],[26]),'认识':([0,18],[22,49]),'高兴':([0,19],[21,48]),'回家':([0,20],[18,52]),'想你':([0,21],[20,65]),'爱你':([0,21],[20,58]),'晚安':([0,18],[20,53]),'早上好':([0,19,41],[17,37,60])}
def expand(x,f):
    hop=365; window=hop*2; off=175
    length=int(len(x)*f)
    x=np.pad(x,(0,window+off))
    out=np.zeros(length+window);out[:window]=x[:window]
    w=.5-.5*np.cos(np.linspace(0,np.pi,hop))
    for j in range(hop,length,hop):
        i=round(j/f);l=max(0,i-off)
        z=x[l:i+off+hop]
        prior=out[j:j+hop]
        n=np.correlate(z,prior,'valid')
        norm=np.sqrt(np.correlate(z**2,np.ones(hop),'valid')*np.sum(prior**2)+1)
        best=l+np.argmax(n/norm-.06*((np.arange(len(n))+l-i)/off)**2)
        out[j:j+hop]=(1-w)*prior+w*x[best:best+hop]
        out[j+hop:j+window]=x[best+hop:best+window]
    out=out[:length];out[:36]*=np.linspace(0,1,36);out[-160:]*=np.linspace(1,0,160)
    return out
timings={}
for w,(pos,starts) in source.items():
    a=np.frombuffer(Path('/private/tmp/tts'+w+'.aiff').read_bytes()[4096:],dtype='>i2').astype(float)
    frames=126 if w=='不客气' else 108
    signal=np.zeros(frames*735)
    times=[]
    for j,(start,syl) in enumerate(zip(starts,w)):
        beg=max(0,pos[j]*735-300); end=pos[j+1]*735-300 if j+1<len(pos) else len(a)
        x=a[beg:end]
        ix=np.where(abs(x)>250)[0]
        x=x[max(0,ix[0]-270):ix[-1]+500]
        d=expand(x,max(1.05,min(1.68,735*(18 if len(w)==1 else 14)/len(x))))
        signal[start*735:start*735+len(d)]=d
        idx=np.where(abs(d)>680)[0];times.append([start,round(start+idx[-1]/735,2)])
    with wave.open(str(root/(w+'.wav')),'wb') as fp:
        fp.setparams((1,2,22050,len(signal),'NONE',''));fp.writeframes((signal*27500/abs(signal).max()).astype('<i2').tobytes())
    print(w,times);timings[w]=times
(root/'语音时序.json').write_text(json.dumps(timings,ensure_ascii=False))
