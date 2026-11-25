"""舉高用近手前臂 → <who>/layers/arm_r_lower_up.png（2026-11-12）
來源：raise/<who>_候選1.png（第五階段 Codex 交件，去背、膚色校正、縮到目標寬度；關節點在 raise/info.json）。
放進休息姿勢的前臂骨頭座標：手肘點對到休息手肘、手腕點對到休息手腕；沿前臂方向壓扁成休息長度（÷S），橫向不變。
套動作工具在手舉高時把前臂骨頭拉長 S 倍（raiseForearm），壓扁的圖就恢復成完整長度。印出每位的 S。"""
import json, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from splitlib import HERE, biggest
W,H=1024,1536
REST={'dj':((757,567),(683,501)),'host':((729,566),(733,482))}
PICK={'dj':'dj_候選1','host':'host_候選1'}
info=json.load(open(HERE/'raise'/'info.json'))
out={}
for who,(En,Wn) in REST.items():
    inf=info[PICK[who]]; src=Image.open(HERE/'raise'/f"{PICK[who]}.png").convert('RGBA')
    Eu=np.array(inf['elbow'],float); Wu=np.array(inf['wrist'],float)
    En=np.array(En,float); Wn=np.array(Wn,float)
    Lup=np.linalg.norm(Wu-Eu); Ln=np.linalg.norm(Wn-En); S=Lup/Ln
    a=(Wu-Eu)/Lup; p=np.array([-a[1],a[0]])
    u=(Wn-En)/Ln; n=np.array([-u[1],u[0]])
    V=np.stack([a,p],1); U=np.stack([u,n],1)
    Ainv=V@np.diag([S,1.0])@U.T          # 目標 → 來源
    off=Eu-Ainv@En
    im=src.transform((W,H),Image.AFFINE,(Ainv[0,0],Ainv[0,1],off[0],Ainv[1,0],Ainv[1,1],off[1]),resample=Image.BICUBIC)
    arr=np.array(im); al=arr[...,3]
    keep=biggest(al>=128); arr[...,3]=np.where(keep,255,0).astype(np.uint8); arr[~keep]=0
    Image.fromarray(arr,'RGBA').save(HERE/who/'layers'/'arm_r_lower_up.png')
    out[who]=round(S,3); print(who,'來源骨長',round(Lup,1),'休息骨長',round(Ln,1),'S',round(S,3),'像素',int(keep.sum()))
json.dump(out,open(HERE/'raise'/'scale.json','w'))
