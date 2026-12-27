"""The soundtrack, all synthesised: wind, drone, wings, roar, fire. python scripts/audio.py writes renders/audio.wav. Times are seconds in the finished film."""
import os
import numpy as np
os.makedirs("renders",exist_ok=True)
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
SR=48000; T=26.3; N=int(SR*T); rng=np.random.default_rng(7); mix=np.zeros((N,2)); send=np.zeros((N,2)); t=np.arange(N)/SR
def bp(x,lo,hi,o=2):
    if lo is None: s=butter(o,hi,'low',fs=SR,output='sos')
    elif hi is None: s=butter(o,lo,'high',fs=SR,output='sos')
    else: s=butter(o,[lo,hi],'band',fs=SR,output='sos')
    return sosfilt(s,x)
nz=lambda n:rng.standard_normal(n)
def nrm(x): return x/(np.abs(x).max()+1e-9)
def smooth(n,pts): x,y=zip(*pts); return np.interp(np.arange(n)/SR,x,y)
def add(x,at,g=1,pan=0,wet=.3):
    i=int(at*SR); x=x[:max(0,N-i)]; st=np.stack([x*np.sqrt((1-pan)/2),x*np.sqrt((1+pan)/2)],1)*g*1.414; mix[i:i+len(x)]+=st; send[i:i+len(x)]+=st*wet
# wind
for ch,sd in ((0,0),(1,1)):
    m=np.interp(t,np.linspace(0,T,40),rng.uniform(.35,1,40)); w=nrm(bp(nz(N),140,700))*.7+nrm(bp(nz(N),500,1900))*.25*m
    lev=np.interp(t,[0,1,8.5,9,12.5,13,19.9,20.3,25.5,26.2],[0,.16,.14,.24,.24,.2,.2,.1,.1,0]); mix[:,ch]+=w*m*lev
# drone
d=sum(np.sin(2*np.pi*f*t+p)*a for f,a,p in ((36.7,.8,0),(36.95,.7,1),(73.4,.4,2),(73.9,.35,.4),(110,.14,1.2),(110.4,.14,2),(146.8,.07,0),(174.6,.06,1)))
mix+= (d*np.interp(t,[0,3,12.5,17,20,25,26.2],[0,.07,.10,.13,.16,.14,0]))[:,None]
def pad(at,dur,fs,g):
    n=int(dur*SR); tt=np.arange(n)/SR; x=np.zeros(n)
    for f in fs:
        for dt in (-.006,-.002,.003,.007):
            ph=2*np.pi*np.cumsum(f*(1+dt+.003*np.sin(2*np.pi*4.7*tt+f)))/SR; x+=((ph/np.pi)%2-1)
    x=bp(x,120,1100); add(nrm(x)*np.sin(np.pi*np.clip(tt/dur,0,1))**.8,at,g,0,.8)
pad(.4,5.2,(146.8,220,293.7),.05); pad(5,4,(146.8,233,349),.06); pad(8.3,4.8,(196,293.7,392,466),.09); pad(12.4,5,(146.8,220,311),.08); pad(19.9,6,(146.8,220,293.7,349,587),.12)
def boom(at,g,f0=70,dur=2.2):
    n=int(dur*SR); tt=np.arange(n)/SR; x=np.sin(2*np.pi*np.cumsum(30+f0*np.exp(-tt*14))/SR)*np.exp(-tt*2.6)+bp(nz(n),None,220)*np.exp(-tt*16)*2; add(np.tanh(x*1.6),at,g,0,.5)
def braam(at,g,dur=2.8):
    n=int(dur*SR); tt=np.arange(n)/SR; x=np.zeros(n)
    for f in (36.7,55,73.4,73.9,110): x+=((f*tt*(1+.002*np.sin(5*tt)))%1*2-1)
    e=np.minimum(1,tt/.05)*np.exp(-tt*1.3); x=bp(np.tanh(x*.7),40,900)+.5*bp(np.tanh(x),40,2200)*np.exp(-tt*5); add(nrm(x)*e,at,g,0,.6)
for a,g in ((8.5,.35),(12.5,.4),(20.0,.55)): boom(a,g); braam(a,g*.6)
boom(5,.28)
b=12.5; k=0
while b<19.6: boom(b+.0,.16+.012*k,90,.9); boom(b+.28,.10+.008*k,110,.6); b+=.92 if b<17 else .46; k+=1
n=int(3*SR); tt=np.arange(n)/SR; r=bp(nz(n),300,5000)*(tt/3)**3; add(nrm(r),17.05,.16,0,.4)
def whoosh(at,g,dur=1.1,lo=45,hi=420,pan=0):
    n=int(dur*SR); u=np.linspace(0,1,n); e=np.sin(np.pi*u**.7)**2.2; x=nrm(bp(nz(n),lo,hi))*e+.5*nrm(bp(nz(n),400,1700))*e**3+.7*np.sin(2*np.pi*np.cumsum(58-20*u)/SR)*e**2; add(x,at-dur*.45,g,pan,.35)
for a,g,p in ((2.75,.10,-.2),(6.2,.34,-.2),(6.75,.42,.2),(8.3,.12,.3),(10.0,.36,.2),(11.5,.16,-.2),(13.4,.42,0),(15.1,.2,.1),(16.9,.42,0),(18.0,.34,-.3),(20.9,0,0),(21.6,.2,0),(23.3,.35,0)): whoosh(a,g,1.2 if g>.3 else .9,pan=p)
def roar(at,dur,g,f=(70,128,92,52),grit=1):
    n=int(dur*SR); u=np.linspace(0,1,n); f0=np.interp(u,[0,.22,.6,1],f)*(1+.05*bp(nz(n),None,18)*8); ph=np.cumsum(f0)/SR
    src=sum(((ph*m)%1*2-1)*a for m,a in ((1,1),(.5,.9),(1.503,.5),(2.01,.35)))
    am=1+.75*np.sin(2*np.pi*np.cumsum(27+9*np.sin(u*9))/SR); src=np.tanh((src*am+nz(n)*.9*grit)*1.4)
    y=sum(bp(src,c*.75,c*1.3)*a for c,a in ((170,1.5),(420,1.3),(850,.9),(1500,.5),(2900,.28)))+bp(src,30,120)*1.4
    e=np.interp(u,[0,.09,.55,.8,1],[0,1,.9,.45,0]); add(np.tanh(nrm(y)*2.2)*e,at,g,.05,.7)
roar(14.75,2.3,.62); roar(14.8,2.1,.3,(140,250,180,90)); roar(17.1,1.7,.24,(34,40,38,30),.5); roar(18.55,1.6,.42,(60,95,120,130)); roar(2.0,2.4,.05,(90,150,120,70))
# fire
n=int(5.9*SR); tt=np.arange(n)/SR; e=np.interp(tt,[0,.12,.6,4.6,5.6,5.9],[0,1,.85,.9,.2,0]); fl=1+.35*nrm(bp(nz(n),None,9))
for p in (-.8,.8):
    x=nrm(bp(np.cumsum(nz(n)),35,None))*.5+nrm(bp(nz(n),60,480))*.9+nrm(bp(nz(n),700,4500))*.35; c=(rng.random(n)>.99965)*rng.uniform(.3,1,n); c=bp(np.convolve(c,np.exp(-np.arange(400)/60),'same'),900,None)
    add(np.tanh(x*fl)*e+nrm(c)*.25*e,19.95,.36,p,.25)
boom(20.0,.5,60,2.5)
# embers/armour
for a in (5.9,7.4):
    m=int(.7*SR); q=np.arange(m)/SR; add(sum(np.sin(2*np.pi*f*q)*np.exp(-q*k) for f,k in ((2130,22),(3480,30),(5210,40),(1270,26)))*np.minimum(1,q/.002),a,.012,-.3,.6)
ir=np.stack([nz(int(2.6*SR))*np.exp(-np.arange(int(2.6*SR))/SR*2.3) for _ in (0,1)],1); ir=np.stack([bp(ir[:,i],150,4200) for i in (0,1)],1); ir/=np.sqrt((ir**2).sum(0))
wet=np.stack([fftconvolve(send[:,i],ir[:,i])[:N] for i in (0,1)],1); y=mix+wet*.55
y*=np.interp(t,[0,.3,23.3,24.38],[0,1,1,0])[:,None]; y=np.tanh(y*1.5); y=y/np.abs(y).max()*.93
wavfile.write('renders/audio.wav',SR,(y*32767).astype(np.int16)); 
for a in range(0,26,2): print(a,round(20*np.log10(np.sqrt((y[a*SR:(a+2)*SR]**2).mean())+1e-9),1))
