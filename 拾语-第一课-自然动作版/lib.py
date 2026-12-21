from pathlib import Path
D=Path(__file__).resolve().parent
words='你好 我 你 认识 高兴 再见 谢谢 不客气 对不起 没关系 早上好 吃饭 回家 想你 晚安 爱你'.split()
def home(w):
 return D.parent/('拾语-五指比例调整' if w in ('你好','谢谢') else '拾语-日常三词-优化版' if w in ('再见','对不起','吃饭') else '拾语-十一词')
def old(w,ext):
 return home(w)/(w+('-手型调整版' if w in ('你好','谢谢') else '-手语教学')+'.'+ext)
def new(w,ext):
 return D/('video' if ext=='mp4' else 'work')/(w+'-自然动作版.'+ext)
