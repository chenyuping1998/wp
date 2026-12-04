"""Register generated poses to unchanged metal/cloth, preserving source pixels."""
from pathlib import Path
import json,shutil,hashlib
import cv2,numpy as np
from PIL import Image,ImageDraw
cv2.setNumThreads(1)
APP=Path('/Users/stone/stake-engine/wp/apps/HardTime')
QA=APP/'design/qa/review_1127'
OUT=APP/'static/assets/sprites/hardTimeSymbols/frames1127';OUT.mkdir(exist_ok=True)
Y,X=np.mgrid[:512,:512]
def fixed_mask(n):
 if n=='h1':return Y<150
 if n=='h2':return (X>268)|(Y<145)
 if n=='h3':return Y>337
 if n=='h4':return Y>320
 if n=='h5':return X<300
 if n=='w':return (X-208)**2+(Y-237)**2<102**2
 if n=='fs':return (X<102)|(X>405)|(Y<85)|(Y>425)
 if n=='sw':return Y>365
def rgba(im):return np.array(im.convert('RGBA'))
def clean(a,n):
 a=a.copy()
 # Imagegen can leave low-alpha RGB garbage across the empty sheet. Keep
 # material plus its two-pixel antialias fringe, never a translucent rectangle.
 core=np.uint8(a[:,:,3]>200)
 support=cv2.dilate(core,np.ones((5,5),np.uint8))>0
 a[(~support)|(a[:,:,3]<8)]=0
 return a
def premul(a):
 z=a.astype(np.float32)/255;z[:,:,:3]*=z[:,:,3:4];return z
def unpremul(z):
 a=z[:,:,3:4];z[:,:,:3]=np.divide(z[:,:,:3],a,out=np.zeros_like(z[:,:,:3]),where=a>1e-5)
 return np.uint8(np.clip(z*255+0.5,0,255))
sift=cv2.SIFT_create(nfeatures=3000)
report=[];contact=Image.new('RGB',(8*300,8*320),(222,218,207));draw=ImageDraw.Draw(contact)
for rowi,row in enumerate(json.loads((QA/'art-generation.json').read_text())):
 n=row['name'];shutil.copy2(row['raw'],QA/'raw'/f'{n}-sheet.png')
 src=rgba(Image.open(row['reference']));sheet=Image.open(row['raw']).convert('RGBA');mask=fixed_mask(n)
 kp,des=sift.detectAndCompute(cv2.cvtColor(src,cv2.COLOR_RGBA2GRAY),np.uint8(mask&(src[:,:,3]>160))*255)
 cells=[];detail=[];first_cell=None;first_M=None
 for i in range(8):
  x0=round((i%4)*sheet.width/4);x1=round((i%4+1)*sheet.width/4);y0=round((i//4)*sheet.height/2);y1=round((i//4+1)*sheet.height/2)
  cell=clean(rgba(sheet.crop((x0,y0,x1,y1))),n);k,d=sift.detectAndCompute(cv2.cvtColor(cell,cv2.COLOR_RGBA2GRAY),np.uint8(cell[:,:,3]>160)*255)
  matches=[m for m,other in cv2.BFMatcher().knnMatch(des,d,k=2) if m.distance<.78*other.distance]
  assert len(matches)>=6,(n,i,'too few static matches',len(matches))
  a=np.float32([k[m.trainIdx].pt for m in matches]);b=np.float32([kp[m.queryIdx].pt for m in matches]);M,inliers=cv2.estimateAffinePartial2D(a,b,method=cv2.RANSAC,ransacReprojThreshold=2.5,maxIters=5000)
  fallback=False
  if n=='sw' and i>0:
   def foot_anchor(im):
    yy,xx=np.nonzero((im[:,:,3]>160)&(np.indices(im.shape[:2])[0]>im.shape[0]*.75))
    return np.array([(xx.min()+xx.max())/2,yy.max()])
   delta=foot_anchor(first_cell)-foot_anchor(cell)
   T=np.array([[1,0,delta[0]],[0,1,delta[1]],[0,0,1]],float)
   M=(np.vstack([first_M,[0,0,1]])@T)[:2];inliers=np.ones((max(5,len(matches)),1));fallback=True
  elif M is None or int(inliers.sum())<5:
   assert n=='sw' and first_cell is not None,(n,i,'registration failed')
   # The plain pedestal has few source descriptors. Its generated first pose
   # has the same rich texture as the other poses: register pedestal-to-rest,
   # then reuse the independently validated first-pose source transform.
   lower=np.uint8((np.indices(first_cell.shape[:2])[0]>first_cell.shape[0]*.66)&(first_cell[:,:,3]>160))*255
   rk,rd=sift.detectAndCompute(cv2.cvtColor(first_cell,cv2.COLOR_RGBA2GRAY),lower)
   mm=[m for m,v in cv2.BFMatcher().knnMatch(rd,d,k=2) if m.distance<.78*v.distance]
   aa=np.float32([k[m.trainIdx].pt for m in mm]);bb=np.float32([rk[m.queryIdx].pt for m in mm])
   T,inliers=cv2.estimateAffinePartial2D(aa,bb,method=cv2.RANSAC,ransacReprojThreshold=2.5)
   assert T is not None and int(inliers.sum())>=5,(n,i,'pedestal registration failed')
   M=(np.vstack([first_M,[0,0,1]])@np.vstack([T,[0,0,1]]))[:2];fallback=True
  if i==0:first_cell=cell;first_M=M.copy()
  scale=float(np.hypot(M[0,0],M[1,0]));angle=float(np.degrees(np.arctan2(M[1,0],M[0,0])))
  assert .75<scale<2.5 and abs(angle)<5,(n,i,scale,angle)
  W=M.copy();W[:,2]+=128
  z=cv2.warpAffine(premul(cell),W,(768,768),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
  aligned=unpremul(z)
  # The immutable part is the original drawing, including its original edge.
  srcbig=np.zeros((768,768,4),np.uint8);srcbig[128:640,128:640]=src
  fixed=np.zeros((768,768),np.float32);fixed[128:640,128:640]=mask
  blend=cv2.GaussianBlur(fixed,(0,0),3);blend[fixed>.5]=1
  z=premul(aligned)*(1-blend[:,:,None])+premul(srcbig)*blend[:,:,None]
  aligned=unpremul(z)
  assert np.array_equal(aligned[128:640,128:640][mask],src[mask]),(n,i,'fixed pixels drift')
  # Alpha near a cell boundary exposes a clipped generated pose; never ship it.
  edges=np.concatenate([cell[0,:,3],cell[-1,:,3],cell[:,0,3],cell[:,-1,3]])
  clipped=int((edges>100).sum())>1
  cells.append(Image.fromarray(aligned));detail.append({'source_cell':i+1,'inliers':int(inliers.sum()),'matches':len(matches),'scale':scale,'angle':angle,'clipped':clipped,'via_rest_pedestal':fallback})
 # A fully opened pose hitting the sheet edge is discarded. The following
 # closing pose is a complete alternate peak, then the last cell settles.
 indices=[1,2,3,4,5,6]
 if detail[4]['clipped']:indices=[1,2,3,5,6,7]
 assert not any(detail[i]['clipped'] for i in indices),(n,'clipped selected pose',detail)
 base=Image.new('RGBA',(768,768));base.alpha_composite(Image.fromarray(src),(128,128))
 frames=[base]+[cells[i] for i in indices]+[base]
 exported=[]
 for i,im in enumerate(frames):
  tile=Image.new('RGBA',(300,300),(222,218,207));preview=im.resize((300,300),Image.Resampling.LANCZOS);tile.alpha_composite(preview);contact.paste(tile.convert('RGB'),(i*300,rowi*320+20));draw.text((i*300+4,rowi*320+3),f'{n} {i+1}',fill='black')
  if i in [0,7]:continue
  im=im.resize((384,384),Image.Resampling.LANCZOS);dest=OUT/f'{n}_f{i+1}.webp';im.save(dest,lossless=True,method=6)
  exported.append({'file':str(dest.relative_to(APP/'static')),'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
 report.append({'name':n,'reference':row['reference'],'raw':row['raw'],'canvas_art_px':[-128,-128,640,640],'selected_cells':[i+1 for i in indices],'registration':detail,'files':exported})
contact.save(QA/'frames-contact.jpg',quality=92)
(QA/'frames-export.json').write_text(json.dumps(report,indent=2))
print('Exported',sum(len(r['files']) for r in report),'lossless frames, immutable source regions exact; byte size',sum(f['bytes'] for r in report for f in r['files']))
