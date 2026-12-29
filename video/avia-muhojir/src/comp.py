"""Avia Muhojir reel compositor. frame(i) -> uint8 RGB 1920x1080x3."""
import sys, os, math, functools; sys.path.insert(0,'/work/avia/tools')
import numpy as np, cv2, skia
import tl as T; from tl import cl,ease,out,inn,back,spring,lerp,mix,bump,ws,we,WORDS,PHONE,CUT
import skh as K; from skh import C,P,stroke,blur,lg,rg,rr,text,width,blob,NAVY,NAVY_D,SKY,SKY_L,GOLD,GOLD_L,WHITE
import shots, phone3d
cv2.setNumThreads(1); S=T.S; W,H,FPS=1080,1920,30; PL=S+'/work/plate/'; D3=S+'/work/3d/'; BR=S+'/work/broll/'
CUB=skia.SamplingOptions(skia.CubicResampler.Mitchell()); LIN=skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear)
yy=np.arange(H,dtype=np.float32)[:,None]; xx=np.arange(W,dtype=np.float32)[None]
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def rd(p,fl=cv2.IMREAD_COLOR):
    im=cv2.imread(p,fl)
    if im is None: raise FileNotFoundError(p)
    return im
# ------------------------------------------------------------------ frame buffer
class Fr:
    def __init__(s,rgb): s.a=np.empty((H,W,4),np.uint8); s.a[...,:3]=rgb; s.a[...,3]=255; s.s=skia.Surface(s.a,skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType); s.c=s.s.getCanvas()
    def snap(s): return s.s.makeImageSnapshot()
    def rgb(s): s.s.flushAndSubmit() if hasattr(s.s,'flushAndSubmit') else None; return s.a[...,:3]
def im4(rgb,a=None):
    q=np.empty(rgb.shape[:2]+(4,),np.uint8); q[...,:3]=rgb; q[...,3]=255 if a is None else a; return skia.Image.fromarray(q,skia.kRGBA_8888_ColorType,skia.kUnpremul_AlphaType)
def sub(fn,ts):
    """temporal supersampling of a vector layer -> premultiplied RGBA image (motion blur)"""
    acc=np.zeros((H,W,4),np.float32)
    for t in ts:
        a=np.zeros((H,W,4),np.uint8); s=skia.Surface(a,skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType); fn(s.getCanvas(),t); acc+=a
    return skia.Image.fromarray((acc/len(ts)+.5).astype(np.uint8),skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType)
def shut(t,n=5,s=.5): return [t+(k/(n-1)-.5)*s/FPS for k in range(n)]
@functools.lru_cache(24)
def sprite(p,k=1.):
    im=rd(p,-1)
    if im.dtype==np.uint16: im=(im/257).astype(np.uint8)
    if k!=1: im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC)
    return im4(im[...,2::-1],im[...,3])
def pass3d(name,t):
    p=D3+f'{name}/{int(round(t*FPS)):04d}.png'
    return p if os.path.exists(p) else None
def draw3d(c,name,t,alpha=1.,grade=None,b=0.):
    p=pass3d(name,t)
    if not p: return
    pt=skia.Paint(AntiAlias=True); pt.setAlphaf(alpha)
    if b: pt.setImageFilter(skia.ImageFilters.Blur(b,b))
    im=sprite(p); c.drawImageRect(im,skia.Rect.MakeWH(W,H),CUB if im.width()!=W else skia.SamplingOptions(),pt)
def fly(c,name,t,f0,alpha=1.,rate=0.,b=0.,wide=False):
    """one high-quality still of the aircraft carried along its 3D path (slow, distant shots)"""
    p=D3+f'{name}{"_w" if wide else ""}/{f0:04d}.png'
    if not os.path.exists(p): return
    q=shots.SH[name]; a=q.pos(f0/FPS); d=q.pos(t); A=q.proj(a); D=q.proj(d); k=a[2]/d[2]; u=max(0,t-f0/FPS); rot=-rate*(1-math.exp(-u/.55))*.55*FPS
    pt=skia.Paint(AntiAlias=True); pt.setAlphaf(alpha)
    if b: pt.setImageFilter(skia.ImageFilters.Blur(b,b*.5))
    c.save(); c.translate(float(D[0]),float(D[1])); c.rotate(rot); c.scale(k,k); c.translate(-float(A[0]),-float(A[1])); im=sprite(p); c.drawImage(im,(W-im.width())/2,0,CUB,pt); c.restore()
# ------------------------------------------------------------------ speaker plate
def matz(z,L,cx=540.,cy=900.): return np.array([[z,0,cx*(1-z)],[0,z,cy*(1-z)-L]],np.float32)
def frng(f):
    for a,b in((0,261),(420,659),(800,1114)):
        if a<=f<=b: return f
    return min((0,261,420,659,800,1114),key=lambda q:abs(q-f))
def defringe(fg,al,jet=False):
    """remove the thin contour lines in the semi-transparent rim of the cut-out; local colour and strands are kept"""
    a=al.astype(np.float32)/255; f=fg.astype(np.float32); w=np.clip(a,.02,1)**1.5; n=cv2.GaussianBlur(f*w[...,None],(0,0),2.6)/cv2.GaussianBlur(w,(0,0),2.6)[...,None]
    m=sm(.80,.99,cv2.GaussianBlur(a,(0,0),.9))[...,None]; o=f*m+n*(1-m)
    if jet:   # the aircraft passes behind the head: bright ceiling baked into the hair rim goes back to the hair colour
        k=np.ones((3,3),np.uint8); sol=(al>=250).astype(np.uint8); inn_=cv2.erode(sol,k,iterations=17).astype(np.float32); rim=1-cv2.GaussianBlur(inn_,(0,0),6.); q=lambda z,g: cv2.resize(cv2.GaussianBlur(cv2.resize(z,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),g),(W,H),interpolation=cv2.INTER_LINEAR); e=q(f*inn_[...,None],8.)/np.maximum(q(inn_,8.),1e-3)[...,None]; wt=np.array([.3,.59,.11],np.float32); L=o@wt/255; Le=e@wt/255; cold=(o[...,2]-o[...,0])/255
        h=cv2.GaussianBlur(rim*sm(.015,.09,cold)*sm(.10,.26,L-Le)*(1-sm(560,660,yy)),(0,0),1.6)[...,None]*.62; o=o*(1-h)+e*h
    return np.clip(o+.5,0,255).astype(np.uint8)
OVAL=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
@functools.lru_cache(1)
def landmarks(): return np.load(PL+'lm_stab.npy')
class Plate:
    def __init__(s,t,z=None,L=None,dx=0.):
        f=frng(int(round(t*FPS))); s.f=f; s.z=T.zoom(t) if z is None else z; s.L=T.lift(t) if L is None else L; s.M=matz(s.z,s.L); s.M[0,2]+=dx
        wa=lambda im,b=cv2.BORDER_REFLECT_101: cv2.warpAffine(im,s.M,(W,H),flags=cv2.INTER_CUBIC,borderMode=b)
        s.bg=wa(rd(PL+f'bg/{f:04d}.jpg')[:,:,::-1]); al=rd(PL+f'a/{f:04d}.png',0); s.fg=wa(defringe(rd(PL+f'fg/{f:04d}.jpg')[:,:,::-1],al,30.2<t<33.0)); s.al=wa(al)
        # lower-third shade for legibility + soft floor when the camera tilts down
        sh=1-.36*sm(1150,1560,yy); k=s.L/160.; fl=sm(1470,1800,yy)*.80*k
        def g(im): q=im.astype(np.float32)*sh[...,None]; q=q*(1-fl[...,None])+np.array([7,17,44],np.float32)*fl[...,None]; return np.clip(q+.5,0,255).astype(np.uint8)
        s.bg,s.fg=g(s.bg),g(s.fg)
    def fgim(s): return im4(s.fg,s.al)
    def hand(s):
        p=PL+f'hand/{s.f:04d}.png'
        if not os.path.exists(p): return None
        m=cv2.warpAffine(rd(p,0),s.M,(W,H),flags=cv2.INTER_LINEAR); return im4(s.fg,m) if m.max()>8 else None
    def headclip(s,beard=66.):
        """face outline incl. the beard + everything above the jaw: the zone where the head hides an aircraft"""
        L=landmarks()[s.f]; q=L[OVAL].astype(np.float64).copy(); m=L[14][1]; q[:,1]+=np.clip((q[:,1]-m)/(L[152][1]-m),0,None)*beard; p=poly([s.pt(x,y) for x,y in q]); p.close(); r=skia.Path(); r.addRect(skia.Rect.MakeWH(W,1000)); return skia.Op(p,r,skia.PathOp.kUnion_PathOp)
    def pt(s,x,y): return (s.M[0,0]*x+s.M[0,2], s.M[1,1]*y+s.M[1,2])
# ------------------------------------------------------------------ typography
ZONE=dict(kin=(512,1452),sub=(512,1472),low=(512,1510),map=(520,1420),top=(520,301),fin=(512,1520))
FNT='Noto-XB'; MAXW=880
STY=dict(g=[(255,240,176),(255,190,34)],s=[(196,236,255),(46,168,255)],w=[(255,255,255),(255,255,255)])
@functools.lru_cache(64)
def layout(k):
    p=T.P[k]; out_=[]; n=len(p['lines']); lh=[]
    for ln in p['lines']:
        ks=[p['k'].get(i,('w',1.))[1] for i in ln]; sz=[p['size']*q for q in ks]; wd=[width(WORDS[i],FNT,z,-.012*z) for i,z in zip(ln,sz)]; sp=p['size']*.32; tot=sum(wd)+sp*(len(ln)-1); f=min(1.,MAXW/tot); x=-tot*f/2; row=[]
        for i,z,w_ in zip(ln,sz,wd): row.append(dict(i=i,x=x+w_*f/2,w=w_*f,sz=z*f)); x+=(w_+sp)*f
        out_.append(row); lh.append(max(r['sz'] for r in row))
    # stack lines tightly, centred
    ys=[]; y=0
    for j,h_ in enumerate(lh):
        y+= h_*1.02 if j else 0; ys.append(y)
    mid=(ys[0]-lh[0]*.70+ys[-1])/2
    for r,y in zip(out_,ys):
        for w_ in r: w_['y']=y-mid
    return [w_ for r in out_ for w_ in r]
def glyphs(c,i,x,y,sz,col,a,glow=0.,sh=1.):
    s=WORDS[i]; tr=-.012*sz
    if sh>0:
        text(c,s,x,y+sz*.10,FNT,sz,blur(P((2,8,26),.62*a*sh),sz*.20),track=tr); text(c,s,x,y+sz*.045,FNT,sz,blur(P((2,8,26),.55*a*sh),sz*.045),track=tr)
    if glow>0: text(c,s,x,y,FNT,sz,blur(P(col[1],.60*a*glow),sz*.24),track=tr)
    p=P(col[0],a)
    if col[0]!=col[1]: p.setShader(lg((0,y-sz*.76),(0,y+sz*.04),[C(col[0],a),C(col[1],a)]))
    text(c,s,x,y,FNT,sz,p,track=tr)
def phrase(c,t,k,off=(0,0)):
    p=T.P[k]; an=p['an']
    if an=='board': return
    cx,cy=ZONE[p['pos']]; cx+=off[0]; cy+=off[1]; q=t-p['t0']; e=ease(q/.15); ex=cl((p['t1']-t)/p.get('fx',.085)); 
    if e<=0 or ex<=0: return
    c.save(); c.translate(cx,cy)
    if an=='gold': s_=1+.085*ease((t-ws(p['i0']))/.75); c.scale(s_,s_)
    if an=='fin': s_=1+.045*ease((t-p['t0'])/1.3); c.scale(s_,s_)
    if an=='slide': c.translate((1-out(q/.26))*70,0)
    if an=='rise': c.translate(0,(1-out(q/.24))*30)
    if ex<1: c.translate(0,-(1-ex)*16)
    for w in layout(k):
        i=w['i']; a0,a1=ws(i)-.035,we(i); kc=p['k'].get(i,('',1.))[0]; u=t-a0; act=a0<=t<max(a1,a0+.12)+.03
        if u<0:
            if an in('kin','fin','big') : 
                if an!='big': continue
            al=.36*e; col=STY['w']; s_=.97; dy=0; gl=0
        else:
            al=lerp(.36,1.,out(u/.07)) if an not in('kin','fin') else out(u/.06); amp=dict(kin=(1.75,.20,1.4),fin=(1.55,.24,1.5),big=(1.18,.22,1.9)).get(an,(.82,.26,2.4)); s_=lerp(amp[0],1.,back(u/amp[1],amp[2]) if amp[0]<1 else out(u/amp[1],3)); dy=(1-out(u/.2))*(12 if amp[0]<1 else 0)
            if kc in('g','s'): col=STY[kc]; gl=.55+.45*math.exp(-u*3.)
            else:
                ac=STY['s' if p['ac']=='s' else 'g']; f=1. if act else 1-out((t-a1-.03)/.14); col=[mix(STY['w'][0],ac[0],f),mix(STY['w'][1],ac[1],f)]; gl=.35*f; s_*=1+.045*(1. if act else f)*(1 if an not in('kin',) else 0)
        c.save(); c.translate(w['x'],w['y']+dy); c.translate(0,-w['sz']*.34); c.scale(s_,s_); c.translate(0,w['sz']*.34)
        if u>=0 and an in('kin','fin') and u<.10: c.saveLayer(None,skia.Paint(ImageFilter=skia.ImageFilters.Blur(14*(1-u/.10),14*(1-u/.10)))); glyphs(c,i,0,0,w['sz'],col,al*ex,gl); c.restore()
        else: glyphs(c,i,0,0,w['sz'],col,al*ex,gl)
        c.restore()
    c.restore()
def subs(c,t,off=(0,0)):
    for k,p in enumerate(T.P):
        if p['t0']-.02<=t<p['t1']: phrase(c,t,k,off)
# ------------------------------------------------------------------ glass
def glass(fr,x,y,w,h,r,M=None,al=1.,tint=(12,34,88),ta=.42,bl=24,gl=0.,gc=SKY,edge=None,sh=1.):
    c=fr.c; R=rr(x,y,w,h,r); M=M or skia.Matrix()
    snap=fr.snap(); c.save(); c.concat(M)
    c.drawRRect(rr(x+6,y+26,w-12,h-6,r),blur(P((1,6,24),.62*al*sh),30)); c.drawRRect(rr(x+2,y+8,w-4,h-4,r),blur(P((1,6,24),.42*al*sh),9))
    if gl>0: c.drawRRect(rr(x-3,y-3,w+6,h+6,r+3),blur(P(gc,.62*gl*al),34)); c.drawRRect(rr(x-1,y-1,w+2,h+2,r+1),blur(P(gc,.75*gl*al),8))
    c.save(); c.clipRRect(R,True); c.save(); c.resetMatrix(); q=skia.Paint(ImageFilter=skia.ImageFilters.Blur(bl,bl,skia.TileMode.kClamp)); q.setAlphaf(al); b=M.mapRect(skia.Rect.MakeXYWH(x,y,w,h)); b.outset(60,60); c.clipRect(b); c.drawImage(snap,0,0,skia.SamplingOptions(),q); c.restore()
    c.drawRect(skia.Rect.MakeXYWH(x,y,w,h),P(Shader=lg((x,y),(x+w*.35,y+h),[C(mix(tint,WHITE,.20),ta*al),C(tint,(ta+.10)*al)])))
    c.drawRect(skia.Rect.MakeXYWH(x,y,w,h*.52),P(Shader=lg((0,y),(0,y+h*.52),[C(WHITE,.20*al),C(WHITE,0)]))); c.restore()
    e=edge or WHITE; st=stroke(WHITE,2.4); st.setShader(lg((x,y),(x+w*.7,y+h),[C(e,.95*al),C(e,.22*al),C(e,.10*al),C(e,.62*al)],[0,.35,.7,1])); c.drawRRect(rr(x+1.2,y+1.2,w-2.4,h-2.4,r-1.2),st); c.restore()
def sheen(c,x,y,w,h,r,u,a=.5):
    """light sweep across a card"""
    if not 0<u<1: return
    c.save(); c.clipRRect(rr(x,y,w,h,r),True); cx=x-w*.3+(w*1.6)*u; c.translate(cx,y+h/2); c.rotate(18); c.drawRect(skia.Rect.MakeXYWH(-110,-h*1.4,220,h*2.8),P(BlendMode=skia.BlendMode.kPlus,Shader=lg((-110,0),(110,0),[C(WHITE,0),C(WHITE,a),C(WHITE,0)]))); c.restore()
def star(c,x,y,r,a,col=WHITE,rot=0.):
    if a<=0 or r<=0: return
    c.save(); c.translate(x,y); c.rotate(rot); p=skia.Path(); 
    for k in range(4):
        th=k*math.pi/2; q=(math.cos(th)*r,math.sin(th)*r); m=(math.cos(th+math.pi/4)*r*.13,math.sin(th+math.pi/4)*r*.13); (p.moveTo if k==0 else p.lineTo)(*q) if k==0 else p.quadTo(0,0,*q)
    p.quadTo(0,0,r,0); p.close(); c.drawCircle(0,0,r*.8,P(BlendMode=skia.BlendMode.kPlus,Shader=rg((0,0),r*.8,[C(col,.55*a),C(col,0)]))); c.drawPath(p,P(WHITE,a,BlendMode=skia.BlendMode.kPlus)); c.restore()
def sparkles(c,t,t0,x,y,w,h,n=14,seed=1,col=GOLD,dur=.9,r=26,ex=None):
    """ex=(x0,y0,x1,y1): keep-out box, so lettering stays readable"""
    g=np.random.default_rng(seed)
    for k in range(n):
        a,b,d,q,z=g.random(5); u=(t-t0-d*dur*.6)/(.28+.3*q)
        px,py=x+w*a,y+h*b-26*u
        if ex and ex[0]<px<ex[2] and ex[1]<py<ex[3]: py=ex[1]-10*q-6 if b<.5 else ex[3]+14*q+8
        if 0<u<1: star(c,px,py,r*(.45+z)*math.sin(math.pi*u),math.sin(math.pi*u),mix(col,WHITE,.3*q),45*u*(1 if a>.5 else -1))
def ripple(c,x,y,u,col=SKY,R=190,n=3):
    for k in range(n):
        v=u-k*.16
        if 0<v<1: c.drawCircle(x,y,24+R*out(v,2.4),stroke(mix(col,WHITE,.35),max(.5,15*(1-v)),.85*(1-v)**1.3)); 
    if 0<u<.5: c.drawCircle(x,y,60+110*u,P(BlendMode=skia.BlendMode.kPlus,Shader=rg((x,y),60+110*u,[C(WHITE,.75*(1-2*u)),C(col,.45*(1-2*u)),C(col,0)])))
def glowline(c,path,w,col=SKY,a=1.,core=1.,dash=None,phase=0.):
    for m,q,b in((5.,.30,16),(2.4,.55,6)): s_=stroke(col,w*m,q*a); s_.setBlendMode(skia.BlendMode.kPlus); blur(s_,b); c.drawPath(path,s_)
    s_=stroke(mix(col,WHITE,.72),w,core*a)
    if dash: s_.setPathEffect(skia.DashPathEffect.Make(list(dash),phase))
    c.drawPath(path,s_)
def poly(pts):
    p=skia.Path(); p.moveTo(float(pts[0][0]),float(pts[0][1])); [p.lineTo(float(x),float(y)) for x,y in pts[1:]]; return p
def flash(c,a,col=WHITE,x=540,y=800,r=1500):
    if a>0: c.drawRect(skia.Rect.MakeWH(W,H),P(BlendMode=skia.BlendMode.kPlus,Shader=rg((x,y),r,[C(col,a),C(col,a*.35),C(col,0)],[0,.45,1])))
def leak(c,t,a,side=1,col=(255,176,70)):
    if a<=0: return
    x=W*(.98 if side>0 else .02)+60*math.sin(t*3); c.drawRect(skia.Rect.MakeWH(W,H),P(BlendMode=skia.BlendMode.kScreen,Shader=rg((x,H*.30),W*1.0,[C(col,.60*a),C(col,.20*a),C(col,0)],[0,.45,1])))
def vapour(c,k,x,y,s,a,rot=0.,b=0.):
    if a<=0: return
    im=sprite(S+f'/work/ui/clouds/v{k}.png',.8); c.save(); c.translate(x,y); c.rotate(rot); c.scale(s/.8,s/.8); p=skia.Paint(AntiAlias=True); p.setAlphaf(cl(a)); 
    if b: p.setImageFilter(skia.ImageFilters.Blur(b,b*.3))
    c.drawImage(im,-im.width()/2,-im.height()/2,LIN,p); c.restore()
def cloudwipe(c,u,seed=0,dr=(0,-1)):
    """fly-through-the-cloud transition: blue air + real vapour in front of it, opaque around u=.5"""
    if not 0<u<1: return
    g=np.random.default_rng(seed); m=math.sin(math.pi*u); v=(u-.5)*2
    al=cl(1.45*m**2.0-.22); c.drawRect(skia.Rect.MakeWH(W,H),P(Shader=lg((0,0),(0,H),[C((84,150,232),al),C((150,198,248),al),C((206,228,252),al)],[0,.55,1])))
    for k in range(11):
        a,b,d,q=g.random(4); s_=(.95+1.25*q)*(.75+1.2*u); x=W*(.02+.96*((k*.381+.2*a)%1))+dr[0]*v*1000*(.5+d); y=H*(.04+.92*((k*.618+.15*b)%1))+dr[1]*v*1150*(.5+d); vapour(c,k%3,x,y,s_,(.62+.38*d)*m**.55,rot=70*(a-.5),b=5+9*abs(v))
# ------------------------------------------------------------------ image-space blurs
def hblur(rgb,L): L=int(L)|1; return cv2.blur(rgb,(L,1)) if L>2 else rgb
def vblur(rgb,L): L=int(L)|1; return cv2.blur(rgb,(1,L)) if L>2 else rgb
def zblur(rgb,k,n=9,cx=520,cy=900):
    if k<.002: return rgb
    acc=np.zeros(rgb.shape,np.float32)
    for j in range(n): z=1+k*j/(n-1); acc+=cv2.warpAffine(rgb,matz(z,0,cx,cy),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    return (acc/n+.5).astype(np.uint8)
def shift(rgb,dx,dy): return cv2.warpAffine(rgb,np.float32([[1,0,dx],[0,1,dy]]),(W,H),borderMode=cv2.BORDER_REFLECT_101)
def scale(rgb,z,cx=540,cy=960,dx=0,dy=0): m=matz(z,0,cx,cy); m[0,2]+=dx; m[1,2]+=dy; return cv2.warpAffine(rgb,m,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101)
def homog(w,h,q):
    m=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),np.float32(q)); return skia.Matrix.MakeAll(*[float(v) for v in m.ravel()])
def quad3d(w,h,cx,cy,s,yaw,pit,rol,f=2200.):
    M=phone3d.mat((yaw,pit,rol)); q=np.array([[-w/2,-h/2,0],[w/2,-h/2,0],[w/2,h/2,0],[-w/2,h/2,0]])*s; q[:,1]*=-1; q=q@M.T; z=f/(f-q[:,2]); return np.stack([cx+q[:,0]*z,cy-q[:,1]*z],1)
def card3d(c,im,cx,cy,s,yaw,pit,rol,a=1.,gloss=None,sh=1.):
    w,h=im.width(),im.height(); q=quad3d(w,h,cx,cy,s,yaw,pit,rol)
    if sh>0: c.drawPath(skia.Path().addPoly([skia.Point(float(x)+16,float(y)+38) for x,y in q],True),blur(P((1,6,24),.50*a*sh),30))
    c.save(); c.concat(homog(w,h,q)); p=skia.Paint(AntiAlias=True); p.setAlphaf(cl(a)); c.drawImage(im,0,0,LIN,p)
    if gloss is not None:
        g=(gloss%1)*1.8-.4; p=P(BlendMode=skia.BlendMode.kPlus,Shader=lg((w*(g-.22),0),(w*(g+.22),h*.35),[C(WHITE,0),C(WHITE,.38*a),C(WHITE,0)])); from tickets import shape_path; c.clipPath(shape_path(),True); c.drawRect(skia.Rect.MakeWH(w,h),p)
    c.restore()
