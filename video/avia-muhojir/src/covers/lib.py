"""shared tools for the ten covers (logical canvas 1080x1920, SS = supersampling)"""
import sys, math, os, functools, numpy as np, cv2; S='/work/avia'; sys.path.insert(0,S+'/tools')
from skh import *; import skia; from scipy.ndimage import gaussian_filter1d; cv2.setNumThreads(2)
SS=int(os.environ.get('SS','1')); W,H=1080*SS,1920*SS; yy,xx=np.mgrid[:H,:W].astype(np.float32); yy=(yy+.5)/SS-.5; xx=(xx+.5)/SS-.5
CUB=skia.SamplingOptions(skia.CubicResampler.Mitchell()); PLUS=skia.BlendMode.kPlus; V3=lambda *c: np.array(c,np.float32); N87,N62,OSW,MB,MX,RUB='cv_noto87','cv_noto62','cv_oswald','Mont-Blk','Mont-XB','cv_rubik'
RED=(236,8,34); BLK=(8,10,18); YEL=(255,204,0)
PHONE=os.environ.get('AVIA_PHONE') or __import__('words').PHONE
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def G(x,s):
    s=s*SS
    if s<=0: return x
    if s<6: return cv2.GaussianBlur(x,(0,0),s)
    k=int(max(2,min(16,s//3))); h,w=x.shape[:2]; y=cv2.resize(x,(max(1,w//k),max(1,h//k)),interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(y,(0,0),s/k),(w,h),interpolation=cv2.INTER_CUBIC)
def over(b,c,a): a=a[...,None] if a.ndim==2 else a; return b*(1-a)+c*a
def ramp(y,st): p=[q[0] for q in st]; return np.stack([np.interp(y,p,[q[1][k]/255. for q in st]) for k in range(3)],-1).astype(np.float32)
def vgrad(st): return ramp(yy[:,0],st)[:,None].repeat(W,1)
def scr(b,c): return 1-(1-np.clip(b,0,1))*(1-np.clip(c,0,1))
lum=lambda x: x@V3(.2126,.7152,.0722)
def rad(cx,cy,r,p=1.3,sx=1.,sy=1.): return np.exp(-(np.hypot((xx-cx)*sx,(yy-cy)*sy)/r)**p)[...,None]
def lay(fn):
    a=np.zeros((H,W,4),np.uint8); s=skia.Surface(a,skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType); c=s.getCanvas(); c.scale(SS,SS); fn(c); s.flushAndSubmit() if hasattr(s,'flushAndSubmit') else None; return a.astype(np.float32)/255
def put(b,l,op=1.): return b*(1-l[...,3:]*op)+l[...,:3]*op
def shift(q,dx,dy): return cv2.warpAffine(q,np.float32([[1,0,dx*SS],[0,1,dy*SS]]),(W,H))
def warp(q,M,b=0):
    z=math.hypot(M[0,0],M[0,1]); q=cv2.GaussianBlur(q,(0,0),.42/z) if z<.7 else q; return cv2.warpAffine(q,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=b)
def premul(rgb,a): return skia.Image.fromarray(np.ascontiguousarray((np.dstack([np.clip(rgb,0,1)*a[...,None],a])*255+.5).astype(np.uint8)),skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType)
def noise(seed,s,sx=None): v=cv2.GaussianBlur(np.random.default_rng(seed).normal(0,1,(H,W)).astype(np.float32),(0,0),sigmaX=(sx or s)*SS,sigmaY=s*SS); return v/v.std()
# ---------------------------------------------------------------- lettering
def capH(font,z,ch='Н'): b=skia.Font(face(font)[0],z); r=b.getBounds([b.unicharToGlyph(ord(ch))])[0]; return -r.top()
def ink(t,font,z,tr=0.):
    g_,p_,_=shape(t,font,z,tr); fo=skia.Font(face(font)[0],z); r=fo.getBounds(g_); return p_[0][0]+r[0].left(),p_[-1][0]+r[-1].right()
def size_for(t,font,w,trk=0.,hmax=1e9): l,r=ink(t,font,100.,trk*100); z=100.*w/(r-l); return min(z,100.*hmax/capH(font,100.))
WT=[(0,(255,255,255)),(.55,(255,255,255)),(1,(204,213,230))]; GD=[(0,(255,240,150)),(.42,(255,208,52)),(1,(248,158,16))]; YL=[(0,(255,232,60)),(.5,(255,208,0)),(1,(246,176,0))]; NV=[(0,(16,46,132)),(.5,(6,20,76)),(1,(2,8,38))]; RD=[(0,(255,48,66)),(.5,(236,6,34)),(1,(170,0,24))]; CY=[(0,(150,246,255)),(.5,(56,206,255)),(1,(18,128,255))]; BK=[(0,(34,36,46)),(.5,(12,13,20)),(1,(2,2,6))]
def word(c,t,x,y,font,z,cols=WT,edge=((150,160,184),(30,36,60)),ex=8,dx=.35,trk=0.,sh=.75,bw=0.,glow=None,align='l',shc=(0,2,18),rim=0.):
    """extruded word; x = ink edge (l/c/r), y = baseline"""
    tr=trk*z; b,_=blob(t,font,z,tr); l,r=ink(t,font,z,tr); x0=x-l if align=='l' else (x-(l+r)/2 if align=='c' else x-r); hh=capH(font,z)
    def fat(p,e=0.):
        if bw+e>0: p.setStyle(skia.Paint.kStrokeAndFill_Style); p.setStrokeWidth(bw+e); p.setStrokeJoin(skia.Paint.kRound_Join)
        return p
    if sh>0: c.drawTextBlob(b,x0+dx*ex+3,y+ex+13,blur(fat(P(shc,sh)),13)); c.drawTextBlob(b,x0+dx*ex+1,y+ex+4,blur(fat(P(shc,sh*.8)),4))
    if glow: c.drawTextBlob(b,x0,y,blur(fat(P(glow,.85)),20)); c.drawTextBlob(b,x0,y,blur(fat(P(glow,.6)),7))
    n=int(ex*2)
    for i in range(n,0,-1): u=i/n; c.drawTextBlob(b,x0+dx*ex*u,y+ex*u,fat(P(tuple(edge[0][q]*(1-u)+edge[1][q]*u for q in range(3)))))
    if rim: c.drawTextBlob(b,x0,y,fat(P(WHITE,.9),rim))
    c.drawTextBlob(b,x0,y,fat(P(Shader=lg((0,y-hh),(0,y),[C(q[1]) for q in cols],[q[0] for q in cols])))); return x0+l,x0+r
def row(c,parts,cx,y,maxw,gap=26.,**k):
    """several words on one baseline, centred: parts = [(text,font,size,kw)]"""
    q=[(t,f,z,kw,ink(t,f,z,kw.get('trk',0)*z)) for t,f,z,kw in parts]; tot=sum(r-l for *_,(l,r) in q)+gap*(len(q)-1); s=min(1.,maxw/tot); x=cx-tot*s/2
    for t,f,z,kw,(l,r) in q: word(c,t,x,y,f,z*s,**{**k,**kw}); x+=(r-l)*s+gap*s
    return s
def tilt(c,a,cx=540,cy=500): c.rotate(a,cx,cy) if False else (c.translate(cx,cy),c.rotate(a),c.translate(-cx,-cy))
# ---------------------------------------------------------------- plates
@functools.lru_cache(16)
def brush(w,h,seed,cols,tone=.08,ends=1.):
    k=2 if SS<2 else 3; M_=70; ww,hh=int((w+2*M_)*k),int((h+2*M_)*k); r_=np.random.default_rng(seed); Y,X=np.mgrid[:hh,:ww].astype(np.float32); Y=Y/k-M_; X=X/k-M_
    n=lambda s: (lambda v: v/v.std())(gaussian_filter1d(r_.normal(0,1,hh+80*k),s*k)[40*k:40*k+hh]); u=lambda s: (lambda v: v/v.std())(gaussian_filter1d(r_.normal(0,1,ww+300*k),s*k)[150*k:150*k+ww])
    env=lambda: ends*(20*np.abs(n(15))+15*np.abs(n(5))+13*n(1.5)+30*np.maximum(0,n(1.1)-1.35)); yv=(np.arange(hh)/k-M_)/h; bow=127*np.abs(yv-.5)**2.2*ends; L=30*ends+bow-env(); R=w-30*ends-bow+env(); T=2.2*u(90)+.9*u(22)+.7*u(2.5); B=h+2.2*u(100)+.9*u(26)+.7*u(2.5); e=.7
    a=np.clip((X-L[:,None])/e+.5,0,1)*np.clip((R[:,None]-X)/e+.5,0,1)*np.clip((Y-T[None])/e+.5,0,1)*np.clip((B[None]-Y)/e+.5,0,1); an=lambda sx,sy: (lambda v: v/v.std())(cv2.GaussianBlur(r_.normal(0,1,(hh,ww+400)).astype(np.float32),(0,0),sigmaX=sx*k,sigmaY=sy*k)[:,200:200+ww])
    z=an(52,.75); de=np.minimum(X-L[:,None],R[:,None]-X); th=.35+2.9*sm(0,150,de); a=a*(1-sm(th,th+.30,z)*(1-sm(120,190,de))); z2=an(34,.8); dv=np.minimum(Y-T[None],B[None]-Y); t2=-.35+3.0*sm(0,15,dv); a=a*(1-sm(t2,t2+.3,z2))
    c=ramp(np.clip(Y[:,0]/h,0,1),cols)[:,None].repeat(ww,1); c=c*(1+tone*np.clip(z,-2,2))[...,None]; shx=np.clip(1-np.abs(X/w-.5)*2,0,1); c=c*(.82+.24*sm(0,.7,shx))[...,None]; return premul(c,a),M_,k
B_RED=((0,(255,34,56)),(.45,(236,8,34)),(1,(158,0,22))); B_NAV=((0,(4,16,60)),(.5,(3,12,48)),(1,(1,6,30))); B_BLK=((0,(30,32,40)),(.5,(12,13,18)),(1,(2,2,6))); B_YEL=((0,(255,226,60)),(.5,(255,204,0)),(1,(240,164,0))); B_WHT=((0,(255,255,255)),(.6,(252,252,254)),(1,(222,226,236))); B_BLU=((0,(40,130,255)),(.5,(8,76,224)),(1,(2,34,140)))
def paint(c,x,y,w,h,seed,cols,sh=.62,tone=.08,ends=1.,shc=(0,4,30)):
    im,m,k=brush(int(w),int(h),seed,cols,tone,ends); p=skia.Paint(AntiAlias=True); p.setImageFilter(skia.ImageFilters.DropShadow(0,12,16,16,C(shc,sh))); c.save(); c.translate(x-m,y-m); c.scale(1/k,1/k); c.drawImage(im,0,0,CUB,p); c.restore()
def plate(c,x,y,w,h,r,cols,border=None,bw=5.,lip=None,lh=14.,glow=None,ga=.95,gs=34.,sh=.72,gloss=.22):
    """glossy slanted plate: glow, shadow, lower lip, face, border light"""
    if glow: c.drawRRect(rr(x-6,y-6,w+12,h+12+(lh if lip else 0),r+6),blur(P(glow,ga),gs)); c.drawRRect(rr(x-2,y-2,w+4,h+4,r+2),blur(P(tuple(.5*v+127 for v in glow),ga),gs*.26))
    c.drawRRect(rr(x+6,y+26,w-12,h,r),blur(P((0,2,24),sh),18))
    if lip: c.drawRRect(rr(x,y+lh,w,h,r),P(Shader=lg((0,y+h-30),(0,y+h+lh),[C(lip[0]),C(lip[1])])))
    c.drawRRect(rr(x,y,w,h,r),P(Shader=lg((x,y),(x+w*.10,y+h),[C(q[1]) for q in cols],[q[0] for q in cols])))
    if gloss: c.save(); c.clipRRect(rr(x,y,w,h,r),True); c.drawRect(skia.Rect.MakeXYWH(x,y,w,h*.46),P(Shader=lg((0,y),(0,y+h*.46),[C(WHITE,gloss),C(WHITE,gloss*.12)]))); c.restore()
    if border: st=stroke(WHITE,bw); st.setShader(lg((x,y),(x+w,y+h),[C(q[1]) for q in border],[q[0] for q in border])); c.drawRRect(rr(x+bw/2,y+bw/2,w-bw,h-bw,r-bw/2),st)
P_RED=[(0,(255,40,58)),(.45,(226,8,32)),(1,(140,0,20))]; P_BLU=[(0,(36,120,255)),(.5,(6,64,214)),(1,(2,28,128))]; P_BLK=[(0,(34,38,52)),(.5,(14,16,26)),(1,(4,5,12))]; P_YEL=[(0,(255,230,64)),(.5,(255,206,0)),(1,(244,170,0))]; P_WHT=[(0,(255,255,255)),(.6,(255,255,255)),(1,(230,237,249))]; P_NAV=[(0,(16,52,150)),(.5,(6,28,96)),(1,(2,12,52))]
def flare(c,x,y,r,a=1.,col=(120,200,255),ang=0.,ln=3.2):
    c.save(); c.translate(x,y); c.rotate(ang); c.drawCircle(0,0,r,P(BlendMode=PLUS,Shader=rg((0,0),r,[C(WHITE,.95*a),C(col,.55*a),C(col,.12*a),C(col,0)],[0,.10,.38,1]))); c.scale(1,.05); c.drawCircle(0,0,r*ln,P(BlendMode=PLUS,Shader=rg((0,0),r*ln,[C(WHITE,.95*a),C(col,.55*a),C(col,0)],[0,.25,1]))); c.restore()
def arrow(c,P0,P1,P2,w0=3.,w1=24.,hd=56.,hl=78.,col=(40,150,255),face_=(214,238,255)):
    B=lambda t: tuple((1-t)**2*P0[i]+2*(1-t)*t*P1[i]+t*t*P2[i] for i in (0,1)); D=lambda t: (2*(1-t)*(P1[0]-P0[0])+2*t*(P2[0]-P1[0]),2*(1-t)*(P1[1]-P0[1])+2*t*(P2[1]-P1[1])); U=[];Q=[]
    for i in range(41): t=i/40; x,y=B(t); dx,dy=D(t); n=math.hypot(dx,dy); w_=w0+(w1-w0)*t**.8; U.append((x-dy/n*w_,y+dx/n*w_)); Q.append((x+dy/n*w_,y-dx/n*w_))
    dx,dy=D(1.); n=math.hypot(dx,dy); dx/=n; dy/=n; x,y=B(1.); h_=[(x-dy*hd,y+dx*hd),(x+dx*hl,y+dy*hl),(x+dy*hd,y-dx*hd)]; p=skia.Path(); p.addPoly([skia.Point(*q) for q in Q+h_[::-1]+U[::-1]],True); q=stroke(WHITE,9); q.setStyle(skia.Paint.kStrokeAndFill_Style)
    for bl,al,cl in ((26,.95,col),(9,.8,tuple(.5*v+127 for v in col))): c.drawPath(p,blur(P(cl,al),bl))
    c.save(); c.translate(3,9); c.drawPath(p,blur(P((0,10,50),.55),8)); c.restore(); q.setShader(lg(P0,B(.6),[C(WHITE,0),C(face_,.92),C(WHITE,1)],[0,.6,1])); c.drawPath(p,q)
def swap(c,cx,cy,s=1.,col=WHITE,sh=(40,0,10)):
    """two-way route arrows"""
    for dy,sg in ((-12,1),(12,-1)):
        p=skia.Path(); p.moveTo(cx-30*sg*s,cy+dy*s); p.lineTo(cx+26*sg*s,cy+dy*s); p.moveTo(cx+12*sg*s,cy+(dy-13)*s); p.lineTo(cx+29*sg*s,cy+dy*s); p.lineTo(cx+12*sg*s,cy+(dy+13)*s); c.save(); c.translate(1,5*s); c.drawPath(p,blur(stroke(sh,9*s,.7),3)); c.restore(); c.drawPath(p,stroke(col,8.5*s))
def route(c,a,b,cx,y,font,z,maxw,cols=WT,edge=((196,200,214),(96,0,14)),ex=6,arr=WHITE,ash=(40,0,10),**k):
    la,ra=ink(a,font,z); lb,rb=ink(b,font,z); g=z*1.42; tot=ra-la+rb-lb+g; s=min(1.,maxw/tot); z*=s; x=cx-tot*s/2; _,x1=word(c,a,x,y,font,z,cols,edge,ex,**k); word(c,b,x1+g*s,y,font,z,cols,edge,ex,**k); swap(c,x1+g*s/2,y-capH(font,z)/2,z/86.,arr,ash)
def goldticket(c,cx,cy,w,rot,cols=((255,236,150),(255,205,64),(246,160,24)),head=((24,82,196),(10,44,130)),ink_=(120,70,6),sh=.65):
    """boarding pass, drawn 276x146 and scaled"""
    c.save(); c.translate(cx,cy); c.rotate(rot); s=w/276.; c.scale(s,s); w_,h_=276.,146.; p=skia.Path(); p.addRRect(rr(-w_/2,-h_/2,w_,h_,20)); q=skia.Path(); px=w_/2-82; q.addCircle(px,-h_/2,13); q.addCircle(px,h_/2,13); p=skia.Op(p,q,skia.PathOp.kDifference_PathOp); c.save(); c.translate(4,14); c.drawPath(p,blur(P((0,8,50),sh),12)); c.restore(); c.drawPath(p,P(Shader=lg((-w_/2,-h_/2),(w_/2,h_/2),[C(v) for v in cols],[0,.45,1])))
    c.save(); c.clipPath(p,True); c.drawRect(skia.Rect.MakeXYWH(-w_/2,-h_/2,w_,36),P(Shader=lg((0,-h_/2),(0,-h_/2+36),[C(head[0]),C(head[1])]))); c.save(); c.translate(-w_/2+30,-h_/2+18); c.rotate(90); c.drawPath(plane_icon(27),P(WHITE)); c.restore(); c.restore()
    a_,b_=(-w_/2+30,h_/2-34),(px-34,h_/2-34); st=stroke(ink_,4,.8); st.setPathEffect(skia.DashPathEffect.Make([.1,9],0)); pt=skia.Path(); pt.moveTo(*a_); pt.quadTo((a_[0]+b_[0])/2,-h_/2+34,*b_); c.drawPath(pt,st)
    for x_,y_ in (a_,b_): c.drawCircle(x_,y_,9,P(ink_)); c.drawCircle(x_,y_,3.6,P(cols[0]))
    c.save(); c.translate((a_[0]+b_[0])/2,-h_/2+73); c.rotate(90); c.drawPath(plane_icon(40),P(ink_)); c.restore(); st=stroke(ink_,4,.6); st.setPathEffect(skia.DashPathEffect.Make([1,10],0)); c.drawLine(px,-h_/2+46,px,h_/2-18,st); g2=np.random.default_rng(4); x=px+16
    while x<w_/2-16: b2=float(g2.choice([3,3,5,7])); c.drawRect(skia.Rect.MakeXYWH(x,-h_/2+50,b2,h_-68),P(tuple(v*.5 for v in ink_),.92)); x+=b2+float(g2.choice([3,4,5]))
    c.drawPath(p,stroke((255,250,225),2.5,.9)); c.restore()
def check(c,x,y,r,bg=YEL,fg=BLK): c.drawCircle(x,y+7,r,blur(P((0,0,20),.6),10)); c.drawCircle(x,y,r,P(Shader=lg((x,y-r),(x,y+r),[C(tuple(min(255,v+40) for v in bg)),C(bg)]))); st=stroke(fg,r*.24); c.drawPath(check_path(x,y,r*1.05),st)
def brandmark(c,x,y,z=48.,align='l',col=WHITE,gold=True,sh=.7):
    t='Avia Muhojir'; w=width(t,MX,z,.4); hh=capH(MX,z,'H'); ic=z*.96; tot=w+ic+z*.34; x0=x if align=='l' else (x-tot/2 if align=='c' else x-tot); b,_=blob(t,MX,z,.4); tx=x0+ic+z*.34; c.drawTextBlob(b,tx,y+4,blur(P((0,4,40),sh),8)) if sh else None
    c.save(); c.translate(x0+ic/2,y-hh/2); c.rotate(45); c.drawPath(plane_icon(z*1.1),P(Shader=lg((0,-z*.5),(0,z*.5),[C(GOLD_L),C((255,176,34))])) if gold else P(col)); c.restore(); c.drawTextBlob(b,tx,y,P(col)); return tot
def telpill(c,cx,y,s=1.,dark=True):
    z_=56.*s; w_=width(PHONE,MX,z_,.5); h_=100.*s; ic=68.*s; W_=22*s+ic+22*s+w_+40*s; x=cx-W_/2; c.drawRRect(rr(x,y+12*s,W_,h_,h_/2),blur(P((0,4,22),.7),16)); c.drawRRect(rr(x,y,W_,h_,h_/2),P(Shader=lg((x,y),(x,y+h_),[C((18,48,116)),C((8,24,70))] if dark else [C((255,226,110)),C((250,176,20))]))); st=stroke(GOLD,3.2*s); st.setShader(lg((x,y),(x+W_,y+h_),[C((255,226,140)),C((236,160,34)),C((255,214,110))])); c.drawRRect(rr(x,y,W_,h_,h_/2),st)
    cx_,cy=x+22*s+ic/2,y+h_/2; c.drawCircle(cx_,cy,ic/2,P(Shader=lg((cx_,cy-ic/2),(cx_,cy+ic/2),[C((255,226,132)),C((250,170,30))])) if dark else P(NAVY)); c.save(); c.translate(cx_,cy); c.drawPath(phone_icon(36*s),P(NAVY_D if dark else WHITE)); c.restore(); text(c,PHONE,x+22*s+ic+22*s,cy+capH(MX,z_,'0')/2,MX,z_,P(WHITE if dark else NAVY_D),'l',.5)
# ---------------------------------------------------------------- pictures
def load3d(p): q=cv2.imread(p,-1)[...,[2,1,0,3]].astype(np.float32)/65535; ys,xs=np.where(q[...,3]>.02); return q[max(0,ys.min()-6):ys.max()+7,max(0,xs.min()-6):xs.max()+7]
def obj(p,w,x,y,rot=0.,flip=False,con=.55,tint=None,blur_=0.,black=.06):
    """3D still: width w, centred at x,y -> premultiplied layer"""
    q=load3d(p if p.startswith('/') else S+'/cv/3d/'+p); q=q[:,::-1].copy() if flip else q; rgb=np.clip((q[...,:3]-black)/(1-black*1.6),0,1); s=rgb*rgb*(3-2*rgb); rgb=np.clip(rgb*(1-con)+s*con,0,1); rgb=np.clip(rgb*(V3(*tint) if tint else 1.),0,1); k=w/q.shape[1]*SS; M=cv2.getRotationMatrix2D((q.shape[1]/2,q.shape[0]/2),-rot,k); M[:,2]+=np.array([x*SS-q.shape[1]/2,y*SS-q.shape[0]/2]); l=np.clip(warp(np.dstack([rgb*q[...,3:],q[...,3]]),np.float32(M)),0,1)
    if k<.75: l[...,:3]=np.clip(l[...,:3]+(l[...,:3]-cv2.GaussianBlur(l[...,:3],(0,0),.8))*.45,0,1)
    l=G(l,blur_) if blur_ else l; np.minimum(l[...,:3],l[...,3:],out=l[...,:3]); return l
def drop(im,l,dx=-10,dy=26,bl=12,op=.5,col=(1.,.92,.72)): im=im*(1-(shift(G(l[...,3],bl),dx,dy)*op*(1-l[...,3]))[...,None]*V3(*col)); return im*(1-l[...,3:])+l[...,:3]
def cloudmap(k,x,y,bl=1.2,detail=.5):
    """relative brightness of the real aerial cloud plate (Pexels 14136790); its cloud tower goes to x,y"""
    f=np.load(S+'/cover/cl2.npy'); lu=f@V3(.30,.45,.25); r=lu/np.maximum(cv2.GaussianBlur(lu,(0,0),95),.02); r=np.clip(r+(r-cv2.GaussianBlur(r,(0,0),2.2))*detail,0,3); M=np.float32([[k*SS,0,(x-588*k)*SS],[0,k*SS,(y-468*k)*SS]]); return G(cv2.warpAffine(r,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101),bl)
def rays(cx,cy,seed=5,n=26,lo=7,hi=60,r0=200,r1=520,fall=900.):
    an=np.arctan2(yy-cy,xx-cx); g_=np.random.default_rng(seed); ph=g_.uniform(0,6.28,n); fq=g_.integers(lo,hi,n); v=sum(np.sin(an*f_+p_)/f_**.30 for f_,p_ in zip(fq,ph)); v=np.clip((v-v.mean())/v.std()*.55+.25,0,1.8); d=np.hypot(xx-cx,yy-cy); return (v*np.exp(-d/fall)*sm(r0,r1,d))[...,None]
def bokeh(im,n,seed,cols,box=(0,1080,0,1920),r=(6,40),a=(.05,.30),soft=2.2):
    g_=np.random.default_rng(seed)
    for _ in range(n):
        x_,y_,r_,q_=g_.uniform(*box[:2]),g_.uniform(*box[2:]),g_.uniform(*r),g_.uniform(*a); col=V3(*cols[g_.integers(len(cols))]); d=np.hypot(xx-x_,yy-y_); im=scr(im,(np.clip((r_-d)/soft+.5,0,1)*(.72+.5*sm(.72,1.,d/r_))*q_)[...,None]*col)
    return im
def sparks(c,n,seed,box,cols=((255,170,60),(255,120,30),(255,220,150)),r=(1.5,5.5)):
    g_=np.random.default_rng(seed)
    for _ in range(n):
        x_,y_=g_.uniform(*box[:2]),g_.uniform(*box[2:]); r_=g_.uniform(*r)*g_.uniform(.4,1.); col=cols[g_.integers(len(cols))]; an=g_.uniform(-60,20); ln=g_.uniform(1.,3.4); c.save(); c.translate(x_,y_); c.rotate(an); c.scale(ln,1); c.drawCircle(0,0,r_*2.6,P(BlendMode=PLUS,Shader=rg((0,0),r_*2.6,[C(col,.7),C(col,0)]))); c.drawCircle(0,0,r_*.8,P(tuple(.4*v+150 for v in col),.95)); c.restore()
# ---------------------------------------------------------------- the speaker
class Man:
    def __init__(s,I): z=np.load(S+f'/cv/e{I}.npz'); s.f=z['rgb'].astype(np.float32)/65535; s.a=z['a'].astype(np.float32)/65535; s.sk=z['skin'].astype(np.float32)/255; s.lm=z['lm']; s.eye=(s.lm[33]+s.lm[263])/2
    def place(s,k,x,y,rot=0.,sharp=.42,skin=.06):
        """eyes (midpoint) at x,y ; hair top = y-590k, beard = y+525k, shoulders about 1660k wide"""
        M=cv2.getRotationMatrix2D((float(s.eye[0]),float(s.eye[1])),-rot,k); M[:,2]+=np.array([x-s.eye[0],y-s.eye[1]]); s.M=M; M=np.float32(M*SS); f=np.clip(warp(s.f,M,cv2.BORDER_REPLICATE),0,1); a=np.clip(warp(s.a,M),0,1); sk=np.clip(warp(s.sk,M),0,1); f=np.clip(f+(f-cv2.GaussianBlur(f,(0,0),.9*SS))*sharp,0,1); f=np.clip(f*(1.02+skin*sk[...,None]),0,1); return f,a,sk
    def pt(s,i): return s.M@np.array([s.lm[i][0],s.lm[i][1],1.])
def light(im,f,a,sk,R=((.72,.90,1.),.8),L=((.30,.66,1.),.72),Tp=None,wrap=.15,shade=.40,shc=(1.,.88,.66),bg=None,grade=None,halo=None):
    """put the cut-out into the scene: contact shade, rim lights, light wrap"""
    bg=im if bg is None else bg; im=im*(1-(G(a,24)*(1-a)*shade)[...,None]*V3(*shc))
    if halo: im=scr(im,(G(a,halo[1])*(1-a))[...,None]*V3(*halo[0])*halo[2])
    ab=cv2.GaussianBlur(G(a,8),(0,0),4*SS); gx=cv2.Sobel(ab,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(ab,cv2.CV_32F,0,1,ksize=3); nr=np.sqrt(gx*gx+gy*gy)+1e-5; nx,ny=-gx/nr,-gy/nr; band=np.clip(G(1-a,16)*2.,0,1)*a; tight=np.clip(G(1-a,4.5)*2.,0,1)*a; sk2=np.clip(G(sk,5)*1.25,0,1); tx=(.30+1.5*lum(f))*(1-.45*sk)
    if grade: f=np.clip(grade(f,sk),0,1)
    for (col,s_),w_ in ((R,np.clip(nx*.95+ny*.1,0,1)),(L,np.clip(-nx*.9-ny*.3,0,1)))+(((Tp,np.clip(-ny,0,1)),) if Tp else ()): f=f+((band*.38+tight*.8)*w_*tx*s_*(1-.62*sk2))[...,None]*V3(*col)
    f=1-(1-np.clip(f,0,1))*(1-G(bg,18)*(np.clip(G(1-a,11)*1.6,0,1)*a)[...,None]*(wrap*(1-.6*sk2))[...,None]); return over(im,np.clip(f,0,1),a)
# ---------------------------------------------------------------- phone with the contact page
def phone(im,k,x,y,rot=2.4,glow=(.05,.40,1.),fr=676):
    import phone3d as P3, ui_phone as U; sys.path.insert(0,S+'/cover2'); q=cv2.imread(S+f'/work/3d/phone/{fr:04d}.png',-1)[...,[2,1,0,3]].astype(np.float32)/65535; cs=P3.corners('phone',fr/30.); s=surf(U.W,U.H); c=s.getCanvas(); b=U.bgimg(); c.drawImage(img(np.dstack([b[:,60:60+U.W],np.full((U.H,U.W),255,np.uint8)])),0,0); c.drawRect(skia.Rect.MakeWH(U.W,U.H),P(Shader=lg((0,0),(0,U.H),[C(NAVY_D,.62),C(NAVY_D,.16),C(NAVY_D,.0),C(NAVY_D,.12)],[0,.30,.6,1]))); W_=U.W
    for i in range(4): c.drawRRect(rr(770+i*17,84-10-i*8,11,20+i*8,4),P(WHITE,.95))
    c.drawRRect(rr(912,62,62,32,11),stroke(WHITE,4,.7)); c.drawRRect(rr(918,68,50,20,6),P(WHITE,.95)); c.save(); c.translate(W_/2,372); c.scale(.74,.74); c.drawCircle(0,14,232,blur(P(NAVY_D,.45),38)); c.drawCircle(0,0,226,P(WHITE)); c.drawCircle(0,0,212,P(Shader=rg((0,-90),360,[C((92,186,255)),C((22,92,200)),C((9,40,110))],[0,.6,1]))); c.save(); c.clipPath(skia.Path().addCircle(0,0,212),True); Av=U.avatar(); h_=470; w_=h_*Av.shape[1]/Av.shape[0]; c.rotate(62); c.drawImageRect(img(Av),skia.Rect.MakeXYWH(-w_/2,-h_/2-6,w_,h_),CUB); c.restore(); c.drawCircle(0,0,219,stroke(WHITE,9)); c.drawCircle(0,0,234,stroke(GOLD,6,1.)); c.restore()
    fs=128.; w=width('Avia Muhojir',MX,fs); fs*=min(1.,(W_-90)/w); text(c,'Avia Muhojir',W_/2,672,MX,fs,blur(P(NAVY_D,.6),14)); text(c,'Avia Muhojir',W_/2,662,MX,fs,P(WHITE)); yn=864; c.drawRRect(rr(34,yn-96,W_-68,224,66),blur(P(NAVY_D,.40),30)); c.drawRRect(rr(34,yn-112,W_-68,224,66),P(Shader=lg((0,yn-112),(0,yn+112),[C((255,226,128)),C((255,190,48))]))); c.drawRRect(rr(38,yn-108,W_-76,216,62),stroke(WHITE,5,.7)); c.drawCircle(132,yn,64,P(NAVY)); c.save(); c.translate(132,yn); c.drawPath(phone_icon(66),P(WHITE)); c.restore(); fs=100.; w=width(PHONE,MB,fs,-1); fs*=min(1.,(W_-68-226)/w); text(c,PHONE,214,yn+fs*.352,MB,fs,P(NAVY_D),'l',-1)
    for i,ic in enumerate((msg_icon(100),phone_icon(96),cam_icon(108))): c.save(); c.translate(W_/2+(i-1)*262,1112); c.drawRRect(rr(-108,-82,216,164,50),P(WHITE,.28)); c.drawRRect(rr(-108,-82,216,164,50),stroke(WHITE,3,.5)); c.drawPath(ic,P(WHITE)); c.restore()
    c.drawRRect(rr(90,1330,W_-180,214,107),P(Shader=lg((0,1330),(0,1544),[C((88,224,140)),C((22,170,84))]))); c.save(); c.translate(W_/2,1437); c.drawPath(phone_icon(96),P(WHITE)); c.restore(); U.island(c)
    ui=np.dstack([U.arr(s)[...,:3],U.mask()]).astype(np.float32)/255; ui[...,:3]*=ui[...,3:]; K_=2; q=cv2.resize(q,(1080*K_,1920*K_),interpolation=cv2.INTER_CUBIC).clip(0,1); Mh=np.diag([K_,K_,1.])@cv2.getPerspectiveTransform(np.float32([[0,0],[U.W,0],[U.W,U.H],[0,U.H]]),np.float32(cs)); zz=cv2.warpPerspective(ui,Mh,(q.shape[1],q.shape[0]),flags=cv2.INTER_AREA).clip(0,1); al=q[...,3:]; o=q[...,:3]*al; refl=np.clip(q[...,:3]-.010,0,1)*al; o=o*(1-zz[...,3:])+zz[...,:3]+refl*zz[...,3:]*.45; ph=np.dstack([np.clip(o,0,1),np.maximum(al,zz[...,3:])]).astype(np.float32)
    top=cs[:2].mean(0); M=cv2.getRotationMatrix2D((float(top[0]*K_),float(top[1]*K_)),rot,k/K_); M[:,2]+=np.array([x-top[0]*K_,y-top[1]*K_]); pp=np.clip(warp(ph,np.float32(M*SS)),0,1); np.minimum(pp[...,:3],pp[...,3:],out=pp[...,:3]); al=pp[...,3]; im=im*(1-(shift(G(al,26),-16,22)*.72)[...,None]*V3(1.,.92,.74)); im=scr(im,(G(al,30)*(1-al))[...,None]*V3(*glow)*.55); return im*(1-pp[...,3:])+pp[...,:3]
# ---------------------------------------------------------------- output
def finish(im,out,vig=.20,sat=1.06,bloom=.45,con=0.,vc=(540,900)):
    im=scr(im,G(np.clip(im-.82,0,1),13)*bloom); L=lum(im)[...,None]; im=np.clip(L+(im-L)*sat,0,1); im=im*(1-con)+(im*im*(3-2*im))*con if con else im; v=((xx-vc[0])/880)**2+((yy-vc[1])/1180)**2; im=im*(1-vig*sm(.6,1.4,v))[...,None]
    if SS>1: im=cv2.resize(im,(1080,1920),interpolation=cv2.INTER_AREA); im=np.clip(im+(im-cv2.GaussianBlur(im,(0,0),.8))*.32,0,1)
    cv2.imwrite(out,(np.clip(im+np.random.default_rng(3).normal(0,.5/255,(1920,1080,1)),0,1)*255+.5).astype(np.uint8)[...,::-1]); print('saved',out,flush=True)
