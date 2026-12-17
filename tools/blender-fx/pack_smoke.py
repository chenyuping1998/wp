from PIL import Image, ImageFilter
import numpy as np, os
D='E:/stake/tmp/blender_fx/smoke/'; W,H=96,192
y=np.linspace(0,1,H)[:,None]                     # 0 top .. 1 bottom (the flame)
fade=np.clip(y*1.5,0,1)**1.3*np.clip((1-y)*10,0,1)*np.ones((1,W))
sheet=Image.new('RGBA',(W*8,H*4)); frames=[]
for f in range(32):
    im=Image.open(f'{D}smoke_{f:02d}.png').convert('RGBA').resize((W,H),Image.LANCZOS).filter(ImageFilter.GaussianBlur(3))
    a=np.array(im).astype(float); a[...,3]*=fade
    for c in range(3): a[...,c]=255
    im=Image.fromarray(a.astype('uint8')); sheet.paste(im,((f%8)*W,(f//8)*H)); frames.append(im)
out='E:/stake/wp/apps/MummyMayhem木乃伊/static/assets/sprites/blenderFx/smoke.webp'
sheet.save(out,quality=75,method=6); sheet.save('E:/stake/wp/tools/blender-fx/packed/smoke.webp',quality=75,method=6)
print(os.path.getsize(out)//1024,'KB')
prev=Image.new('RGBA',(W*6,H),(60,45,35,255))
for c,f in enumerate((0,5,10,16,22,28)): prev.alpha_composite(frames[f],(c*W,0))
prev.save('E:/stake/tmp/blender_fx/smoke_prev.png')
