"""Speaker plate: HLG -> linear -> stabilise -> per-frame WB/exposure levelling -> grade -> skin retouch -> detail -> background blur -> rim light.
Writes bg/%04d.jpg (clean blurred background, speaker removed) + fg/%04d.jpg (speaker colour) + a/%04d.png (stabilised matte)."""
import numpy as np, cv2, subprocess, sys, os, time
from scipy.ndimage import gaussian_filter1d
S='/work/avia'; SRC=S+'/in/src/source.mov'; PL=S+'/work/plate/'; W,H=1080,1920
cv2.setNumThreads(1)
STAB=np.load(PL+'stab.npy'); LM=np.load(PL+'lm_stab.npy'); ST=np.load(PL+'stats.npy')
Yw=np.array([.2126,.7152,.0722],np.float32)
def lum(x): return x@Yw
def g(x,s):
    if s<5: return cv2.GaussianBlur(x,(0,0),s)
    k=4 if s>=9 else 2; h,w=x.shape[:2]; y=cv2.resize(x,(w//k,h//k),interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(y,(0,0),s/k),(w,h),interpolation=cv2.INTER_LINEAR)
def oetf(x):
    x=np.clip(x,0,1); return np.where(x<.0031308,12.92*x,1.055*np.power(np.maximum(x,1e-8),1/2.4)-.055).astype(np.float32)
def smoothstep(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def shoulder(Y,knee,white):
    t=np.clip((Y-knee)/(white-knee),0,1); k=max((white-knee)/(1-knee),1.); return np.where(Y<=knee,Y,knee+(1-knee)*(1-(1-t)**k))
def disc(r):
    n=int(np.ceil(r))*2+1; y,x=np.mgrid[:n,:n]-n//2; k=np.clip(r+.5-np.hypot(x,y),0,1).astype(np.float32); return k/k.sum()
K_BG=disc(6.5)     # half res -> 13 px radius
# per-frame levelling tables (smoothed so nothing flickers)
sk=gaussian_filter1d(ST[:,:3],8,axis=0,mode='nearest'); bk=gaussian_filter1d(ST[:,3:],10,axis=0,mode='nearest')
rg,bgr=sk[:,0]/sk[:,1],sk[:,2]/sk[:,1]; Ys=sk@Yw; Yb=bk@Yw
G_SK=np.stack([(1.96/rg)**.85*(1.96/2.38)**.15,np.ones(len(sk)),(.755/bgr)**.85*(.755/.71)**.15],1)*((1.16/Ys)**.60)[:,None]
G_BG=np.stack([(.94/(bk[:,0]/bk[:,1])),np.ones(len(sk)),(1.20/(bk[:,2]/bk[:,1]))],1)*((1.2/Yb)**.55)[:,None]
OVAL=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
EYE_L=[33,246,161,160,159,158,157,173,133,155,154,153,145,144,163,7]; EYE_R=[362,398,384,385,386,387,388,466,263,249,390,373,374,380,381,382]
BROW_L=[70,63,105,66,107,55,65,52,53,46]; BROW_R=[300,293,334,296,336,285,295,282,283,276]
LIPS=[61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146]; NOSTR=[98,97,2,326,327,294,278,344,440,275,4,45,220,115,48,64]
def poly(lm,ids,blur=0,grow=1.):
    m=np.zeros((H,W),np.uint8); p=lm[ids]; c=p.mean(0); p=c+(p-c)*grow; cv2.fillPoly(m,[np.round(p*8).astype(np.int32)],255,cv2.LINE_AA,3); m=m.astype(np.float32)/255
    return g(m,blur) if blur else m
def inpaint_bg(x,a):
    b2=cv2.resize(np.minimum(x,3.0),(W//2,H//2),interpolation=cv2.INTER_AREA); a2=cv2.resize(a,(W//2,H//2),interpolation=cv2.INTER_AREA)
    w=cv2.erode(np.clip(1-a2*1.8,0,1),np.ones((7,7),np.uint8)); lv=[(b2*w[...,None],w)]
    for _ in range(7):
        q,ww=lv[-1]; sz=(max(1,q.shape[1]//2),max(1,q.shape[0]//2)); lv.append((cv2.resize(q,sz,interpolation=cv2.INTER_AREA),cv2.resize(ww,sz,interpolation=cv2.INTER_AREA)))
    est=lv[-1][0]/np.maximum(lv[-1][1],1e-4)[...,None]
    for q,ww in lv[-2::-1]: est=q+cv2.resize(est,(q.shape[1],q.shape[0]),interpolation=cv2.INTER_LINEAR)*(1-np.clip(ww,0,1))[...,None]
    return np.maximum(est,0)
yy,xx=np.mgrid[:H,:W].astype(np.float32); V=((xx-W*.47)/(W*.82))**2+((yy-H*.47)/(H*.74))**2; VB=(1-.40*smoothstep(.45,1.5,V))[...,None]; VF=(1-.28*smoothstep(.62,1.5,V))[...,None]
def process(lin,alpha,lm,A,i):
    x=np.maximum(cv2.warpAffine(lin,A,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101),0)
    a=cv2.warpAffine(alpha,A,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); a=np.clip((a-.03)/.94,0,1)
    # lamp light seen through the hair line is background, not hair: open the matte there
    browY=lm[[105,334],1].mean()-90; near=np.clip(g(1-a,9)*9-.12,0,1)*smoothstep(browY+30,browY-60,yy); lx=lum(np.minimum(x,4.)); cr0=smoothstep(.8,.98,a)
    loc=g(np.minimum(lx,.42)*cr0,16)/np.maximum(g(cr0,16),2e-2); over=smoothstep(1.7,3.4,g(lx,.8)/np.maximum(loc,.02)); a=a*(1-.94*g(near*over,.7))
    est=inpaint_bg(x,a)
    # ---------------- background
    bgl=cv2.resize(cv2.filter2D(est,-1,K_BG,borderType=cv2.BORDER_REFLECT_101),(W,H),interpolation=cv2.INTER_CUBIC); bgl=np.maximum(bgl,0)*G_BG[i].astype(np.float32)
    Y=lum(bgl); Yt=shoulder(Y*.165,.16,.78)*.98; Yt=Yt*(.70+.30*smoothstep(.02,.30,Yt))+.55*smoothstep(.42,.95,Yt)*Yt; bgl=bgl*(Yt/np.maximum(Y,1e-4))[...,None]
    Y=lum(bgl)[...,None]; bgl=Y+(bgl-Y)*.62; sh=np.clip(1-Y/.30,0,1); bgl=bgl*(1-sh*.26)+sh*np.array([.002,.007,.020],np.float32)
    cl=smoothstep(.20,.58,lum(bgl))[...,None]; bgl=bgl*(np.array([.75,1.0,1.22],np.float32)*(1-cl)+np.array([.94,1.0,1.06],np.float32)*cl)
    # ---------------- speaker: remove old wall from soft edges
    aa=a[...,None]; Bw=cv2.resize(est,(W,H),interpolation=cv2.INTER_LINEAR); x3=np.minimum(x,4.)
    core=smoothstep(.80,.985,a); gw=g(core,5); ex=g(x3*core[...,None],5)/np.maximum(gw,2e-3)[...,None]            # colour of the solid part next to the edge
    un=np.clip((x3-(1-aa)*Bw)/np.maximum(aa,.25),0,None); un=np.clip(un,ex*.45,np.maximum(ex*1.9,.02))
    t=smoothstep(.30,.90,a)[...,None]; ok=np.clip(gw*30,0,1)[...,None]; edge=ex*(1-t)+un*t; f=np.where(aa>.985,x3,edge*ok+np.minimum(un,x3)*(1-ok))
    f=f*G_SK[i].astype(np.float32); Y=lum(f); Yt=shoulder(Y*.36,.30,1.60); f=f*(Yt/np.maximum(Y,1e-4))[...,None]
    hi=smoothstep(.50,1.,lum(f))[...,None]; f=f*(1-hi*.25)+lum(f)[...,None]*hi*.25; f=oetf(f)
    # ---------------- masks
    face=poly(lm,OVAL,9); feats=np.maximum.reduce([poly(lm,EYE_L,5,1.35),poly(lm,EYE_R,5,1.35),poly(lm,BROW_L,5,1.12),poly(lm,BROW_R,5,1.12),poly(lm,LIPS,6,1.10),poly(lm,NOSTR,5,.9)*.6])
    ycc=cv2.cvtColor(np.clip(f,0,1),cv2.COLOR_RGB2YCrCb); L,cr,cb=ycc[...,0],ycc[...,1],ycc[...,2]
    skin=smoothstep(.515,.555,cr)*smoothstep(.60,.44,cb)*smoothstep(.20,.38,L); tex=g(np.abs(L-g(L,2.2)),7); keep=smoothstep(.032,.015,tex)
    smask=g(skin,3)*face*(1-feats)*keep*a; m=(g(skin,4)*a)[...,None]
    # ---------------- retouch: spots, blotches; pores stay
    red=f[...,0]-f[...,1]; s1,s2=g(L,1.4),g(L,7.); r1,r2=g(red,1.4),g(red,7.)
    spot=np.clip((s2-s1-.008)/.030,0,1)+np.clip((r1-r2-.008)/.030,0,1); spot=g(np.clip(spot,0,1),1.6)*smoothstep(.55,.9,smask)
    lo=g(f,14); mid=cv2.bilateralFilter(f,9,.07,5)-lo; hf=f-(mid+lo); f2=lo+mid*(.60-.45*spot[...,None])+hf*(1-.35*spot[...,None])
    f=f*(1-smask[...,None])+f2*smask[...,None]
    # ---------------- detail: eyes, hair, clothes
    det=f-g(f,1.3); det2=f-g(f,3.2); eyes=np.maximum(poly(lm,EYE_L,3,1.15),poly(lm,EYE_R,3,1.15))[...,None]; inner=smoothstep(.55,.98,a)[...,None]
    ns=(1-np.clip(g(skin,3)*face*1.2,0,1))[...,None]*inner; f=f+det*(.42*ns+.15+.70*eyes)+det2*(.17*ns+.18*eyes); f=f*(1+.075*eyes)
    # ---------------- contrast + split tone
    f=np.clip(f,0,1); Y=lum(f)[...,None]; s=Y*Y*(3-2*Y); kS=.27*(1-m*.50); f=f*(1-kS)+np.clip(f*(s/np.maximum(Y,1e-3)),0,1.1)*kS
    shd=np.clip(1-Y/.38,0,1)**1.4; f=f+shd*np.array([-.006,.001,.016],np.float32)
    # ---------------- soft rim light: sky-blue from the right, warm white from the left
    ab=g(a,11); gx=cv2.Sobel(ab,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(ab,cv2.CV_32F,0,1,ksize=3); nr=np.sqrt(gx*gx+gy*gy)+1e-4; nx,ny=-gx/nr,-gy/nr
    band=np.clip(g(1-a,15)*2.,0,1)*a; tight=np.clip(g(1-a,5)*2.,0,1)*a; right=np.clip(nx*.85-ny*.35,0,1); left=np.clip(-nx*.75-ny*.45,0,1)
    tx=.34+1.5*lum(np.clip(f,0,1)); rim=(band*.50+tight*.55)*(1-.78*m[...,0])
    f=f+(rim*right*tx*.62)[...,None]*np.array([.58,.85,1.0],np.float32)+(rim*left*tx*.28)[...,None]*np.array([1.0,.93,.80],np.float32)
    # ---------------- finish
    bg=oetf(bgl); halo=cv2.resize(g(cv2.resize(a,(W//4,H//4)),34),(W,H))[...,None]; bg=(bg+halo*np.array([.020,.050,.085],np.float32))*VB
    return np.clip(bg,0,1),np.clip(f*VF,0,1),a
def reader(a,b):
    ss=['-ss',f'{a/30-0.0005:.4f}'] if a>0 else []
    p=subprocess.Popen(['ffmpeg','-v','error','-threads','2',*ss,'-i',SRC,'-frames:v',str(b-a),'-vf','zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,format=gbrpf32le','-f','rawvideo','-pix_fmt','gbrpf32le','-'],stdout=subprocess.PIPE,bufsize=W*H*12)
    for i in range(a,b):
        buf=p.stdout.read(W*H*12)
        if len(buf)<W*H*12: break
        q=np.frombuffer(buf,np.float32).reshape(3,H,W); yield i,np.stack([q[2],q[0],q[1]],-1)
def comp(bg,f,a): return bg*(1-a[...,None])+f*a[...,None]
if __name__=='__main__':
    if sys.argv[1]=='test':
        for i in [int(q) for q in sys.argv[2].split(',')]:
            t=time.time(); _,lin=next(reader(i,i+1)); al=cv2.imread(PL+f'alpha/{i:04d}.png',0).astype(np.float32)/255
            bg,f,a=process(lin,al,LM[i],STAB[i],i); c=comp(bg,f,a); print(i,round(time.time()-t,2),flush=True)
            cv2.imwrite(PL+f'test_{i:04d}.png',(c[...,::-1]*255+.5).astype(np.uint8))
    else:
        a0,b0=int(sys.argv[2]),int(sys.argv[3]); rng=np.random.default_rng(a0); J=[cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]
        for d in('bg','fg','a'): os.makedirs(PL+d,exist_ok=True)
        t=time.time()
        for i,lin in reader(a0,b0):
            al=cv2.imread(PL+f'alpha/{i:04d}.png',0).astype(np.float32)/255; bg,f,a=process(lin,al,LM[i],STAB[i],i); n=rng.normal(0,.6/255,(H,W,1)).astype(np.float32)
            cv2.imwrite(PL+f'bg/{i:04d}.jpg',np.clip((bg+n)[...,::-1]*255+.5,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,97]+J)
            cv2.imwrite(PL+f'fg/{i:04d}.jpg',np.clip(f[...,::-1]*255+.5,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,98]+J); cv2.imwrite(PL+f'a/{i:04d}.png',(a*255+.5).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,2])
            if (i-a0)%50==0: print(i,round(time.time()-t,1),flush=True)
        print('done',a0,b0,round(time.time()-t,1))
