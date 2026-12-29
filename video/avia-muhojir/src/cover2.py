"""Avia Muhojir cover in the customer's own plate style (slanted plates on top, big face, neon tile, phone). usage: cover2.py out.png [ss] [key=value ...]"""
import sys, math, os, numpy as np, cv2; S='/work/avia'; sys.path.insert(0,S+'/tools'); sys.path.insert(0,S+'/cover2')
from skh import *; import skia; from scipy.ndimage import gaussian_filter1d; cv2.setNumThreads(4)
A=dict(l1a='Тоҷикистон',l1b='Россия',l2a='БИЛЕТИ',l2b='АРЗОН',l3a='аз куҷо',l3b='ЁБЕМ?',ang=-3.4,ps=.72,px=8.,py=738.,rot=2.0,tel=1.,brand=1.,f2='cv_oswald',f1='cv_noto87'); OUT=sys.argv[1]; SS=int(sys.argv[2]) if len(sys.argv)>2 else 1
for q in sys.argv[3:]: k,v=q.split('=',1); A[k]=v if isinstance(A.get(k),str) else tuple(float(z) for z in v.split(',')) if ',' in v else float(v)
W,H=1080*SS,1920*SS; yy,xx=np.mgrid[:H,:W].astype(np.float32); yy=(yy+.5)/SS-.5; xx=(xx+.5)/SS-.5
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def G(x,s):
    s=s*SS
    if s<6: return cv2.GaussianBlur(x,(0,0),s)
    k=int(max(2,min(16,s//3))); h,w=x.shape[:2]; y=cv2.resize(x,(max(1,w//k),max(1,h//k)),interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(y,(0,0),s/k),(w,h),interpolation=cv2.INTER_CUBIC)
def over(b,c,a): a=a[...,None] if a.ndim==2 else a; return b*(1-a)+c*a
def ramp(y,st): p=[q[0] for q in st]; return np.stack([np.interp(y,p,[q[1][k]/255. for q in st]) for k in range(3)],-1).astype(np.float32)
def scr(b,c): return 1-(1-np.clip(b,0,1))*(1-np.clip(c,0,1))
def shift(q,dx,dy): return cv2.warpAffine(q,np.float32([[1,0,dx*SS],[0,1,dy*SS]]),(W,H))
def lay(fn):
    a=np.zeros((H,W,4),np.uint8); s=skia.Surface(a,skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType); c=s.getCanvas(); c.scale(SS,SS); fn(c); s.flushAndSubmit() if hasattr(s,'flushAndSubmit') else None; return a.astype(np.float32)/255
def put(b,l,op=1.): return b*(1-l[...,3:]*op)+l[...,:3]*op
def capH(font,z,ch='Н'): b=skia.Font(face(font)[0],z); r=b.getBounds([b.unicharToGlyph(ord(ch))])[0]; return -r.top()
def ink(t,font,z,tr):
    g_,p_,_=shape(t,font,z,tr); fo=skia.Font(face(font)[0],z); r=fo.getBounds(g_); return p_[0][0]+r[0].left(),p_[-1][0]+r[-1].right()
CUB=skia.SamplingOptions(skia.CubicResampler.Mitchell()); PLUS=skia.BlendMode.kPlus
def premul(rgb,a):
    q=np.dstack([np.clip(rgb,0,1)*a[...,None],a]); return skia.Image.fromarray(np.ascontiguousarray((q*255+.5).astype(np.uint8)),skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType)
# ================================================================= background: vivid sky, sun rays, real clouds (Pexels 14136790)
HZ=1210.; sky=ramp(yy[:,0],[(0,(2,22,96)),(330,(4,44,150)),(700,(8,92,224)),(960,(52,156,250)),(HZ,(176,222,255)),(1920,(150,200,245))])[:,None].repeat(W,1); sx,sy=800.,1120.
d=np.hypot(xx-sx,(yy-sy)*1.15); sky=scr(sky,np.exp(-(d/420)**1.3)[...,None]*np.array([.55,.72,.80],np.float32)*.75); hd=np.hypot((xx-330)/560.,(yy-1000)/600.); sky=scr(sky,np.exp(-hd**2*1.2)[...,None]*np.array([.05,.28,.50],np.float32))
an=np.arctan2(yy-1040,xx-400); g_=np.random.default_rng(5); ph=g_.uniform(0,6.28,26); fq=g_.integers(7,60,26); ry=sum(np.sin(an*f_+p_)/f_**.30 for f_,p_ in zip(fq,ph)); ry=np.clip((ry-ry.mean())/ry.std()*.55+.25,0,1.8); dd=np.hypot(xx-400,yy-1040); sky=scr(sky,(ry*np.exp(-dd/900.)*sm(200,520,dd))[...,None]*np.array([.30,.62,1.],np.float32)*.34)
f=np.load(S+'/cover/cl2.npy'); lu=f@np.array([.30,.45,.25],np.float32); r=lu/np.maximum(cv2.GaussianBlur(lu,(0,0),95),.02); r=np.clip(r+(r-cv2.GaussianBlur(r,(0,0),2.2))*.4,0,3); ck=1.02; M=np.float32([[ck*SS,0,(980-588*ck)*SS],[0,ck*SS,(HZ+14-468*ck)*SS]]); r=G(cv2.warpAffine(r,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101),1.6)
base=ramp(yy[:,0],[(0,(5,25,84)),(HZ-150,(84,176,252)),(HZ-20,(190,228,255)),(HZ+90,(150,200,248)),(HZ+260,(84,142,220)),(1920,(30,70,150))])[:,None].repeat(W,1); base=scr(base,np.exp(-(d/330)**1.3)[...,None]*np.array([.80,.72,.55],np.float32)*.5)
dk=np.clip(1-r,0,1)[...,None]; li=np.clip(r-1,0,1)[...,None]; cc=base*(1-dk*np.array([1.55,1.1,.62],np.float32)); cc=np.clip(cc+(1-cc)*np.clip(li*2.1,0,1),0,1); bg=over(sky,cc,sm(HZ-190,HZ-50,yy+18*np.sin(xx/90.)))
for _ in range(26):   # soft light dust
    x_,y_,r_,q_=g_.uniform(0,1080),g_.uniform(0,1300),g_.uniform(3,17),g_.uniform(.05,.28); bg=scr(bg,(np.clip((r_-np.hypot(xx-x_,yy-y_))/2.2+.5,0,1)*q_)[...,None]*np.array([.55,.82,1.],np.float32)) if SS==1 or True else bg
bg=G(bg,1.0)*(1-sm(HZ-260,HZ-120,yy))[...,None]+G(bg,6.5)*sm(HZ-260,HZ-120,yy)[...,None]
# ================================================================= brush plates
def brush(w,h,seed,cols,tone=.07,k=2):
    """torn dry-brush plate, premultiplied; origin of the plate at (M_,M_)"""
    M_=70; ww,hh=int((w+2*M_)*k),int((h+2*M_)*k); r_=np.random.default_rng(seed); Y,X=np.mgrid[:hh,:ww].astype(np.float32); Y=Y/k-M_; X=X/k-M_
    n=lambda s: (lambda v: v/v.std())(gaussian_filter1d(r_.normal(0,1,hh+80*k),s*k)[40*k:40*k+hh])
    env=lambda: 20*np.abs(n(15))+15*np.abs(n(5))+13*n(1.5)+30*np.maximum(0,n(1.1)-1.35)
    yv=(np.arange(hh)/k-M_)/h; bow=58*np.abs(yv-.5)**2.2*2.2; L=30+bow-env(); R=w-30-bow+env(); u=lambda s: (lambda v: v/v.std())(gaussian_filter1d(r_.normal(0,1,ww+300*k),s*k)[150*k:150*k+ww])
    T=2.2*u(90)+.9*u(22)+.7*u(2.5); B=h+2.2*u(100)+.9*u(26)+.7*u(2.5); e=.7; a=np.clip((X-L[:,None])/e+.5,0,1)*np.clip((R[:,None]-X)/e+.5,0,1)*np.clip((Y-T[None])/e+.5,0,1)*np.clip((B[None]-Y)/e+.5,0,1)
    z=cv2.GaussianBlur(r_.normal(0,1,(hh,ww+400)).astype(np.float32),(0,0),sigmaX=52*k,sigmaY=.75*k)[:,200:200+ww]; z/=z.std(); de=np.minimum(X-L[:,None],R[:,None]-X); th=.35+2.9*sm(0,150,de); a=a*(1-sm(th,th+.30,z)*(1-sm(120,190,de))); z2=cv2.GaussianBlur(r_.normal(0,1,(hh,ww+400)).astype(np.float32),(0,0),sigmaX=34*k,sigmaY=.8*k)[:,200:200+ww]; z2/=z2.std(); dv=np.minimum(Y-T[None],B[None]-Y); t2=-.35+3.0*sm(0,15,dv); a=a*(1-sm(t2,t2+.3,z2))
    c=ramp(np.clip(Y[:,0]/h,0,1),cols)[:,None].repeat(ww,1); c=c*(1+tone*np.clip(z,-2,2))[...,None]; shx=np.clip(1-np.abs(X/w-.5)*2,0,1); c=c*(.80+.28*sm(0,.7,shx))[...,None]; return premul(c,a),M_,k
RED=[(0,(255,34,56)),(.45,(236,8,34)),(1,(158,0,22))]; NAVYB=[(0,(4,16,60)),(.5,(3,12,48)),(1,(1,6,30))]
def draw_brush(c,b,x,y,sh=1.):
    im,m,k=b; p=skia.Paint(AntiAlias=True); p.setImageFilter(skia.ImageFilters.DropShadow(0,12,16,16,C((0,4,30),.62*sh))); c.save(); c.translate(x-m,y-m); c.scale(1/k,1/k); c.drawImage(im,0,0,CUB,p); c.restore()
def solid(c,t,x,y,font,z,cols,edge,ex=7,tr=0.,sh=.75,glow=None):
    """extruded lettering: soft shadow, side wall, gradient face, thin light on the upper edge"""
    b,_=blob(t,font,z,tr); hh=capH(font,z)
    c.drawTextBlob(b,x+3,y+ex+13,blur(P((0,2,18),sh),13)); c.drawTextBlob(b,x+2,y+ex+4,blur(P((0,2,18),sh*.8),4))
    if glow: c.drawTextBlob(b,x,y,blur(P(glow,.85),20)); c.drawTextBlob(b,x,y,blur(P(glow,.6),7))
    for i in range(int(ex*2),0,-1): u=i/(ex*2); c.drawTextBlob(b,x+.35*ex*u,y+ex*u,P(tuple(edge[0][q]*(1-u)+edge[1][q]*u for q in range(3))))
    c.drawTextBlob(b,x,y,P(Shader=lg((0,y-hh),(0,y),[C(q[1]) for q in cols],[q[0] for q in cols])))
def flare(c,x,y,r,a=1.,col=(120,200,255),ang=0.):
    c.save(); c.translate(x,y); c.rotate(ang); c.drawCircle(0,0,r,P(BlendMode=PLUS,Shader=rg((0,0),r,[C(WHITE,.95*a),C(col,.55*a),C(col,.12*a),C(col,0)],[0,.10,.38,1]))); c.scale(1,.05); c.drawCircle(0,0,r*3.2,P(BlendMode=PLUS,Shader=rg((0,0),r*3.2,[C(WHITE,.95*a),C(col,.55*a),C(col,0)],[0,.25,1]))); c.restore()
WT=[(0,(255,255,255)),(.55,(255,255,255)),(1,(206,214,230))]; LAY={}
F1,F2=A['f1'],A['f2']
B1=brush(860,128,11,RED,k=2*SS if SS<2 else 3); B3=brush(960,190,23,NAVYB,.10,k=2*SS if SS<2 else 3)
def headline(c):
    c.save(); c.translate(540,500); c.rotate(A['ang']); c.translate(-540,-500)
    draw_brush(c,B3,60,548); draw_brush(c,B1,110,252)
    # --- row 1: route
    a_,b_=A['l1a'],A['l1b']; z=86.; tr=-.3; wa,wb=width(a_,F1,z,tr),width(b_,F1,z,tr); gap=136.; s_=min(1.,A.get('w1',716.)/(wa+wb+gap)); z*=s_; wa*=s_; wb*=s_; gap*=s_; x=540-(wa+wb+gap)/2; y=330.; solid(c,a_,x,y,F1,z,WT,((196,200,214),(96,0,14)),6,tr); solid(c,b_,x+wa+gap,y,F1,z,WT,((196,200,214),(96,0,14)),6,tr)
    m=x+wa+gap/2; yy_=y-capH(F1,z)/2
    for dy,sg in ((-12,1),(12,-1)):
        p=skia.Path(); p.moveTo(m-30*sg,yy_+dy); p.lineTo(m+26*sg,yy_+dy); p.moveTo(m+12*sg,yy_+dy-13); p.lineTo(m+29*sg,yy_+dy); p.lineTo(m+12*sg,yy_+dy+13)
        c.save(); c.translate(1,5); c.drawPath(p,blur(stroke((60,0,10),9,.7),3)); c.restore(); c.drawPath(p,stroke(WHITE,8.5))
    # --- row 2: white plate, red lip, blue neon light
    X,Y,w_,h_=50.,372.,980.,186.; r_=36.
    c.drawRRect(rr(X-6,Y-6,w_+12,h_+22,r_+6),blur(P((30,120,255),.95),36)); c.drawRRect(rr(X-2,Y-2,w_+4,h_+4,r_+2),blur(P((150,215,255),.95),9)); c.drawRRect(rr(X+6,Y+26,w_-12,h_,r_),blur(P((0,2,30),.75),18))
    c.drawRRect(rr(X,Y+17,w_,h_,r_),P(Shader=lg((0,Y+h_-30),(0,Y+h_+17),[C((255,26,54)),C((176,0,26))]))); c.drawRRect(rr(X,Y,w_,h_,r_),P(Shader=lg((X,Y),(X+w_*.12,Y+h_),[C((255,255,255)),C((255,255,255)),C((232,239,250))],[0,.6,1])))
    st=stroke(WHITE,4.); c.drawRRect(rr(X+2,Y+2,w_-4,h_-4,r_-2),st)
    z=100.; TR=A.get('tr2',3.4); l1,r1=ink(A['l2a'],F2,z,TR); l2,r2=ink(A['l2b'],F2,z,TR); sp=.30*z; tot=(r1-l1)+sp+(r2-l2); k=min(896/tot,A.get('h2',136.)/capH(F2,z)); z*=k; l1,r1,l2,r2,sp=[q*k for q in (l1,r1,l2,r2,sp)]; tot*=k; hh=capH(F2,z); x=540-tot/2; y=Y+h_/2+hh/2-2
    for t,x_,cols,edge in ((A['l2a'],x-l1,[(0,(14,44,132)),(.45,(6,20,76)),(1,(2,8,38))],((120,140,190),(170,186,220))),(A['l2b'],x+(r1-l1)+sp-l2,[(0,(255,44,64)),(.5,(236,4,34)),(1,(170,0,24))],((236,150,160),(232,190,196)))):
        b,_=blob(t,F2,z,TR*k); BW=A.get('bw',5.5)
        def fat(p): p.setStyle(skia.Paint.kStrokeAndFill_Style); p.setStrokeWidth(BW); p.setStrokeJoin(skia.Paint.kMiter_Join); return p
        c.drawTextBlob(b,x_+2,y+10,blur(fat(P((10,20,70),.40)),6)); [c.drawTextBlob(b,x_+.3*i/2,y+i/2,fat(P(tuple(edge[0][q]*(1-i/12)+edge[1][q]*i/12 for q in range(3))))) for i in range(12,0,-1)]; c.drawTextBlob(b,x_,y,fat(P(Shader=lg((0,y-hh),(0,y),[C(q[1]) for q in cols],[q[0] for q in cols]))))
    # --- row 3
    a_,b_=A['l3a'],A['l3b']; za,zb=106.,124.; wa,wb=width(a_,F1,za,-.5),width(b_,F1,zb,-.5); gap=30.; s_=min(1.,800/(wa+wb+gap)); za*=s_; zb*=s_; wa*=s_; wb*=s_; x=540-(wa+wb+gap)/2; y=692.; solid(c,a_,x,y,F1,za,WT,((180,188,206),(0,4,26)),7,-.5); solid(c,b_,x+wa+gap,y,F1,zb,[(0,(150,246,255)),(.5,(56,206,255)),(1,(18,128,255))],((10,70,190),(0,14,70)),8,-.5,.8,(0,120,255))
    flare(c,X+150,Y+1,70,.95); flare(c,X+w_-86,Y+h_+10,58,.8,(255,120,150)); c.restore()
im_=put(bg,lay(headline))
# ================================================================= speaker
PX=np.load(S+'/cover2/P_rgb.npy'); a=np.load(S+'/cover2/P_a.npy'); sk=np.load(S+'/cover2/P_skin.npy'); z=A['ps']; h,w=a.shape; PAD=200
PX=cv2.copyMakeBorder(PX,0,PAD,PAD,PAD,cv2.BORDER_REFLECT_101); a2=cv2.copyMakeBorder(a,0,PAD,PAD,PAD,cv2.BORDER_REPLICATE); sk=cv2.copyMakeBorder(sk,0,PAD,PAD,PAD,cv2.BORDER_CONSTANT)
c0=(PAD+450.,250.); M=cv2.getRotationMatrix2D(c0,-A['rot'],z); M[:,2]+=np.array([A['px']+450*z-c0[0],A['py']-c0[1]]); M=np.float32(M*SS)
def warp(q,M,b=0):
    z_=math.hypot(M[0,0],M[0,1]); q=cv2.GaussianBlur(q,(0,0),.42/z_) if z_<.7 else q; return cv2.warpAffine(q,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=b)
f=np.clip(warp(PX,M,cv2.BORDER_REFLECT_101),0,1); a=np.clip(warp(a2,M,cv2.BORDER_REPLICATE),0,1); sk=np.clip(warp(sk,M),0,1); lum=lambda x: x@np.array([.2126,.7152,.0722],np.float32); f=np.clip(f+(f-cv2.GaussianBlur(f,(0,0),.9*SS))*.45,0,1)
im_=im_*(1-(G(a,24)*(1-a)*.40)[...,None]*np.array([1.,.88,.66],np.float32))
ab=cv2.GaussianBlur(G(a,8),(0,0),4*SS); gx=cv2.Sobel(ab,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(ab,cv2.CV_32F,0,1,ksize=3); nr=np.sqrt(gx*gx+gy*gy)+1e-5; nx,ny=-gx/nr,-gy/nr; band=np.clip(G(1-a,16)*2.,0,1)*a; tight=np.clip(G(1-a,4.5)*2.,0,1)*a; sk2=np.clip(G(sk,5)*1.25,0,1)
right=np.clip(nx*.95+ny*.1,0,1); left=np.clip(-nx*.9-ny*.3,0,1); f=np.clip(f*(1.03+.07*sk[...,None]),0,1); tx=(.30+1.5*lum(f))*(1-.45*sk)
f=f+((band*.30+tight*.8)*right*tx*(.80-.55*sk2))[...,None]*np.array([.72,.90,1.],np.float32)+((band*.45+tight*.8)*left*tx*(.72-.35*sk2))[...,None]*np.array([.30,.66,1.],np.float32); f=1-(1-np.clip(f,0,1))*(1-G(bg,18)*(np.clip(G(1-a,11)*1.6,0,1)*a)[...,None]*(.16-.10*sk2[...,None]))
flo=sm(1560,1920,yy)[...,None]*(1-sk[...,None]); f=f*(1-flo*.35); im_=over(im_,np.clip(f,0,1),a)
# ================================================================= arrow, neon tile, ticket, aircraft
def arrow(c):
    P0,P1,P2=(652,822),(770,744),(862,842); B=lambda t: tuple((1-t)**2*P0[i]+2*(1-t)*t*P1[i]+t*t*P2[i] for i in (0,1)); D=lambda t: (2*(1-t)*(P1[0]-P0[0])+2*t*(P2[0]-P1[0]),2*(1-t)*(P1[1]-P0[1])+2*t*(P2[1]-P1[1])); U=[];V=[]
    for i in range(41):
        t=i/40; x,y=B(t); dx,dy=D(t); n=math.hypot(dx,dy); w_=3+21*t**.8; U.append((x-dy/n*w_,y+dx/n*w_)); V.append((x+dy/n*w_,y-dx/n*w_))
    dx,dy=D(1.); n=math.hypot(dx,dy); dx/=n; dy/=n; x,y=B(1.); hd_=[(x-dy*56,y+dx*56),(x+dx*78,y+dy*78),(x+dy*56,y-dx*56)]; p=skia.Path(); p.addPoly([skia.Point(*q) for q in V+hd_[::-1]+U[::-1]],True); q=stroke(WHITE,9); q.setStyle(skia.Paint.kStrokeAndFill_Style)
    for bl,al,col in ((26,.95,(40,150,255)),(9,.8,(150,220,255))): z_=blur(P(col,al),bl); c.drawPath(p,z_)
    c.save(); c.translate(3,9); c.drawPath(p,blur(P((0,20,80),.55),8)); c.restore(); q.setShader(lg(P0,(790,800),[C(WHITE,0),C((214,238,255),.92),C(WHITE,1)],[0,.5,1])); c.drawPath(p,q)
TC=(872.,1052.); TS=334.
def tile(c):
    c.save(); c.translate(*TC); c.rotate(-5); h2=TS/2; R=rr(-h2,-h2,TS,TS,62)
    c.drawRRect(rr(-h2-10,-h2-10,TS+20,TS+20,70),blur(P((0,100,255),1.),52)); c.drawRRect(rr(-h2-6,-h2-6,TS+12,TS+12,68),blur(P((40,160,255),1.),22)); c.drawRRect(rr(-h2-3,-h2-3,TS+6,TS+6,65),blur(P((170,230,255),1.),8)); c.drawRRect(rr(-h2+8,-h2+30,TS-16,TS,62),blur(P((0,8,50),.7),24))
    c.drawRRect(R,P(Shader=lg((-h2,-h2),(h2,h2),[C((22,92,226)),C((6,42,146)),C((3,22,92))],[0,.5,1]))); c.save(); c.clipRRect(R,True); c.drawCircle(-60,-150,300,P(BlendMode=PLUS,Shader=rg((-60,-150),300,[C((90,180,255),.55),C((60,140,255),0)]))); c.drawCircle(120,190,220,P(BlendMode=PLUS,Shader=rg((120,190),220,[C((0,140,255),.45),C((0,120,255),0)]))); c.restore()
    c.drawRRect(R,blur(stroke((70,180,255),12,.9),7)); st=stroke(WHITE,5.5); st.setShader(lg((-h2,-h2),(h2,h2),[C((235,250,255)),C((90,200,255)),C((40,140,255)),C((190,235,255))],[0,.35,.7,1])); c.drawRRect(rr(-h2+2,-h2+2,TS-4,TS-4,60),st)
    # boarding pass in gold
    c.save(); c.translate(-14,44); c.rotate(-15); w_,h_=276.,146.; p=skia.Path(); p.addRRect(rr(-w_/2,-h_/2,w_,h_,20)); q=skia.Path(); px=w_/2-82; q.addCircle(px,-h_/2,13); q.addCircle(px,h_/2,13); p=skia.Op(p,q,skia.PathOp.kDifference_PathOp)
    c.save(); c.translate(4,16); c.drawPath(p,blur(P((0,8,50),.65),12)); c.restore(); c.drawPath(p,P(Shader=lg((-w_/2,-h_/2),(w_/2,h_/2),[C((255,236,150)),C((255,205,64)),C((246,160,24))],[0,.45,1]))); c.save(); c.clipPath(p,True); c.drawRect(skia.Rect.MakeXYWH(-w_/2,-h_/2,w_,34),P(Shader=lg((0,-h_/2),(0,-h_/2+34),[C((24,82,196)),C((10,44,130))]))); c.restore()
    st=stroke((150,88,8),4,.75); st.setPathEffect(skia.DashPathEffect.Make([1,10],0)); c.drawLine(px,-h_/2+44,px,h_/2-18,st); g2=np.random.default_rng(4); x=px+16
    while x<w_/2-16: b_=float(g2.choice([3,3,5,7])); c.drawRect(skia.Rect.MakeXYWH(x,-h_/2+48,b_,h_-66),P((62,34,2),.92)); x+=b_+float(g2.choice([3,4,5]))
    for i,(ww_,yy_) in enumerate(((118,62),(84,84),(140,106))): c.drawRRect(rr(-w_/2+20,-h_/2+yy_-6,ww_,11,5),P((150,88,8),.55))
    c.drawPath(p,stroke((255,246,200),2.5,.9)); c.restore(); c.restore()
im_=put(put(im_,lay(tile)),lay(arrow))
q=cv2.imread(S+'/cover/3d/hero_m.png',-1)[...,[2,1,0,3]].astype(np.float32)/65535; pa=q[...,3]; pr=np.clip((q[...,:3]-.08)/.80,0,1); s=pr*pr*(3-2*pr); pr=np.clip(pr*.4+s*.6,0,1); k=.272; nx_,ny_=1068.,874.; M=np.float32([[k*SS,0,(nx_-1908*k)*SS],[0,k*SS,(ny_-594*k)*SS]]); pp=np.clip(warp(np.dstack([pr*pa[...,None],pa]),M),0,1); np.minimum(pp[...,:3],pp[...,3:],out=pp[...,:3])
if SS*k<.7: pp[...,:3]=np.clip(pp[...,:3]+(pp[...,:3]-cv2.GaussianBlur(pp[...,:3],(0,0),.8))*.5,0,1)*(pp[...,3:]>0); np.minimum(pp[...,:3],pp[...,3:],out=pp[...,:3])
shd=shift(G(pp[...,3],9),-10,26); im_=im_*(1-(shd*.50*(1-pp[...,3]))[...,None]*np.array([1.,.92,.72],np.float32)); im_=im_*(1-pp[...,3:])+pp[...,:3]
def badge(c):
    x,y,r=1008.,1186.,56.; c.drawCircle(x,y+9,r,blur(P((60,0,10),.8),13)); c.drawCircle(x,y,r+6,P(WHITE)); c.drawCircle(x,y,r,P(Shader=lg((x,y-r),(x,y+r),[C((255,64,80)),C((228,0,30)),C((168,0,22))],[0,.5,1]))); c.drawOval(skia.Rect.MakeXYWH(x-36,y-r+6,72,40),P(Shader=lg((0,y-r+6),(0,y-r+46),[C(WHITE,.55),C(WHITE,0)])))
    z_=66.; F_='Noto-Blk'; hh=capH(F_,z_,'Р'); text(c,'₽',x-13,y+hh/2,F_,z_,P(WHITE)); st=stroke(WHITE,8.5); c.drawLine(x+28,y-20,x+28,y+16,st); p=skia.Path(); p.moveTo(x+16,y+6); p.lineTo(x+28,y+20); p.lineTo(x+40,y+6); c.drawPath(p,st)
im_=put(im_,lay(badge))
# ================================================================= phone with the contact page (3D still)
def cscreen(U):
    """contact page for the cover: number right under the name"""
    s=surf(U.W,U.H); c=s.getCanvas(); b=U.bgimg(); c.drawImage(img(np.dstack([b[:,60:60+U.W],np.full((U.H,U.W),255,np.uint8)])),0,0); c.drawRect(skia.Rect.MakeWH(U.W,U.H),P(Shader=lg((0,0),(0,U.H),[C(NAVY_D,.62),C(NAVY_D,.16),C(NAVY_D,.0),C(NAVY_D,.12)],[0,.30,.6,1])))
    for i in range(4): c.drawRRect(rr(770+i*17,84-10-i*8,11,20+i*8,4),P(WHITE,.95))
    for r in (10,21,32): p=skia.Path(); p.addArc(skia.Rect.MakeXYWH(868-r,92-r,2*r,2*r),225,90); c.drawPath(p,stroke(WHITE,7,.95))
    c.drawRRect(rr(912,62,62,32,11),stroke(WHITE,4,.7)); c.drawRRect(rr(918,68,50,20,6),P(WHITE,.95)); W_=U.W
    c.save(); c.translate(W_/2,372); c.scale(.74,.74); c.drawCircle(0,14,232,blur(P(NAVY_D,.45),38)); c.drawCircle(0,0,226,P(WHITE)); c.drawCircle(0,0,212,P(Shader=rg((0,-90),360,[C((92,186,255)),C((22,92,200)),C((9,40,110))],[0,.6,1]))); c.save(); c.clipPath(skia.Path().addCircle(0,0,212),True); Av=U.avatar(); h_=470; w_=h_*Av.shape[1]/Av.shape[0]; c.rotate(62); c.drawImageRect(img(Av),skia.Rect.MakeXYWH(-w_/2,-h_/2-6,w_,h_),CUB); c.restore(); c.drawCircle(0,0,219,stroke(WHITE,9)); c.drawCircle(0,0,234,stroke(GOLD,6,1.)); c.restore()
    fs=128.; w=width('Avia Muhojir','Mont-XB',fs); fs*=min(1.,(W_-90)/w); text(c,'Avia Muhojir',W_/2,672,'Mont-XB',fs,blur(P(NAVY_D,.6),14)); text(c,'Avia Muhojir',W_/2,662,'Mont-XB',fs,P(WHITE))
    num=os.environ.get('AVIA_PHONE') or __import__('words').PHONE; y=864; c.drawRRect(rr(34,y-112+16,W_-68,224,66),blur(P(NAVY_D,.40),30)); c.drawRRect(rr(34,y-112,W_-68,224,66),P(Shader=lg((0,y-112),(0,y+112),[C((255,226,128)),C((255,190,48))]))); c.drawRRect(rr(38,y-108,W_-76,216,62),stroke(WHITE,5,.7)); c.drawCircle(132,y,64,P(NAVY)); c.save(); c.translate(132,y); c.drawPath(phone_icon(66),P(WHITE)); c.restore(); fs=100.; w=width(num,'Mont-Blk',fs,-1); fs*=min(1.,(W_-68-226)/w); text(c,num,214,y+fs*.352,'Mont-Blk',fs,P(NAVY_D),'l',-1)
    for i,ic in enumerate((msg_icon(100),phone_icon(96),cam_icon(108))): c.save(); c.translate(W_/2+(i-1)*262,1112); c.drawRRect(rr(-108,-82,216,164,50),P(WHITE,.28)); c.drawRRect(rr(-108,-82,216,164,50),stroke(WHITE,3,.5)); c.drawPath(ic,P(WHITE)); c.restore()
    c.drawRRect(rr(90,1330,W_-180,214,107),P(Shader=lg((0,1330),(0,1544),[C((88,224,140)),C((22,170,84))]))); c.save(); c.translate(W_/2,1437); c.drawPath(phone_icon(96),P(WHITE)); c.restore(); U.island(c); return s
PT_=int(A.get('phf',676.)); pf=S+f'/work/3d/phone/{PT_:04d}.png'
if A['tel']:
    import phone3d as P3, ui_phone as UI; q=cv2.imread(pf,-1)[...,[2,1,0,3]].astype(np.float32)/65535; cs=P3.corners('phone',PT_/30.); ui=np.dstack([UI.arr(cscreen(UI))[...,:3],UI.mask()]).astype(np.float32)/255; ui[...,:3]*=ui[...,3:]; K_=2; q=cv2.resize(q,(1080*K_,1920*K_),interpolation=cv2.INTER_CUBIC).clip(0,1); Mh=np.diag([K_,K_,1.])@cv2.getPerspectiveTransform(np.float32([[0,0],[UI.W,0],[UI.W,UI.H],[0,UI.H]]),np.float32(cs)); zz=cv2.warpPerspective(ui,Mh,(q.shape[1],q.shape[0]),flags=cv2.INTER_AREA).clip(0,1); al_=q[...,3:]; o=q[...,:3]*al_; refl=np.clip(q[...,:3]-.010,0,1)*al_; o=o*(1-zz[...,3:])+zz[...,:3]+refl*zz[...,3:]*.45; ph_=np.dstack([np.clip(o,0,1),np.maximum(al_,zz[...,3:])]).astype(np.float32)
    k=A.get('phk',.54); tx_,ty_=A.get('php',(846.,1286.)); top=cs[:2].mean(0); M=cv2.getRotationMatrix2D((float(top[0]*K_),float(top[1]*K_)),A.get('phr',2.4),k/K_); M[:,2]+=np.array([tx_-top[0]*K_,ty_-top[1]*K_]); M=np.float32(M*SS); pp=np.clip(warp(ph_,M),0,1); np.minimum(pp[...,:3],pp[...,3:],out=pp[...,:3]); al_=pp[...,3]; sh=shift(G(al_,26),-16,22); im_=im_*(1-(sh*.72)[...,None]*np.array([1.,.92,.74],np.float32)); im_=scr(im_,(G(al_,30)*(1-al_))[...,None]*np.array([.05,.40,1.],np.float32)*.55); im_=im_*(1-pp[...,3:])+pp[...,:3]
def brand(c):
    z_=56.; F_='Mont-XB'; t='Avia Muhojir'; w_=width(t,F_,z_,.5); hh=capH(F_,z_,'H'); x=540-(w_+76)/2; y=168.; b,_=blob(t,F_,z_,.5); c.drawTextBlob(b,x+76,y+5,blur(P((0,4,40),.7),9)); c.save(); c.translate(x+28,y-hh/2); c.rotate(45); c.drawPath(plane_icon(62),P(Shader=lg((0,-30),(0,30),[C(GOLD_L),C((255,176,34))]))); c.restore(); c.drawTextBlob(b,x+76,y,P(Shader=lg((0,y-hh),(0,y),[C(WHITE),C((206,230,255))])))
if A['brand']: im_=put(im_,lay(brand))
# ================================================================= finish
fl=lay(lambda c:(flare(c,TC[0]-TS/2+66,TC[1]-TS/2+22,54,.9,ang=-5),flare(c,TC[0]+TS/2-40,TC[1]+TS/2-26,40,.6,ang=-5))); im_=np.clip(im_+fl[...,:3],0,1)
im_=scr(im_,G(np.clip(im_-.82,0,1),13)*.45); L=lum(im_)[...,None]; im_=np.clip(L+(im_-L)*1.07,0,1); v=((xx-540)/880)**2+((yy-900)/1180)**2; im_=im_*(1-.20*sm(.6,1.4,v))[...,None]
if SS>1: im_=cv2.resize(im_,(1080,1920),interpolation=cv2.INTER_AREA); im_=np.clip(im_+(im_-cv2.GaussianBlur(im_,(0,0),.8))*.32,0,1)
cv2.imwrite(OUT,(np.clip(im_+np.random.default_rng(3).normal(0,.5/255,(1920,1080,1)),0,1)*255+.5).astype(np.uint8)[...,::-1])
