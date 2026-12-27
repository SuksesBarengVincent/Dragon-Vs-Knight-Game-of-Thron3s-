import bpy,math,os,random,sys
from mathutils import Vector,Euler,Matrix,noise,Quaternion
ROOT=os.getcwd()
def P(*a): return os.path.join(ROOT,*a)
def use_gpu(c):
    """Cycles on the best graphics card it finds, or on the processor."""
    pr = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try: pr.compute_device_type = kind
        except TypeError: continue
        pr.get_devices(); on = [d for d in pr.devices if d.type == kind]
        if on:
            for d in pr.devices: d.use = d.type == kind
            c.device = "GPU"; print("CYCLES ON", kind, flush=True); return kind
    c.device = "CPU"; print("CYCLES ON CPU: this will be slow", flush=True)
def init(sky='belfast_sunset_puresky',rot=0,strength=1.0,samples=48,res=(1920,804)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.engine='CYCLES'; s.render.fps=24
    c=s.cycles; use_gpu(c); c.samples=samples; c.use_adaptive_sampling=True; c.adaptive_threshold=0.04
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
    try: c.denoising_use_gpu=True
    except Exception: pass
    c.max_bounces=5; c.diffuse_bounces=2; c.glossy_bounces=2; c.transmission_bounces=2; c.transparent_max_bounces=12; c.volume_bounces=0
    c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4
    s.render.use_persistent_data=True; s.render.use_motion_blur=True; s.render.motion_blur_shutter=0.5
    s.render.resolution_x,s.render.resolution_y=res; s.render.resolution_percentage=100
    s.view_settings.view_transform='AgX'
    try: s.view_settings.look='AgX - High Contrast'
    except Exception as e: print('look',e)
    s.render.image_settings.file_format='PNG'
    w=bpy.data.worlds.new('w'); s.world=w; nt=w.node_tree; bg=[n for n in nt.nodes if n.type=='BACKGROUND'][0]
    e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(P('assets',sky,sky+'.hdr'))
    m=nt.nodes.new('ShaderNodeMapping'); t=nt.nodes.new('ShaderNodeTexCoord'); m.inputs['Rotation'].default_value[2]=math.radians(rot)
    nt.links.new(t.outputs['Generated'],m.inputs[0]); nt.links.new(m.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=strength
    return s
def link(o): bpy.context.scene.collection.objects.link(o); return o
def empty(n,loc=(0,0,0),par=None):
    o=link(bpy.data.objects.new(n,None)); o.location=loc
    if par: o.parent=par
    return o
def imp(path):
    b=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new=[o for o in bpy.data.objects if o not in b]
    for o in list(new):
        if o.name.startswith('Icosphere'): new.remove(o); bpy.data.objects.remove(o)
    return new
def fcurves(id):
    ad=id.animation_data; a=ad.action
    for l in a.layers:
        for st in l.strips:
            for cb in st.channelbags: return cb.fcurves
def ease(id,path=None,mode='BEZIER'):
    for f in fcurves(id):
        for k in f.keyframe_points: k.interpolation=mode
def key(o,path,vals,mode='BEZIER'):
    for f,v in vals: 
        setattr(o,path,v); o.keyframe_insert(path,frame=f)
    for fc in fcurves(o):
        if fc.data_path==path:
            for k in fc.keyframe_points: k.interpolation=mode
def bsdf(m): return next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
def out(m): return next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
def math_(nt,op,a,b=None):
    n=nt.nodes.new('ShaderNodeMath'); n.operation=op
    for i,v in enumerate((a,b)):
        if v is None: continue
        if isinstance(v,(int,float)): n.inputs[i].default_value=v
        else: nt.links.new(v,n.inputs[i])
    return n.outputs[0]
def mixrgb(nt,mode,fac,a,b):
    n=nt.nodes.new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=mode
    ins=[i for i in n.inputs if i.enabled]
    for i,v in zip(ins,(fac,a,b)):
        if isinstance(v,(int,float)): i.default_value=v
        elif isinstance(v,tuple): i.default_value=(*v[:3],1)
        else: nt.links.new(v,i)
    return [o for o in n.outputs if o.enabled][0]
def fog_all(color=(.42,.42,.47),density=0.006,H=60,skip=()):
    for m in bpy.data.materials:
        if m.name in skip or not m.node_tree or m.get('fog'): continue
        nt=m.node_tree; o=out(m)
        if not o.inputs['Surface'].links: continue
        src=o.inputs['Surface'].links[0].from_socket
        cd=nt.nodes.new('ShaderNodeCameraData'); ge=nt.nodes.new('ShaderNodeNewGeometry'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(ge.outputs['Position'],sx.inputs[0])
        z=math_(nt,'MAXIMUM',sx.outputs[2],0.0); h=math_(nt,'EXPONENT',math_(nt,'MULTIPLY',z,-1/H))
        f=math_(nt,'SUBTRACT',1.0,math_(nt,'EXPONENT',math_(nt,'MULTIPLY',math_(nt,'MULTIPLY',cd.outputs['View Distance'],-density),h)))
        lp=nt.nodes.new('ShaderNodeLightPath'); f=math_(nt,'MULTIPLY',f,lp.outputs['Is Camera Ray'])
        em=nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value=(*color,1); mx=nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(f,mx.inputs[0]); nt.links.new(src,mx.inputs[1]); nt.links.new(em.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],o.inputs['Surface']); m['fog']=1
def camera(loc,tgt,lens=35,fstop=None,focus=None):
    s=bpy.context.scene; c=bpy.data.cameras.new('cam'); c.lens=lens; c.clip_end=6000; c.clip_start=.05; o=link(bpy.data.objects.new('cam',c)); s.camera=o
    t=empty('camtgt'); con=o.constraints.new('TRACK_TO'); con.target=t; con.track_axis='TRACK_NEGATIVE_Z'; con.up_axis='UP_Y'
    key(o,'location',loc if isinstance(loc,list) else [(1,loc)]); key(t,'location',tgt if isinstance(tgt,list) else [(1,tgt)])
    if fstop: c.dof.use_dof=True; c.dof.aperture_fstop=fstop; c.dof.focus_object=focus
    return o,t
def shake(o,amp=.01,scale=18,seed=0):
    for fc in fcurves(o):
        if fc.data_path=='location':
            m=fc.modifiers.new('NOISE'); m.strength=amp; m.scale=scale; m.phase=seed+fc.array_index*37
def sun(rot,energy=3,color=(1,.86,.72),angle=2):
    l=bpy.data.lights.new('sun','SUN'); l.energy=energy; l.color=color; l.angle=math.radians(angle); o=link(bpy.data.objects.new('sun',l)); o.rotation_euler=[math.radians(a) for a in rot]; return o
def area(loc,tgt,energy,color=(1,.4,.1),size=2):
    l=bpy.data.lights.new('a','AREA'); l.energy=energy; l.color=color; l.size=size; o=link(bpy.data.objects.new('a',l)); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
def flicker(l,frames,base,ramp=8,seed=1):
    r=random.Random(seed)
    a,b=frames
    for f in range(a,b+1,2): l.data.energy=base*min(1,(f-a)/ramp)*r.uniform(.72,1.2); l.data.keyframe_insert('energy',frame=f)
# ---------- terrain
def H(x,y):
    r=math.hypot(x,y); v=Vector((x,y,0))
    h=noise.fractal(v*.05,1,2,5)*.9*min(1,(r/8)**1.5)+noise.fractal(v*.5+Vector((9,3,1)),1,2,4)*.07
    d=max(0,r-70); valley=min(1,(abs(x+y*.08)/170)**1.3) if y>0 else 1
    if d>0:
        k=min(1,d/260); k=k*k*(3-2*k)
        h+=k*(.12+.88*valley)*(noise.ridged_multi_fractal(v*.0042+Vector((3.3,7.7,0)),1.0,2.1,7,1.0,2.0)*95+10)
    return h
def terrain(n=420,snow=.55):
    vs=[];fs=[]
    def g(i): u=2*i/(n-1)-1; return math.copysign(abs(u)**2.6*1300+abs(u)*18,u)
    c=[g(i) for i in range(n)]
    for y in c:
        for x in c: vs.append((x,y,H(x,y)))
    for j in range(n-1):
        for i in range(n-1): a=j*n+i; fs.append((a,a+1,a+n+1,a+n))
    me=bpy.data.meshes.new('ter'); me.from_pydata(vs,[],fs); me.polygons.foreach_set('use_smooth',[True]*len(fs)); o=link(bpy.data.objects.new('ter',me))
    m=bpy.data.materials.new('ter'); me.materials.append(m); nt=m.node_tree; b=bsdf(m); L=nt.links.new
    tc=nt.nodes.new('ShaderNodeTexCoord')
    def tex(a,k,sc,non=False):
        i=nt.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(P('assets',a,'textures',f'{a}_{k}_2k.jpg'),check_existing=True); i.projection='BOX'; i.projection_blend=.3
        if non: i.image.colorspace_settings.name='Non-Color'
        mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(sc,)*3; L(tc.outputs['Object'],mp.inputs[0]); L(mp.outputs[0],i.inputs[0]); return i.outputs[0]
    def noi(sc,det=6,lo=.45,hi=.6):
        k=nt.nodes.new('ShaderNodeTexNoise'); k.inputs['Scale'].default_value=sc; k.inputs['Detail'].default_value=det; L(tc.outputs['Object'],k.inputs['Vector'])
        r=nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value=lo; r.inputs[2].default_value=hi; L(k.outputs[0],r.inputs[0]); return r.outputs[0]
    n1=noi(.18); near=mixrgb(nt,'MIX',n1,tex('aerial_rocks_02','diff',.16),tex('burned_ground_01','diff',.3))
    near=mixrgb(nt,'MULTIPLY',.75,near,(.36,.35,.36)); hsn=nt.nodes.new('ShaderNodeHueSaturation'); hsn.inputs['Saturation'].default_value=.45; L(near,hsn.inputs['Color']); near=hsn.outputs[0]; far=mixrgb(nt,'MULTIPLY',.6,tex('cliff_side','diff',.018),(.26,.27,.31)); hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=.22; L(far,hs.inputs['Color']); far=hs.outputs[0]
    ge=nt.nodes.new('ShaderNodeNewGeometry'); sp=nt.nodes.new('ShaderNodeVectorMath'); sp.operation='LENGTH'; L(ge.outputs['Position'],sp.inputs[0])
    fr=nt.nodes.new('ShaderNodeMapRange'); fr.inputs[1].default_value=70; fr.inputs[2].default_value=140; L(sp.outputs['Value'],fr.inputs[0])
    col=mixrgb(nt,'MIX',fr.outputs[0],near,far)
    sn=nt.nodes.new('ShaderNodeSeparateXYZ'); L(ge.outputs['Normal'],sn.inputs[0])
    sr=nt.nodes.new('ShaderNodeMapRange'); sr.inputs[1].default_value=.62; sr.inputs[2].default_value=.84; L(sn.outputs[2],sr.inputs[0])
    sf=math_(nt,'MULTIPLY',math_(nt,'MULTIPLY',sr.outputs[0],math_(nt,'ADD',math_(nt,'MULTIPLY',math_(nt,'MULTIPLY',fr.outputs[0],noi(.045,13,.40,.56)),.9),math_(nt,'MULTIPLY',noi(.55,9,.52,.60),snow))),1.0)
    sf.node.use_clamp=True
    col=mixrgb(nt,'MIX',sf,col,(.62,.66,.72)); L(col,b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.88; b.inputs['Specular IOR Level'].default_value=.3
    nm=nt.nodes.new('ShaderNodeNormalMap'); L(mixrgb(nt,'MIX',n1,tex('aerial_rocks_02','nor_gl',.16,True),tex('burned_ground_01','nor_gl',.3,True)),nm.inputs['Color']); nm.inputs[0].default_value=1.0
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.6; bp.inputs['Distance'].default_value=7.0
    cn=nt.nodes.new('ShaderNodeTexNoise'); cn.inputs['Scale'].default_value=.07; cn.inputs['Detail'].default_value=12; L(tc.outputs['Object'],cn.inputs['Vector']); L(math_(nt,'MULTIPLY',cn.outputs[0],fr.outputs[0]),bp.inputs['Height']); L(nm.outputs[0],bp.inputs['Normal']); L(bp.outputs[0],b.inputs['Normal'])
    return o
def rocks(count=70,seed=3,keep=lambda x,y:False):
    r=random.Random(seed); src=[]
    for a in ('namaqualand_boulder_02','namaqualand_boulder_05','namaqualand_cliff_02'):
        ob=[o for o in imp(P('assets',a,a+'.gltf')) if o.type=='MESH'][0]; src.append(ob); b=bsdf(ob.data.materials[0]); nt=ob.data.materials[0].node_tree
        l=b.inputs['Base Color'].links[0].from_socket; nt.links.new(mixrgb(nt,'MULTIPLY',.8,l,(.42,.41,.42)),b.inputs['Base Color']); ob.hide_render=True; ob.location=(0,0,-500)
    for i in range(count):
        a=r.uniform(0,6.283); d=5+r.random()**1.6*85; x,y=d*math.cos(a),d*math.sin(a)
        if keep(x,y): continue
        big=r.random()<.10 and d>30; s=src[2] if big else r.choice(src[:2]); o=link(s.copy()); o.hide_render=False
        k=r.uniform(.5,1.1) if big else r.uniform(.12,.5)*(1+d/35); o.scale=(k*r.uniform(.8,1.2),k,k*r.uniform(.7,1.1)); o.location=(x,y,H(x,y)-.12*k); o.rotation_mode='XYZ'; o.rotation_euler=(r.uniform(-.2,.2),r.uniform(-.2,.2),r.uniform(0,6.28))
# ---------- dragon
def dragon(loc=(0,0,0),scale=7,offset=0,speed=1.0,dark=(.10,.085,.085)):
    new=imp(P('assets','dragon','dragon.glb')); arm=[o for o in new if o.type=='ARMATURE'][0]; me=[o for o in new if o.type=='MESH'][0]
    root=empty('DR',loc); mid=empty('DRm',(0,0,-3.1*scale),root); mid.scale=(scale,)*3
    for o in new:
        if o.parent is None: o.parent=mid
    for fc in fcurves(arm):
        for k in fc.keyframe_points:
            for a in ('co','handle_left','handle_right'): v=getattr(k,a); v[0]=(v[0]-offset)/speed+1
    g=me.vertex_groups; wing={x.index for x in g if any(t in x.name for t in ('fingerD','fingerE','fingerF','fingerG','wingFlap'))}
    at=me.data.attributes.new('wing','FLOAT','POINT'); at.data.foreach_set('value',[min(1,sum(e.weight for e in v.groups if e.group in wing)) for v in me.data.vertices])
    sd=me.modifiers.new('sub','SUBSURF'); sd.levels=0; sd.render_levels=1
    m=me.data.materials[0]; nt=m.node_tree; b=bsdf(m); L=nt.links.new
    bc=b.inputs['Base Color']; src=bc.links[0].from_socket
    hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=.55; L(src,hs.inputs['Color'])
    gm=nt.nodes.new('ShaderNodeGamma'); gm.inputs[1].default_value=1.35; L(hs.outputs[0],gm.inputs[0])
    wa=nt.nodes.new('ShaderNodeAttribute'); wa.attribute_name='wing'
    tint=mixrgb(nt,'MIX',wa.outputs['Fac'],tuple(d*3.2 for d in dark),(.42,.20,.17)); col=mixrgb(nt,'MULTIPLY',1.0,gm.outputs[0],tint)
    L(col,bc)
    # scales: UV voronoi bump
    uv=nt.nodes.new('ShaderNodeTexCoord'); vo=nt.nodes.new('ShaderNodeTexVoronoi'); vo.feature='SMOOTH_F1'; vo.inputs['Smoothness'].default_value=.35; vo.inputs['Scale'].default_value=230; L(uv.outputs['UV'],vo.inputs['Vector'])
    v2=nt.nodes.new('ShaderNodeTexNoise'); v2.inputs['Scale'].default_value=60; v2.inputs['Detail'].default_value=10; L(uv.outputs['UV'],v2.inputs['Vector'])
    hh=math_(nt,'ADD',math_(nt,'MULTIPLY',vo.outputs['Distance'],math_(nt,'SUBTRACT',-1.0,math_(nt,'MULTIPLY',wa.outputs['Fac'],-.85))),math_(nt,'MULTIPLY',v2.outputs[0],.35))
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.07; L(hh,bp.inputs['Height'])
    ni=b.inputs['Normal']
    if ni.links: L(ni.links[0].from_socket,bp.inputs['Normal'])
    L(bp.outputs[0],ni)
    for l in list(b.inputs['Metallic'].links): nt.links.remove(l)
    b.inputs['Metallic'].default_value=0
    for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
    L(math_(nt,'ADD',math_(nt,'MULTIPLY',v2.outputs[0],.35),.27),b.inputs['Roughness'])
    tr=nt.nodes.new('ShaderNodeBsdfTranslucent'); L(mixrgb(nt,'MULTIPLY',1.0,src,(.75,.26,.14)),tr.inputs[0]); L(bp.outputs[0],tr.inputs['Normal'])
    mx=nt.nodes.new('ShaderNodeMixShader'); L(math_(nt,'MULTIPLY',wa.outputs['Fac'],.42),mx.inputs[0]); o=out(m); L(o.inputs['Surface'].links[0].from_socket,mx.inputs[1]); L(tr.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs['Surface'])
    if b.inputs['Emission Color'].links: b.inputs['Emission Strength'].default_value=3
    m.use_backface_culling=False
    return root,arm,me
def bone(arm,pre): return next(b for b in arm.pose.bones if b.name.split('.')[0]==pre)
def bw(arm,pre,tail=False): b=bone(arm,pre); return arm.matrix_world@(b.tail if tail else b.head)
def drop_anim(arm,pre):
    n=bone(arm,pre).name; fc=fcurves(arm)
    for f in [f for f in fc if f'"{n}"' in f.data_path]: fc.remove(f)
def jaw(arm,vals,axis=0,sign=1):
    b=bone(arm,'jaw_01'); drop_anim(arm,'jaw_01'); b.rotation_mode='QUATERNION'; base=b.rotation_quaternion.copy()
    for f,deg in vals:
        ax=[0,0,0]; ax[axis]=1; b.rotation_quaternion=base@Quaternion(ax,math.radians(deg)*sign); b.keyframe_insert('rotation_quaternion',frame=f)
def head_ik(arm,pos,look,chain=10):
    bpy.context.scene.frame_set(20); hb=bone(arm,'head'); M=(arm.matrix_world@hb.matrix).to_3x3().normalized(); fw=(root_of(arm).matrix_world.to_3x3().normalized()@Vector((0,-1,-.12))).normalized()
    best=max(((M.col[i].dot(fw)*sg,i,sg) for i in range(3) for sg in (1,-1))); print('HEADAXIS',best)
    t=empty('hik'); key(t,'location',pos); l=empty('hlook'); key(l,'location',look)
    c=bone(arm,'neck_11').constraints.new('IK'); c.target=t; c.chain_count=chain; c.iterations=60
    d=hb.constraints.new('DAMPED_TRACK'); d.target=l; d.track_axis=('TRACK_' if best[2]>0 else 'TRACK_NEGATIVE_')+'XYZ'[best[1]]; d.influence=.85
    return t,l
def root_of(o):
    while o.parent: o=o.parent
    return o
# ---------- knight
def knight(loc=(0,0,0),rotz=180,scale=.0108):
    new=imp(P('assets','heavy','heavy.glb')); arm=[o for o in new if o.type=='ARMATURE'][0]
    k=empty('KN',loc); k.scale=(scale,)*3; k.rotation_euler[2]=math.radians(rotz)
    for o in new:
        if o.parent is None: o.parent=k
    for m in {m for o in new if o.type=='MESH' for m in o.data.materials}:
        b=bsdf(m)
        if not b: continue
        nt=m.node_tree; bc=b.inputs['Base Color']
        if bc.links: nt.links.new(mixrgb(nt,'MULTIPLY',.75,bc.links[0].from_socket,(.45,.45,.48)),bc)
        rg=b.inputs['Roughness']; tn=nt.nodes.new('ShaderNodeTexNoise'); tn.inputs['Scale'].default_value=9; tn.inputs['Detail'].default_value=9
        tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['UV'],tn.inputs['Vector'])
        if rg.links: r=math_(nt,'ADD',rg.links[0].from_socket,math_(nt,'MULTIPLY',math_(nt,'SUBTRACT',tn.outputs[0],.42),.7)); r.node.use_clamp=True; nt.links.new(r,rg)
    return k,arm,[o for o in new if o.type=='MESH']
def still(name,frame,pct=50,samples=24):
    s=bpy.context.scene; s.render.resolution_percentage=pct; s.cycles.samples=samples; s.frame_set(frame); s.render.filepath=P('renders',name+'.png'); bpy.ops.render.render(write_still=True)
