"""Blender -b --factory-startup --python render.py -- 高兴 --video"""
import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib import *
from analyze import measure
from flow import curves
w=sys.argv[sys.argv.index('--')+1]
args=sys.argv[sys.argv.index('--')+2:]
src=home(w)/('render_'+w+'.py' if w in ('你好','谢谢') else 'render.py')
sys.argv=[sys.argv[0],'--',str(home(w)/(w+'-动作.json')),'--out',str(D/'work'),'--size','1080','--samples','6','--avatar']+args
s=src.read_text()
s=s.replace('bpy.ops.wm.read_factory_settings(use_empty=True)',"""
from flow import curves
raw_sample=sample
for_left={}
for side in [False,True]:
    arg.left=side
    for_left[side]=curves(name,N,side,raw_sample)
arg.left=False
def sample(t):
    return for_left[arg.left][min(2*N,max(0,round(2*t)))].tolist()
bpy.ops.wm.read_factory_settings(use_empty=True)
""")
s=s.replace("for screen in bpy.data.screens:","measure(name,'新',sc)\nfor screen in bpy.data.screens:")
s=s.replace('if not arg.preview:',"if not arg.preview:")
import re
s=re.sub(r"bpy.ops.wm.save_as_mainfile\(filepath=str\(out/.*?,compress=True\)","bpy.ops.wm.save_as_mainfile(filepath=str(project),compress=True)",s)
s=re.sub(r"sc.render.filepath=str\(out/[^\n]+\.mp4[^\n]+","sc.render.filepath=str(movie)",s)
s=re.sub(r"sc.render.filepath='//'.+?mp4'|sc.render.filepath='//[^']+mp4'","sc.render.filepath='//../video/'+movie.name",s)
# The four old renderers retain their own thumb joint conventions.
assert 'filepath=str(project)' in s and 'filepath=str(movie)' in s
scope=dict(__name__='__main__',__file__=str(src),project=new(w,'blend'),movie=new(w,'mp4'),name=w,measure=measure)
s=s.replace('curves(name,N,side','curves(flowword,N,side').replace("measure(name,'新'","measure(flowword,'新'")
scope['flowword']=w
from flow import envelope
scope['envelope']=envelope
if w in ('早上好','不客气','爱你','想你'):
    i=s.index('    for fr in range(first-10,lastframe+11):')
    j=s.index("    sc['fit_offsets_cm']",i)
    s=s[:i]+"    for fr,d in envelope(offset,word).items():shift(fr,d)\n"+s[j:]
if w in ('对不起','我'):
    # Refit continuous surface depth instead of freezing the correction
    # outside the exact fingertip contacts. Preserve each tap on the shirt.
    i=s.index("        sc['contact_fit_cm']")
    s=s[:i]+"""
        depth_smooth=[0.]*(N*RATE+2)
        groups=([range(47,62),[105],[126],[147]] if word=='对不起' else [list(samples)])
        for group in groups:
            centre=sum(group)/len(group)
            if len(group)==1:
                for f in range(int(centre)-10,int(centre)+11):
                    u=(f-centre)/10
                    depth_smooth[f]+=depth[int(centre)]*(1-u*u)**3
            else:
                fine=envelope({fr:depth[fr] for fr in group},word)
                for fr,x in fine.items():depth_smooth[fr]=x
        depth=depth_smooth
        bake_hand(depth)
""" +s[i:]
exec(compile(s,str(src),'exec'),scope)
