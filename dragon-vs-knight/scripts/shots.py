import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
def cape(k,ms,wind=(1.0,-1.0),frames=120,strength=3200,warm=40):
    """cloth cape pinned at the shoulders behind a knight standing at origin facing +Y; back is -Y"""
    nx,ny=34,46; W0,W1,L=.50,1.05,1.42; vs=[];fs=[];uvs=[]
    for j in range(ny):
        t=j/(ny-1)
        for i in range(nx):
            u=i/(nx-1)*2-1; w=(W0+(W1-W0)*t)/2
            vs.append((u*w+math.sin(i*1.3)*.012*(1-t), -.235-.05*(1-u*u)-.22*t+.02*math.sin(i*1.9), 1.585-.05*u*u-L*t*.97)); uvs.append((i/(nx-1),t))
    for j in range(ny-1):
        for i in range(nx-1): a=j*nx+i; fs.append((a,a+1,a+nx+1,a+nx))
    me=bpy.data.meshes.new('cape'); me.from_pydata(vs,[],fs); me.polygons.foreach_set('use_smooth',[True]*len(fs)); o=link(bpy.data.objects.new('cape',me))
    g=o.vertex_groups.new(name='pin'); g.add(list(range(nx)),1,'REPLACE'); g.add(list(range(nx,2*nx)),.6,'REPLACE')
    at=me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices: at.data[li].uv=uvs[me.loops[li].vertex_index]
    for c in ms:
        if any(t in c.name for t in ('underMesh','breastplate','waistclothOuter')):
            q=c.modifiers.new('col','COLLISION'); c.collision.thickness_outer=.012
    m=o.modifiers.new('cloth','CLOTH'); st=m.settings; st.quality=7; st.mass=.22; st.vertex_group_mass='pin'; st.tension_stiffness=25; st.compression_stiffness=25; st.shear_stiffness=12; st.bending_stiffness=.4; st.air_damping=1.2
    m.collision_settings.distance_min=.012; m.collision_settings.use_self_collision=False
    m.point_cache.frame_start=1-warm; m.point_cache.frame_end=frames
    s=bpy.context.scene; s.frame_start=1-warm; s.frame_end=frames
    f=empty('wind',(0,0,1)); f.rotation_mode='QUATERNION'; f.rotation_quaternion=Vector((wind[0],wind[1],.12)).to_track_quat('Z','Y')
    bpy.context.view_layer.objects.active=f; f.select_set(True); bpy.ops.object.forcefield_toggle(); f.field.type='WIND'; f.field.strength=strength; f.field.noise=3; f.field.flow=.4
    r=random.Random(4)
    for fr in range(1-warm,frames+1,9): f.field.strength=strength*r.uniform(.55,1.35); f.field.keyframe_insert('strength',frame=fr)
    t=empty('turb',(.3,-1,1)); bpy.context.view_layer.objects.active=t; bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.ops.object.forcefield_toggle(); t.field.type='TURBULENCE'; t.field.strength=strength*.10; t.field.size=.6; t.field.flow=.3; t.field.noise=2
    sd=o.modifiers.new('s','SUBSURF'); sd.levels=0; sd.render_levels=2; so=o.modifiers.new('t','SOLIDIFY'); so.thickness=.008
    mt=bpy.data.materials.new('cape'); me.materials.append(mt); nt=mt.node_tree; b=bsdf(mt); L=nt.links.new
    tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=7; n.inputs['Detail'].default_value=10; L(tc.outputs['UV'],n.inputs['Vector'])
    sx=nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['UV'],sx.inputs[0])
    d=math_(nt,'MULTIPLY',math_(nt,'POWER',sx.outputs[1],3.0),n.outputs[0]); L(mixrgb(nt,'MIX',d,mixrgb(nt,'MIX',n.outputs[0],(.085,.008,.010),(.028,.004,.006)),(.05,.04,.035)),b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.9; b.inputs['Sheen Weight'].default_value=.12
    # torn hem
    te=nt.nodes.new('ShaderNodeTexNoise'); te.inputs['Scale'].default_value=16; te.inputs['Detail'].default_value=6; L(tc.outputs['UV'],te.inputs['Vector'])
    al=math_(nt,'LESS_THAN',math_(nt,'ADD',sx.outputs[1],math_(nt,'MULTIPLY',te.outputs[0],.30)),1.09); L(al,b.inputs['Alpha'])
    we=nt.nodes.new('ShaderNodeTexWave'); we.inputs['Scale'].default_value=130; L(tc.outputs['UV'],we.inputs['Vector']); bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.12; bp.inputs['Distance'].default_value=.004; L(math_(nt,'ADD',we.outputs[1],n.outputs[0]),bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    m.point_cache.name='c'; ov=bpy.context.copy() if False else None
    with bpy.context.temp_override(scene=s,point_cache=m.point_cache,active_object=o,object=o): bpy.ops.ptcache.bake(bake=True)
    return o
def bits(n,center,size,frames,vel,seed=1,ember=.5,scale=(.004,.014),hot=14,avoid=1.6):
    r=random.Random(seed); em=bpy.data.materials.new('ember'); e=em.node_tree.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,.22,.03,1); e.inputs[1].default_value=hot; em.node_tree.links.new(e.outputs[0],out(em).inputs['Surface']); em['fog']=1
    ash=bpy.data.materials.new('ash'); bsdf(ash).inputs['Base Color'].default_value=(.35,.34,.34,1)
    ms=[]
    for m in (em,ash):
        me=bpy.data.meshes.new('bit'); me.from_pydata([(-1,-.6,0),(.9,-.8,.2),(1.1,.7,0),(-.5,1,.3)],[],[(0,1,2),(0,2,3)]); me.materials.append(m); ms.append(me)
    a,b=frames
    for i in range(n):
        o=link(bpy.data.objects.new('bit',ms[0] if r.random()<ember else ms[1])); k=r.uniform(*scale); o.scale=(k,)*3; o.visible_shadow=False
        p=Vector([center[j]+r.uniform(-1,1)*size[j] for j in range(3)])
        cm=bpy.context.scene.camera
        if cm and (p-Vector(fcurves(cm)[q].evaluate((a+b)/2) for q in range(3))).length<avoid: bpy.data.objects.remove(o); continue
        ph=[r.uniform(0,6.28) for _ in range(6)]; sp=r.uniform(.6,1.4)
        for f in range(a,b+5,5):
            t=(f-(a+b)/2)/24*sp
            o.location=p+Vector(vel)*t+Vector((math.sin(t*2.1+ph[0]),math.sin(t*1.7+ph[1]),math.sin(t*2.6+ph[2])))*.22; o.rotation_euler=(ph[3]+t*4,ph[4]+t*3,ph[5]); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
def mist(cards,color=(.42,.42,.47)):
    m=bpy.data.materials.new('mist'); m['fog']=1; nt=m.node_tree; L=nt.links.new; tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); n.noise_dimensions='4D'; n.inputs['Scale'].default_value=2.2; n.inputs['Detail'].default_value=7
    oi=nt.nodes.new('ShaderNodeObjectInfo'); L(math_(nt,'MULTIPLY',oi.outputs['Random'],50.0),n.inputs['W']); L(tc.outputs['Object'],n.inputs['Vector'])
    ln=nt.nodes.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; L(tc.outputs['Object'],ln.inputs[0]); e=math_(nt,'SUBTRACT',1.0,ln.outputs['Value']); e.node.use_clamp=True
    f=math_(nt,'MULTIPLY',math_(nt,'POWER',e,1.3),math_(nt,'MULTIPLY',math_(nt,'SUBTRACT',n.outputs[0],.33),1.7)); f.node.use_clamp=True
    lp=nt.nodes.new('ShaderNodeLightPath'); f=math_(nt,'MULTIPLY',f,lp.outputs['Is Camera Ray'])
    em=nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value=(*color,1); tr=nt.nodes.new('ShaderNodeBsdfTransparent'); mx=nt.nodes.new('ShaderNodeMixShader'); L(f,mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(em.outputs[0],mx.inputs[2]); L(mx.outputs[0],out(m).inputs['Surface'])
    me=bpy.data.meshes.new('card'); me.from_pydata([(-1,0,-1),(1,0,-1),(1,0,1),(-1,0,1)],[],[(0,1,2,3)]); me.materials.append(m)
    for (x,y,z,w,h,v,fr) in cards:
        o=link(bpy.data.objects.new('mist',me)); o.scale=(w,1,h); key(o,'location',[(1,(x,y,z)),(fr,(x+v,y,z))],'LINEAR')
def turn_helmet(ms,vals):
    """rotate helmet pieces about the neck in world space: vals [(frame,(pitch,yaw))]"""
    bpy.context.view_layer.update(); piv=empty('hp',(0.03,0.03,1.62)); bpy.context.view_layer.update()
    for o in ms:
        if any(t in o.name for t in ('helmet','eyes')): w=o.matrix_world.copy(); o.parent=piv; o.matrix_parent_inverse=piv.matrix_world.inverted(); o.matrix_world=w
    key(piv,'rotation_euler',[(f,(math.radians(p),0,math.radians(y))) for f,(p,y) in vals])
def castle(x,y,s):
    m=bpy.data.materials.new('st'); bsdf(m).inputs['Base Color'].default_value=(.07,.07,.075,1); r=random.Random(2); z0=H(x,y)-8*s/10
    def cyl(cx,cy,rad,h,roof=False):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=rad,depth=h,location=(cx,cy,z0+h/2)); o=bpy.context.object; o.data.materials.append(m)
        for i in range(10):
            a=i*.6283; bpy.ops.mesh.primitive_cube_add(size=rad*.38,location=(cx+math.cos(a)*rad,cy+math.sin(a)*rad,z0+h+rad*.12)); bpy.context.object.data.materials.append(m)
        if roof: bpy.ops.mesh.primitive_cone_add(vertices=24,radius1=rad*1.1,depth=rad*3,location=(cx,cy,z0+h+rad*1.5)); bpy.context.object.data.materials.append(m)
    for dx,dy,rad,h,ro in ((0,0,1.5,9,1),(-3.4,1,1.1,5.6,0),(3,-.5,1.2,6.8,1),(6,1,.9,4.4,0),(-6,0,.8,4,1),(1.4,2,.9,11,1)): cyl(x+dx*s,y+dy*s,rad*s,h*s,ro)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z0+1.6*s)); o=bpy.context.object; o.scale=(12*s,1*s,3.2*s); o.data.materials.append(m)
FC=os.path.join(os.environ.get('FIRE_CACHE') or P('cache'),'dragonfire')   # the baked fire, about 900 MB; bake.py empties this folder before it bakes
OV=(.19,.205,.245)
def shot(n):
    if n==1:
        L_=120; s=init(samples=40,strength=.5,rot=150); terrain(); rocks(80,keep=lambda x,y:abs(x)<3.4 and -9<y<12)
        k,ka,ms=knight(); cape(k,ms,(.9,-.55),L_)
        d,arm,me=dragon(offset=60,speed=1.0); key(d,'location',[(1,(-46,330,92)),(L_,(-6,150,40))],'LINEAR'); d.rotation_euler=(math.radians(-6),math.radians(-9),math.radians(12))
        castle(70,430,5.5)
        sun((62,0,158),3.2,(1,.80,.62),1.5)
        mist([(-20,60,3,55,7,6,L_),(30,110,8,90,16,-8,L_),(-60,170,10,120,24,9,L_),(10,24,.4,26,1.6,3,L_),(40,260,20,190,40,6,L_)],OV)
        c,t=camera([(1,(1.5,-7.4,1.0)),(L_,(1.15,-5.2,1.25))],[(1,(-.6,20,3.7)),(L_,(-.6,20,4.2))],32,4,k); shake(c,.02,30)
        bits(90,(0,-1,2),(5,5,2.4),(1,L_),(1.6,-.8,.35),1,.45); fog_all(OV,.0042,70)
    if n==2:
        L_=84; s=init(samples=48,strength=.46,rot=150); terrain(300); rocks(50,5,keep=lambda x,y:abs(x)<2.5 and abs(y)<3)
        k,ka,ms=knight(); cape(k,ms,(.7,-1),L_); turn_helmet(ms,[(1,(-4.5,2)),(30,(-3.5,1)),(58,(-2,-1.5)),(L_,(-1.8,-1.5))])
        d,arm,me=dragon(offset=5,speed=1.25); key(d,'location',[(1,(6,95,27)),(L_,(-14,-125,17))],'LINEAR')
        sun((38,12,20),4.2,(1,.82,.66),1.5); area((-3,2.5,3),(0,0,1.5),120,(.6,.75,1),2)
        c,t=camera([(1,(.95,2.35,1.38)),(L_,(.7,2.05,1.42))],[(1,(-.05,0,1.64)),(L_,(-.10,0,1.70))],58,2.8,empty('f',(0,.15,1.7))); shake(c,.008,22)
        mist([(0,-50,3,60,9,6,L_),(-30,-110,10,120,22,8,L_)],OV); bits(110,(.3,.8,1.6),(1.6,1.1,.9),(1,L_),(1.3,-.9,.3),2,.5,(.002,.006)); fog_all(OV,.0045,70)
    if n==3:
        L_=96; s=init(samples=40,strength=.42,rot=215); terrain(460); castle(-150,-190,7)
        d,arm,me=dragon(offset=0,speed=1.15); key(d,'location',[(1,(0,150,137)),(L_,(0,60,133))],'LINEAR'); d.rotation_euler=(0,math.radians(-14),0)
        key(d,'rotation_euler',[(1,(math.radians(-2),math.radians(-16),0)),(L_,(math.radians(3),math.radians(8),math.radians(-5)))])
        sun((64,0,-70),2.6,(1,.76,.56),1); area((-60,60,120),(0,100,135),60000,(.7,.8,1),20)
        c,t=camera([(1,(-17,117,128)),(L_,(-25,22,127))],[(1,(3,146,138)),(L_,(3,57,134))],32); shake(c,.25,26)
        mist([(0,-60,45,300,40,20,L_),(-120,-200,60,350,60,20,L_),(80,20,30,160,25,-20,L_)],(.19,.20,.235)); fog_all((.17,.185,.225),.0036,150)
    if n==4:
        L_=108; s=init(samples=40,strength=.46,rot=150); terrain(); rocks(80,keep=lambda x,y:abs(x)<4 and -9<y<14)
        k,ka,ms=knight(); cape(k,ms,(.6,-1.1),L_,4200)
        d,arm,me=dragon(offset=20,speed=1.0); key(d,'location',[(1,(5,44,27)),(60,(2.6,25.5,12.4)),(L_,(2.2,24,11.4))]); d.rotation_euler[0]=math.radians(-14)
        head_ik(arm,[(1,(4.5,37.5,27.5)),(48,(2.8,20.6,14)),(60,(2.4,19.6,13.4)),(72,(1.7,17.3,10)),(L_,(1.5,16.6,9.2))],[(1,(0,3.5,-2))]); jaw(arm,[(1,0),(52,3),(66,34),(94,36),(L_,16)],2,-1)
        sun((60,0,150),3.4,(1,.80,.62),1.5)
        a_=area((-9,4,2),(2,19,11),15000,(1,.82,.66),5); a_=area((14,30,20),(2,20,11),6000,(.6,.74,1),5)
        c,t=camera([(1,(-1.9,-4.6,.75)),(L_,(-1.55,-4.0,.8))],[(1,(1.8,16,10.6)),(60,(1.6,16,7.9)),(L_,(1.4,16,7.2))],24,5.6,k); shake(c,.03,9)
        mist([(0,20,.6,26,2.2,-9,L_),(14,45,3,50,6,-10,L_),(-40,130,10,120,22,9,L_)],OV); bits(170,(0,3,2.5),(7,8,3),(1,L_),(.8,-5.5,.8),3,.4,(.005,.02)); fog_all(OV,.0045,70)
    if n==5:
        L_=72; s=init(samples=48,strength=.36,rot=150); terrain(300)
        d,arm,me=dragon((2.2,24,11.4),offset=112,speed=.6); d.rotation_euler[0]=math.radians(-14)
        head_ik(arm,[(1,(1.8,17.4,10.2)),(34,(1.9,18.0,11.0)),(L_,(1.4,16.6,9.3))],[(1,(0,3.5,-2))]); jaw(arm,[(1,4),(22,8),(48,34),(L_,40)],2,-1)
        sun((55,0,120),3.2,(1,.80,.62),1.5)
        tr=[]
        for f in range(1,L_+1,6):
            s.frame_set(f); v=bw(arm,'fireBreath').copy(); tr.append((f,tuple(v+Vector((-.1,-.1,.1))))); print('HEADPOS',f,v)
        c,t=camera([(1,(-3.9,12.6,8.6)),(L_,(-3.0,12.9,8.2))],tr,40,5.6,bpy.data.objects['hik']); area((-7,12,13),(1.5,17,9.8),1500,(1,.80,.62),4); area((7,20,14),(1.5,17,9.8),1800,(.62,.75,1),3); shake(c,.03,8)
        g=bpy.data.lights.new('gl','POINT'); g.color=(1,.28,.05); g.shadow_soft_size=.12; go=link(bpy.data.objects.new('gl',g)); go.visible_camera=False
        for f in range(1,L_+1,2):
            s.frame_set(f); go.location=bw(arm,'tongue_05')*.55+bw(arm,'fireBreath')*.45+Vector((0,0,.16)); go.keyframe_insert('location',frame=f)
        flicker(go,(30,L_),950,34); s.frame_set(L_)
        bits(120,(0,15,9),(4,4,2.5),(1,L_),(-.6,-3,.8),6,.7,(.004,.012),avoid=3); fog_all(OV,.0045,70)
    if n==6:
        L_=132; s=init(samples=40,strength=.16,rot=150); terrain(); rocks(80,keep=lambda x,y:(abs(x)<5 and -12<y<20) or (x<-2 and y<2 and x>-14))
        k,ka,ms=knight(); cape(k,ms,(.6,-1.1),L_,4200)
        d,arm,me=dragon((2.2,24,11.4),offset=20,speed=1.0); d.rotation_euler[0]=math.radians(-14)
        head_ik(arm,[(1,(1.5,16.6,9.2)),(L_,(1.5,16.6,9.1))],[(1,(0,3.5,-2))]); jaw(arm,[(1,38),(L_,42)],2,-1)
        sun((66,0,150),.8,(1,.72,.5),1.5)
        c,t=camera([(1,(-3.6,-8.2,1.0)),(L_,(-2.7,-6.4,1.05))],[(1,(1.0,10,5.4)),(L_,(.8,10,4.9))],25,5.6,k); shake(c,.035,7)
        for loc,e,sz in (((1,14,7),26000,3),((.5,7.5,2.5),16000,4),((0,5,1.2),3500,3)):
            l=bpy.data.lights.new('f','POINT'); l.color=(1,.36,.09); l.shadow_soft_size=sz*.4; lo=link(bpy.data.objects.new('f',l)); lo.location=loc; lo.visible_camera=False; flicker(lo,(8,L_),e*.55,14,int(loc[1]))
        fire()
        mist([(14,45,3,50,6,-10,L_),(-40,130,10,120,22,9,L_)],(.10,.095,.11)); bits(260,(0,3,2.5),(7,8,3),(1,L_),(.8,-6,1.6),8,.8,(.005,.018)); fog_all((.10,.097,.115),.0045,70)
    bpy.context.scene.view_settings.exposure={6:-.1,5:-.15}.get(n,-.35)
    for m in bpy.data.materials:
        if 'high-poly' in m.name and bsdf(m):
            b=bsdf(m); [m.node_tree.links.remove(l) for k in ('Base Color','Emission Color') for l in list(b.inputs[k].links)]; b.inputs['Base Color'].default_value=(.01,.01,.012,1); b.inputs['Emission Strength'].default_value=0
    bpy.context.scene.frame_start=1; bpy.context.scene.frame_end=L_
    return L_
MOUTH=Vector((1.0,20.0,11.6)); HIT=Vector((.6,7.2,.2))
def fire():
    m=bpy.data.materials.new('fire'); m['fog']=1; nt=m.node_tree; L=nt.links.new; o=out(m)
    for n in [n for n in nt.nodes if n.type=='BSDF_PRINCIPLED']: nt.nodes.remove(n)
    pv=nt.nodes.new('ShaderNodeVolumePrincipled'); fl=nt.nodes.new('ShaderNodeAttribute'); fl.attribute_name='flame'
    cr=nt.nodes.new('ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].position=.0; e[0].color=(.6,.03,.0,1); e[1].position=1; e[1].color=(1,.50,.10,1); x=e.new(.35); x.color=(1,.13,.006,1); x=e.new(.7); x.color=(1,.30,.025,1)
    L(fl.outputs['Fac'],cr.inputs[0]); L(cr.outputs[0],pv.inputs['Emission Color']); L(math_(nt,'MULTIPLY',math_(nt,'POWER',fl.outputs['Fac'],2.0),3.4),pv.inputs['Emission Strength'])
    pv.inputs['Color'].default_value=(.03,.028,.028,1); pv.inputs['Density'].default_value=2.6; ab=nt.nodes.new('ShaderNodeVolumeAbsorption'); ab.inputs[0].default_value=(.05,.02,.01,1); L(math_(nt,'MULTIPLY',fl.outputs['Fac'],1.5),ab.inputs[1]); ad=nt.nodes.new('ShaderNodeAddShader'); L(pv.outputs[0],ad.inputs[0]); L(ab.outputs[0],ad.inputs[1]); L(ad.outputs[0],o.inputs['Volume'])
    v=bpy.data.volumes.new('fire'); fs=sorted(f for f in os.listdir(os.path.join(FC,'data')) if f.endswith('.vdb')); print('VDB',len(fs),fs[0]); v.filepath=os.path.join(FC,'data',fs[0]); v.is_sequence=True; v.frame_duration=len(fs); v.frame_start=1; v.frame_offset=int(''.join(c for c in fs[0] if c.isdigit()))-1
    v.materials.append(m); v.render.step_size=.0; ob=link(bpy.data.objects.new('fire',v)); ob['fire']=1; ob.location=(-7,-3,0)
    bpy.context.scene.frame_set(20); dg=bpy.context.evaluated_depsgraph_get(); bb=[Vector(c) for c in ob.evaluated_get(dg).bound_box]; print('FBB',[round(min(c[i] for c in bb),2) for i in range(3)],[round(max(c[i] for c in bb),2) for i in range(3)]); return ob
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]; n=int(a[0]); L_=shot(n); import time
    if a[1]=='still':
        for f in a[2].split(','): t=time.time(); still(f's{n}_{int(f):03d}',int(f),int(a[3]),int(a[4])); print('STILL',n,f,round(time.time()-t,1))
    else:
        s=bpy.context.scene; os.makedirs(P('f',str(n)),exist_ok=True)
        for f in range(int(a[2]) if len(a)>2 else 1,L_+1):
            p=P('f',str(n),f'{f:04d}.png')
            if os.path.exists(p): continue
            t=time.time(); s.frame_set(f); s.render.filepath=p; bpy.ops.render.render(write_still=True); print('FRAME',n,f,round(time.time()-t,1),flush=True)


