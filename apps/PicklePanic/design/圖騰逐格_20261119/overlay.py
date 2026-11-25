# rest outline (magenta) over drawings 2..7 of work/final_<SYM>.npz -> work/overlay_all.jpg (review aid)
import sys, numpy as np; from PIL import Image
from scipy import ndimage as ndi
codes = sys.argv[1:] or ['H1','H2','H3','H4','W','S','P']; rows=[]
for c in codes:
    z=np.load(f'work/final_{c}.npz'); rest=z['orig']; S=rest.shape[0]
    e=(rest[...,3]>128)^ndi.binary_erosion(rest[...,3]>128,iterations=max(2,S//340))
    t=[]
    for k in ['orig','f2','f3','f4','f5','f6','f7']:
        x=z[k]; a=x[...,3:4]/255; im=(x[...,:3]*a+np.array([216,210,237])*(1-a)).astype(np.uint8)
        if k!='orig': im[e]=(255,0,200)
        t.append(Image.fromarray(im).resize((300,300),Image.LANCZOS))
    r=Image.new('RGB',(2100,300)); [r.paste(im,(i*300,0)) for i,im in enumerate(t)]; rows.append(r)
o=Image.new('RGB',(2100,300*len(rows))); [o.paste(r,(0,i*300)) for i,r in enumerate(rows)]; o.save('work/overlay_all.jpg',quality=85)
