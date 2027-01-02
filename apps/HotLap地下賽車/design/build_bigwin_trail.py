"""The soft light trail of the big-win traffic (BigWinFx.svelte). Original, drawn by formula."""
import numpy as np
from pathlib import Path
from PIL import Image
OUT = Path(__file__).resolve().parents[1] / 'static/assets/sprites/hotlapFx/light_trail.webp'
# trail: head on the right, tail fades left
W,Hh=512,48; y,x=np.mgrid[0:Hh,0:W].astype(float); u=(x+.5)/W; v=((y+.5)/Hh-.5)*2
w=.10+.34*u**1.5; cap=np.clip((1-u)/.035,0,1)**.6
core=np.exp(-(v/(w*.42))**2); halo=np.exp(-(v/w)**2)*.35
a=np.clip((core+halo)*u**1.7*cap,0,1)
a*=np.clip((1-np.abs(v))/.2,0,1)
im=Image.fromarray(np.dstack([np.full(a.shape,255)]*3+[a*255]).astype('uint8'),'RGBA'); im.save(OUT, 'WEBP',quality=90)
