# build globe textures: colour (sRGB->satellite look), height, water, borders; plus a hi-res Eurasia tile set
import numpy as np, cv2, math, glob, json, struct, os
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
S='/work/avia'; G=S+'/in/geo/'; O=S+'/work/globe/'
im=np.asarray(Image.open(G+'ne1/NE1_HR_LC_SR_W_DR.tif').convert('RGB')); print('ne1',im.shape)
g8=cv2.resize(im,(10800,5400),interpolation=cv2.INTER_AREA); cv2.imwrite(O+'col_10k.png',g8[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
# region: lon 18..102, lat 22..70
L0,L1,B0,B1=18,102,22,70; sx=21600/360; r=im[int((90-B1)*sx):int((90-B0)*sx),int((L0+180)*sx):int((L1+180)*sx)]; cv2.imwrite(O+'reg_col.png',r[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1]); print('reg',r.shape)
# DEM mosaic (web mercator z7) -> equirect region at 60 px/deg
z=7;n=2**z; xs=sorted({int(os.path.basename(f).split('_')[1]) for f in glob.glob(G+'dem/7_*.png')}); ys=sorted({int(os.path.basename(f)[:-4].split('_')[2]) for f in glob.glob(G+'dem/7_*.png')})
mos=np.zeros((len(ys)*256,len(xs)*256),np.float32); bad=0
for x in xs:
    for y in ys:
        q=cv2.imread(G+f'dem/7_{x}_{y}.png')
        if q is None: bad+=1; continue
        q=q.astype(np.float32); mos[(y-ys[0])*256:(y-ys[0]+1)*256,(x-xs[0])*256:(x-xs[0]+1)*256]=q[:,:,2]*256+q[:,:,1]+q[:,:,0]/256-32768
H,W=r.shape[:2]; lon=L0+(np.arange(W)+.5)/sx; lat=B1-(np.arange(H)+.5)/sx
mx=((lon+180)/360*n*256-xs[0]*256-.5).astype(np.float32); my=((1-np.arcsinh(np.tan(np.radians(lat)))/math.pi)/2*n*256-ys[0]*256-.5).astype(np.float32)
dem=cv2.remap(cv2.GaussianBlur(mos,(0,0),.6),np.tile(mx,(H,1)),np.tile(my[:,None],(1,W)),cv2.INTER_CUBIC); np.save(O+'reg_dem.npy',dem.astype(np.float32)); print('dem',dem.shape,dem.min(),dem.max(),'missing tiles',bad)
