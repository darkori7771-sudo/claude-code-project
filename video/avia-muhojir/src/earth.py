"""Sphere ray-caster for the map scenes: relief, ocean, clouds with shadows, atmosphere, city lights, country glows. Linear light, float32."""
import numpy as np, cv2, math, os
S='/work/avia'; G=S+'/in/geo/'; O=S+'/work/globe/'
cv2.setNumThreads(1)
def ll(lat,lon):
    a,b=np.radians(lat),np.radians(lon); return np.stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)],-1)
def norm(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def slerp(p,q,t):
    w=np.arccos(np.clip((p*q).sum(-1),-1,1)); t=np.asarray(t)[...,None]; return (np.sin((1-t)*w)*p+np.sin(t*w)*q)/np.sin(w)
def lin(x): x=x.astype(np.float32)/255; return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4).astype(np.float32)
def fbm(h,w,cell,octv,seed,gain=.5):
    r=np.random.default_rng(seed); o=np.zeros((h,w),np.float32); a=1.;s=0.
    for k in range(octv):
        c=max(cell/2**k,1.); n=r.random((int(h/c)+4,int(w/c)+4)).astype(np.float32); o+=a*cv2.resize(n,(int((n.shape[1])*c),int((n.shape[0])*c)),interpolation=cv2.INTER_CUBIC)[:h,:w]; s+=a; a*=gain
    return o/s
def mips(x,n):
    L=[x]
    for _ in range(n-1): L.append(cv2.resize(L[-1],(L[-1].shape[1]//2,L[-1].shape[0]//2),interpolation=cv2.INTER_AREA))
    return L
def save(name,arr,n):
    """arr float32 HxWxC -> compact int mips on disk (mmap shared between workers)"""
    for k in range(n):
        np.save(O+f'{name}_{k}.npy',np.clip(arr*32767+(.5),-32767,32767).astype(np.int16))
        if k<n-1: arr=cv2.resize(arr,(arr.shape[1]//2,arr.shape[0]//2),interpolation=cv2.INTER_AREA); arr=arr if arr.ndim==3 or arr.ndim==2 else arr[...,None]
def build():
    """textures: name0 = rgb+water, name1 = gx,gy,tj,tjedge, name2 = soft Russia; int16 scaled by 32767 (gradients /1.5)"""
    def one(name,colf,tjk,rus,ppd,lat0,lon0,dem=None,bump=None,seed=5,rb=70,size=None,n=5):
        c=cv2.imread(O+colf)[:,:,::-1]
        if size: c=cv2.resize(c,size,interpolation=cv2.INTER_AREA)
        c=lin(c); H,W=c.shape[:2]; lat=(lat0-(np.arange(H,dtype=np.float32)+.5)/ppd)[:,None]; water=((c[...,2]>c[...,0]*1.45)&(c[...,2]>c[...,1]*1.02)).astype(np.float32); water=cv2.GaussianBlur(water,(0,0),.7)
        L=c.mean(-1,keepdims=True); land=np.clip(L+(c-L)*1.55,0,1)**1.12*np.array([.80,.80,.66],np.float32); del c
        kx=111195./ppd*np.maximum(np.cos(np.radians(lat)),.1); ky=111195./ppd
        if dem is not None:
            ds=cv2.GaussianBlur(np.where(water>.5,0,dem).astype(np.float32),(0,0),.9); gx=cv2.Sobel(ds,cv2.CV_32F,1,0,ksize=3)/8/kx; gy=-cv2.Sobel(ds,cv2.CV_32F,0,1,ksize=3)/8/ky
            sl=np.sqrt(gx*gx+gy*gy); snow=smooth(3300,5000,dem+900*(fbm(H,W,24,3,5)-.5)*2)*(1-.35*smooth(.10,.35,sl)); snow=snow[...,None].astype(np.float32); land=land*(1-snow)+snow*np.array([.74,.80,.88],np.float32)
            dep=smooth(-3500,-20,cv2.GaussianBlur(dem,(0,0),14))[...,None]; sea=np.array([.004,.020,.062],np.float32)+dep*np.array([.006,.045,.075],np.float32)
        else:
            b=cv2.resize(bump,(W,H),interpolation=cv2.INTER_AREA); b=cv2.GaussianBlur(b*(1-water),(0,0),1.); gx=cv2.Sobel(b,cv2.CV_32F,1,0,ksize=3)/8*26/kx; gy=-cv2.Sobel(b,cv2.CV_32F,0,1,ksize=3)/8*26/ky
            sea=np.array([.005,.028,.082],np.float32)+np.clip(L*1.2-.12,0,.3)*np.array([.05,.2,.35],np.float32)
        w=water[...,None]; col=(land*(1-w)+sea*w).astype(np.float32); save(name+'0',np.dstack([col,water]).astype(np.float32),n); del col,land,sea
        f=lambda q:cv2.resize(cv2.imread(O+q,0),(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
        save(name+'1',np.dstack([gx/1.5,gy/1.5,f(tjk+'.png'),f(tjk+'_e.png')]).astype(np.float32),n); save(name+'2',cv2.GaussianBlur(f(rus+'.png'),(0,0),rb),n)
    one('reg','reg_col.png','reg_TJK','reg_RUS',60,70,18,dem=np.load(O+'reg_dem.npy'))
    one('glb','col_10k.png','glb_TJK','glb_RUS',16,90,-180,bump=cv2.imread(G+'tur_elev_bump_4k.jpg',0).astype(np.float32),rb=18,size=(5760,2880))
    n=lin(cv2.imread(G+'package/example/img/earth-night.jpg')[:,:,::-1]); nl=np.clip(n.max(-1)-.035,0,1); save('night',cv2.resize(nl,(4096,2048),interpolation=cv2.INTER_CUBIC).astype(np.float32),4)
    a=cv2.imread(G+'tur_fair_clouds_4k.png',-1)[...,3].astype(np.float32)/255; a=cv2.resize(a,(8192,4096),interpolation=cv2.INTER_CUBIC); f=fbm(4096,8192,48,6,3,.62); f2=fbm(4096,8192,220,5,9,.55); den=a*1.25+(f-.5)*1.1*smooth(.02,.5,a+.12)+(f2-.5)*.35-.05; save('cloud',smooth(.10,.85,den).astype(np.float32),5)
class Earth:
    def __init__(s):
        ld=lambda q,n:[np.load(O+f'{q}_{k}.npy',mmap_mode='r') for k in range(n)]
        s.R=[ld('reg0',5),ld('reg1',5),ld('reg2',5)]; s.Gm=[ld('glb0',5),ld('glb1',5),ld('glb2',5)]; s.N=[ld('night',4)]; s.C=[ld('cloud',5)]
    @staticmethod
    def samp(TT,u,v,lod):
        """trilinear sample of every texture in the group; u,v in level-0 pixels"""
        res=[]
        for L in TT:
            n=len(L); l=np.clip(lod,0,n-1.001); k0=np.floor(l).astype(np.int32); f=(l-k0).astype(np.float32); out=None; lo,hi=int(k0.min()),int(k0.max())+1
            for k in range(lo,min(hi,n-1)+1):
                w=np.where(k0==k,1-f,np.where(k0+1==k,f,0)).astype(np.float32)
                if w.max()<=0: continue
                q=cv2.remap(np.asarray(L[k]),((u+.5)/2.**k-.5).astype(np.float32),((v+.5)/2.**k-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)/32767; q=(q if q.ndim==3 else q[...,None])*w[...,None]; out=q if out is None else out+q
            res.append(out)
        return np.concatenate(res,-1)
    def render(s,cam,W,H,sun,p=None):
        p=dict(dict(tj=0.,tje=0.,ru=0.,cloud=1.,haze=1.,stars=True,relief=7.,sunp=2.1,cloudrot=0.,exposure=1.),**(p or {}))
        C,F,Rt,U,tanv=cam['C'],cam['F'],cam['R'],cam['U'],cam['tanv']
        x=((np.arange(W)+.5)/W*2-1)*tanv*W/H; y=(1-(np.arange(H)+.5)/H*2)*tanv; X,Y=np.meshgrid(x,y)
        D=norm(F+X[...,None]*Rt+Y[...,None]*U).astype(np.float32); b=(D@C); c0=C@C-1; disc=b*b-c0; hit=disc>0; t=np.where(hit,-b-np.sqrt(np.maximum(disc,0)),0); hit&=t>0
        P=C+D*t[...,None]; N=np.where(hit[...,None],P,0); lat=np.degrees(np.arcsin(np.clip(P[...,2],-1,1))); lon=np.degrees(np.arctan2(P[...,1],P[...,0]))
        # footprint in degrees
        cosi=np.clip(-(D*N).sum(-1),.02,1); fp=np.degrees(t*2*tanv/H)/np.sqrt(cosi)
        uR,vR=(lon-18)*60-.5,(70-lat)*60-.5; uG,vG=(lon+180)*16-.5,(90-lat)*16-.5
        reg=hit&(lon>18.2)&(lon<101.8)&(lat>22.2)&(lat<69.8); wr=np.clip(np.minimum.reduce([lon-18.2,101.8-lon,lat-22.2,69.8-lat])/3,0,1)*hit; wr=wr.astype(np.float32)
        useR=reg.any() and np.median(fp[reg])<.075
        T=s.samp(s.Gm,uG,vG,np.log2(np.maximum(fp*16,1)))
        if useR: T=T*(1-wr[...,None])+s.samp(s.R,uR,vR,np.log2(np.maximum(fp*60*.85,1)))*wr[...,None]
        col,wat,gx,gy,tj,te,ru=T[...,:3],T[...,3],T[...,4]*1.5,T[...,5]*1.5,T[...,6],T[...,7],T[...,8]
        la,lo=np.radians(lat),np.radians(lon); E=np.stack([-np.sin(lo),np.cos(lo),0*lo],-1); Nn=np.stack([-np.sin(la)*np.cos(lo),-np.sin(la)*np.sin(lo),np.cos(la)],-1)
        col=np.where(wat[...,None]>.5,col*.62,np.clip(col,0,1)**1.30*np.array([.50,.47,.50],np.float32)); lumc=col.mean(-1,keepdims=True); col=lumc+(col-lumc)*np.where(wat[...,None]>.5,1.1,.66)
        ex=p['relief']; n=norm(N-ex*(1-wat)[...,None]*(gx[...,None]*E+gy[...,None]*Nn)); nd0=(N@sun); ndl=np.clip((n@sun),0,1); day=smooth(-.10,.22,nd0)
        # clouds (own shell, with ground shadow)
        def cl(PP):
            la_=np.degrees(np.arcsin(np.clip(PP[...,2]/np.linalg.norm(PP,axis=-1),-1,1))); lo_=np.degrees(np.arctan2(PP[...,1],PP[...,0]))+p['cloudrot']; lo_=(lo_+180)%360-180; return s.samp(s.C,(lo_+180)*8192/360-.5,(90-la_)*4096/180-.5,np.log2(np.maximum(fp*22.75,1)))[...,0]
        rc=1.0035; dc=b*b-(C@C-rc*rc); tc=-b-np.sqrt(np.maximum(dc,0)); Pc=C+D*tc[...,None]; cd=cl(Pc)*(dc>0)*(tc>0)*p['cloud']; sh=cl(N+sun*.010)*p['cloud']
        sunc=np.array([1.0,.86,.66],np.float32); amb=np.array([.085,.155,.31],np.float32)
        light=(ndl*(1-.62*sh)*p['sunp'])[...,None]*sunc*day[...,None]+amb*(.16+.62*day)[...,None]
        g=col*light
        Hh=norm(sun-D); spec=np.clip((N*Hh).sum(-1),0,1); g=g+(wat*(spec**70*.40+spec**14*.025)*day*(1-sh))[...,None]*np.array([1.,.86,.66],np.float32)
        night=s.samp(s.N,(lon+180)*4096/360-.5,(90-lat)*2048/180-.5,np.log2(np.maximum(fp*11.4,1)))[...,0]; g=g+(night*(1-smooth(-.12,.10,nd0)))[...,None]*np.array([1.9,1.25,.55],np.float32)
        cln=np.clip(N@sun*.85+.15,0,1); cc=(cln*.80)[...,None]*np.array([1.,.90,.78],np.float32)+amb*.8*(.25+.75*day)[...,None]; g=g*(1-cd[...,None]*.94)+cc*cd[...,None]*.94
        # country glows follow the ground
        g=g*(1+(tj*p['tj']*.9)[...,None]*np.array([1.2,.95,.35],np.float32))+(tj*p['tj']*.040+te*p['tje']*1.15)[...,None]*np.array([1.0,.62,.10],np.float32)
        g=g*(1+(ru*p['ru']*.55)[...,None]*np.array([.25,.75,1.35],np.float32))+(ru*p['ru']*.045)[...,None]*np.array([.12,.55,1.0],np.float32)
        # aerial perspective + limb
        graz=1-cosi; hz=p['haze']*(1-np.exp(-(.03+1.15*graz**3.4+.03*t))); hzc=np.array([.075,.225,.56],np.float32)*(.10+1.0*day)[...,None]; g=g*(1-hz[...,None]*.80)+hzc*hz[...,None]*.80
        out=np.where(hit[...,None],g,0)
        # space + atmosphere glow outside the disc
        tm=np.clip(-b,0,None); Q=C+D*tm[...,None]; hgt=np.linalg.norm(Q,axis=-1)-1; qn=norm(Q); q_sun=smooth(-.35,.35,qn@sun); glow=(np.exp(-np.maximum(hgt,0)/.016)*1.05+np.exp(-np.maximum(hgt,0)/.060)*.22)*(.05+q_sun)
        sp=np.array([.0022,.0060,.0180],np.float32)*(1+.8*(1-Y/tanv))[...,None]; sky=sp+glow[...,None]*np.array([.15,.42,.95],np.float32)
        # antialiased limb
        rim=np.sqrt(np.maximum((Q*Q).sum(-1),0)); px=t*0+np.linalg.norm(C)*2*tanv/H; cov=np.clip(.5-(rim-1)/px,0,1); cov=np.where(tm>0,cov,0)[...,None]
        # limb colour for partially covered pixels
        res=np.where(hit[...,None],out*np.maximum(cov,.5*(cov>0)+(cov>=1)*.5)+sky*(1-np.maximum(cov,.5*(cov>0)+(cov>=1)*.5)),sky)
        return np.maximum(res*p['exposure'],0).astype(np.float32),hit
def camera(target,heading_vec,tilt,dist,fov=42.,roll=0.,shift=(0,0)):
    """target: unit ground point; heading_vec: tangent pointing 'up' on screen; tilt from nadir (deg); dist in earth radii"""
    n=norm(target); h=norm(heading_vec-(heading_vec@n)*n); a=math.radians(tilt); C=n+dist*(n*math.cos(a)-h*math.sin(a)); F=norm(n-C); Rt=norm(np.cross(F,n) if tilt>1 else np.cross(F,h)); 
    if tilt<=1: Rt=norm(np.cross(F,h))
    U=np.cross(Rt,F)
    if U@h<0 and tilt<=1: U=-U; Rt=-Rt
    r=math.radians(roll); R2=Rt*math.cos(r)+U*math.sin(r); U2=-Rt*math.sin(r)+U*math.cos(r); tv=math.tan(math.radians(fov/2)); F=norm(F+R2*shift[0]*tv*9/16+U2*shift[1]*tv); R2=norm(np.cross(F,U2)); U2=np.cross(R2,F)
    return dict(C=C,F=F,R=R2,U=U2,tanv=tv)
def project(cam,P,W,H):
    d=P-cam['C']; z=d@cam['F']; x=(d@cam['R'])/z/(cam['tanv']*W/H); y=(d@cam['U'])/z/cam['tanv']; occ=np.zeros(z.shape,bool)
    # hidden behind the sphere
    dn=norm(d); L=np.linalg.norm(d,axis=-1); b=dn@cam['C']; dd=b*b-(cam['C']@cam['C']-1); t=-b-np.sqrt(np.maximum(dd,0)); occ=(dd>0)&(t>0)&(t<L-.004)
    return np.stack([(x+1)/2*W,(1-y)/2*H],-1),z,occ
def tone(x):
    a,b,c,d,e=2.51,.03,2.43,.59,.14; y=np.clip((x*(a*x+b))/(x*(c*x+d)+e),0,1); return np.where(y<.0031308,12.92*y,1.055*np.power(np.maximum(y,1e-8),1/2.4)-.055)
if __name__=='__main__':
    import time; t=time.time(); build(); print('built',round(time.time()-t,1))
