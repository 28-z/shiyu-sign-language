"""Run via Blender -b --factory-startup --python build.py -- [motion.json] [flags]."""
import bpy, os, sys, json, math, argparse
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
from math import radians as rad, atan2, sin, cos
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent/'拾语-Blender手部'
ap=argparse.ArgumentParser()
ap.add_argument('motion',nargs='?',default=str(HERE/'你好-动作.json'))
ap.add_argument('--out',default=str(HERE))
ap.add_argument('--video',action='store_true')
ap.add_argument('--render',action='store_true')
ap.add_argument('--preview',action='store_true')
ap.add_argument('--avatar',action='store_true')
ap.add_argument('--left',action='store_true')
ap.add_argument('--size',type=int,default=1080)
ap.add_argument('--samples',type=int,default=8)
ap.add_argument('--frames',default='')
arg=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
arg.avatar=True
motion=json.loads(Path(arg.motion).read_text('utf-8'))
data=json.loads((ROOT/('arm.json' if arg.avatar else 'hand.json')).read_text('utf-8'))
out=Path(arg.out).resolve()
out.mkdir(parents=True,exist_ok=True)
keys=motion['keys'];N=motion['frames']
assert motion['version'] in (1,2) and motion['fps']==30 and 1<=N<=300 and len(keys)>0
assert all(len(k['p'])==(54 if motion['version']==2 else 23) and all(math.isfinite(a) for a in k['p']) and 0<=k['t']<=N for k in keys)
assert all(a['t']<b['t'] for a,b in zip(keys,keys[1:]))
if arg.avatar and motion['version']!=2:ap.error('人物模式请选择双手动作 JSON')
if motion['version']==1:arg.left=motion.get('side')==-1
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
    return p[27:] if arg.left else p[:27]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=.01
sc.render.engine='CYCLES';sc.cycles.samples=arg.samples
sc.cycles.use_denoising=True
if hasattr(sc.cycles,"denoising_use_gpu"):sc.cycles.denoising_use_gpu=True
sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=2
sc.cycles.use_adaptive_sampling=False;sc.cycles.seed=14
sc.render.use_persistent_data=True;sc.render.fps=30
sc.render.resolution_x=sc.render.resolution_y=arg.size
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.compression=15
sc.render.film_transparent=False
sc.frame_start=1;sc.frame_end=N;sc.render.filepath='//frames/hand_'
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
def lips():
    # Each ring follows the lip seam of the supplied frontal portrait.
    def material(name,color):
        m=bpy.data.materials.new(name);m.use_nodes=True
        nt=m.node_tree;es=nt.nodes.new('ShaderNodeEmission');es.inputs[0].default_value=(*color,1)
        nt.links.new(es.outputs[0],nt.nodes['Material Output'].inputs[0]);return m
    cavity=material('口腔',(.085,.014,.012))
    tooth=material('上齿',(.88,.75,.61))
    tongue=material('舌面',(.32,.055,.044))
    face=bpy.data.objects['拾语 · 正面角色图'].data.materials[0]
    # frame, mouth opening, width, rounding
    cues=[(0,0,1,0),(15,0,1,0),(17,.95,1.01,0),(19,4.9,1.05,0),(21,6.7,1.1,0),
          (24,6.15,1.09,0),(27,4.4,1.06,0),(29,2,1.025,0),(31,0,1,0),(43,0,1,0),
          (45,2.6,.96,.06),(47,8.4,.95,.18),(49,14.8,.975,.22),(51,16,.97,.31),
          (53,14,.88,.52),(55,12.9,.74,.76),(57,8.2,.64,.94),(59,4.6,.79,.59),
          (61,.45,.98,.06),(63,0,1,0),(108,0,1,0)]
    n=64
    def coord(x,y,z):return ((x-573)/9.5,(487-y)/9.5,z)
    def geom(kind,op,width,roundness):
        pts=[];uv=[]
        for j in range(13 if kind in ('upper','lower') else 4):
            for i in range(n+1):
                f=(i/n*2-1); u=f*57
                r=min(1,abs(u)/35)
                arch=(1-r*r)**(.85-.25*roundness)
                center=357.05-8.8*r*r
                stretch=1+(width-1)*(1-max(0,(abs(u)-33)/24))
                inner=op*arch
                yTop=center-.23*inner+1.6*arch*roundness
                yBottom=yTop+inner
                if kind in ('upper','lower'):
                    frac=j/12
                    upper=kind=='upper'
                    bound=338 if upper else 389
                    offset=(bound-center)*frac
                    fade=(1-frac)**(1.6 if upper else 1)
                    px=573+u*(1+(stretch-1)*fade)
                    y=center+offset+((yTop if upper else yBottom)-center)*fade
                    z=.035+arch*(.04+.22*math.exp(-((abs(offset)-3)/3)**2)+.07*roundness)*fade
                    uv.append(((573+u)/2720,1-(center+offset)/1530))
                else:
                    px=573+u*stretch
                    v=j/3
                    # Rounded 3D tooth edge and lower tongue inside the moving aperture.
                    if kind=='cavity': y=yTop+inner*v; z=.07
                    elif kind=='teeth':
                        q=max(0,1-(r/.83)**4)
                        y=yTop+min(3.6,op*(.68-.43*roundness))*arch*q*v;z=.085+.015*arch
                    else:
                        q=max(0,1-(r/.73)**2)
                        y=yBottom-inner*.27*q*v;z=.089
                pts.append(coord(px,y,z))
        return pts,uv
    for kind,material1 in [('cavity',cavity),('teeth',tooth),('tongue',tongue),('upper',face),('lower',face)]:
        pts,uv=geom(kind,0,1,0);faces=[]
        for j in range(len(pts)//(n+1)-1):
            for i in range(n):
                a=j*(n+1)+i;faces.append((a,a+1,a+n+2,a+n+1))
        mesh=bpy.data.meshes.new(kind);mesh.from_pydata(pts,[],faces);mesh.update()
        ob=obj('口型 · '+kind,mesh);ob.visible_shadow=False;ob.visible_diffuse=False;ob.visible_glossy=False
        mesh.materials.append(material1)
        if uv:
            layer=mesh.uv_layers.new(name='Actor')
            for lp in mesh.loops:layer.data[lp.index].uv=uv[lp.vertex_index]
        ob.shape_key_add(name='Basis')
        for idx,(t0,opening,wide,roundness) in enumerate(cues):
            if not opening:continue
            k=ob.shape_key_add(name=('你' if t0<32 else '好')+' %03d'%t0)
            shape,_=geom(kind,opening,wide,roundness)
            for v,co in zip(k.data,shape):v.co=co
            for t1,v in ((cues[idx-1][0],0),(t0,1),(cues[idx+1][0],0)):
                k.value=v;k.keyframe_insert('value',frame=t1+1)
        for fc in mesh.shape_keys.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
    for k,title in [(0,'准备'),(18,'你 · 食指向前'),(34,'收回食指'),(45,'好 · 拇指展开'),(55,'点赞定型'),(63,'静止')]:
        sc.timeline_markers.new(title,frame=k+1)
    seq=sc.sequence_editor_create()
    seq.strips.new_sound('普通话 · 你好',str(HERE/'你好.wav'),1,1)
    sc.render.use_sequencer=True
    sc.sync_mode='AUDIO_SYNC'

def teacher():
    # Polygon follows the front-view silhouette on the original turnaround.
    line=[(377,566),(388,545),(400,516),(416,480),(432,458),(444,449),(518,421),(527,415),(534,404),(534,389),(506,364),(501,350),(497,374),(489,354),(470,324),(465,242),(482,192),(507,169),(544,153),(616,151),(664,183),(681,221),(677,293),(659,350),(645,378),(642,349),(611,389),(612,405),(620,418),(630,422),(697,446),(709,452),(718,462),(735,493),(753,536),(769,566),(748,581),(724,594),(695,608),(683,586),(678,635),(676,684),(681,705),(687,737),(700,775),(711,827),(706,832),(715,875),(715,928),(431,928),(431,871),(439,832),(434,826),(444,780),(458,730),(467,691),(469,659),(466,621),(462,586),(452,608),(420,593),(396,580)]
    # Explicitly keep the light parts of the eyes and face opaque.
    c=bpy.data.meshes.new('Front cutout')
    c.from_pydata([((u-573)/9.5,(487-v)/9.5,0) for u,v in line],[],[list(reversed(range(len(line))))]);c.update()
    uv=c.uv_layers.new(name='Actor')
    for l in c.loops:
        x,y=line[l.vertex_index];uv.data[l.index].uv=(x/2720,1-y/1530)
    o=obj('拾语 · 正面角色图',c)
    o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
    m=bpy.data.materials.new('Character');m.use_nodes=True;c.materials.append(m)
    nt=m.node_tree;nt.nodes.clear()
    def mk(name,x,y):
        n=nt.nodes.new('ShaderNode'+name);n.location=x,y;return n
    L=nt.links.new
    def calc(op,a,b,x,y):
        n=mk('Math',x,y);n.operation=op
        for i,w in enumerate([a,b]):
            if hasattr(w,'node'):L(w,n.inputs[i])
            else:n.inputs[i].default_value=w
        return n.outputs[0]
    tex=mk('TexImage',-1200,200);tex.image=bpy.data.images.load(str(ROOT/'teacher.png'));tex.image.pack()
    sep=mk('SeparateColor',-890,200);L(tex.outputs[0],sep.inputs[0])
    rgb=mk('RGBToBW',-890,370);L(tex.outputs[0],rgb.inputs[0])
    chroma=calc('SUBTRACT',sep.outputs[0],sep.outputs[2],-660,160)
    sat=calc('MULTIPLY',chroma,6,-470,160)
    lum=calc('SUBTRACT',.57,rgb.outputs[0],-660,390)
    dark=calc('MULTIPLY',lum,10,-470,390)
    uvnode=mk('UVMap',-1190,-200);uvnode.uv_map='Actor'
    dist=mk('VectorMath',-910,-210);dist.operation='DISTANCE';L(uvnode.outputs[0],dist.inputs[0]);dist.inputs[1].default_value=(573/2720,1-290/1530,0)
    eyes=calc('LESS_THAN',dist.outputs['Value'],.026,-660,-140)
    alpha=calc('MAXIMUM',calc('MAXIMUM',dark,sat,-260,330),eyes,-60,200)
    e=mk('Emission',100,440);L(tex.outputs[0],e.inputs['Color']);e.inputs['Strength'].default_value=1.27
    tr=mk('BsdfTransparent',120,-20)
    blend=mk('MixShader',360,210);L(alpha,blend.inputs[0]);L(tr.outputs[0],blend.inputs[1]);L(e.outputs[0],blend.inputs[2])
    L(blend.outputs[0],mk('OutputMaterial',620,260).inputs[0])

if arg.avatar:
    teacher()
    lips()
    cam.data.type='PERSP';cam.data.lens=106;cam.location=(0,1.6,229)
    cam.data.clip_end=500
    bg.scale.x=bg.scale.y=2

    bg.location.z=-39
    plain=back.node_tree.nodes.new('ShaderNodeEmission')
    plain.inputs[0].default_value=(.82,.87,.96,1)
    back.node_tree.links.new(plain.outputs[0],back.node_tree.nodes['Material Output'].inputs[0])
    for o in sc.objects:
        if o.type=='LIGHT':
            o.location*=2.9
            o.data.energy*=8.5
            o.data.size*=2.9
            point(o,(0,-6,12))
            o.visible_camera=False
    light("Bounce",(0,-29,44),(1,.94,.88),14300,38)
for side in ([False,True] if arg.avatar else [arg.left]):
    arg.left=side
    # Preserve original topology and UVs. Discard the unused upper arm.
    orig=data['verts']; faces=[];tex=[]
    for f,uv in zip(data['faces'],data['uv']):
        if all((orig[i][1]>-35 and orig[i][0]<18 and orig[i][2]<7.6) if arg.avatar else orig[i][1]>-17.5 for i in f):faces.append(f);tex.append(uv)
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
    skin.inputs['Subsurface Weight'].default_value=.068;skin.inputs['Subsurface Scale'].default_value=.10
    skin.inputs['Subsurface Radius'].default_value=(1,.41,.24)
    nails=image(ROOT/'nails.jpg','MPFB',-850,660,True)
    pal=image(ROOT.parent/'拾语-自然手部造型参考.png','Palm detail',-860,260)
    reg=node('ShaderNodeVertexColor',-820,-120);reg.layer_name='Region'
    sep=node('ShaderNodeSeparateColor',-590,-100);link(reg.outputs[0],sep.inputs[0])
    tone=mix(sep.outputs[1],(.627,.285,.158,1),(.665,.239,.142,1),-340,330)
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
    link(mix(nails.outputs[0],albedo,(.73,.365,.25,1),380,420),skin.inputs['Base Color'])
    rough=mix(nails.outputs[0],(.49,.49,.49,1),(.27,.27,.27,1),380,670)
    link(rough,skin.inputs['Roughness'])
    noise=node('ShaderNodeTexNoise',-350,-440);noise.inputs['Scale'].default_value=820;noise.inputs['Detail'].default_value=3
    bump=node('ShaderNodeBump',300,-240);bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.016
    link(noise.outputs['Fac'],bump.inputs['Height']);link(bump.outputs['Normal'],skin.inputs['Normal'])
    if arg.avatar:
        # Occlude the rear upper arms with the projected edge of each short sleeve.
        geo=node('ShaderNodeNewGeometry',-850,-720)
        xyz=node('ShaderNodeSeparateXYZ',-650,-720);link(geo.outputs['Position'],xyz.inputs[0])
        def mathnode(op,a,b,x,y):
            t=node('ShaderNodeMath',x,y);t.operation=op
            for k,v in enumerate([a,b]):
                if hasattr(v,'node'):link(v,t.inputs[k])
                else:t.inputs[k].default_value=v
            return t.outputs[0]
        xx=mathnode('ABSOLUTE',xyz.outputs[0],0,-430,-690)
        edge=mathnode('MULTIPLY',xx,.557,-240,-730)
        edge=mathnode('SUBTRACT',edge,19.5,-60,-730)
        above=mathnode('GREATER_THAN',xyz.outputs[1],edge,145,-730)
        rear=mathnode('LESS_THAN',xyz.outputs[2],1.3,145,-905)
        mask=mathnode('MULTIPLY',above,rear,345,-740)
        clear=node('ShaderNodeBsdfTransparent',740,-450)
        mixnode=node('ShaderNodeMixShader',1020,0)
        link(mask,mixnode.inputs[0]);link(skin.outputs[0],mixnode.inputs[1]);link(clear.outputs[0],mixnode.inputs[2])
        nodes['Material Output'].location=(1260,180)
        link(mixnode.outputs[0],nodes['Material Output'].inputs[0])
    # Corrective volume change when the fingers flex.
    hand.shape_key_add(name='Basis')
    cup=hand.shape_key_add(name='Palm cupping')
    for i,(x,y,z) in enumerate(verts):
        f=clamp((y-1)/4)*clamp((10.4-y)/3)
        cup.data[i].co.z+=f*(.24*(x/3.5)**2-.085)
        cup.data[i].co.x-=.025*x*f
    if not arg.left:
        grip=hand.shape_key_add(name='收指 · 指缝和拇指')
        for i,(x,y,z) in enumerate(verts):
            W=weights[i]
            n=max(W,key=W.get)
            if n.startswith('finger'):
                f=int(n[6])
                strength=sum(v for bone,v in W.items() if bone.startswith('finger%d-'%f))
                if f>1:
                    grip.data[i].co.x+=[0,0,-.39,.025,.13,.30][f]*strength*clamp((y-6.25)/3)
                else:
                    bone=rig.data.bones[n]
                    along=bone.tail_local-bone.head_local
                    rel=Vector((x,y,z))-bone.head_local
                    lateral=rel-along*rel.dot(along)/along.length_squared
                    grip.data[i].co+=(.18 if n.endswith("1.R") else .36)*strength*lateral
            elif n.startswith('metacarpal'):
                grip.data[i].co.x-=x*.054*clamp((y-3)/5)
    mods=hand.modifiers
    deform=mods.new('Preserve volume','ARMATURE');deform.object=rig;deform.use_deform_preserve_volume=True
    smooth=mods.new('Joint relaxation','CORRECTIVE_SMOOTH');smooth.factor=.38;smooth.iterations=3;smooth.use_pin_boundary=True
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
    def arm_pose(p,fr,w):
        # Two-bone IK with the elbow pole outside the body.
        S=Vector((-13.1,-.6,-13.9))
        W=Vector((p[24]/9.5,(487+p[25])/9.5,14.5+p[23]*.114))
        src=Vector(bones['upperarm01.R'][0])
        el=Vector(bones['lowerarm01.R'][0])
        u=el-src;v=-el
        d=(W-S).normalized();dist=min((W-S).length,u.length+v.length-.15)
        W=S+d*dist
        along=(u.length**2-v.length**2+dist**2)/(2*dist)
        pole=Vector((-24,-22,1.7))-S
        E=S+along*d+(pole-pole.dot(d)*d).normalized()*math.sqrt(max(u.length**2-along**2,0))
        up=plane(E-S,W-E)@plane(u,v).transposed()
        low=plane(W-E,S-E)@plane(v,-u).transposed()
        # Distribute forearm twist, then orient the wrist and hand.
        axis=(W-E).normalized()
        x0=low@Vector((1,0,0));x1=w@Vector((1,0,0))
        a0=(x0-x0.dot(axis)*axis).normalized();a1=(x1-x1.dot(axis)*axis).normalized()
        twist=math.atan2(a0.cross(a1).dot(axis),a0.dot(a1))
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
        w=Z(-bank)@Y(p[22])@X(p[20])
        if arg.avatar:arm_pose(p,fr,w)
        else:
            armrot=Z(-bank*.44)@Y(p[22]*.48)@X(p[20]*.34)
            key('lowerarm01.R',armrot,fr);key('lowerarm02.R',Matrix.Identity(3),fr)
            key('wrist.R',armrot.transposed()@w,fr)
            root=rig.pose.bones['lowerarm01.R'];e=root.bone.head_local
            root.location=local[root.name].transposed()@(Vector((dx,dy,p[23]*.04))-e+armrot@e)
            root.keyframe_insert('location',frame=fr,group=root.name)
        cu=clamp((p[12]+p[16]-8)/113)
        if not arg.left:
            grip.value=clamp((p[8]-45)/32);grip.keyframe_insert('value',frame=fr)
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
        amount=clamp((88-p[3])/78)
        for j in range(3):
            n='finger1-%d.R'%(j+1)
            shape=Y(-(p[3]-40)*.93)@Z(-(p[0]-44))
            if j>0:shape=shape@Z(.82*(p[1]-12))
            if j>1:shape=shape@Z(.9*(p[2]-8))
            if not arg.left:
                folded=[(.21,.80,.56),(-.51,.68,.53),(-.92,-.29,.18)]
                upright=[(.67,.45,.59),(.94,.15,.32),(.84,.42,.34)]
                v=Vector(folded[j]).normalized().slerp(Vector(upright[j]).normalized(),amount)
                shape=align(rig.data.bones[n].tail_local-rig.data.bones[n].head_local,v)
            key(n,d.transposed()@shape,fr);d=shape
    for fr in range(1,N+2):pose(sample(fr-1),fr)
    for item in [rig,hand.data.shape_keys]:
        for fc in item.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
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
for fr in range(1,N+1):
    sc.frame_set(fr)
    for pb in rig.pose.bones:
        if pb.name.startswith('finger'):
            tips.extend([rig.matrix_world @ pb.head,rig.matrix_world @ pb.tail])
if not arg.avatar:cam.location.x=(max(p.x for p in tips)+min(p.x for p in tips))/2
if not arg.avatar:cam.location.y=max(p.y for p in tips)-cam.data.ortho_scale*.5+2.05
sc.frame_set(min(36,N));sc['motion_file']=Path(arg.motion).name
sc['asset']='MakeHuman MPFB base mesh, rig definitions, weights, morph, nail mask (CC0).'
bpy.context.preferences.filepaths.save_version=0
if not arg.preview:
    sc.render.image_settings.file_format='FFMPEG'
    sc.render.ffmpeg.format='MPEG4'
    sc.render.ffmpeg.codec='H264'
    sc.render.ffmpeg.audio_codec='AAC'
    sc.render.ffmpeg.audio_bitrate=192
    sc.render.ffmpeg.audio_mixrate=48000
    sc.render.filepath='//你好-手语示范.mp4'
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'你好-口型与手势.blend'),compress=True)
if arg.frames:
    sc.render.image_settings.file_format='PNG'
    for fr in map(int,arg.frames.split(',')):
        sc.frame_set(fr);sc.render.filepath=str(out/(('actor' if arg.avatar else 'test')+'%03d.png'%fr))
        bpy.ops.render.render(write_still=True)
if arg.render:
    sc.render.filepath=str(out/'frames'/'hand_')
    bpy.ops.render.render(animation=True)

if arg.video:
    sc.render.image_settings.file_format='FFMPEG'
    sc.render.ffmpeg.format='MPEG4'
    sc.render.ffmpeg.audio_codec='AAC'
    sc.render.ffmpeg.audio_bitrate=192
    sc.render.ffmpeg.audio_mixrate=48000
    sc.render.ffmpeg.codec='H264'
    sc.render.ffmpeg.constant_rate_factor='HIGH'
    sc.render.ffmpeg.ffmpeg_preset='GOOD'
    sc.render.use_file_extension=True
    sc.render.filepath=str(out/'你好-手语示范.mp4')
    bpy.ops.render.render(animation=True)
