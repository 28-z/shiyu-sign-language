from lib import *
import json,hashlib,struct,re
def aud(path):
 raw=path.read_bytes()
 def boxes(start,end):
  while start+8<=end:
   size,tag=struct.unpack_from('>I4s',raw,start)
   if size<8:raise ValueError((start,tag))
   yield tag,(start+8,start+size)
   start+=size
 def child(region,tag):return next((pair for t,pair in boxes(*region) if t==tag),None)
 for tag,track in boxes(*child((0,len(raw)),b'moov')):
  if tag!=b'trak':continue
  mdia=child(track,b'mdia')
  typ=child(mdia,b'hdlr')[0]
  if raw[typ+8:typ+12]!=b'soun':continue
  stbl=child(child(mdia,b'minf'),b'stbl')
  def table(tag):
   i,j=child(stbl,tag)
   return struct.unpack('>'+str((j-i)//4-1)+'I',raw[i+4:j])
  offsets=table(b'stco')[1:];lengths=table(b'stsz')[2:]
  runs=table(b'stsc')[1:];idx=0;run=0;chk=hashlib.sha256()
  for ix,off in enumerate(offsets,1):
   if run+3<len(runs) and runs[run+3]==ix:run+=3
   for _ in range(runs[run+1]):
    length=lengths[idx];idx+=1
    chk.update(raw[off:off+length]);off+=length
  assert idx==len(lengths) and idx>20
  return chk.digest()
 raise ValueError(path)
ok=[]
for w in words:
 p=new(w,'mp4')
 if not (Path('/private/tmp/syflowqa')/(w+'.txt')).exists():continue
 if aud(old(w,'mp4'))==aud(p):ok.append(w)
 else:print('different',w)
print('same audio',len(ok))
