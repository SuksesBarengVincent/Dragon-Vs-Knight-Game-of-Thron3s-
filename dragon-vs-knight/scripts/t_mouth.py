"""Writes scripts/mouth.json: where the mouth is on every frame of the fire shot. Run again after moving the dragon in shot 6."""
import sys; sys.path.insert(0,'scripts'); from shots import *
s=init(samples=8); d,arm,me=dragon((2.2,24,11.4),offset=20); d.rotation_euler[0]=math.radians(-14)
head_ik(arm,[(1,(1.5,16.6,9.2)),(132,(1.5,16.6,9.1))],[(1,(0,3.5,-2))]); jaw(arm,[(1,38),(132,42)],2,-1)
path=[]
for f in range(1,133,3):
    s.frame_set(f); h=bw(arm,'head').copy(); T=bw(arm,'tongue_05').copy(); path.append((f,h,T))
    if f%12==1: print('MP',f,[round(x,2) for x in h],[round(x,2) for x in bw(arm,'fireBreath')],[round(x,2) for x in T])
import json; json.dump([(f,list(h),list(T)) for f,h,T in path],open('scripts/mouth.json','w'))
c,t=camera((-5,11,9),(1.6,16.5,9.6),40); sun((50,0,-60),4); s.render.resolution_y=804; 


still('m1',60,50,16)
