"""Avia Muhojir: Instagram cover 1080x1920. usage: cover.py out.png [ss] [key=value ...]"""
import sys, math, os, numpy as np, cv2; S='/work/avia'; sys.path.insert(0,S+'/tools')
from skh import *; import skia; cv2.setNumThreads(4)
A=dict(font='cv_noto87',ps=.74,fx=346.,fy=660.,rot=2.6,nose=(1038.,366.),pk=.452,hz=858.,l1='БИЛЕТИ',l2='АРЗОН',tw=906.,brand='top'); OUT=sys.argv[1]; SS=int(sys.argv[2]) if len(sys.argv)>2 else 1
for q in sys.argv[3:]: k,v=q.split('=',1); A[k]=v if k in('font','l1','l2','brand') else tuple(float(z) for z in v.split(',')) if ',' in v else float(v)
W,H=1080*SS,1920*SS; yy,xx=np.mgrid[:H,:W].astype(np.float32); yy=(yy+.5)/SS-.5; xx=(xx+.5)/SS-.5
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def G(x,s):
    s=s*SS
    if s<6: return cv2.GaussianBlur(x,(0,0),s)
    k=int(max(2,min(16,s//3))); h,w=x.shape[:2]; y=cv2.resize(x,(max(1,w//k),max(1,h//k)),interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(y,(0,0),s/k),(w,h),interpolation=cv2.INTER_CUBIC)
def over(b,c,a): a=a[...,None] if a.ndim==2 else a; return b*(1-a)+c*a
def ramp(y,st): p=[q[0] for q in st]; return np.stack([np.interp(y,p,[q[1][k]/255. for q in st]) for k in range(3)],-1).astype(np.float32)
def scr(b,c): return 1-(1-np.clip(b,0,1))*(1-np.clip(c,0,1))
def lay(fn):
    """vector layer in logical units -> premultiplied float RGBA"""
    a=np.zeros((H,W,4),np.uint8); s=skia.Surface(a,skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType); c=s.getCanvas(); c.scale(SS,SS); fn(c); s.flushAndSubmit() if hasattr(s,'flushAndSubmit') else None; return a.astype(np.float32)/255
def put(b,l,op=1.): return b*(1-l[...,3:]*op)+l[...,:3]*op
# ================================================================= sky
HZ=A['hz']; sky=ramp(yy[:,0],[(0,(5,25,84)),(260,(8,44,128)),(520,(16,86,200)),(700,(44,138,236)),(800,(108,190,250)),(HZ,(186,226,255)),(1920,(150,200,245))])[:,None].repeat(W,1)
sx,sy=812.,HZ-34; d=np.hypot((xx-sx),(yy-sy)*1.25); sky=scr(sky,np.exp(-(d/330)**1.25)[...,None]*np.array([1.,.80,.50],np.float32)*.62); sky=scr(sky,np.exp(-(d/95)**1.5)[...,None]*np.array([1.,.95,.82],np.float32)*.85)
hd=np.hypot((xx-360)/520.,(yy-600)/620.); sky=scr(sky,np.exp(-hd**2*1.3)[...,None]*np.array([.03,.17,.34],np.float32))
# ================================================================= soft rays from the sun behind the clouds
an=np.arctan2(yy-sy,xx-sx); rg_=np.random.default_rng(8); ph=rg_.uniform(0,6.28,24); fr=rg_.integers(5,46,24); ry=sum(np.sin(an*f_+p_)/f_**.35 for f_,p_ in zip(fr,ph)); ry=(ry-ry.mean())/ry.std(); ry=np.clip(ry*.5+.35,0,1.6)*np.exp(-d/560.)*sm(60,240,d)*(yy<sy+80); sky=scr(sky,ry[...,None]*np.array([.62,.80,1.],np.float32)*A.get('rays',.20))
# ================================================================= clouds: structure of a real aerial plate (Pexels 14136790) on the brand's light
cf=S+'/cover/cl2.npy'
if not os.path.exists(cf):
    c=cv2.VideoCapture(S+'/in/broll/clips/14136790.mp4'); fr=[]; n0=int(1.0*c.get(5)); c.set(1,n0-4)
    for _ in range(9): ok,f=c.read(); fr.append(f)
    r=fr[4]; g0=cv2.cvtColor(r,cv2.COLOR_BGR2GRAY); dis=cv2.DISOpticalFlow_create(2); Y0,X0=np.mgrid[:1080,:1920].astype(np.float32); acc=np.zeros((1080,1920,3),np.float32)
    for f in fr: fw=dis.calc(g0,cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),None); acc+=cv2.remap(f.astype(np.float32),X0+fw[...,0],Y0+fw[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    np.save(cf,(acc/9/255)[...,::-1].copy())
f=np.load(cf); lu=f@np.array([.30,.45,.25],np.float32); bl_=cv2.GaussianBlur(lu,(0,0),95); r=lu/np.maximum(bl_,.02); r=np.clip(r+(r-cv2.GaussianBlur(r,(0,0),2.2))*.55,0,3)
ck=A.get('ck',.98); tx_,ty_=A.get('cl',(872.,HZ+8)); M=np.float32([[ck*SS,0,(tx_-588*ck)*SS],[0,ck*SS,(ty_-468*ck)*SS]]); r=cv2.warpAffine(r,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT_101); r=G(r,.9)
base=ramp(yy[:,0],[(0,(5,25,84)),(HZ-120,(100,186,250)),(HZ-20,(182,224,255)),(HZ+60,(150,200,246)),(HZ+150,(96,152,222)),(HZ+260,(48,92,170)),(HZ+400,(16,42,104)),(1920,(6,20,58))])[:,None].repeat(W,1); base=scr(base,np.exp(-(np.hypot(xx-sx,(yy-sy-10)*1.5)/330)**1.3)[...,None]*np.array([.95,.70,.36],np.float32)*.62)
dk=np.clip(1-r,0,1)[...,None]; li=np.clip(r-1,0,1)[...,None]; cc=base*(1-dk*np.array([1.75,1.35,.86],np.float32)); near=np.exp(-(np.hypot(xx-sx,yy-sy)/420)**1.4)[...,None]; cc=cc+(np.array([1.,.96,.88],np.float32)-cc)*np.clip(li*(1.7+1.2*near),0,1); cc=np.clip(cc,0,1)
am=sm(HZ-165,HZ-40,yy+18*np.sin(xx/90.)); bg=over(sky,cc,am)
# ================================================================= aircraft
im=cv2.imread(S+'/cover/3d/hero_m.png',-1)[...,[2,1,0,3]].astype(np.float32)/65535; k=A['pk']; nx,ny=A['nose']; pa=im[...,3]; pr=im[...,:3]
Y=pr@np.array([.3,.59,.11],np.float32); q=np.clip((pr-.10)/.80,0,1); s=q*q*(3-2*q); pr=q*.45+s*.55; hi=sm(.60,.95,Y)[...,None]; pr=pr*(1-hi)+np.clip(pr*np.array([1.06,1.015,.95],np.float32),0,1)*hi
M=np.float32([[k*SS,0,(nx-1908*k)*SS],[0,k*SS,(ny-594*k)*SS]]); fl=cv2.INTER_AREA if k*SS<.7 else cv2.INTER_CUBIC
def warp(q,M,b=0): 
    z=M[0,0] if M[0,1]==0 else math.hypot(M[0,0],M[0,1])
    if z<.7: q=cv2.GaussianBlur(q,(0,0),.42/z)
    return cv2.warpAffine(q,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=b)
pp=np.clip(warp(np.dstack([pr*pa[...,None],pa]),M),0,1); pp*=sm(300,330,xx)[...,None]; np.minimum(pp[...,:3],pp[...,3:],out=pp[...,:3])
bg=bg*(1-pp[...,3:])+pp[...,:3]
# ================================================================= speaker
PX=np.load(S+'/cover/P_rgb.npy'); a=np.load(S+'/cover/P_a.npy'); sk=np.load(S+'/cover/P_skin.npy'); z=A['ps']; h,w=a.shape; PAD=260
# continue the jacket past the frame of the footage (dark, later under the navy shade)
PX=cv2.copyMakeBorder(PX,0,PAD,PAD,PAD,cv2.BORDER_REFLECT_101); a2=cv2.copyMakeBorder(a,0,PAD,PAD,PAD,cv2.BORDER_REPLICATE); sk=cv2.copyMakeBorder(sk,0,PAD,PAD,PAD,cv2.BORDER_CONSTANT); Yp,Xp=np.mgrid[:h+PAD,:w+2*PAD].astype(np.float32); Xp-=PAD
xr=np.interp(Yp[:,0],[1320,1345,1372,1392,1400,1573,1700,1920,2180],[1075,1086,1090,1078,1040,1080,1121,1200,1310])[:,None]; a2=np.where(Xp>1066,sm(4,-4,Xp-xr) if False else np.clip((xr-Xp)/6+.5,0,1)*(Yp>1318),a2)
lw=lambda q: q@np.array([.2126,.7152,.0722],np.float32); OX,OY=172,112; sh_=np.roll(np.roll(PX,-OX,axis=1),-OY,axis=0); slo=cv2.GaussianBlur(sh_,(0,0),5); rowC=cv2.GaussianBlur(cv2.GaussianBlur(PX,(0,0),7)[:,PAD+8:PAD+44].mean(1)[:,None],(1,0) if False else (0,0),sigmaX=.01,sigmaY=12.); rowC=rowC.reshape(-1,1,3); ext=rowC*np.exp(np.minimum(Xp-24,0)/150.)[...,None]; ext=ext+(sh_-slo)*np.clip(lw(ext)/np.maximum(lw(slo),.01),0,1.)[...,None]*.9; wl=(sm(44,3,Xp)*sm(1050,1100,Yp))[...,None]; PX=np.clip(PX*(1-wl)+ext*wl,0,1).astype(np.float32)
xl=np.interp(Yp[:,0],[1040,1100,1134,1158,1200,1270,1400,2180],[60,16,0,-36,-86,-142,-215,-400])[:,None]; a2=np.where(Xp<1,np.clip((Xp-xl)/5+.5,0,1)*(Yp>1040),a2)
c0=(PAD+350.,790.); M=cv2.getRotationMatrix2D(c0,-A['rot'],z); M[:,2]+=np.array([A['fx']-c0[0],A['fy']-c0[1]]); M=np.float32(M*SS); f=np.clip(warp(PX,M,cv2.BORDER_REFLECT_101),0,1); a=np.clip(warp(a2.astype(np.float32),M),0,1); sk=np.clip(warp(sk,M),0,1)
if SS*z<1: f=np.clip(f+(f-cv2.GaussianBlur(f,(0,0),.9))*.35,0,1)
pt=lambda x,y: (M/SS)@np.array([x+PAD,y,1.])
lum=lambda x: x@np.array([.2126,.7152,.0722],np.float32)
# contact shade of the head on what flies behind it
sh=G(a,26)*(1-a); bg=bg*(1-(sh*.42)[...,None]*np.array([1.,.86,.62],np.float32))
# light from the new surroundings
ab=cv2.GaussianBlur(G(a,9),(0,0),4*SS); gx=cv2.Sobel(ab,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(ab,cv2.CV_32F,0,1,ksize=3); nr=np.sqrt(gx*gx+gy*gy)+1e-5; nx_,ny_=-gx/nr,-gy/nr; band=np.clip(G(1-a,16)*2.,0,1)*a; tight=np.clip(G(1-a,4.5)*2.,0,1)*a; right=np.clip(nx_*.92+ny_*.10,0,1); left=np.clip(-nx_*.85-ny_*.40,0,1); top=np.clip(-ny_,0,1)
f=f*(1.02+.05*sk[...,None]); sk2=np.clip(G(sk,5)*1.25,0,1); tx=(.30+1.6*lum(f))*(1-.45*sk); f=f+((band*.30+tight*.80)*right*tx*(.70-.56*sk2))[...,None]*np.array([1.,.86,.62],np.float32)+((band*.45+tight*.60)*left*tx*(.46-.16*sk2))[...,None]*np.array([.42,.74,1.],np.float32)+((band*.35+tight*.4)*top*tx*.25)[...,None]*np.array([.6,.82,1.],np.float32)
wrap=G(bg,20)*(np.clip(G(1-a,12)*1.6,0,1)*a)[...,None]; f=1-(1-np.clip(f,0,1))*(1-wrap*(.17-.11*sk2[...,None]))
low=sm(900,1250,yy)[...,None]*(1-sk[...,None]); f=f*(1-low*.30)+f*np.array([.55,.80,1.35],np.float32)*low*.30
im_=over(bg,np.clip(f,0,1),a)
# ================================================================= navy floor for the lettering
nv=ramp(yy[:,0],[(0,(6,20,58)),(1150,(6,22,64)),(1500,(5,18,54)),(1920,(3,10,34))])[:,None].repeat(W,1); gl=np.exp(-(((xx-540)/620)**2+((yy-1420)/300)**2))[...,None]; nv=nv+gl*np.array([.012,.050,.125],np.float32)
g=np.interp(yy[:,0],[960,1060,1140,1230,1330,1480,1560],[0,.10,.42,.74,.90,.985,1.])[:,None]; g=cv2.GaussianBlur(g.astype(np.float32),(1,0) if False else (0,0),12*SS) if SS else g; im_=over(im_,nv,np.repeat(g,W,1) if g.shape[1]==1 else g)
# ================================================================= lettering
FN=A['font']; TW=A['tw']
def capH(font,z,ch='Н'): b=skia.Font(face(font)[0],z); r=b.getBounds([b.unicharToGlyph(ord(ch))])[0]; return -r.top()
def ink(t,font,z,tr):
    b,w_=blob(t,font,z,tr); g_,p_,_=shape(t,font,z,tr); fo=skia.Font(face(font)[0],z); r=fo.getBounds(g_); return p_[0][0]+r[0].left(),p_[-1][0]+r[-1].right()
def fit(t,font,W_,tr=-.012): z=100.; l,r=ink(t,font,z,tr*z); return z*W_/(r-l)
bot=1630. if A['brand']=='bottom' else 1622.; bh=32.; tkH=96.; gap1=30.; gap2=30.
if A['brand']=='bottom': yb=bot; ytk=yb-bh-gap2-tkH
else: ytk=bot-tkH
z2=fit(A['l2'],FN,TW); h2=capH(FN,z2); z1=fit(A['l1'],FN,TW); h1=capH(FN,z1); y2=ytk-gap1; y1=y2-h2-26; X0=540-TW/2
print('lines',round(y1-h1),round(y1),round(y2-h2),round(y2),'ticket',ytk,'beard',pt(400,1345).round(),'hair top',pt(350,262).round(),'eyes',pt(240,840).round())
def word(c,t,y,z,cols,edge,ex):
    l,r=ink(t,FN,z,-.012*z); x=X0-l; b,_=blob(t,FN,z,-.012*z); hh=capH(FN,z)
    c.drawTextBlob(b,x,y+ex+22,blur(P((0,6,26),.70),26)); c.drawTextBlob(b,x,y+ex+6,blur(P((0,6,26),.55),7))
    n=int(ex*2)
    for i in range(n,0,-1): u=i/n; c.drawTextBlob(b,x,y+ex*u,P(tuple(edge[0][k]*(1-u)+edge[1][k]*u for k in range(3))))
    c.drawTextBlob(b,x,y,P(Shader=lg((0,y-hh),(0,y),[C(q[1]) for q in cols],[q[0] for q in cols])))
L=lay(lambda c:(word(c,A['l1'],y1,z1,[(0,(255,255,255)),(.55,(255,255,255)),(1,(205,226,252))],((120,152,200),(58,88,146)),9),word(c,A['l2'],y2,z2,[(0,(255,240,168)),(.42,(255,209,74)),(1,(250,164,26))],((176,96,8),(110,52,2)),9)))
im_=put(im_,L)
def poly_(q): p=skia.Path(); p.moveTo(*q[0]); [p.lineTo(*z) for z in q[1:]]; return p
def ticket(c):
    x,y,w_,h_=540-TW/2,ytk,TW,tkH; r=24.; nt=15.; p=skia.Path(); p.addRRect(rr(x,y,w_,h_,r)); q=skia.Path()
    for cx in (x,x+w_): q.addCircle(cx,y+h_/2,nt)
    p=skia.Op(p,q,skia.PathOp.kDifference_PathOp); c.save(); c.translate(0,14); c.drawPath(p,blur(P((0,5,24),.65),16)); c.restore(); c.drawPath(p,P(Shader=lg((x,y),(x+w_*.2,y+h_),[C((255,255,255)),C((216,233,252))])))
    ty=y+h_/2; tz=48.; F_='Mont-Blk'; hh=capH(F_,tz); base=ty+hh/2; a_,b_='ТОҶИКИСТОН','РОССИЯ'; tr=.5; wa_,wb=width(a_,F_,tz,tr),width(b_,F_,tz,tr); m=44.; xa=x+m; xb=x+w_-m-wb; text(c,a_,xa,base,F_,tz,P(NAVY),'l',tr); text(c,b_,xb,base,F_,tz,P(NAVY),'l',tr)
    l,r_=xa+wa_+26,xb-26; mid=(l+r_)/2; st=stroke((92,140,206),5); st.setPathEffect(skia.DashPathEffect.Make([.1,13],0)); c.drawLine(l+4,ty,mid-36,ty,st); c.drawLine(mid+36,ty,r_-4,ty,st); hd_=stroke((92,140,206),6); [c.drawPath(poly_([(xx_+sg*11,ty-10),(xx_,ty),(xx_+sg*11,ty+10)]),hd_) for xx_,sg in ((l-6,1),(r_+6,-1))]; c.save(); c.translate(mid,ty); c.rotate(90); c.drawPath(plane_icon(60),P((246,166,20))); c.restore()
im_=put(im_,lay(ticket))
def brand(c):
    z_=43. if A['brand']=='bottom' else 41.; F_='Mont-XB'; t='Avia Muhojir'; w_=width(t,F_,z_,.4); hh=capH(F_,z_,'H'); iw=40.; tot=w_+iw+16; x=540-tot/2 if A['brand']=='bottom' else 556.; y=bot if A['brand']=='bottom' else 302.
    c.save(); c.translate(x+iw/2,y-hh/2); c.rotate(45); c.drawPath(plane_icon(46),P(GOLD)); c.restore(); text(c,t,x+iw+16,y,F_,z_,P(WHITE),'l',.4)
im_=put(im_,lay(brand))
def phone(c):
    num=os.environ.get('AVIA_PHONE') or __import__('words').PHONE; z_=56.; F_='Mont-XB'; w_=width(num,F_,z_,.5); h_=100.; ic=68.; W_=22+ic+22+w_+40; x=540-W_/2; y=1722.; R=rr(x,y,W_,h_,h_/2)
    c.drawRRect(rr(x,y+12,W_,h_,h_/2),blur(P((0,4,22),.7),16)); c.drawRRect(R,P(Shader=lg((x,y),(x,y+h_),[C((18,48,116)),C((8,24,70))]))); st=stroke(GOLD,3.2); st.setShader(lg((x,y),(x+W_,y+h_),[C((255,226,140)),C((236,160,34)),C((255,214,110))])); c.drawRRect(R,st)
    cx,cy=x+22+ic/2,y+h_/2; c.drawCircle(cx,cy,ic/2,P(Shader=lg((cx,cy-ic/2),(cx,cy+ic/2),[C((255,226,132)),C((250,170,30))]))); c.save(); c.translate(cx,cy); c.drawPath(phone_icon(36),P(NAVY_D)); c.restore(); text(c,num,x+22+ic+22,cy+capH(F_,z_,'0')/2,F_,z_,P(WHITE),'l',.5)
if A.get('tel',1.): im_=put(im_,lay(phone))
# ================================================================= finish
bl=G(np.clip(im_-.80,0,1),14); im_=scr(im_,bl*.55); v=((xx-540)/900)**2+((yy-820)/1250)**2; im_=im_*(1-.22*sm(.55,1.35,v))[...,None]
if SS>1: im_=cv2.resize(im_,(1080,1920),interpolation=cv2.INTER_AREA); im_=np.clip(im_+(im_-cv2.GaussianBlur(im_,(0,0),.8))*.28,0,1)
im_=im_+np.random.default_rng(3).normal(0,.55/255,(1920,1080,1)); cv2.imwrite(OUT,(np.clip(im_,0,1)*255+.5).astype(np.uint8)[...,::-1])
