"""parallel frame renderer: writes lossless PNG frames; python render_all.py <worker> <workers> [start end]"""
import sys, os, time; sys.path.insert(0,'/work/avia/tools')
import cv2, scenes2 as Q, tl as T
k,n=int(sys.argv[1]),int(sys.argv[2]); a=int(sys.argv[3]) if len(sys.argv)>3 else 0; b=int(sys.argv[4]) if len(sys.argv)>4 else T.N
O=T.S+'/work/out/frames/'; t=time.time(); c=0
# contiguous blocks of 12 keep the sprite caches warm
for i in range(a,b):
    if (i//12)%n!=k: continue
    fn=O+f'{i:05d}.png'
    if os.path.exists(fn): continue
    im=Q.frame(i); cv2.imwrite(fn+'.tmp.png',im[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1]); os.rename(fn+'.tmp.png',fn); c+=1
print('W',k,'done',c,round(time.time()-t))
