"""one frame of the talking head -> clean cover plate (denoise, hair matte, fibres, lamp spots, reel grade). usage: plate.py FRAME"""
import sys, os, json, subprocess, time, numpy as np, cv2, torch; S='/work/avia'; sys.path.insert(0,S+'/tools'); import grade as G; from scipy.ndimage import gaussian_filter1d, median_filter
I=int(sys.argv[1]); W,H=1080,1920; A,B=max(0,I-5),min(1115,I+6); cv2.setNumThreads(2); torch.set_num_threads(2); t0=time.time(); sm,g,lum=G.smoothstep,G.g,G.lum; O=S+f'/cv/p{I}'; LMK=np.load(S+'/work/plate/landmarks.npz')['face']; lm=LMK[I][:,:2].astype(np.float32); yy,xx=np.mgrid[:H,:W].astype(np.float32); el=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
tm=lambda x: np.clip(1.055*np.power(np.clip(x*.62/(1+x*.30),1e-7,None),1/2.4)-.055,0,1).astype(np.float32)
import os
MC=O+'_m.npz'
if not os.path.exists(MC):
    # 1 --- linear frame, temporal denoise
    p=subprocess.run(['ffmpeg','-v','error','-ss',f'{max(0,A/30-.0005):.4f}','-i',S+'/in/src/source.mov','-frames:v',str(B-A),'-vf','zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,format=gbrpf32le','-f','rawvideo','-pix_fmt','gbrpf32le','-'],capture_output=True); L=np.frombuffer(p.stdout,np.float32).reshape(-1,3,H,W); L=np.stack([L[:,2],L[:,0],L[:,1]],-1); r=I-A
    Gm=[(tm(q)*255).astype(np.uint8) for q in L]; g0=cv2.cvtColor(Gm[r],cv2.COLOR_RGB2GRAY); dis=cv2.DISOpticalFlow_create(1); acc=L[r].copy(); wt=np.ones((H,W,1),np.float32); ref=cv2.GaussianBlur(Gm[r].astype(np.float32),(0,0),1.6)
    for k in range(len(L)):
        if k==r: continue
        f=dis.calc(g0,cv2.cvtColor(Gm[k],cv2.COLOR_RGB2GRAY),None); q=cv2.remap(L[k],xx+f[...,0],yy+f[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); d=cv2.GaussianBlur((tm(q)*255).astype(np.float32),(0,0),1.6)-ref; w=np.exp(-(cv2.GaussianBlur(np.sqrt((d**2).mean(-1)),(0,0),2.)/3.2)**2)[...,None]*.8; acc+=q*w; wt+=w
    X=acc/wt; im=(tm(X)*255+.5).astype(np.uint8)
    # 2 --- matte
    from transformers import VitMatteForImageMatting; from pymatting import estimate_foreground_ml
    a0=cv2.imread(S+f'/work/plate/alpha/{I:04d}.png',0).astype(np.float32)/255; ear=max(lm[234,1],lm[454,1]); so=(a0>.5).astype(np.uint8); er=lambda n: cv2.erode(so,el(n),borderType=cv2.BORDER_CONSTANT,borderValue=1); hair=yy<ear-40; T=np.where(np.where(hair,er(30),er(9))>0,255,np.where(np.where(hair,cv2.dilate(so,el(46)),cv2.dilate(so,el(9)))>0,128,0)).astype(np.uint8)
    m=VitMatteForImageMatting.from_pretrained(S+'/models/vitmatte').eval(); y0,y1=96,1600; x=torch.from_numpy(im[y0:y1].astype(np.float32)/127.5-1).permute(2,0,1); q=torch.from_numpy(T[y0:y1].astype(np.float32)/255)[None]; inp=torch.cat([x,q])[None]; inp=torch.nn.functional.pad(inp,(0,(-W)%32,0,(-(y1-y0))%32))
    with torch.inference_mode(): o=m(pixel_values=inp).alphas[0,0].numpy()[:y1-y0,:W]
    a=a0.copy(); a[y0:y1]=o; a[T==255]=1; a[T==0]=0; a=a.astype(np.float32); F=estimate_foreground_ml(np.power(np.clip(X,0,6)/6,1/2.2).astype(np.float64),a.astype(np.float64)); F=(np.power(np.clip(F,0,1),2.2)*6).astype(np.float32); print(I,'matte',round(time.time()-t0,1),flush=True)
    np.savez(MC,X=X.astype(np.float32),a=a,F=F)
z_=np.load(MC); X,a,F=z_['X'],z_['a'],z_['F']; im=(tm(X)*255+.5).astype(np.uint8)
if len(sys.argv)>2: sys.exit()
# 3 --- white fibres: carried from a reference frame (landmarks + flow), then snapped
FBR={219:[[(268,366),(277,363),(310,353),(350,338),(390,331),(404,331)],[(182,447),(190,440),(220,418),(260,395),(300,383),(332,379),(346,379)],[(132,484),(160,477),(210,470),(250,470),(284,473)]],1112:[[(230,382),(250,377),(270,369),(290,358),(312,347),(332,341),(346,341)],[(146,451),(165,434),(187,417),(208,404),(230,393),(254,386),(277,382),(292,384)],[(24,496),(52,488),(83,481),(108,476),(133,473),(155,473),(173,475),(194,482),(213,490)]]}
Rf=min(FBR,key=lambda k: abs(k-I)); ks=[10,109,338,67,297,103,332,54,284,21,251,9,8,105,334]; Tm,_=cv2.estimateAffinePartial2D(LMK[Rf][ks,:2],LMK[I][ks,:2]); gR=cv2.warpAffine(cv2.imread(S+f'/work/plate/sdr/{Rf:04d}.jpg',0),Tm,(W,H)); gT=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY); cl=cv2.createCLAHE(3.,(8,8)); fw=cv2.DISOpticalFlow_create(2).calc(cl.apply(gR),cl.apply(gT),None); fw=np.stack([cv2.medianBlur(fw[...,k].copy(),5) for k in (0,1)],-1)
def carry(fb):
    o=[]
    for x_,y_ in fb: q=Tm@np.array([x_,y_,1.]); i,j=int(np.clip(q[1],0,H-1)),int(np.clip(q[0],0,W-1)); v=np.median(fw[max(0,i-6):i+7,max(0,j-6):j+7].reshape(-1,2),axis=0); o.append((q[0]+v[0],q[1]+v[1]))
    return o
MANF=json.load(open(S+'/cv/fib.json')) if os.path.exists(S+'/cv/fib.json') else {}; FB=[ (MANF.get(str(I)) or {}).get(str(n)) or carry(fb) for n,fb in enumerate(FBR[Rf])]; Lg=(tm(F)@np.array([.3,.59,.11],np.float32)).astype(np.float32); th=cv2.morphologyEx(Lg,cv2.MORPH_TOPHAT,el(4))
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra
tF=tm(F); sat=(tF.max(-1)-tF.min(-1))/np.maximum(tF.max(-1),.05); score=cv2.GaussianBlur(th*np.clip(1.25-sat*1.6,.15,1.),(0,0),.6)
def trace(fb):
    p=np.array(fb,float); e0,e1=p[0],p[-1]; x0,y0_=np.maximum(np.floor(p.min(0)-34).astype(int),0); x1,y1_=np.ceil(p.max(0)+34).astype(int); sc=score[y0_:y1_,x0:x1]; h,w=sc.shape; Yl,Xl=np.mgrid[:h,:w]
    # stay near the carried path
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; s_=np.linspace(0,d[-1],60); q=np.stack([np.interp(s_,d,p[:,0])-x0,np.interp(s_,d,p[:,1])-y0_],1); dist=np.hypot(Xl[...,None]-q[:,0],Yl[...,None]-q[:,1]).min(-1); cost=1/(sc+.012)+np.clip(dist-9,0,None)**2*.35
    def end(e): m=np.hypot(Xl-(e[0]-x0),Yl-(e[1]-y0_)); v=np.where(m<17,sc-.0012*m,-9); k=int(v.argmax()); return k
    n=h*w; idx=np.arange(n).reshape(h,w); I_,J_,C_=[],[],[]
    for dy,dx,l in((0,1,1.),(1,0,1.),(1,1,1.414),(1,-1,1.414)):
        A_=idx[:h-dy,(0 if dx>=0 else 1):(w-dx if dx>0 else w)]; B_=idx[dy:,(dx if dx>0 else 0):(w if dx>=0 else w-1)]; I_.append(A_.ravel()); J_.append(B_.ravel()); C_.append(l*.5*(cost.ravel()[A_.ravel()]+cost.ravel()[B_.ravel()]))
    g_=coo_matrix((np.concatenate(C_),(np.concatenate(I_),np.concatenate(J_))),shape=(n,n)).tocsr(); a_,b_=end(e0),end(e1); D,P_=dijkstra(g_,directed=False,indices=a_,return_predecessors=True); k=b_; pa=[k]
    while k!=a_ and k>=0: k=int(P_[k]); pa.append(k)
    pa=np.array(pa[::-1]); q=np.stack([pa%w+x0,pa//w+y0_],1).astype(float); return gaussian_filter1d(q,1.6,axis=0,mode='nearest'),float(np.mean(sc.ravel()[pa]))
def grow(q):
    """follow the fibre past its ends while it stays bright"""
    for side in (0,1):
        q=q[::-1] if side==0 else q
        for _ in range(60):
            t=q[-1]-q[-8] if len(q)>8 else q[-1]-q[0]; t/=np.hypot(*t)+1e-6; best=None
            for ang_ in np.radians((-24,-12,0,12,24)): c_,s_=np.cos(ang_),np.sin(ang_); u=np.array([t[0]*c_-t[1]*s_,t[0]*s_+t[1]*c_]); v=q[-1]+u*2; i,j=int(round(v[1])),int(round(v[0])); z=score[np.clip(i,0,H-1),np.clip(j,0,W-1)]-.002*abs(ang_); best=(z,v) if best is None or z>best[0] else best
            if best[0]<.045: break
            q=np.vstack([q,best[1]])
        q=q[::-1] if side==0 else q
    return q
def snap(fb):
    q,v=trace(fb); q=grow(q); print('   fibre brightness',round(v,3),'length',len(q)); 
    if v<.020: return None
    q=gaussian_filter1d(q,2.2,axis=0,mode='nearest'); t0_=np.arange(len(q)); t1=np.arange(0,len(q)-1,.2); return np.stack([np.interp(t1,t0_,q[:,0]),np.interp(t1,t0_,q[:,1])],1)
before=tm(F).copy(); MAN=json.load(open(S+'/cv/fib.json')) if os.path.exists(S+'/cv/fib.json') else {}; PQ=[] if False else None; PQ=[q for q in (snap(fb) for fb in FB) if q is not None]; dbg=(before*a[...,None]+np.array([.16,.47,.80])*(1-a[...,None]))*255; [cv2.polylines(dbg,[np.round(q*8).astype(np.int32)],False,(0,255,0),1,cv2.LINE_AA,3) for q in PQ]; np.save(O+'_dbg.npy',dbg.clip(0,255).astype(np.uint8)); mk=np.zeros((H,W),np.uint8); [cv2.polylines(mk,[np.round(q*16).astype(np.int32)],False,255,9,cv2.LINE_AA,4) for q in PQ]; free=1-(mk>0).astype(np.float32); Ls=cv2.GaussianBlur(Lg,(0,0),1.); gx=cv2.Sobel(Ls,cv2.CV_32F,1,0,ksize=3)*free; gy=cv2.Sobel(Ls,cv2.CV_32F,0,1,ksize=3)*free; J=[cv2.GaussianBlur(z,(0,0),7) for z in (gx*gx,gy*gy,gx*gy)]; ang=.5*np.arctan2(2*J[2],J[0]-J[1])+np.pi/2; TX,TY=np.cos(ang),np.sin(ang)
for q in PQ:
    tn=gaussian_filter1d(np.gradient(q,axis=0),60,axis=0,mode='nearest'); tn/=np.hypot(*tn.T)[:,None]; nm=np.stack([-tn[:,1],tn[:,0]],1); x0,y0_=np.maximum(np.floor(q.min(0)-14).astype(int),0); x1,y1_=np.ceil(q.max(0)+14).astype(int); sx,sy=xx[y0_:y1_,x0:x1],yy[y0_:y1_,x0:x1]; D=np.hypot(sx[...,None]-q[:,0],sy[...,None]-q[:,1]); j=D.argmin(-1); dist=D.min(-1); nx,ny=nm[j,0],nm[j,1]; sg=(sx-q[j,0])*nx+(sy-q[j,1])*ny; tx,ty=TX[y0_:y1_,x0:x1],TY[y0_:y1_,x0:x1]; c=tx*nx+ty*ny; fl=np.where(c<0,-1.,1.); tx,ty,c=tx*fl,ty*fl,np.maximum(np.abs(c),.45); r_=4.6; Q=[]
    for sd in (-1,1): st=(sd*r_-sg)/c; Q.append(cv2.remap(F,(sx+tx*st).astype(np.float32),(sy+ty*st).astype(np.float32),cv2.INTER_CUBIC))
    u=np.clip((sg/r_+1)/2,0,1)[...,None]; ww=sm(4.4,2.6,dist)[...,None]; F[y0_:y1_,x0:x1]=F[y0_:y1_,x0:x1]*(1-ww)+(Q[0]*(1-u)+Q[1]*u)*ww
# --- lamp-bright wisps at the left temple: down to the tone of the hair beside them
yb0,yb1=int(lm[10,1]-120),int(lm[105,1]-6); xe=np.array([int(np.argmax(a[y]>.35)) for y in range(H)]); xe=median_filter(xe,41); dx_=xx-xe[:,None]; band=sm(-60,-10,dx_)*(1-sm(38,78,dx_))*sm(yb0,yb0+40,yy)*(1-sm(yb1-40,yb1,yy)); ref_=((dx_>45)&(dx_<105)&(yy>yb0)&(yy<lm[10,1]-10)); Lm=float(np.median(lum(F)[ref_])); hcol=np.median(F[ref_],axis=0); LF=lum(F); gn=np.clip(2.1*Lm/np.maximum(LF,1e-4),0,1)**.85; Fd=F*gn[...,None]; Fd=Fd*.45+(hcol/max(float(lum(hcol)),1e-4))*lum(Fd)[...,None]*.55; F=(F*(1-band[...,None])+Fd*band[...,None]).astype(np.float32)
# lint specks on the dark collar
dkz=(yy>lm[152,1]-60)&(lum(cv2.GaussianBlur(F,(0,0),6))<.05); sp=((cv2.GaussianBlur(lum(F),(0,0),.8)-cv2.GaussianBlur(lum(F),(0,0),5)>.05)&dkz&(xx<lm[152,0]-60)&(yy<1330)).astype(np.uint8); nlab,lab,st_,_=cv2.connectedComponentsWithStats(sp,8); sm_=np.isin(lab,[k for k in range(1,nlab) if st_[k,4]<60]); sm_=cv2.GaussianBlur(cv2.dilate(sm_.astype(np.uint8),el(3)).astype(np.float32),(0,0),1.5)[...,None]; F=F*(1-sm_)+cv2.GaussianBlur(np.minimum(F,.03),(0,0),4)*sm_
# 5 --- grade
f=F*G.G_SK[I].astype(np.float32); Y=lum(f); f=f*(G.shoulder(Y*.375,.30,1.60)/np.maximum(Y,1e-4))[...,None]; hi=sm(.50,1.,lum(f))[...,None]; f=f*(1-hi*.25)+lum(f)[...,None]*hi*.25; f=G.oetf(f)
face=G.poly(lm,G.OVAL,9); feats=np.maximum.reduce([G.poly(lm,G.EYE_L,5,1.35),G.poly(lm,G.EYE_R,5,1.35),G.poly(lm,G.BROW_L,5,1.12),G.poly(lm,G.BROW_R,5,1.12),G.poly(lm,G.LIPS,6,1.10),G.poly(lm,G.NOSTR,5,.9)*.6]); ycc=cv2.cvtColor(np.clip(f,0,1),cv2.COLOR_RGB2YCrCb); Lc,cr,cb=ycc[...,0],ycc[...,1],ycc[...,2]; skin=sm(.515,.555,cr)*sm(.60,.44,cb)*sm(.20,.38,Lc); tex=g(np.abs(Lc-g(Lc,2.2)),7); keep=sm(.032,.015,tex); smask=g(skin,3)*face*(1-feats)*keep*a; mm=(g(skin,4)*a)[...,None]
red=f[...,0]-f[...,1]; s1,s2=g(Lc,1.4),g(Lc,7.); r1,r2=g(red,1.4),g(red,7.); spot=np.clip((s2-s1-.005)/.022,0,1)+np.clip((r1-r2-.005)/.022,0,1); spot=g(np.clip(spot,0,1),1.6)*sm(.55,.9,smask); lo=g(f,14); mid=cv2.bilateralFilter(f,9,.07,5)-lo; hf=f-(mid+lo); f2=lo+mid*(.84-.68*spot[...,None])+hf*(1.06-.55*spot[...,None]); f=f*(1-smask[...,None])+f2*smask[...,None]
det=f-g(f,1.3); det2=f-g(f,3.2); eyes=np.maximum(G.poly(lm,G.EYE_L,3,1.15),G.poly(lm,G.EYE_R,3,1.15))[...,None]; inner=sm(.55,.98,a)[...,None]; ns=(1-np.clip(g(skin,3)*face*1.2,0,1))[...,None]*inner; f=f+det*(.42*ns+.20+.55*eyes)+det2*(.17*ns+.14*eyes); f=f*(1+.085*eyes)
f=np.clip(f,0,1); Y=lum(f)[...,None]; s=Y*Y*(3-2*Y); kS=.27*(1-mm*.55); f=f*(1-kS)+np.clip(f*(s/np.maximum(Y,1e-3)),0,1.1)*kS; shd=np.clip(1-Y/.38,0,1)**1.4; f=np.clip(f+shd*np.array([-.006,.001,.016],np.float32),0,1)
sock=np.maximum(G.poly(lm,[70,63,105,66,107,193,245,233,232,231,230,229,228,31,35,143],16),G.poly(lm,[336,296,334,293,300,372,265,261,448,449,450,451,452,453,465,417],16)); br=np.maximum(G.poly(lm,G.BROW_L,4,1.05),G.poly(lm,G.BROW_R,4,1.05)); dod=(sock*(1-br)*(1-np.maximum(G.poly(lm,G.EYE_L,2),G.poly(lm,G.EYE_R,2))))[...,None]; f=f*(1+dod*(.32*np.clip(1-lum(f)/.55,0,1))[...,None])+dod*np.array([.010,.004,.014],np.float32); c11=f-g(f,11); f=np.clip(f+c11*(.03+.24*ns)+(f-g(f,1.1))*.32*a[...,None],0,1).astype(np.float32)
np.savez(O+'.npz',rgb=(f*65535+.5).astype(np.uint16),a=(a*65535+.5).astype(np.uint16),skin=((g(skin,4)*a).clip(0,1)*255).astype(np.uint8),lm=lm)
bgc=np.array([.16,.47,.80]); o=(f*a[...,None]+bgc*(1-a[...,None]))*255; ob=(before*a[...,None]+bgc*(1-a[...,None]))*255; hx=int(np.clip(lm[10,0]-330,0,W-620)); hy=int(max(0,lm[10,1]-380)); hc=lambda q: q[hy:hy+420,hx:hx+620]
cv2.imwrite(O+'.jpg',np.hstack([np.vstack([hc(ob),hc(o)]),cv2.resize(o[hy:1920],(int(1080*840/(1920-hy)),840),interpolation=cv2.INTER_AREA)]).clip(0,255).astype(np.uint8)[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,92]); print(I,'done',round(time.time()-t0,1),flush=True)
