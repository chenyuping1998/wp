"""Render the same cropped textures and mesh vertices that SumoFigure draws."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
cv2.setNumThreads(1)

def mesh(image, src, dst, triangles, size):
    width,height=size
    mx=np.full((height,width),-1,np.float32);my=mx.copy()
    for indices in np.array(triangles).reshape(-1,3):
        target=dst[indices].astype(np.float32);source=src[indices].astype(np.float32)
        x0=max(0,int(np.floor(target[:,0].min())));x1=min(width,int(np.ceil(target[:,0].max()))+1)
        y0=max(0,int(np.floor(target[:,1].min())));y1=min(height,int(np.ceil(target[:,1].max()))+1)
        if x1<=x0 or y1<=y0:continue
        yy,xx=np.mgrid[y0:y1,x0:x1].astype(np.float32)
        transform=cv2.getAffineTransform(target,source)
        mask=np.zeros(xx.shape,np.uint8)
        cv2.fillConvexPoly(mask,np.round(target-[x0,y0]).astype(np.int32),1)
        tx=transform[0,0]*xx+transform[0,1]*yy+transform[0,2]
        ty=transform[1,0]*xx+transform[1,1]*yy+transform[1,2]
        mx[y0:y1,x0:x1][mask>0]=tx[mask>0];my[y0:y1,x0:x1][mask>0]=ty[mask>0]
    rgba=np.array(image).astype(np.float32)/255
    rgba[:,:,:3]*=rgba[:,:,3:]
    pixels=cv2.remap(rgba,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
    pixels[:,:,:3]/=np.maximum(pixels[:,:,3:],1e-8)
    return Image.fromarray(np.uint8(np.clip(pixels*255,0,255)))

def images(source, names):
    return {n:Image.open(Path(source)/f'{n}.png').convert('RGBA') for n in names}

def render(data, textures, clip, frame, size=(600,620), scale=.4, origin=None):
    width,height=size;ox,oy=origin or (width*.40,height*.96)
    view=np.array([[scale,0,ox],[0,scale,oy],[0,0,1.]])
    out=Image.new('RGBA',size)
    c=data['clips'][clip]
    for name,values in zip(data['names'],c['frames'][frame]):
        texture=textures[name]
        geometry=data.get('meshes',{}).get(name)
        if geometry:
            uv=np.array(geometry['uvs']).reshape(-1,2)*texture.size
            vertices=np.array(c['meshFrames'][name][frame]).reshape(-1,2)*scale+[ox,oy]
            layer=mesh(texture,uv,vertices,geometry['indices'],size)
        else:
            a,b,cc,d,x,y=values
            matrix=np.array([[a,cc,x],[b,d,y],[0,0,1.]])
            inv=np.linalg.inv(view@matrix)
            layer=texture.transform(size,Image.Transform.AFFINE,tuple(inv[:2].ravel()),Image.Resampling.BICUBIC)
        out.alpha_composite(layer)
    return out
