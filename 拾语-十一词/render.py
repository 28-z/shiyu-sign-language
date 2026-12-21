"""Rebuild with Blender -b --factory-startup --python render.py -- 我-动作.json --video.

The source pose curves use 30 ticks per second. Sample both hands, the
head and the lip shapes on the same 60 fps timeline for the final movie.
"""
import bpy, os, sys, json, math, argparse
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
from math import radians as rad, atan2, sin, cos
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent/'拾语-Blender手部'
ap=argparse.ArgumentParser()
ap.add_argument('motion',nargs='?',default=str(HERE/'我-动作.json'))
ap.add_argument('--out',default=str(HERE))
ap.add_argument('--video',action='store_true')
ap.add_argument('--detail', action='store_true', help='Render a separate close-up of the right hand')
ap.add_argument('--render',action='store_true')
ap.add_argument('--preview',action='store_true')
ap.add_argument('--avatar',action='store_true')
ap.add_argument('--left',action='store_true')
ap.add_argument('--size',type=int,default=1080)
ap.add_argument('--samples',type=int,default=10)
ap.add_argument('--frames',default='')
arg=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
arg.avatar=True
motion=json.loads(Path(arg.motion).read_text('utf-8'))
data=json.loads((ROOT/('arm.json' if arg.avatar else 'hand.json')).read_text('utf-8'))
import runpy
runpy.run_path(str(HERE/'hand_fit.py'))['refit'](data)
word=motion['word'];face=motion['face']
out=Path(arg.out).resolve()
out.mkdir(parents=True,exist_ok=True)
keys=motion['keys'];N=motion['frames']
assert motion['version'] in (1,2) and motion['fps']==30 and 1<=N<=300 and len(keys)>0
assert all(len(k['p'])==(54 if motion['version']==2 else 23) and all(math.isfinite(a) for a in k['p']) and 0<=k['t']<=N for k in keys)
assert all(a['t']<b['t'] for a,b in zip(keys,keys[1:]))
if arg.avatar and motion['version']!=2:ap.error('人物模式请选择双手动作 JSON')
if motion['version']==1:arg.left=motion.get('side')==-1
for k in keys:k['p']=k['p']+k['thumb_axes']
def sample(t):
    i=next((j for j,k in enumerate(keys) if k['t']>=t),len(keys)-1)
    if not i or keys[i]['t']<=t:p=keys[i]['p'][:]
    else:
        a,b=keys[i-1],keys[i];h=b['t']-a['t'];u=(t-a['t'])/h
        def slope(x,y,L,R):
            return 0 if x*y<=0 else 3*(L+R)/((L+2*R)/x+(2*L+R)/y)
        p=[]
        for k,v in enumerate(a['p']):
            d=(b['p'][k]-v)/h
            m0=m1=0
            if i>=2:
                prev=keys[i-2];L=a['t']-prev['t']
                m0=slope((v-prev['p'][k])/L,d,L,h)
            if i+1<len(keys):
                nex=keys[i+1];R=nex['t']-b['t']
                m1=slope(d,(nex['p'][k]-b['p'][k])/R,h,R)
            p.append(v+h*(d*u*u*(3-2*u)+u*(1-u)*((1-u)*m0-u*m1)))
    if len(p)==23:return p+[0,-176,-585,0]
    return (p[27:54]+p[63:72]) if arg.left else (p[:27]+p[54:63])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=.01
sc.render.engine='CYCLES';sc.cycles.samples=arg.samples
sc.cycles.use_denoising=True
if hasattr(sc.cycles,"denoising_use_gpu"):sc.cycles.denoising_use_gpu=True
sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=2
sc.cycles.use_adaptive_sampling=False;sc.cycles.seed=14
sc.render.use_persistent_data=True;RATE=2;sc.render.fps=30*RATE
sc.render.resolution_x=sc.render.resolution_y=arg.size
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.compression=15
sc.render.film_transparent=False
sc.frame_start=1;sc.frame_end=N*RATE;sc.render.filepath='//frames/hand_'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=-.17
try:
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='METAL'; devices=pref.get_devices_for_type('METAL')
    for d in devices:d.use=(d.type=='METAL')
    if any(d.type=='METAL' for d in devices):sc.cycles.device='GPU'
except Exception as e:print(e)
def obj(n,d):
    o=bpy.data.objects.new(n,d);sc.collection.objects.link(o);return o
def point(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def light(n,p,c,energy,w):
    l=bpy.data.lights.new(n,'AREA');l.color=c;l.energy=energy;l.shape='DISK';l.size=w
    o=obj(n,l);o.location=p;point(o,(0,5,0))
world=bpy.data.worlds.new('Studio');sc.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.51,.55,.60,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.39
light('Softbox',(-14,19,23),(1,.9,.83),10100,14)
light('Fill',(15,2,17),(.82,.91,1),3250,12)
light('Rim',(5,11,-9),(1,.77,.56),4700,11)
cam=obj('Hand Camera',bpy.data.cameras.new('Hand Camera'));sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=24.6
cam.location=(.5,6.58,46);cam.data.clip_start=.1;cam.data.clip_end=200
bpy.ops.mesh.primitive_plane_add(size=130,location=(0,0,-16))
bg=bpy.context.object;bg.name='Studio backdrop'
back=bpy.data.materials.new('Soft grey');back.use_nodes=True;bg.data.materials.append(back)
b=back.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.39,.47,.61,1)
b.inputs['Emission Color'].default_value=(.39,.45,.58,1);b.inputs['Emission Strength'].default_value=.68
bg.hide_select=True;bg.display_type='WIRE'
# Camera-facing sculpt. The UV landmarks stay fixed while the lids, jaw, lips and brows articulate.
from math import exp, pi,sqrt
def sat(x):return min(1,max(0,x))
def bell(x,s):return exp(-((x/s)**2))
def smooth(u):return u*u*(3-2*u)
def curve(time,knots):
    if time<=knots[0][0]:return knots[0][1]
    for i in range(1,len(knots)):
        b,y=knots[i];a,x=knots[i-1]
        if time>b:continue
        m0=0 if i<2 else (y-knots[i-2][1])/(b-knots[i-2][0])
        m1=0 if i+1>=len(knots) else (knots[i+1][1]-x)/(knots[i+1][0]-a)
        u=(time-a)/(b-a)
        return x+(y-x)*smooth(u)+(b-a)*u*(1-u)*((1-u)*m0-u*m1)
    return knots[-1][1]
def interp(x,pts):
    for (a,v),(b,w) in zip(pts,pts[1:]):
        if x<=b:return v+(w-v)*sat((x-a)/(b-a))
    return pts[-1][1]
def mesh_obj(name,vs,faces,mat,uvs=None,sub=0,parent=None):
    g=bpy.data.meshes.new(name);g.from_pydata(vs,[],faces);g.update()
    for f in g.polygons:f.use_smooth=True
    o=obj(name,g);g.materials.append(mat)
    if uvs:
        layer=g.uv_layers.new(name='Projection')
        for lp in g.loops:layer.data[lp.index].uv=uvs[lp.vertex_index]
    if sub:
        mod=o.modifiers.new('Curvature','SUBSURF');mod.levels=mod.render_levels=sub
    if parent:o.parent=parent
    return o
def basic(name,col,rough=.5,scatter=0,emission=.0,grain=0):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    b=mat.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*col,1)
    mat.diffuse_color=(*col,1)
    b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.26
    b.inputs['Subsurface Weight'].default_value=scatter;b.inputs['Subsurface Scale'].default_value=.13
    b.inputs['Emission Color'].default_value=(*col,1);b.inputs['Emission Strength'].default_value=emission
    if grain:
        nt=mat.node_tree
        noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=grain;noise.inputs['Detail'].default_value=3
        bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.20;bump.inputs['Distance'].default_value=.023
        nt.links.new(noise.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],b.inputs['Normal'])
    return mat
def grid(rows,cols):
    return [(a,a+cols,a+cols+1,a+1) for j in range(rows-1) for i in range(cols-1) for a in [j*cols+i]]
def roundgrid(nrows,cols):
    return [(i*cols+k,i*cols+(k+1)%cols,(i+1)*cols+(k+1)%cols,(i+1)*cols+k) for i in range(nrows-1) for k in range(cols)]
def headmat(eye=False):
    m=basic('眼睛 · 角膜' if eye else '面部 · 柔光',(.53,.27,.18),.35 if eye else .55,0 if eye else .035,0,0 if eye else 500)
    nt=m.node_tree;nd=nt.nodes;L=nt.links.new
    p=nd['Principled BSDF'];p.inputs['Specular IOR Level'].default_value=.08 if eye else .14
    tex=nd.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(ROOT.parent/'拾语-自然手部造型参考.png'),check_existing=True)
    if not tex.image.packed_file:tex.image.pack()
    tex.interpolation='Cubic'
    uv=nd.new('ShaderNodeUVMap');uv.uv_map='Projection';L(uv.outputs[0],tex.inputs[0])
    mix=nd.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1
    mix.inputs[2].default_value=(.23,.23,.23,1) if eye else (.48,.48,.48,1)
    L(tex.outputs[0],mix.inputs[1]);L(mix.outputs[0],p.inputs['Base Color'])
    L(tex.outputs[0],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=1.0 if eye else .73
    # Matte restricted to the outer hair silhouette, away from the sclera.
    if not eye:
        def mathnode(op,a,b):
            o=nd.new('ShaderNodeMath');o.operation=op
            for k,u in enumerate((a,b)):
                if isinstance(u,float):o.inputs[k].default_value=u
                else:L(u,o.inputs[k])
            return o.outputs[0]
        split=nd.new('ShaderNodeSeparateColor');L(tex.outputs[0],split.inputs[0])
        diff=mathnode('SUBTRACT',split.outputs[0],split.outputs[2])
        chroma=mathnode('MULTIPLY',diff,9.)
        dark=mathnode('MULTIPLY',mathnode('SUBTRACT',.45,split.outputs[1]),8.)
        sep=nd.new('ShaderNodeSeparateXYZ');L(uv.outputs[0],sep.inputs[0])
        inside=mathnode('LESS_THAN',mathnode('ABSOLUTE',mathnode('SUBTRACT',sep.outputs[0],.515),0.),.099)
        inside=mathnode('MULTIPLY',inside,mathnode('LESS_THAN',sep.outputs[1],.90))
        opaque=mathnode('MAXIMUM',inside,mathnode('MAXIMUM',dark,chroma))
        blend=nd.new('ShaderNodeMixShader');tr=nd.new('ShaderNodeBsdfTransparent')
        L(opaque,blend.inputs[0]);L(tr.outputs[0],blend.inputs[1]);L(p.outputs[0],blend.inputs[2]);L(blend.outputs[0],nd['Material Output'].inputs['Surface'])
    return m
def facepoint(u,v,depth=0):
    x=u-646
    base=interp(v,[(17,-4.1),(36,-1.6),(65,.1),(130,2.0),(210,2.7),(265,2.45),(320,2.65),(358,2.75),(414,2.36),(453,1.52),(482,.45),(489,.1)])
    base-=.000126*x*x+.0000000013*x**4
    base+=1.96*bell(x-3,31)*bell(v-351,23)+1.13*bell(x-3,19)*bell(v-317,52)
    base+=.48*bell(abs(x)-91,42)*bell(v-344,38)+.38*bell(x-3,61)*bell(v-411,28)
    base-=.50*bell(abs(x)-69,42)*bell(v-280,27)
    base+=.56*bell(abs(x)-69,32)*bell(v-283,20)
    base+=.22*bell(x-3,42)*bell(v-455,18)
    if v<218:base+=.68*bell(x+96,120)*bell(v-110,103)
    if word=='对不起':
        # Lower both mouth corners with the cheeks, lips and teeth together.
        offset=bell(abs(u-650)-73,38)*bell(v-395,35)
        return (x*.053,(650-v)*.053-.90*offset,base+depth)
    return (x*.053,(650-v)*.053,base+depth)
def uvt(u,v):return (u/1254,1-v/1254)
def slit(x):
    # Upper and lower lash paths in neutral coordinates.
    left=[(528,283,283),(533,287,289),(541,280,295),(550,275,301),(560,272,304),(570,269,306),(578,268,306),(588,275,306),(595,280,305),(601,287,304),(607,299,304),(610,304,304)]
    right=[(688,301,301),(692,293,301),(697,280,302),(704,273,303),(713,267,303),(723,265,302),(733,265,301),(743,269,298),(753,274,294),(759,281,286),(763,280,280)]
    pts=left if x<646 else right
    if x<=pts[0][0] or x>=pts[-1][0]:return (pts[0][1],)*2 if x<=pts[0][0] else (pts[-1][1],)*2
    for (x1,a,b),(x2,c,d) in zip(pts,pts[1:]):
        if x<=x2:
            k=(x-x1)/(x2-x1);return a+(c-a)*k,b+(d-b)*k
def seam(x):
    a=max(-1,min(1,(x-650)/62))
    return 410.95-16.6*a*a-1.8*a
def keys_for(o,positions):
    o.shape_key_add(name='Basis')
    for name,(pts,keys) in positions.items():
        k=o.shape_key_add(name=name);k.slider_min=-1;k.slider_max=1.5
        for pt,coords in zip(k.data,pts):pt.co=coords
        for t,v in keys:
            k.value=v;k.keyframe_insert('value',frame=1+t*RATE)
def build_face():
    portrait=obj('头颈 · 点头与侧倾',None)
    portrait.location=(0,11,-3)
    def attach(o):
        o.parent=portrait;o.matrix_parent_inverse=Matrix.Translation((0,-11,3));return o
    front=headmat();eye=headmat(True)
    # Ordered cross sections. Both lips and lids share the cheek surface.
    rows=[]
    for v,l,r in [(19,611,640),(25,582,689),(46,549,728),(73,506,773),(113,480,801),(147,459,820),(186,448,830),(222,445,838),(237,444,840)]:
        rows.append((v,l,r,'head'))
    for f in [.26,.48,.64,.75,.82,.88,.91,.94,.97,1]:rows.append((f,444,840,'lid'))
    for f in [0,.04,.1,.25,.45,.70,1]:rows.append((f,444,840,'lowerlid'))
    for v,l,r in [(340,459,833),(349,465,828),(357,470,821),(365,476,813),(374,486,807),(381,500,793)]:
        rows.append((v,l,r,'head'))
    for f in [.27,.49,.64,.74,.83,.90,.95,1]:rows.append((f,502,791,'top'))
    for f in [0,.04,.09,.15,.22,.32,.43,.55,.7,.85,1]:rows.append((f,502+f*36,791-f*38,'bottom'))
    for v,l,r in [(445,554,742),(455,572,726),(466,591,706),(477,616,683),(483,633,666),(485,642,658)]:
        rows.append((v,l,r,'head'))
    cols=199;verts=[];uvs=[];faces=[];params=[]
    jaw=[];smile=[];roundlip=[];blink=[];brow=[];cheeks=[]
    for j,(v0,x1,x2,area) in enumerate(rows):
        for i in range(cols):
            x=x1+(x2-x1)*i/(cols-1)
            # Keep mouth vertices aligned at both sides of the aperture.
            top,bot=slit(x);v=v0
            if area=='lid':v=237+v0*(top-237)
            if area=='lowerlid':v=bot+v0*(330-bot)
            if area=='top':v=381+v0*(seam(x)-381)
            if area=='bottom':v=seam(x)+v0*(437-seam(x))
            h=facepoint(x,v);verts.append(h);uvs.append(uvt(x,v))
            if j and i and not ((area=='bottom' or area=='lowerlid') and v0==0):
                k=len(verts)-1;faces.append((k-cols-1,k-1,k,k-cols))
            u=x-650;r=min(1,abs(u)/62);fall=max(0,1-r*r)**.84
            close=0
            if area=='lid':close=(bot-top)*.82*sat(v0*1.32)**1.45
            if area=='lowerlid':close=-(bot-top)*.18*(1-v0)**2
            q=facepoint(x,v+close,.013*abs(close)/31)
            blink.append(q if area in ('lid','lowerlid') else h)
            lift=bell(abs(x-646)-69,46)*bell(v-221,23)
            if word=="对不起":lift*=2.1-2.89*sat((abs(x-646)-38)/50)
            brow.append((h[0],h[1]+lift*(.38 if x<646 else .30),h[2]+.04*lift))
            bu=bell(abs(x-646)-81,44)*bell(v-348,46)
            cheeks.append((h[0]+(.06 if u>0 else -.06)*bu,h[1]+.16*bu,h[2]+.16*bu))
            lip=area in ('top','bottom')
            upper=area=='top'; w=(v0**2 if upper else (1-v0)**1.55) if lip else 0
            dy=0
            if upper:dy=-5*fall*w
            elif area=='bottom':dy=19*fall*w+7*v0*bell(u,110)
            elif v>436:dy=7*bell(u,110)
            jaw.append((h[0],h[1]-dy*.053,h[2]-.09*sat((v-403)/52)+.045*w))
            fade=w*smooth(sat((121-abs(u))/59))
            smile.append((h[0]+.053*u*.084*fade,h[1]+.053*4*r*r*fade,h[2]+fade*.05))
            roundlip.append((h[0]-.053*u*.30*fade,h[1]-.053*12*r*r*fade,h[2]+.31*fade))
    o=attach(mesh_obj('面部 · 眼睑、眉弓、颌骨和唇形',verts,faces,front,uvs))
    closekeys,openkeys,widekeys,roundkeys=(face[k] for k in ('blink','jaw','smile','round'))
    if word=='对不起':
        # Reduce vertical corner drop independently of horizontal rounding.
        for a,r in enumerate(roundlip):
            roundlip[a]=(r[0],verts[a][1]+(r[1]-verts[a][1])*.35,r[2])
    keys_for(o,{'下颌和双唇':(jaw,openkeys),'展唇':(smile,widekeys),'圆唇':(roundlip,roundkeys),'眨眼':(blink,closekeys),
     '提眉':(brow,face['brows']),'颊部微笑':(cheeks,face['cheeks'])})
    # The eyes retain a convex surface behind moving upper and lower lids.
    for side,(x0,x1) in enumerate([(528,610),(688,763)]):
        v=[];uv=[]
        for j in range(15):
            for i in range(61):
                x=x0+(x1-x0)*i/60
                a,b=slit(x);y=a-2+(b-a+4)*j/14
                v.append(facepoint(x,y,-.070));uv.append(uvt(x,y))
        eyeobj=attach(mesh_obj('眼球 · '+str(side),v,grid(15,61),eye,uv))
        for t,dx,dy in [(0,0,0),(10,0,0),(14,-.074,-.068),(17,0,0),(33,.012,0),(37,-.055,-.04),(43,0,0),(69,0,0),(72,-.018,.016),(86,0,0)]:
            eyeobj.location=(dx,dy,0);eyeobj.keyframe_insert('location',frame=t*RATE+1)
    # Balanced cavity, enamel and tongue, all keyed to the same jaw and labial channels.
    cavity=basic('口腔深处',(.063,.008,.012),.77,0,.11)
    teeth=basic('牙釉质',(.60,.51,.43),.36,.065,.16)
    pink=basic('舌面',(.26,.041,.045),.54,.04,.04)
    for typ,mat in [('inner',cavity),('teeth',teeth),('tongue',pink)]:
        vv=[];openpos=[];widepos=[];roundpos=[]
        for j in range(6):
            t=j/5
            for i in range(81):
                u=-62+124*i/80;r=abs(u)/62;fall=max(0,1-r*r)**.84
                x=650+u;y=seam(x)
                bias=-.17
                if typ=='inner':dy=-5*fall-3+t*(24*fall+6)
                elif typ=='teeth':
                    dy=-5*fall-2+t*7.2*max(0,1-(r/.85)**4)-.52*math.cos(u*.34);bias=-.089
                else:dy=19*fall+1-(1-t)*7.5*max(0,1-(r/.80)**2);bias=-.11
                p=facepoint(x,y,bias)
                vv.append(p)
                openpos.append((p[0],p[1]-dy*.053,p[2]+.03))
                widepos.append((p[0]+u*.084*.053,p[1]+4*r*r*.053,p[2]))
                roundpos.append((p[0]-u*.30*.053,p[1]-(4.2 if word=="对不起" else 12)*r*r*.053,p[2]+.12))
        o=attach(mesh_obj('发音 · '+typ,vv,grid(6,81),mat,sub=1))
        keys_for(o,{'下颌':(openpos,openkeys),'展唇':(widepos,widekeys),'圆唇':(roundpos,roundkeys)})
    # Fine side locks and the shadowed edge behind each ear.
    hair=basic('鬓发',(.032,.015,.011),.46)
    for sign in [-1,1]:
        for i in range(9):
            cu=bpy.data.curves.new('发丝','CURVE');cu.dimensions='3D';cu.bevel_depth=.091 if i<5 else .039;cu.bevel_resolution=3;cu.resolution_u=14
            spline=cu.splines.new('BEZIER');spline.bezier_points.add(3)
            for pt,(h,r,t) in zip(spline.bezier_points,[(234,158,1),(321,153,1),(392,150,.73),(464,128,.02)]):
                pt.co=facepoint(647+sign*(r+i*1.0),h+i*1.6,1.32);pt.radius=t;pt.handle_left_type=pt.handle_right_type='AUTO'
            cu.materials.append(hair);attach(obj('鬓发',cu))
    # A nod comes from the neck, not from camera motion.
    for t,tilt,turn,roll,dx,dy in face['nod']:
        portrait.rotation_euler=tuple(rad(n) for n in (tilt*1.32,turn*1.25,roll*1.18));portrait.location=(dx,9.7+dy*1.3,-3)
        for path in ['rotation_euler','location']:portrait.keyframe_insert(path,frame=1+RATE*t)

def knit():
    m=basic('精梳棉 · 石墨',(.014,.015,.017),.70)
    nd=m.node_tree.nodes;L=m.node_tree.links.new;b=nd['Principled BSDF']
    b.inputs['Sheen Weight'].default_value=.064;b.inputs['Sheen Roughness'].default_value=.68
    tex=nd.new('ShaderNodeTexCoord')
    wave=nd.new('ShaderNodeTexWave');wave.inputs['Scale'].default_value=137;wave.inputs['Distortion'].default_value=1.3
    L(tex.outputs['Generated'],wave.inputs['Vector'])
    n=nd.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=245;n.inputs['Detail'].default_value=2.5
    mix=nd.new('ShaderNodeMixRGB');mix.inputs[0].default_value=.7;L(wave.outputs[0],mix.inputs[1]);L(n.outputs[0],mix.inputs[2])
    bn=nd.new('ShaderNodeBump');bn.inputs['Strength'].default_value=.165;bn.inputs['Distance'].default_value=.048
    L(mix.outputs[0],bn.inputs['Height']);L(bn.outputs[0],b.inputs['Normal'])
    base=nd.new('ShaderNodeMixRGB');base.inputs[1].default_value=(.008,.009,.010,1);base.inputs[2].default_value=(.030,.031,.035,1)
    L(n.outputs[0],base.inputs[0]);L(base.outputs[0],b.inputs['Base Color'])
    return m
cotton=knit()
def body():
    neck=basic('颈部 · 柔光',(.55,.262,.145),.56,.115,.025,180)
    vs=[];n=72
    for y,w,d,z in [(-2,4.2,3,-7),(.2,5,3,-6.25),(2.5,5.32,4,-5.6),(4.85,4.78,4.1,-4.45),(7.5,4.05,3.97,-3.9),(11,4.3,4.02,-3.64),(15,5.4,4.34,-3.51),(17,6,5,-3.6)]:
        for i in range(n):
            a=i*2*pi/n;vs.append((w*cos(a),y,z+d*sin(a)))
    mesh_obj('颈部',vs,[q[::-1] for q in roundgrid(len(vs)//n,n)],neck,sub=2)
    n=104;vs=[]
    for y,w,d,z,fold in [(-51,15,9.6,-9,.6),(-42,14.8,9.7,-9,.8),(-38,14.5,9.45,-9,1),(-35,13.8,9.15,-9,1),(-32,13.9,9.55,-9,1),(-28,13.45,9.22,-9,1),(-22,13.75,9.49,-9,.8),(-17,14.26,10.52,-9,.5),(-13,14.75,11.09,-9,.3),(-8,15.25,10.65,-9,.25),(-4,16.12,9.6,-9,.59),(-.1,15.99,9.1,-9,.37),(1.85,15.45,8.5,-8.7,.31),(3.15,11.44,7.62,-8,.14),(4.18,8.75,7.06,-7,.1),(5.28,6.57,6.05,-5.95,0),(5.31,6.32,5.91,-5.95,0),(5.31,6.19,5.78,-5.95,0),(5.53,6.16,5.71,-5.9,0),(5.6,5.78,5.4,-5.9,0),(5.66,5.23,5.05,-5.8,0),(5.6,5,4.91,-5.8,0),(5.3,4.91,4.85,-5.8,0)]:
        for i in range(n):
            a=i*2*pi/n;c=cos(a);s=sin(a);x=c*w
            dip=sat((y+2)/7)**1.5*(2.69*max(0,s)**1.85+.63*max(0,-s))
            change=.24*sin(13*a+.32*y)+.14*sin(22*a+.15*y)+.09*cos(32*a+.7*y)
            wrinkle=.31*fold*bell(y+32+2.8*c,4)*sin(y*1.64+2*c)+fold*change*(.1+.92*c**2)
            swell=1.53*bell(y+13,6)*max(0,s)**1.3*bell(abs(c)-.43,.36)
            vs.append((x+wrinkle*c,y-dip,z+d*s+wrinkle*s+swell+.85*bell(y+7,12)*bell(abs(c)-.62,.15)*s+.27*sin(26*a+.24*y)*bell(abs(c)-.68,.24)*bell(y+9,9)+.13*sin(3.2*c+1.2*y)*bell(y+24,5)))
    o=mesh_obj('针织上衣 · 领口与衣褶',vs,[q[::-1] for q in roundgrid(len(vs)//n,n)],cotton,sub=2)
    o.shape_key_add(name='Basis')
    k=o.shape_key_add(name='呼吸')
    for v in k.data:
        x,y,z=v.co
        q=bell(y+9,11)
        v.co.z+=q*.28;v.co.y+=q*.14
    for t,val in [(0,.23),(17,.77),(33,.47),(46,.51),(66,.06),(90,.39),(108,.64)]:
        k.value=val;k.keyframe_insert('value',frame=1+t*RATE)
def make_sleeve(flag):
    vs=[];n=64;sign=-1 if flag else 1
    for y,r in [(-5.2,.2),(-4.65,2.42),(-3.47,3.91),(-2.5,4.48),(-.4,5.08),(1.9,5.21),(3.8,5.06),(5.4,5.02),(7.5,4.93),(9.5,4.88),(9.63,4.84),(9.7,4.93),(10.45,4.92),(10.8,4.93),(10.88,4.76),(10.75,4.44),(10.4,4.38),(8.44,4.38)]:
        for i in range(n):
            a=2*pi*i/n
            k=r*(1+.032*sin(5*a+y*.18)+.026*sin(9*a+y*.14)+.027*sin(a+.5)+.022*sin(y*1.4+a*6)*bell(y-5,4))
            vs.append((k*cos(a),k*sin(a),y+.24*sin(a*2+.55)))
    return mesh_obj('袖口 · '+('左' if flag else '右'),vs,[q[::-1] for q in roundgrid(len(vs)//n,n)],cotton,sub=2)
def stage():
    build_face();body()
    cam.data.type='PERSP';cam.data.lens=112;cam.location=(0,.72,229)
    cam.data.clip_end=500
    bg.scale.x=bg.scale.y=2;bg.location.z=-48
    nt=back.node_tree;nt.nodes.clear()
    t=nt.nodes.new('ShaderNodeTexCoord');dist=nt.nodes.new('ShaderNodeVectorMath');dist.operation='DISTANCE'
    nt.links.new(t.outputs['Generated'],dist.inputs[0]);dist.inputs[1].default_value=(.545,.60,.5)
    grad=nt.nodes.new('ShaderNodeValToRGB')
    grad.color_ramp.elements[0].color=(1.06,1.08,1.04,1)
    grad.color_ramp.elements[1].color=(.27,.43,.48,1);grad.color_ramp.elements[1].position=.27
    nt.links.new(dist.outputs['Value'],grad.inputs[0])
    plain=nt.nodes.new('ShaderNodeEmission');nt.links.new(grad.outputs[0],plain.inputs[0])
    nt.links.new(plain.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    for o in sc.objects:
        if o.type=='LIGHT':
            name=o.name
            if name=='Softbox':o.location=(35,46,58);o.data.energy=88600;o.data.size=39
            if name=='Fill':o.location=(-41,13,44);o.data.energy=23200;o.data.size=42
            if name=='Rim':o.location=(-18,34,-25);o.data.energy=30200;o.data.size=37
            point(o,(0,2,6));o.visible_camera=False
    light('Bounce',(0,-30,46),(1,.89,.77),8900,44)
    for k,title in motion['events']:
        sc.timeline_markers.new(title,frame=round(1+k*RATE))
    seq=sc.sequence_editor_create()
    seq.strips.new_sound('普通话 · '+word,str(HERE/(word+'.wav')),1,1)
    sc.render.use_sequencer=True;sc.sync_mode='AUDIO_SYNC'
stage()
if arg.detail:
    cam.data.lens=335
    cam.data.shift_x=-.356
    cam.data.shift_y=-.257
    arg.preview=True

for side in ([False,True] if arg.avatar else [arg.left]):
    arg.left=side
    # Preserve original topology and UVs. Discard the unused upper arm.
    orig=data['verts']; faces=[];tex=[]
    for f,uv in zip(data['faces'],data['uv']):
        if all((orig[i][1]>-33 and orig[i][0]<15.8 and orig[i][2]<7.6) if arg.avatar else orig[i][1]>-17.5 for i in f):faces.append(f);tex.append(uv)
    remap=sorted(set(i for f in faces for i in f));ix={v:i for i,v in enumerate(remap)}
    verts=[orig[i] for i in remap]
    me=bpy.data.meshes.new('Continuous skin');me.from_pydata(verts,[],[[ix[i] for i in f] for f in faces]);me.update()
    hand=obj('拾语 · 手与前臂',me)
    uvs=me.uv_layers.new(name='MPFB')
    for poly,uv in zip(me.polygons,tex):
        poly.use_smooth=True
        for i,v in zip(poly.loop_indices,uv):uvs.data[i].uv=v
    rig=obj('拾语 · 手指骨架',bpy.data.armatures.new('Hand skeleton'))
    bpy.context.view_layer.objects.active=rig;bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);rig.show_in_front=True;rig.data.display_type='STICK'
    bpy.ops.object.mode_set(mode='EDIT')
    bones=data['bones']
    for name,(a,b,parent) in bones.items():
        bone=rig.data.edit_bones.new(name);bone.head=a;bone.tail=b
        bone.align_roll(Vector((0,0,1)))
    for name,(a,b,parent) in bones.items():
        if parent in bones:rig.data.edit_bones[name].parent=rig.data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    weights=[{} for i in verts]
    for name,group in data['groups'].items():
        for i,w in group:
            if i in ix:weights[ix[i]][name]=w
    for name in bones:
        group=hand.vertex_groups.new(name=name)
        for i,W in enumerate(weights):
            if name in W:group.add([i],W[name]/sum(W.values()),'REPLACE')
    # Palm detail stays attached to the skin in rest coordinates.
    uvp=me.uv_layers.new(name='Palm detail'); tint=me.color_attributes.new(name='Region',type='FLOAT_COLOR',domain='POINT')
    def clamp(x):return max(0,min(1,x))
    # Fixed UVs for the palm and distal pads, with feathering at the web spaces.
    lines=[
     [(227,569),(270,550),(304,525),(340,507)],
     [(222,494),(235,451),(248,415),(258,380)],
     [(192,489),(204,431),(213,390),(224,354)],
     [(160,495),(161,449),(170,407),(181,378)],
     [(135,513),(125,480),(124,453),(132,430)]]
    uvlist=[]
    for i,(x,y,z) in enumerate(verts):
        px=185+16*x+.45*y;py=650-17.8*y-2.3*x
        pad=clamp((y+.6)/1.9)*clamp((8.8-y)/1.9)*clamp((3.6-abs(x))/1.2)*clamp((z-.1)/.8)
        warmth=clamp((y-6)/7)
        if x>3 and y>4:warmth=clamp((y-3)/5)
        W=weights[i];dominant=max(W,key=W.get)
        if dominant.startswith('finger'):
            q=int(dominant[6]);k=int(dominant[8])-1
            head,tail,parent=bones[dominant]
            axis=Vector(tail)-Vector(head);delta=Vector((x,y,z))-Vector(head)
            across=axis.cross(Vector((0,0,1))).normalized()
            normal=across.cross(axis).normalized()
            h=clamp(delta.dot(axis)/axis.length_squared)
            lateral=delta.dot(across)
            depth=delta.dot(normal)
            a,b=lines[q-1][k:k+2]
            if q==1:pad*=clamp((3.-x)*2)
            if depth>.02 and q!=1:
                px=a[0]+h*(b[0]-a[0])+lateral*12
                py=a[1]+h*(b[1]-a[1])+lateral*3
                pad=clamp((depth-.1)/.55)*clamp(4*(1-abs(lateral)))*.91
                if k==2:pad*=clamp((1-h)*3)
        uvlist.append((px/1254,1-py/1254))
        # A soft tint follows the knuckles; shallow dorsal ridges follow the metacarpals.
        if 2<y<10.4 and z<0.25:
            back=clamp((.45-z)/.8)
            red=math.exp(-((y-8.3)/1.08)**2)
            warmth=clamp(warmth+.37*back*red)
            lift=0
            for xf in (-3.06,-1.42,.17,2.04):
                lift+=math.exp(-((x-xf*(.62+.38*clamp((y-2)/6)))/.28)**2)
            me.vertices[i].co.z-=back*(.064*lift*math.sin(math.pi*clamp((y-2)/7))+.087*red)
        tint.data[i].color=(pad,warmth,0,1)
    for loop in me.loops:uvp.data[loop.index].uv=uvlist[loop.vertex_index]
    mat=bpy.data.materials.new('Skin · warm peach');mat.use_nodes=True
    hand.data.materials.append(mat);nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
    def node(kind,x,y):
        n=nodes.new(kind);n.location=x,y;return n
    def image(path,uv,x,y,non=False):
        n=node('ShaderNodeTexImage',x,y);n.image=bpy.data.images.load(str(path))
        if non:n.image.colorspace_settings.name='Non-Color'
        n.image.pack()
        a=node('ShaderNodeUVMap',x-220,y);a.uv_map=uv;link(a.outputs[0],n.inputs[0]);return n
    def mix(f,a,b,x,y):
        n=node('ShaderNodeMixRGB',x,y)
        for i,v in enumerate([f,a,b]):
            if hasattr(v,'node'):link(v,n.inputs[i])
            else:n.inputs[i].default_value=v
        return n.outputs[0]
    skin=nodes['Principled BSDF'];skin.location=(700,300);nodes['Material Output'].location=(1060,300)
    skin.inputs['Roughness'].default_value=.49;skin.inputs['Specular IOR Level'].default_value=.29
    skin.inputs['Subsurface Weight'].default_value=.13;skin.inputs['Subsurface Scale'].default_value=.16
    skin.inputs['Subsurface Radius'].default_value=(1,.41,.24)
    nails=image(ROOT/'nails.jpg','MPFB',-850,660,True)
    pal=image(ROOT.parent/'拾语-自然手部造型参考.png','Palm detail',-860,260)
    reg=node('ShaderNodeVertexColor',-820,-120);reg.layer_name='Region'
    sep=node('ShaderNodeSeparateColor',-590,-100);link(reg.outputs[0],sep.inputs[0])
    tone=mix(sep.outputs[1],(.581,.266,.143,1),(.638,.224,.133,1),-340,330)
    # Discard neutral studio background as UV coordinates traverse the gaps between digits.
    colorSplit=node('ShaderNodeSeparateColor',-570,100);link(pal.outputs[0],colorSplit.inputs[0])
    delta=node('ShaderNodeMath',-360,90);delta.operation='SUBTRACT'
    link(colorSplit.outputs[0],delta.inputs[0]);link(colorSplit.outputs[2],delta.inputs[1])
    mask=node('ShaderNodeMapRange',-170,40);mask.clamp=True
    mask.inputs[1].default_value=.085;mask.inputs[2].default_value=.31
    link(delta.outputs[0],mask.inputs[0])
    atten=node('ShaderNodeMath',30,-50);atten.operation='MULTIPLY'
    link(mask.outputs[0],atten.inputs[0]);link(sep.outputs[0],atten.inputs[1])
    albedo=mix(atten.outputs[0],tone,mix(.74,tone,pal.outputs[0],-100,290),125,300)
    # A fine skin pattern remains in rest-space through bending.
    fiber=node('ShaderNodeTexNoise',-280,900);fiber.inputs['Scale'].default_value=187;fiber.inputs['Detail'].default_value=3.7
    grain=mix(fiber.outputs[0],(.835,.795,.787,1),(1.15,1.17,1.19,1),-30,845)
    detail=node('ShaderNodeMixRGB',220,480);detail.blend_type='MULTIPLY';detail.inputs[0].default_value=1;link(grain,detail.inputs[1]);link(albedo,detail.inputs[2])
    link(mix(nails.outputs[0],detail.outputs[0],(.72,.355,.25,1),435,420),skin.inputs['Base Color'])
    rough=mix(nails.outputs[0],(.49,.49,.49,1),(.27,.27,.27,1),380,670)
    link(rough,skin.inputs['Roughness'])
    noise=node('ShaderNodeTexNoise',-350,-440);noise.inputs['Scale'].default_value=480;noise.inputs['Detail'].default_value=3
    bump=node('ShaderNodeBump',300,-240);bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.016
    link(noise.outputs['Fac'],bump.inputs['Height']);link(bump.outputs['Normal'],skin.inputs['Normal'])
    # Corrective volume change when the fingers flex.
    hand.shape_key_add(name='Basis')
    cup=hand.shape_key_add(name='Palm cupping')
    for i,(x,y,z) in enumerate(verts):
        f=clamp((y-1)/4)*clamp((10.4-y)/3)
        cup.data[i].co.z+=f*(.24*(x/3.5)**2-.085)
        cup.data[i].co.x-=.025*x*f
    if True:
        grip=hand.shape_key_add(name='收指 · 指缝和拇指')
        for i,(x,y,z) in enumerate(verts):
            W=weights[i]
            n=max(W,key=W.get)
            if n.startswith('finger'):
                f=int(n[6])
                strength=sum(v for bone,v in W.items() if bone.startswith('finger%d-'%f))
                if f>1:
                    grip.data[i].co.x+=[0,0,-.48,.00,.16,.38][f]*strength*clamp((y-6.25)/3)
                else:
                    bone=rig.data.bones[n]
                    along=bone.tail_local-bone.head_local
                    rel=Vector((x,y,z))-bone.head_local
                    lateral=rel-along*rel.dot(along)/along.length_squared
                    h=clamp(rel.dot(along)/along.length_squared)
                    flare=.16 if n.endswith("1.R") else .36
                    if n.endswith("3.R"):
                        # Restore fingertip volume lost to subdivision and relaxation.
                        flare+=.24*smooth(clamp((h-.3)/.55))
                        pad_axis=Vector((-.96,.22,.16)).normalized()
                        pad_offset=(.62*smooth(clamp((h-.23)/.8))-.095)
                        grip.data[i].co+=(pad_axis*pad_offset-along*.067*h*h)*strength
                    grip.data[i].co+=flare*strength*lateral
            elif n.startswith('metacarpal'):
                grip.data[i].co.x-=x*.054*clamp((y-3)/5)
    mods=hand.modifiers
    deform=mods.new('Preserve volume','ARMATURE');deform.object=rig;deform.use_deform_preserve_volume=True
    relax_mod=mods.new('Joint relaxation','CORRECTIVE_SMOOTH');relax_mod.factor=.38;relax_mod.iterations=3;relax_mod.use_pin_boundary=True
    sub=mods.new('Smooth silhouette','SUBSURF');sub.levels=2;sub.render_levels=2
    if arg.left:
        for item in [hand,rig]:item.scale.x=-1
    def X(n):return Matrix.Rotation(rad(n),3,'X')
    def Y(n):return Matrix.Rotation(rad(n),3,'Y')
    def Z(n):return Matrix.Rotation(rad(n),3,'Z')
    def basis(v):
        x,y,z=v;return Matrix.Rotation(-atan2(x,y),3,'Z')@Matrix.Rotation(atan2(z,math.hypot(x,y)),3,'X')
    def rest(n):
        b=rig.data.bones[n];return basis(b.tail_local-b.head_local)
    B={n:rest(n) for n in bones}
    local={n:rig.data.bones[n].matrix_local.to_3x3() for n in bones}
    first=sample(0);last={}
    def key(n,D,fr):
        pb=rig.pose.bones[n];pb.rotation_mode='QUATERNION'
        rot=(local[n].transposed()@D@local[n]).to_quaternion().normalized()
        if n in last:rot.make_compatible(last[n])
        last[n]=rot.copy();pb.rotation_quaternion=rot;pb.keyframe_insert('rotation_quaternion',frame=fr,group=n)
    def align(A,B):
        d=(A.normalized()).rotation_difference(B.normalized())
        return d.to_matrix()
    def plane(a,b):
        x=a.normalized()
        z=x.cross(b).normalized()
        return Matrix((x,z.cross(x),z)).transposed()
    last_twist=None
    def arm_pose(p,fr,w):
        global last_twist
        # Two-bone IK with the elbow pole outside the body.
        sec=(fr-1)/RATE
        reach=clamp((p[23]+33)/100)
        S=Vector((-12.13-.17*reach,-1.3+.62*reach,-11.45+1.0*reach))
        W=Vector((p[24]/9.5,(487+p[25])/9.5,13.3+p[23]*.125))
        src=Vector(bones['upperarm01.R'][0])
        el=Vector(bones['lowerarm01.R'][0])
        u=el-src;v=-el
        steady=0.
        if not arg.left and word=='吃饭':
            # Keep the upper arm settled during the two scoops. The wrist
            # follows the forearm's arc while the fingers close at the lips.
            ramp=lambda t:t*t*(3-2*t)
            steady=ramp(sat((sec-6)/12))*ramp(sat((96-sec)/14))
            rest_elbow=Vector((-28.48,-8.06,1.72))
            pivot=S+(rest_elbow-S).normalized()*u.length
            W.x+=.48*steady*sat((p[26]-66)/10)
            height=sqrt(max(.01,v.length**2-(W.x-pivot.x)**2-(W.y-pivot.y)**2))
            W.z+=steady*(pivot.z+height-W.z)
        d=(W-S).normalized();dist=min((W-S).length,u.length+v.length-.15)
        W=S+d*dist
        along=(u.length**2-v.length**2+dist**2)/(2*dist)
        pole=Vector((-19.3,-28.4,1.0) if arg.left else (-25.2,-22.6,1.0))-S
        if not arg.left:
            if word=='再见':pole=Vector((-25,-20,-5))-S
            if word=='对不起':pole=Vector((-31-9*sat((W.y-6)/12),-17+12*sat((W.y-6)/12),2))-S
            if word=='吃饭':pole=Vector((-30-3*sat((W.y+8)/10),-17+7*sat((W.y+8)/10),3.8))-S
        if word in ('不客气','没关系','高兴','认识','回家','爱你'):pole=Vector((-27,-20,1.8))-S
        if word in ('早上好','想你','晚安') and not arg.left:pole=Vector((-31-6*sat((W.y-6)/12),-16+10*sat((W.y-6)/12),2))-S
        if steady>0.:pole=pole.lerp(pivot-S,steady)
        E=S+along*d+(pole-pole.dot(d)*d).normalized()*math.sqrt(max(u.length**2-along**2,0))
        sign=-1 if arg.left else 1
        P=Vector((S.x*sign*.95,S.y-1.19,S.z+1.8))
        A=Vector((E.x*sign,E.y,E.z))
        if not arg.left or motion['two']:
            P.y+=.55*sat((3-W.y)/8)
            sleeve.scale=(1.055,1.055,1)
        sleeve.location=P
        sleeve.rotation_mode='QUATERNION';sleeve.rotation_quaternion=(A-P).to_track_quat('Z','Y')
        for attr in ['location','rotation_quaternion']:sleeve.keyframe_insert(attr,frame=fr)
        up=plane(E-S,W-E)@plane(u,v).transposed()
        low=plane(W-E,S-E)@plane(v,-u).transposed()
        # Distribute forearm twist, then orient the wrist and hand.
        axis=(W-E).normalized()
        x0=low@Vector((1,0,0));x1=w@Vector((1,0,0))
        a0=(x0-x0.dot(axis)*axis).normalized();a1=(x1-x1.dot(axis)*axis).normalized()
        twist=math.atan2(a0.cross(a1).dot(axis),a0.dot(a1))
        if last_twist!=None:twist+=2*math.pi*round((last_twist-twist)/(2*math.pi))
        last_twist=twist
        fore=Matrix.Rotation(twist*.53,3,axis)@low
        end=Matrix.Rotation(twist,3,axis)@low
        key('upperarm01.R',up,fr);key('upperarm02.R',Matrix.Identity(3),fr)
        key('lowerarm01.R',up.transposed()@fore,fr);key('lowerarm02.R',fore.transposed()@end,fr)
        key('wrist.R',end.transposed()@w,fr)
        root=rig.pose.bones['upperarm01.R']
        root.location=local[root.name].transposed()@(S-src)
        root.keyframe_insert('location',frame=fr,group=root.name)

    def pose(p,fr):
        # Pan follows only a small fraction of wrist travel for the tracking close-up.
        mid=78 if arg.left else 176
        dx=(p[24]+mid)*.026;dy=(p[25]+(658 if arg.left else 585))*.016
        bank=p[26]+p[21]
        if arg.left and not arg.avatar:bank-=76
        w=Z(-bank)@X(p[20])@Y(p[22])
        if arg.avatar:arm_pose(p,fr,w)
        else:
            armrot=Z(-bank*.44)@Y(p[22]*.48)@X(p[20]*.34)
            key('lowerarm01.R',armrot,fr);key('lowerarm02.R',Matrix.Identity(3),fr)
            key('wrist.R',armrot.transposed()@w,fr)
            root=rig.pose.bones['lowerarm01.R'];e=root.bone.head_local
            root.location=local[root.name].transposed()@(Vector((dx,dy,p[23]*.04))-e+armrot@e)
            root.keyframe_insert('location',frame=fr,group=root.name)
        cu=clamp((p[12]+p[16]-8)/113)
        if True:
            grip.value=.15+.85*clamp((p[12]-28)/52);grip.keyframe_insert('value',frame=fr)
        cup.value=cu;cup.keyframe_insert('value',frame=fr)
        for i in range(1,5):
            meta=X([0,0,-.6,2,6][i]*cu)
            key('metacarpal%d.R'%i,meta,fr)
            d=meta;curl=0
            for j in range(3):
                n='finger%d-%d.R'%(i+1,j+1);curl+=p[i*4+j]
                target=Z(-p[i*4+3])@X(curl)@B[n].transposed()
                key(n,d.transposed()@target,fr);d=target
        # Coupled thumb abduction, opposition and axial rotation.
        d=Matrix.Identity(3)
        thumb=p[27:36]
        fold=clamp((p[3]-10)/78)
        for j in range(3):
            n='finger1-%d.R'%(j+1)
            v=Vector(thumb[j*3:j*3+3]).normalized()
            shape=align(rig.data.bones[n].tail_local-rig.data.bones[n].head_local,v)
            key(n,d.transposed()@shape,fr);d=shape
    sleeve=make_sleeve(arg.left)
    def bake_hand(depth):
        global last_twist
        last_twist=None
        last.clear()
        for fr in range(1,N*RATE+2):
            t=(fr-1)/RATE
            p=sample(t)
            if depth:p[23]+=8*depth[fr]
            pose(p,fr)
    bake_hand(None)

    if not arg.left and 'contact' in motion:
        from mathutils.bvhtree import BVHTree
        # Solve a small depth offset at the wrist from the subdivided fingertip
        # surface, in camera space. Fit after head, soft tissue and cloth motion.
        dg=bpy.context.evaluated_depsgraph_get()
        samples={}
        for start,end,digit in motion['contact']:
            for fr in range(int(start*RATE)+1,int(end*RATE)+2):
                samples[fr]=digit
        targets={};patches={};depth=[0.]*(N*RATE+2)
        into=Vector((0,0,-1))
        for iteration in range(4):
            adjustments={}
            for fr,digit in samples.items():
                sc.frame_set(fr)
                dg.update()
                skin=hand.evaluated_get(dg)
                if digit not in patches:
                    group=hand.vertex_groups['finger%d-3.R'%digit].index
                    patches[digit]=[v.index for v in skin.data.vertices if any(g.group==group and g.weight>.10 for g in v.groups)]
                if fr not in targets:
                    name='针织上衣 · 领口与衣褶' if word=='我' else '面部 · 眼睑、眉弓、颌骨和唇形'
                    ref=bpy.data.objects[name].evaluated_get(dg)
                    targets[fr]=BVHTree.FromPolygons([ref.matrix_world@v.co for v in ref.data.vertices],[p.vertices[:] for p in ref.data.polygons])
                distances=[]
                for vi in patches[digit]:
                    v=skin.matrix_world @ skin.data.vertices[vi].co
                    hit=targets[fr].ray_cast(v-into*4,into,16)[0]
                    if hit is not None:distances.append(v.z-hit.z)
                gap=min(distances)
                adjustments[fr]=(.004-gap)
                print('Contact',iteration,fr,'gap cm',round(gap,5))
            if max(abs(g) for g in adjustments.values())<.001:break
            # C2 taper back to the authored motion away from contact.
            for j in range(1,len(depth)):
                ref=min(samples,key=lambda k:abs(j-k))
                weight=sat(1-abs(j-ref)/(10 if samples[ref]==2 else 8))
                depth[j]+=adjustments[ref]*weight**3*(10+weight*(6*weight-15))
            bake_hand(depth)
        sc['contact_fit_cm']=json.dumps({f:round(depth[f],5) for f in samples})
        sc.frame_set(1)

    for item in [rig,hand.data.shape_keys]:
        for fc in item.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
# World-space skin fitting for light contact, in centimetres. Use a
# continuous displacement curve, tapering off on approach and release.
if word in ('爱你','早上好','想你','不客气'):
    from mathutils.bvhtree import BVHTree
    a,b={'爱你':(20,41),'早上好':(24,41),'想你':(50,53),'不客气':(96,104)}[word]
    first,lastframe=2*a+1,2*b+1
    armature=bpy.data.objects['拾语 · 手指骨架']
    mesh=bpy.data.objects['拾语 · 手与前臂']
    love=word=='爱你'
    ref=bpy.data.objects['拾语 · 手与前臂.001' if love else '面部 · 眼睑、眉弓、颌骨和唇形']
    axis=Vector((0,1,0) if love else (0,0,1))
    dg=bpy.context.evaluated_depsgraph_get()
    offset={}
    def shift(fr,delta):
        for item in (armature,mesh):
            item.location=axis*delta
            item.keyframe_insert('location',frame=fr)
    for fr in range(first,lastframe+1):
        sc.frame_set(fr);dg.update()
        objA=mesh.evaluated_get(dg);objB=ref.evaluated_get(dg)
        if love:objA,objB=objB,objA
        matA=objA.matrix_world;matB=objB.matrix_world
        tree=BVHTree.FromPolygons([matB@p.co for p in objB.data.vertices],[p.vertices[:] for p in objB.data.polygons])
        distances=[]
        for p in objA.data.vertices:
            v=matA@p.co
            if love:
                if v.y<-9 or v.z<6:continue
                h=tree.ray_cast(v-axis*6,axis,16)[0]
                if h is not None:distances.append(h.y-v.y)
            else:
                if v.y<6 or abs(v.x)>11:continue
                h=tree.ray_cast(v+axis*5,-axis,25)[0]
                if h is not None:distances.append(v.z-h.z)
        offset[fr]=.015-min(distances)
    print('Contact range',word,min(offset.values()),max(offset.values()))
    for fr in range(first-10,lastframe+11):
        k=max(first,min(fr,lastframe));x=sat(1-abs(fr-k)/10)
        shift(fr,offset[k]*x**3*(10+x*(6*x-15)))
    sc['fit_offsets_cm']=json.dumps({k:round(y,5) for k,y in offset.items()})
    sc.frame_set(1)

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.overlay.show_overlays=False
            sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=10
            sp.shading.color_type='MATERIAL'
for material in bpy.data.materials:
    if material.name.startswith('Skin'):material.diffuse_color=(.79,.44,.31,1)
# Keep the fingers inside the camera at every sample.
tips=[]
for fr in range(1,sc.frame_end+1):
    sc.frame_set(fr)
    for pb in rig.pose.bones:
        if pb.name.startswith('finger'):
            tips.extend([rig.matrix_world @ pb.head,rig.matrix_world @ pb.tail])
if not arg.avatar:cam.location.x=(max(p.x for p in tips)+min(p.x for p in tips))/2
if not arg.avatar:cam.location.y=max(p.y for p in tips)-cam.data.ortho_scale*.5+2.05
if True:
    rr=bpy.data.objects['拾语 · 手指骨架']
    prev={};speeds={};maxang=[]
    for fr in range(1,sc.frame_end+1):
        sc.frame_set(fr)
        for n in ['wrist.R','lowerarm01.R','lowerarm02.R','finger1-3.R','finger2-3.R','finger5-3.R']:
            bb=rr.pose.bones[n]
            v=bb.tail.copy()
            q=bb.matrix.to_quaternion()
            if fr>1:
                vv,qq=prev[n]
                speeds.setdefault(n,[]).append((round((v-vv).length,2),round(math.degrees(2*math.acos(min(1,abs(q.dot(qq))))),1),fr))
            prev[n]=v,q
        a=rr.pose.bones['wrist.R'];b=rr.pose.bones['lowerarm02.R']
        maxang.append((round(math.degrees((a.tail-a.head).angle(b.tail-b.head)),1),fr))
    print('IK',word,max(maxang),[(n,max(z),max(z,key=lambda t:t[1])) for n,z in speeds.items()])
sc.frame_set(motion['poster']);sc['motion_file']=Path(arg.motion).name
sc['asset']='MakeHuman MPFB base mesh, rig definitions, weights, morph, nail mask (CC0).'
bpy.context.preferences.filepaths.save_version=0
if not arg.preview:
    sc.render.image_settings.file_format='FFMPEG'
    sc.render.ffmpeg.format='MPEG4'
    sc.render.ffmpeg.codec='H264'
    sc.render.ffmpeg.audio_codec='AAC'
    sc.render.ffmpeg.audio_bitrate=192
    sc.render.ffmpeg.audio_mixrate=48000
    sc.render.filepath='//'+word+'-手语教学.mp4'
    sc.render.ffmpeg.constant_rate_factor='PERC_LOSSLESS'
    sc.render.ffmpeg.gopsize=30
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(word+'-手语教学.blend')),compress=True)
if arg.frames:
    from bpy_extras.object_utils import world_to_camera_view
    rigR=bpy.data.objects['拾语 · 手指骨架']
    for fr in map(int,arg.frames.split(',')):
        sc.frame_set(fr)
        print('Coord',fr,end=' ')
        for n in ['lowerarm01.R','wrist.R','finger1-3.R','finger2-3.R','finger3-3.R','finger4-3.R','finger5-3.R']:
            b=rigR.pose.bones[n];P=b.head if not n.startswith('finger') else b.tail
            print(tuple(round(v,1) for v in P),end=' ')
        print()
    sc.render.image_settings.file_format='PNG'
    for fr in map(int,arg.frames.split(',')):
        sc.frame_set(fr);sc.render.filepath=str(out/(word+'%03d.png'%fr))
        bpy.ops.render.render(write_still=True)
if arg.render:
    sc.render.image_settings.file_format='PNG'
    sc.render.filepath=str(out/'frames'/'hand_')
    bpy.ops.render.render(animation=True)

if arg.video:
    sc.render.image_settings.file_format='FFMPEG'
    sc.render.ffmpeg.format='MPEG4'
    sc.render.ffmpeg.audio_codec='AAC'
    sc.render.ffmpeg.audio_bitrate=192
    sc.render.ffmpeg.audio_mixrate=48000
    sc.render.ffmpeg.codec='H264'
    sc.render.ffmpeg.constant_rate_factor='PERC_LOSSLESS'
    sc.render.ffmpeg.ffmpeg_preset='GOOD'
    sc.render.use_file_extension=True
    sc.render.filepath=str(out/(word+'-手语教学.mp4'))
    bpy.ops.render.render(animation=True)
