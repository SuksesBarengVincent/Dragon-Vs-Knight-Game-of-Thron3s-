import sys,glob
from PIL import Image
fs=sorted(sum([glob.glob(a) for a in sys.argv[3:]],[])); c=int(sys.argv[2]); ims=[Image.open(f).convert('RGB') for f in fs]
w,h=ims[0].size; W=Image.new('RGB',(w*c,h*((len(ims)+c-1)//c)))
for i,m in enumerate(ims): W.paste(m.resize((w,h)),((i%c)*w,(i//c)*h))
W.save(sys.argv[1])
