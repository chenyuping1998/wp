"""The feather of the big-win wings (BigWinFx.svelte). Original, drawn by formula."""
import numpy as np
from pathlib import Path
from PIL import Image
OUT = Path(__file__).resolve().parents[1] / 'static/assets/sprites/valkissFx/wing_feather.webp'
# feather: root at the bottom centre, tip up; white, alpha carries the shape
W,L=96,384; S=2
y,x=np.mgrid[0:L*S,0:W*S].astype(float); u=1-(y+.5)/(L*S); v=((x+.5)/(W*S)-.5)*2
bend=.16*np.sin(u*np.pi*.9); v=v-bend
half=.62*np.clip(u/.16,0,1)**.7*np.sqrt(np.clip(1-((u-.35)/.65).clip(0,1)**2.6,0,1))
side=np.where(v<0,.72,1.0); r=np.abs(v)/(half*side+1e-6)
edge=np.clip((1-r)/.28,0,1)
barb=.93+.07*np.sin((u*40-np.abs(v)*8)*2*np.pi*.5)
shaft=np.exp(-(v/.035)**2)*np.clip(1-u*.9,0,1)
a=edge*(.66+.22*u)*barb*np.clip(u/.05,0,1)+shaft*.55*(u>.01)*(half>0)
a=np.clip(a,0,1)*np.clip((1-u)/.03,0,1)
im=Image.fromarray(np.dstack([np.full(a.shape,255)]*3+[a*255]).astype('uint8'),'RGBA').resize((W,L),Image.LANCZOS)
im.save(OUT, 'WEBP',quality=90)
