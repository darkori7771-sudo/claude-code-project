"""Cover plate of the speaker: repair of the lamp-burnt hair notch, stray white fibres, reel grade without vignette/rim"""
import sys, numpy as np, cv2; S='/work/avia'; sys.path.insert(0,S+'/tools'); import grade as G; from scipy.ndimage import gaussian_filter1d, median_filter; cv2.setNumThreads(4)
W,H=1080,1920; I=219; F=np.load(S+'/cover2/fg_lin.npy').copy(); a=np.load(S+'/cover2/alpha_vm.npy').copy(); lm=np.load(S+'/work/plate/landmarks.npz')['face'][I][:,:2].astype(np.float32); yy,xx=np.mgrid[:H,:W].astype(np.float32); sm=G.smoothstep; g=G.g; lum=G.lum
def tm(x): return np.clip(1.055*np.power(np.clip(x*.62/(1+x*.30),1e-7,None),1/2.4)-.055,0,1)
# ---- 2. three white fibres lying on the hair: bridge them from both sides, across the fibre
F=F.astype(np.float32); a=a.astype(np.float32); L=(tm(F)@np.array([.3,.59,.11],np.float32)).astype(np.float32); th=cv2.morphologyEx(L,cv2.MORPH_TOPHAT,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
FB=[[(230,382),(250,377),(270,369),(290,358),(312,347),(332,341),(346,341)],[(146,451),(165,434),(187,417),(208,404),(230,393),(254,386),(277,382),(292,384)],[(24,496),(52,488),(83,481),(108,476),(133,473),(155,473),(173,475),(194,482),(213,490)]]
FB=[[(268,366),(277,363),(310,353),(350,338),(390,331),(404,331)],[(182,447),(190,440),(220,418),(260,395),(300,383),(332,379),(346,379)],[(132,484),(160,477),(210,470),(250,470),(284,473)]]
def snap(fb):
    p=np.array(fb,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; s=np.arange(0,d[-1],1.); q=np.stack([np.interp(s,d,p[:,0]),np.interp(s,d,p[:,1])],1); q=gaussian_filter1d(q,5,axis=0,mode='nearest'); tn=np.gradient(q,axis=0); tn/=np.hypot(*tn.T)[:,None]; nm=np.stack([-tn[:,1],tn[:,0]],1)
    of=np.arange(-5,5.01,.5); X=q[:,None]+nm[:,None]*of[None,:,None]; v=cv2.remap(th,X[...,0].astype(np.float32),X[...,1].astype(np.float32),cv2.INTER_LINEAR); v=gaussian_filter1d(v,2.,axis=0)-.004*np.abs(of)[None]; k=gaussian_filter1d(of[v.argmax(1)],4,mode='nearest'); q=gaussian_filter1d(q+nm*k[:,None],3,axis=0,mode='nearest'); t0=np.arange(len(q)); t1=np.arange(0,len(q)-1,.2); return np.stack([np.interp(t1,t0,q[:,0]),np.interp(t1,t0,q[:,1])],1)
PQ=[snap(fb) for fb in FB]; mk=np.zeros((H,W),np.uint8)
for q in PQ: cv2.polylines(mk,[np.round(q*16).astype(np.int32)],False,255,9,cv2.LINE_AA,4)
free=1-(mk>0).astype(np.float32); Ls=cv2.GaussianBlur(L,(0,0),1.); gx=cv2.Sobel(Ls,cv2.CV_32F,1,0,ksize=3)*free; gy=cv2.Sobel(Ls,cv2.CV_32F,0,1,ksize=3)*free; J=[cv2.GaussianBlur(z,(0,0),7) for z in (gx*gx,gy*gy,gx*gy)]; ang=.5*np.arctan2(2*J[2],J[0]-J[1])+np.pi/2; TX,TY=np.cos(ang),np.sin(ang)   # direction of the strands around the fibre
for q in PQ:
    tn=gaussian_filter1d(np.gradient(q,axis=0),60,axis=0,mode='nearest'); tn/=np.hypot(*tn.T)[:,None]; nm=np.stack([-tn[:,1],tn[:,0]],1); x0,y0=np.floor(q.min(0)-14).astype(int); x1,y1=np.ceil(q.max(0)+14).astype(int); sx,sy=xx[y0:y1,x0:x1],yy[y0:y1,x0:x1]; D=np.hypot(sx[...,None]-q[:,0],sy[...,None]-q[:,1]); j=D.argmin(-1); dist=D.min(-1); nx,ny=nm[j,0],nm[j,1]; sg=(sx-q[j,0])*nx+(sy-q[j,1])*ny; tx,ty=TX[y0:y1,x0:x1],TY[y0:y1,x0:x1]; c=tx*nx+ty*ny; fl=np.where(c<0,-1.,1.); tx,ty,c=tx*fl,ty*fl,np.maximum(np.abs(c),.45); r=4.6; A=[]
    for sd in (-1,1): st=(sd*r-sg)/c; A.append(cv2.remap(F,(sx+tx*st).astype(np.float32),(sy+ty*st).astype(np.float32),cv2.INTER_CUBIC))
    u=np.clip((sg/r+1)/2,0,1)[...,None]; fill=A[0]*(1-u)+A[1]*u; ww=sm(4.4,2.6,dist)[...,None]; F[y0:y1,x0:x1]=F[y0:y1,x0:x1]*(1-ww)+fill*ww
# lamp-lit patches at the left hair edge: back to the colour of the hair next to them
inr=cv2.GaussianBlur(F*((a>.97)&(xx>150)&(xx<250)&(yy>380)&(yy<640))[...,None],(0,0),16)/np.maximum(cv2.GaussianBlur(((a>.97)&(xx>150)&(xx<250)&(yy>380)&(yy<640)).astype(np.float32),(0,0),16),1e-3)[...,None]
for (cx,cy,rx,ry,k_) in ((128,460,26,26,.9),(114,560,30,34,.55)):
    tz=(np.exp(-(((xx-cx)/rx)**2+((yy-cy)/ry)**2)**1.6)*k_)[...,None]; ratio=np.clip(lum(F)/np.maximum(lum(inr),1e-3),.35,1.35)[...,None]; F=(F*(1-tz)+inr*ratio**.55*tz).astype(np.float32)
LINT=[(117,1202)]
# lint dots on the collar
for (cx,cy) in LINT:
    c=F[cy-14:cy+15,cx-14:cx+15]; md=median_filter(c,size=(9,9,1)); md=cv2.GaussianBlur(md,(0,0),2.); ww=np.exp(-((np.mgrid[-14:15,-14:15]**2).sum(0)/6.**2)**2)[...,None].astype(np.float32); F[cy-14:cy+15,cx-14:cx+15]=c*(1-ww)+np.minimum(md,c)*ww
# ---- 3. grade of the reel (same numbers), without vignette and rim
i=I; aa=a[...,None]; f=F*G.G_SK[i].astype(np.float32); Y=lum(f); Yt=G.shoulder(Y*.375,.30,1.60); f=f*(Yt/np.maximum(Y,1e-4))[...,None]; hi=sm(.50,1.,lum(f))[...,None]; f=f*(1-hi*.25)+lum(f)[...,None]*hi*.25; f=G.oetf(f)
face=G.poly(lm,G.OVAL,9); feats=np.maximum.reduce([G.poly(lm,G.EYE_L,5,1.35),G.poly(lm,G.EYE_R,5,1.35),G.poly(lm,G.BROW_L,5,1.12),G.poly(lm,G.BROW_R,5,1.12),G.poly(lm,G.LIPS,6,1.10),G.poly(lm,G.NOSTR,5,.9)*.6])
ycc=cv2.cvtColor(np.clip(f,0,1),cv2.COLOR_RGB2YCrCb); L,cr,cb=ycc[...,0],ycc[...,1],ycc[...,2]; skin=sm(.515,.555,cr)*sm(.60,.44,cb)*sm(.20,.38,L); tex=g(np.abs(L-g(L,2.2)),7); keep=sm(.032,.015,tex); smask=g(skin,3)*face*(1-feats)*keep*a; m=(g(skin,4)*a)[...,None]
red=f[...,0]-f[...,1]; s1,s2=g(L,1.4),g(L,7.); r1,r2=g(red,1.4),g(red,7.); spot=np.clip((s2-s1-.005)/.022,0,1)+np.clip((r1-r2-.005)/.022,0,1); spot=g(np.clip(spot,0,1),1.6)*sm(.55,.9,smask)
lo=g(f,14); mid=cv2.bilateralFilter(f,9,.07,5)-lo; hf=f-(mid+lo); f2=lo+mid*(.86-.60*spot[...,None])+hf*(1.10-.45*spot[...,None]); f=f*(1-smask[...,None])+f2*smask[...,None]
det=f-g(f,1.3); det2=f-g(f,3.2); eyes=np.maximum(G.poly(lm,G.EYE_L,3,1.15),G.poly(lm,G.EYE_R,3,1.15))[...,None]; inner=sm(.55,.98,a)[...,None]; ns=(1-np.clip(g(skin,3)*face*1.2,0,1))[...,None]*inner; f=f+det*(.42*ns+.20+.70*eyes)+det2*(.17*ns+.18*eyes); f=f*(1+.075*eyes)
f=np.clip(f,0,1); Y=lum(f)[...,None]; s=Y*Y*(3-2*Y); kS=.27*(1-m*.50); f=f*(1-kS)+np.clip(f*(s/np.maximum(Y,1e-3)),0,1.1)*kS; shd=np.clip(1-Y/.38,0,1)**1.4; f=np.clip(f+shd*np.array([-.006,.001,.016],np.float32),0,1).astype(np.float32)
cl=f-g(f,11); sock=np.maximum(G.poly(lm,G.EYE_L+G.BROW_L[5:],0) if False else G.poly(lm,[70,63,105,66,107,193,245,233,232,231,230,229,228,31,35,143],16),G.poly(lm,[336,296,334,293,300,372,265,261,448,449,450,451,452,453,465,417],16)); browm=np.maximum(G.poly(lm,G.BROW_L,4,1.05),G.poly(lm,G.BROW_R,4,1.05)); dod=(sock*(1-browm)*(1-np.maximum(G.poly(lm,G.EYE_L,2),G.poly(lm,G.EYE_R,2))))[...,None]; f=f*(1+dod*(.30*np.clip(1-lum(f)/.55,0,1))[...,None])+dod*np.array([.010,.004,.014],np.float32); f=np.clip(f+cl*(.03+.24*ns)+(f-g(f,1.1))*.35*aa,0,1).astype(np.float32); np.save(S+'/cover2/P_rgb.npy',f); np.save(S+'/cover2/P_a.npy',a.astype(np.float32)); np.save(S+'/cover2/P_skin.npy',(g(skin,4)*a).astype(np.float32)); np.save(S+'/cover2/P_face.npy',face.astype(np.float32))
o=(f*aa*0+f*a[...,None]+np.array([.16,.47,.80])*(1-a[...,None]))*255; o=o.clip(0,255).astype(np.uint8)[...,::-1]
cv2.imwrite(S+'/cover2/look/person.jpg',o[180:],[cv2.IMWRITE_JPEG_QUALITY,93]); cv2.imwrite(S+'/cover2/look/notch.jpg',np.hstack([cv2.resize(o[230:580,80:600],None,fx=2.2,fy=2.2,interpolation=cv2.INTER_CUBIC),o[1130:1900,0:1080]]),[cv2.IMWRITE_JPEG_QUALITY,94])
