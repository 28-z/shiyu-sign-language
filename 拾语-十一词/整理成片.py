from pathlib import Path
import re, json, sys, base64, zipfile, hashlib
D=Path(__file__).resolve().parent
G={'本次新增':'我 你 认识 高兴 不客气 没关系 早上好 回家 想你 晚安 爱你'.split(),'初次见面':'你好 我 你 认识 高兴 再见'.split(),'日常礼貌用语':'你好 谢谢 不客气 对不起 没关系 再见'.split(),'亲友日常交流':'早上好 吃饭 回家 想你 晚安 爱你'.split()}
words=list(dict.fromkeys(w for g in list(G.values())[1:] for w in g))
new=G['本次新增']
assert len(words)==16 and len(new)==11
def path(w):
 if w in new:return D/(w+'-手语教学.mp4')
 if w in ('你好','谢谢'):return D.parent/'拾语-五指比例调整'/(w+'-手型调整版.mp4')
 return D.parent/'拾语-日常三词-优化版'/(w+'-手语教学.mp4')
def sub(w):return path(w).parent/(w+'-教学提示.srt')
def cues(w):
 return [[int(a)+int(b)/1000,c] for a,b,c in re.findall(r'00:00:(\d\d),(\d+) --> [^\n]+\n([^\n]+)',sub(w).read_text())]
# Coordinates are normalized percentages of the fixed teaching camera.
# Keys use the 30 Hz authoring clock. Hold the camera still during a gesture.
track={
'我':[[0,36,58,38]],
'你':[[0,35,60,37],[24,35,52,34],[58,35,52,34],[86,35,60,37]],
'认识':[[0,50,65,64],[16,50,58,67],[70,50,58,67],[98,50,65,64]],
'高兴':[[0,50,64,69]],
'不客气':[[0,31,57,45],[15,31,37,41],[34,31,37,41],[45,50,57,55],[70,50,57,55],[88,42,42,39],[105,42,42,39],[122,37,61,42]],
'没关系':[[0,50,65,63],[18,50,59,42],[26,50,59,42],[37,50,61,65],[44,50,61,65],[55,50,59,42],[60,50,59,42],[72,50,61,65],[103,50,65,64]],
'早上好':[[0,36,60,42],[19,41,43,46],[43,41,43,46],[62,37,56,36],[81,37,56,36],[102,36,61,40]],
'回家':[[0,49,62,64],[16,44,53,64],[30,38,40,71],[39,38,40,71],[58,50,51,48],[77,50,51,48],[102,50,64,64]],
'想你':[[0,33,59,41],[17,30,32,39],[39,30,32,39],[50,43,23,44],[54,43,23,44],[69,35,52,37],[83,35,52,37],[103,35,61,40]],
'晚安':[[0,34,59,40],[17,36,34,42],[41,36,34,42],[57,41,54,44],[75,41,65,44],[99,36,61,40]],
'爱你':[[0,50,65,61],[18,49,63,45],[43,49,63,45],[62,35,53,36],[76,35,53,36],[99,36,61,40]],
'你好':[[0,36,55,42]],'谢谢':[[0,37,55,35]],
'再见':[[0,27,34,54],[22,21,23,42],[82,21,23,42],[108,27,34,54]],
'对不起':[[0,35,34,49],[32,35,28,43],[52,36,52,41],[107,36,55,41]],
'吃饭':[[0,34,48,44]]
}
key={'我':[34,54],'你':[33,62],'认识':[30,44,57],'高兴':[28,42,56],'不客气':[20,53,65,87,100],'没关系':[21,39,57,74],'早上好':[24,41,65],'回家':[17,35,63],'想你':[23,34,51,71],'晚安':[18,37,55,72],'爱你':[20,28,41,66],'你好':[29,60,89],'谢谢':[30,45,60],'再见':[24,35,48],'对不起':[24,52,63,74],'吃饭':[23,33,48,59]}
demo='--test' in sys.argv
out=Path('/private/tmp/试看11.html') if demo else D/'拾语-第一课16词.html'
data={}
for w in words:
 if demo and w not in ('我','你','高兴','认识','你好','谢谢','再见','对不起','吃饭'):continue
 m=path(w).read_bytes()
 assert b'moov' in m and len(m)>300000
 c=cues(w)
 assert c[0][0]==0 and len(c)>1
 data[w]=dict(video=base64.b64encode(m).decode(),moves=c,track=track[w],marks=key[w],end=4.2 if w=='不客气' else 3.6)
template=(D/'对照页模板.txt').read_text()
out.write_text(template.replace('@@GROUPS@@',json.dumps(G,ensure_ascii=False)).replace('@@DATA@@',json.dumps(data,ensure_ascii=False,separators=(',',':'))))
print(out,out.stat().st_size)
if demo:sys.exit(0)
assert len({hashlib.sha256(path(w).read_bytes()).digest() for w in words})==16
for title,ws in [('本次新增11词',new),('第一课16词',words)]:
 z=D/('拾语-'+title+'-视频与字幕.zip')
 with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED) as arc:
  for i,w in enumerate(ws,1):
   stem=f'{i:02d}-{w}'
   arc.write(path(w),stem+'.mp4')
   arc.write(sub(w),stem+'.srt')
  arc.write(D/'动作依据与复核说明.md','动作依据与复核说明.md')
 with zipfile.ZipFile(z) as arc:
  assert not arc.testzip()
  assert len(arc.namelist())==len(ws)*2+1
  for i,w in enumerate(ws,1):
   for file in (path(w),sub(w)):
    assert arc.read(f'{i:02d}-{w}'+file.suffix)==file.read_bytes()
 print(z,z.stat().st_size)
