import json,base64,zipfile,re,sys,hashlib
from lib import *
from framing import key,track
from check import stat
test='--test' in sys.argv
G={'重点复看':'高兴 认识 谢谢 没关系 想你 爱你 不客气 回家'.split(),'初次见面':'你好 我 你 认识 高兴 再见'.split(),'日常礼貌用语':'你好 谢谢 不客气 对不起 没关系 再见'.split(),'亲友日常交流':'早上好 吃饭 回家 想你 晚安 爱你'.split()}
H={
'你好':'看食指收回时，拇指如何接着展开并停稳。',
'我':'看食指接近胸前时的减速和离开时的弧线。',
'你':'看向前指时的伸展和回收，留意手腕转向。',
'认识':'看两次靠拢之间，手腕和手指怎样衔接。',
'高兴':'看两次抬手之间的回落，以及左右手的时间差。',
'再见':'看手腕换向时，指尖如何跟随。',
'谢谢':'看两次下压之间拇指回正的过程。四指保持握拳。',
'不客气':'看摆手后双掌翻转，再转到鼻下的过程。',
'对不起':'看贴额后怎样换手形，再用小指点胸三次。',
'没关系':'看两次套环打开时的手腕转向。',
'早上好':'看手离开下巴后如何收起四指、竖起拇指。',
'吃饭':'看食指与中指在两次靠近嘴边时如何收拢。',
'回家':'看外挥时的转腕和两手相合后的停稳。',
'想你':'看绕圈、轻拍前额、前指之间的衔接。',
'晚安':'看四指捏合后如何过渡到平掌下按。',
'爱你':'看右手抚过左拇指时是否有突然跳动。'}
def enc(x):return base64.b64encode(x.read_bytes()).decode('ascii')
def subtitle(w):return new(w,'mp4').with_suffix('.srt')
def times(s):
 return [[int(a)+int(b)/1000,c] for a,b,c in re.findall(r'00:00:(\d\d),(\d+) --> [^\n]+\n([^\n]+)',s)]
data={}
qa=Path('/private/tmp/syflowqa')
for w in words:
 f=new(w,'mp4')
 if test and not (qa/(w+'.txt')).exists():continue
 if not test:
  entry=D/'work'/(w+'-解码记录.txt')
  if (qa/(w+'.txt')).exists():entry.write_bytes((qa/(w+'.txt')).read_bytes())
  report=entry.read_text()
  assert 'PASS' in report and '黑帧0' in report and 'PTS异常0' in report
  assert new(w,'blend').stat().st_size>5000000
 s=(home(w)/(w+'-教学提示.srt')).read_text()
 subtitle(w).write_text(s)
 assert len(times(s))>=2 and times(s)[0][0]==0
 assert f.read_bytes()!=old(w,'mp4').read_bytes() and b'moov' in f.read_bytes()
 data[w]=dict(video=enc(f),before=enc(old(w,'mp4')),moves=times(s),marks=key[w],track=track[w],hint=H[w],end=4.2 if w=='不客气' else 3.6)
G={k:[w for w in v if w in data] for k,v in G.items() if any(w in data for w in v)}
out=Path('/private/tmp/flowtest.html') if test else D/'拾语-16词新旧动作对照.html'
text=(D/'comparison.txt').read_text()
out.write_text(text.replace('@@GROUPS@@',json.dumps(G,ensure_ascii=False)).replace('@@DATA@@',json.dumps(data,ensure_ascii=False,separators=(',',':'))))
print(list(data),out.name,out.stat().st_size)
if test:sys.exit()
assert len(data)==16 and len({hashlib.sha256(new(w,'mp4').read_bytes()).digest() for w in words})==16
header="""# 拾语 · 第一课自然动作版

16 个词均重新渲染，沿用原人物、五指比例、镜头、配音和口型时间轴。每个 MP4 配有同名 SRT。教学提示可按需关闭。每条为 1080 × 1080、60 帧/秒，《不客气》4.2 秒，其余 3.6 秒。

## 发现与处理

- 《高兴》《认识》双手起落过于整齐，在反向前有明显停顿。现在让每次移动沿略有不同的弧线进行，保留两手共同发力的节奏。
- 《爱你》原工程中手与拇指接触时，手部高度校正量曾在一帧内变化约 3 毫米。新版让高度在接触前后连续变化，在第 33 至 89 帧逐帧检查了两手表面，未发现交叉。
- 《谢谢》原片的右腕长时间完全固定，新版让手腕轻微跟随。两次下压低点约在 1.12 秒和 2.10 秒，中间拇指回正，四指保持握拳。《你好》结束时按原教学要求保持竖拇指。
- 《对不起》小指点胸三次的时间约为 1.73、2.08、2.45 秒。《吃饭》仍分两次靠近嘴边，食指和中指每次先收拢再分开。《没关系》两次套环之间保持完整打开。
- 新版沿用原配音，运动调整没有改变视频或音轨时长。单个教学词的时间有限，细看手形时可用 0.5 倍速。

## 复看建议

在新旧动作对照页选“手部对照”，打开 0.5 倍速，点击关键帧时间或使用方向键移一帧。新版位于左侧或上方，只有新版播放声音。手部、口型均从各自成片的同一构图中裁切。若电脑播放两路视频不够流畅，可单独打开 MP4。

## 动作检查记录

先比较原工程与新版的指尖轨迹，再抽帧查看成片。表中数字为示范者右手五个指尖在相邻四帧间的位置三阶差分的均方根，单位为厘米/帧³。两版帧率、时间和模型比例一致，较小的数值通常意味着加速度变化更缓和。这个指标不能评定手语表达是否正确，也无法替代实际观看。部分教学停留刻意保留，例如《你好》结束时的竖拇指。

| 词语 | 原版 | 新版 | 复看要点 |
| --- | ---: | ---: | --- |
"""
rows=[];values=[]
for w in words:
 a,b=(stat(w,q)[1] for q in ['原','新'])
 rows.append(f'| {w} | {a:.4f} | {b:.4f} | {H[w]} |')
 values.append((a,b))
doc=D/'动作自检与调整说明.md'
doc.write_text(header+'\n'.join(rows)+'\n\n## 教学使用提示\n\n本次检查涵盖动画流畅度、接触位置、动作次数和音画时间轴。手语语义仍需专业审校。尤其请复核“不客气、早上好、想你、晚安、爱你”五个分词组合的表达。“不客气”手指靠近鼻下时，仍会短暂遮住部分嘴唇。\n\n附带《动作依据与复核说明》沿用前版的词义、选词说明及参考链接。\n')
import statistics
print('median reduction',statistics.median(1-b/a for a,b in values))
z=D/'拾语-16词自然动作版-视频与字幕.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as arc:
 for i,w in enumerate(words,1):
  for p in [new(w,'mp4'),subtitle(w)]:arc.write(p,f'{i:02d}-{w}'+p.suffix)
 arc.write(doc,doc.name)
 ref=home('我')/'动作依据与复核说明.md'
 arc.writestr('动作依据与复核说明.md',ref.read_text().split('## 对照方法')[0])
with zipfile.ZipFile(z) as arc:
 assert not arc.testzip() and len(arc.namelist())==34
 for i,w in enumerate(words,1):
  for p in [new(w,'mp4'),subtitle(w)]:assert arc.read(f'{i:02d}-{w}'+p.suffix)==p.read_bytes()
print(z.name,z.stat().st_size)
