# Recolors the shipped Bedside Ref icon PNGs (burgundy and gold) to HCAVa navy and a warm white book. Run once on fresh copies of the shipped icons: python3 recolor_icons.py icon-192.png icon-512.png icon-1024.png apple-touch-icon.png favicon-32.png
import sys, numpy as np
from PIL import Image
B=np.array([134,38,57.]); G=np.array([250.5,201,82.])
NB=np.array([0x16,0x3c,0x75]); NG=np.array([0xf7,0xf3,0xec])   # navy background, warm white book
def rec(src,dst):
    a=np.asarray(Image.open(src).convert('RGB')).astype(float)
    d=G-B; t=np.clip(((a-B)@d)/(d@d),0,1)[...,None]
    o=NB.astype(float)+(NG-NB)*t
    Image.fromarray(o.round().astype('uint8')).save(dst)
for f in sys.argv[1:]: rec(f,f)
