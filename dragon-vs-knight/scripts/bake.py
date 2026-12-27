"""The fire: blender -b --factory-startup -P scripts/bake.py -- <detail> <frames> <speed>. Quick look 96 60 75, film 185 132 75 (about 15 minutes)."""
import sys,json,shutil,time,glob; sys.path.insert(0,'scripts'); from shots import *
RES=int(sys.argv[sys.argv.index('--')+1]); END=int(sys.argv[sys.argv.index('--')+2])
shutil.rmtree(FC,ignore_errors=True); os.makedirs(FC)
s=init(samples=8); s.frame_start=1; s.frame_end=END
lo=Vector((-7,-3,0)); hi=Vector((9,20,14))
bpy.ops.mesh.primitive_cube_add(size=1,location=(lo+hi)/2); dom=bpy.context.object; dom.scale=hi-lo; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); dom.name='dom'
bpy.ops.object.modifier_add(type='FLUID'); m=dom.modifiers[-1]; m.fluid_type='DOMAIN'; d=m.domain_settings; d.domain_type='GAS'; d.resolution_max=RES
d.cache_directory=FC; d.cache_frame_start=1; d.cache_frame_end=END; d.cache_type='ALL'; d.cache_data_format='OPENVDB'
d.use_adaptive_domain=False; d.use_collision_border_bottom=True
for k in ('left','right','front','back','top'): setattr(d,'use_collision_border_'+k,False)
d.vorticity=.2; d.burning_rate=.30; d.flame_smoke=.35; d.flame_vorticity=.55; d.flame_max_temp=2.6; d.flame_ignition=1.4; d.alpha=.6; d.beta=.55; d.use_dissolve_smoke=True; d.dissolve_speed=38; d.use_adaptive_timesteps=True; d.cfl_condition=5; d.timesteps_max=5
mp=json.load(open('scripts/mouth.json'))
bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.42); e=bpy.context.object
bpy.ops.object.modifier_add(type='FLUID'); fm=e.modifiers[-1]; fm.fluid_type='FLOW'; f=fm.flow_settings; f.flow_type='FIRE'; f.flow_behavior='INFLOW'; f.fuel_amount=1.7; f.use_initial_velocity=True; f.velocity_factor=0; f.subframes=2; f.surface_distance=.8
for fr,h,T in mp:
    T=Vector(T); di=(HIT-T).normalized(); p=T+di*.55-Vector((0,0,.05)); e.location=p; e.keyframe_insert('location',frame=fr)
    f.velocity_coord=di*float(sys.argv[sys.argv.index('--')+3]); f.keyframe_insert('velocity_coord',frame=fr)
for fr,v in ((1,False),(8,True)): f.use_inflow=v; f.keyframe_insert('use_inflow',frame=fr)
t=time.time()
bpy.context.view_layer.objects.active=dom
with bpy.context.temp_override(object=dom,active_object=dom,scene=s): bpy.ops.fluid.bake_all()
g=sorted(glob.glob(FC+'/data/*.vdb')); print('BAKED',len(g),round(time.time()-t),'s',sum(map(os.path.getsize,g))/1e6,'MB',g[:1])
