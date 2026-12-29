"""Draws the poses pose.mjs writes with the rig's own sheet (every slot in draw order), without a browser."""
import json, numpy as np, cv2
X0,Y0,W,H=-290,-900,580,910
def page(p):
    im=cv2.imread(p,cv2.IMREAD_UNCHANGED).astype(np.float32)/255; im[...,:3]*=im[...,3:]; return im
def draw(frame,pg,ss=2,box=(X0,Y0,W,H),skip=(),bg=(.91,.843,.784)):
    x0,y0,w,h=box; ph,pw=pg.shape[:2]; acc=np.zeros((h*ss,w*ss,4),np.float32)
    for s in frame['slots']:
        if s['slot'] in skip: continue
        v=(np.array(s['v'],np.float32).reshape(-1,2)-[x0,y0])*ss; uv=np.array(s['uvs'],np.float32).reshape(-1,2)*[pw,ph]; T=np.array(s['t']).reshape(-1,3)
        lo=np.maximum(np.floor(v.min(0)).astype(int),0); hi=np.minimum(np.ceil(v.max(0)).astype(int)+1,[w*ss,h*ss])
        if (hi<=lo).any(): continue
        mx=np.full((hi[1]-lo[1],hi[0]-lo[0]),-9.,np.float32); my=mx.copy()
        for t in T:
            P=v[t]-lo; Q=uv[t]; a=np.maximum(np.floor(P.min(0)).astype(int),0); b=np.minimum(np.ceil(P.max(0)).astype(int)+1,[mx.shape[1],mx.shape[0]])
            if (b<=a).any(): continue
            d=(P[1,1]-P[2,1])*(P[0,0]-P[2,0])+(P[2,0]-P[1,0])*(P[0,1]-P[2,1])
            if abs(d)<1e-9: continue
            gx,gy=np.meshgrid(np.arange(a[0],b[0])+.5,np.arange(a[1],b[1])+.5)
            l0=((P[1,1]-P[2,1])*(gx-P[2,0])+(P[2,0]-P[1,0])*(gy-P[2,1]))/d; l1=((P[2,1]-P[0,1])*(gx-P[2,0])+(P[0,0]-P[2,0])*(gy-P[2,1]))/d; l2=1-l0-l1
            m=(l0>=-1e-4)&(l1>=-1e-4)&(l2>=-1e-4); sub=np.s_[a[1]:b[1],a[0]:b[0]]
            mx[sub][m]=(l0*Q[0,0]+l1*Q[1,0]+l2*Q[2,0]-.5)[m]; my[sub][m]=(l0*Q[0,1]+l1*Q[1,1]+l2*Q[2,1]-.5)[m]
        px=cv2.remap(pg,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0); sub=np.s_[lo[1]:hi[1],lo[0]:hi[0]]
        acc[sub]=px+acc[sub]*(1-px[...,3:])
    if ss>1: acc=cv2.resize(acc,(w,h),interpolation=cv2.INTER_AREA)
    if bg is None: return acc
    return np.clip((acc[...,:3]+np.array(bg,np.float32)*(1-acc[...,3:]))*255,0,255).astype(np.uint8)
