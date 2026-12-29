import numpy as np, cv2, shapefile, math
S='/work/avia'; G=S+'/in/geo/'; O=S+'/work/globe/'
sf=shapefile.Reader(G+'c10/ne_10m_admin_0_countries.shp'); names=[f[0] for f in sf.fields[1:]]; ia=names.index('ADM0_A3')
geo={r.record[ia]:r.shape for r in sf.iterShapeRecords() if r.record[ia] in('TJK','RUS')}
def rast(sh,W,H,fx,fy,ss=8):
    m=np.zeros((H,W),np.uint8); parts=list(sh.parts)+[len(sh.points)]
    for a,b in zip(parts,parts[1:]):
        p=np.array(sh.points[a:b]); q=np.stack([fx(p[:,0]),fy(p[:,1])],1); t=np.zeros_like(m); cv2.fillPoly(t,[np.round(q*ss).astype(np.int32)],255,cv2.LINE_AA,3); m=np.maximum(m,t)
    return m
def glow(m):
    f=m.astype(np.float32)/255; ed=np.abs(cv2.GaussianBlur(f,(0,0),1.2)-cv2.GaussianBlur(f,(0,0),2.6)); ed=np.clip(ed*7,0,1); return ed
# region 60 px/deg
W,H=5040,2880
for k in('TJK','RUS'):
    m=rast(geo[k],W,H,lambda x:(x-18)*60,lambda y:(70-y)*60); cv2.imwrite(O+f'reg_{k}.png',m); cv2.imwrite(O+f'reg_{k}_e.png',(glow(m)*255).astype(np.uint8)); print(k,(m>0).mean())
    m=rast(geo[k],10800,5400,lambda x:(x+180)*30,lambda y:(90-y)*30); cv2.imwrite(O+f'glb_{k}.png',m); cv2.imwrite(O+f'glb_{k}_e.png',(glow(m)*255).astype(np.uint8))
c=cv2.imread(G+'tur_fair_clouds_4k.png',-1); print('clouds',c.shape,c.reshape(-1,c.shape[-1]).mean(0),c.max())
n=cv2.imread(G+'tur_water_4k.png',-1); print('water',n.shape)
r=cv2.imread(O+'reg_col.png'); d=np.load(O+'reg_dem.npy')
gx=cv2.Sobel(cv2.GaussianBlur(d,(0,0),.8),cv2.CV_32F,1,0,ksize=3)/8/1850; gy=cv2.Sobel(cv2.GaussianBlur(d,(0,0),.8),cv2.CV_32F,0,1,ksize=3)/8/1850
hs=np.clip(.55+ (gx*-.7-gy*-.7)*-6,0,1.4); prev=np.clip(r*hs[...,None],0,255).astype(np.uint8); cv2.imwrite(O+'reg_prev.jpg',cv2.resize(prev,(1680,960),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,90])
