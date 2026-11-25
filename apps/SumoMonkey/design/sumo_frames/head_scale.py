"""Same-part scale check (frame-animation.md step 3): SIFT + RANSAC similarity on the head region
(top 38% of the figure) between a reference drawing and each frame; prints the head scale."""
import sys, cv2, numpy as np
from PIL import Image
def head(p, frac=.38):
    im = np.array(Image.open(p).convert('RGBA')); a = im[:, :, 3] > 40
    ys = np.where(a.any(1))[0]; xs = np.where(a.any(0))[0]
    top = ys[0]; H = ys[-1] - top
    crop = im[top:top + int(H * frac), xs[0]:xs[-1] + 1]
    rgb = crop[:, :, :3].copy(); rgb[crop[:, :, 3] < 40] = 255
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
sift = cv2.SIFT_create()
def scale(pa, pb):
    A = head(pa); B = head(pb)
    ka, da = sift.detectAndCompute(A, None); kb, db = sift.detectAndCompute(B, None)
    good = [x for x, y in cv2.BFMatcher().knnMatch(da, db, k=2) if x.distance < .75 * y.distance]
    if len(good) < 6: return None, len(good)
    src = np.float32([ka[g.queryIdx].pt for g in good]); dst = np.float32([kb[g.trainIdx].pt for g in good])
    M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=4)
    if M is None: return None, len(good)
    return float(np.hypot(M[0, 0], M[1, 0])), int(inl.sum())
if __name__ == '__main__':
    ref = sys.argv[1]
    for p in sys.argv[2:]:
        s, n = scale(ref, p); print(p, None if s is None else round(s, 3), n)
