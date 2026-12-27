import subprocess,sys,os
"""Grade, sound and cuts. python scripts/assemble.py film [out.mp4]   or   test <in.png> <out.png> ... to try the grade on stills."""
L=[120,84,96,108,72,132]; START={6:27}                 # frames in each shot; shot 6 enters late, when the fire is already pouring
TOTAL=sum(L)-sum(v-1 for v in START.values())
def vf(test=False):
    return ("split[a][b];[b]format=gbrp,curves=all='0/0 0.62/0 0.85/0.55 1/1',gblur=sigma=26[g];[a]format=gbrp[a1];[a1][g]blend=all_mode=screen:all_opacity=0.38,"
     "curves=r='0/0 0.25/0.215 0.6/0.61 1/1':g='0/0 0.25/0.22 0.6/0.585 1/0.99':b='0/0.012 0.25/0.245 0.6/0.585 1/0.95',eq=saturation=1.12:gamma=1.22,vignette=PI/6,unsharp=5:5:0.35,noise=alls=5:allf=t"+("" if test else ",fade=t=in:st=0:d=0.8,fade=t=out:st="+f"{TOTAL/24-.867:.2f}"+":d=0.8")+",format=yuv420p")
if sys.argv[1]=='test':
    for i,o in zip(sys.argv[2::2],sys.argv[3::2]): subprocess.run(['ffmpeg','-v','error','-y','-i',i,'-filter_complex',vf(True),'-frames:v','1',o],check=True)
else:
    os.makedirs('renders',exist_ok=True)
    with open('renders/list.txt','w') as f:
        for n,k in enumerate(L,1):
            for i in range(START.get(n,1),k+1): p=f'f/{n}/{i:04d}.png'; assert os.path.exists(p),p; f.write(f"file '../{p}'\nduration {1/24:.8f}\n")
    subprocess.run(['ffmpeg','-v','error','-y','-r','24','-f','concat','-safe','0','-i','renders/list.txt','-i','renders/audio.wav','-filter_complex','[0:v]setpts=N/24/TB,'+vf()+'[v]','-map','[v]','-map','1:a','-r','24','-c:v','libx264','-preset','slow','-crf','20','-c:a','aac','-b:a','256k','-frames:v',str(TOTAL),'-t',f'{TOTAL/24:.4f}','-movflags','+faststart',sys.argv[2] if len(sys.argv)>2 else 'dragon_and_knight.mp4'],check=True)

