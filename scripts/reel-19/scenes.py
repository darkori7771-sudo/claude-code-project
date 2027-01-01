"""Schedule insert (built only from the attached photo), WhatsApp icon, calendar, clock and date cards."""
import numpy as np, skia, math, cv2
from functools import lru_cache
from gfx import *
from fontTools.svgLib.path import parse_path
from fontTools.pens.basePen import BasePen
LIN=skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear); CUB=skia.SamplingOptions(skia.CubicResampler.Mitchell())
def wt(i,k='o0'): return WORDS[i][k]
def img(a):                                   # numpy RGB/RGBA uint8 -> skia image (premultiplied)
    a=np.asarray(a); 
    if a.shape[2]==3: a=np.dstack([a,np.full(a.shape[:2],255,np.uint8)])
    f=a.astype(np.float32); f[...,:3]*=f[...,3:]/255; a=np.ascontiguousarray((f+.5).astype(np.uint8)); h,w=a.shape[:2]
    info=skia.ImageInfo.Make(w,h,skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType); return skia.Image.MakeRasterData(info,skia.Data.MakeWithCopy(a.tobytes()),w*4).withDefaultMipmaps()
# ---------- schedule ----------
CX0,CY0,CW,CH=24,228,1032,773; CR=38
@lru_cache(None)
def photo():
    a=cv2.imread(f'{ROOT}/work/grafik_x4.png')[...,::-1]; return a
@lru_cache(None)
def photo_img(): return img(cv2.resize(photo(),(2560,1918),interpolation=cv2.INTER_AREA))
PX=2560/1280
def _round_mask(h,w,r,ss=4):
    m=np.zeros((h,w),np.uint8); cv2.rectangle(m,(r,0),(w-1-r,h-1),255,-1); cv2.rectangle(m,(0,r),(w-1,h-1-r),255,-1)
    for x,y in ((r,r),(w-1-r,r),(r,h-1-r),(w-1-r,h-1-r)): cv2.circle(m,(x,y),r,255,-1)
    return m
@lru_cache(None)
def sprite(name):
    x0,y0,x1,y1,kind=SPR[name]; a=photo()[int(y0*4):int(y1*4),int(x0*4):int(x1*4)]; h,w=a.shape[:2]
    if kind=='cell': m=cv2.GaussianBlur(cv2.erode(_round_mask(h,w,52),np.ones((3,3),np.uint8)),(0,0),1.0)
    else:
        f=44; yy=np.minimum(np.arange(h),np.arange(h)[::-1]); xx=np.minimum(np.arange(w),np.arange(w)[::-1]); d=np.clip(np.minimum(yy[:,None],xx[None])/f,0,1); m=(255*(d*d*(3-2*d))).astype(np.uint8)
    if kind=='soft': a=np.clip(a.astype(np.float32)*1.045,0,255).astype(np.uint8)      # clean white, so nothing but the artwork shows
    return img(np.dstack([a,m]))
SPR=dict(title=(40,22,746,207,'soft'),cal=(934,14,1232,216,'soft'),logo=(40,852,332,938,'soft'),label=(27,297,452.5,364.5,'cell'),
         h1=(724,227.5,850.8,288,'cell'),h2=(857.2,227.5,984,288,'cell'),h3=(991.2,227.5,1118,288,'cell'),c1=(725,297,850.5,364.5,'cell'),c2=(858.3,297,983.8,364.5,'cell'),c3=(992.3,297,1118,364.5,'cell'))
# card-local target layout of the enlarged row: same pieces, same values, only bigger and closer together
_cw,_gx,_x0=302.,15.,48.
DST=dict(title=(22,10,532,139),cal=(802,8,208,141),label=(_x0,160,936,148))
for n in (1,2,3): DST[f'h{n}']=(_x0+(n-1)*(_cw+_gx),330,_cw,_cw*60.5/126.8); DST[f'c{n}']=(_x0+(n-1)*(_cw+_gx),330+_cw*60.5/126.8+14,_cw,_cw*67.5/125.5)
DST['logo']=(30,CH-96,272,80)
ROW_B=DST['c1'][1]+DST['c1'][3]
@lru_cache(None)
def plate():                                  # calm background of the card: photo corners, without the table
    w,h=CW,CH; y=np.linspace(0,1,h)[:,None,None]; a=np.array([252,253,255.])*(1-y)+np.array([238,240,246.])*y; a=np.broadcast_to(a,(h,w,3)).copy()
    p=photo(); s=CW/1280
    for (x0,y0,x1,y1) in ((0,0,126,118),(1108,800,1280,959)):
        b=p[int(y0*4):int(y1*4),int(x0*4):int(x1*4)].astype(np.float32); hsv=cv2.cvtColor(b.astype(np.uint8),cv2.COLOR_RGB2HSV); m=np.zeros(b.shape[:2],np.uint8); q=np.array([[0,0],[124,0],[0,116]] if x0==0 else [[1280,812],[1280,959],[1121,959]],np.float32); q=((q-[x0,y0])*4).astype(np.int32); cv2.fillPoly(m,[q],255); m=m.astype(np.float32)/255*(hsv[...,1]>40); m=cv2.GaussianBlur(cv2.erode(m,np.ones((3,3))),(0,0),1.2)[...,None]
        W2,H2=int((x1-x0)*s),int((y1-y0)*s); b=cv2.resize(b,(W2,H2),interpolation=cv2.INTER_AREA); m=cv2.resize(m,(W2,H2),interpolation=cv2.INTER_AREA)[...,None]; X=0 if x0==0 else w-W2; Y=0 if y0==0 else h-H2
        a[Y:Y+H2,X:X+W2]=a[Y:Y+H2,X:X+W2]*(1-m)+b*m
    return img(np.clip(a,0,255).astype(np.uint8))
T_COL=wt(20)-.03                               # "8-уми" -> column 01-08.01
T_ROW=S_ROW=wt(25)-.02                         # "Кадоме ки патент" -> the patent row grows
T_LAB=wt(27)+.02; T_D9=wt(44)-.03              # "патент" -> label frame; "9-уми" -> date frame
K0=(CW/1280,0.,0.); K1=(CW/862.,10.,206.)      # card camera: scale, left, top of the photo
def table_cam(t):
    u=eio(prog(t,wt(18)-.10,.62),2.6); d=.012*prog(t,cam.T_IN[1],2)*(1-u); s=lerp(K0[0],K1[0],u)*(1+d)
    return s,lerp(K0[1],K1[1],u)+CW/s*0+ (d*640 if u<1 else 0),lerp(K0[2],K1[2],u)+(d*480 if u<1 else 0),u
def frame(c,x,y,w,h,r,t,t0,width=6):
    u=prog(t,t0,.26)
    if u<=0: return
    z=lerp(1.07,1,eout(u)); a=eout(u,2); g=.35+.35*math.exp(-3.2*max(0,t-t0)); c.save(); c.translate(x+w/2,y+h/2); c.scale(z,z); c.translate(-x-w/2,-y-h/2)
    c.drawRRect(rr(x,y,w,h,r),P(RED_HI,a*g,stroke=width+8,blur=9)); c.drawRRect(rr(x,y,w,h,r),P(RED,a,stroke=width)); c.restore()
WORD_RECT=dict(priem=(154.5,317.5,216.5,341.5),vydacha=(221.8,317.5,291.8,341.5))   # inside the label cell, photo px
def marker(c,box,key,u,a):
    x0,y0,x1,y1=WORD_RECT[key]; sx0,sy0,sx1,sy1,_=SPR['label']; k=box[2]/(sx1-sx0); X,Y=box[0]+(x0-sx0)*k,box[1]+(y0-sy0)*k; w,h=(x1-x0)*k,(y1-y0)*k
    c.save(); c.clipRect(skia.Rect.MakeXYWH(X-8,Y-8,(w+16)*u,h+16),True); c.drawRRect(rr(X-5,Y-2,w+10,h+4,12),P((255,176,184),a,mode=skia.BlendMode.kMultiply)); c.restore()
def table(c,t):
    if t<cam.T_IN[0] or t>cam.T_OUT[1]: return
    u=prog(t,cam.T_IN[0]+.04,.60); q=prog(t,cam.T_OUT[0],.44); y=lerp(-CH-320,0,eout(u,4)) if u<1 else 0
    if q>0: y=lerp(0,-CH-330,ein(q,2.6))
    v=0
    if u<1: v=abs(lerp(-CH-320,0,eout(u+.028,4))-lerp(-CH-320,0,eout(u,4)))
    elif q>0: v=abs(lerp(0,-CH-330,ein(q+.04,2.6))-y)
    rot=lerp(-3.2,0,eout(u,3))+2.2*ein(q,2); c.save()
    if v>5: c.saveLayer(None,skia.Paint(ImageFilter=skia.ImageFilters.Blur(.01,min(26.,v*.34))))
    c.translate(CX0+CW/2,CY0+CH/2+y); c.rotate(rot); c.translate(-CW/2,-CH/2)
    c.drawRRect(rr(0,16,CW,CH,CR),P((0,0,0),.50,blur=30)); c.save(); c.clipRRect(rr(0,0,CW,CH,CR),True)
    s,x0,y0,zu=table_cam(t); e=eio(prog(t,T_ROW,.66),2.8)
    R=lambda b:(s*(b[0]-x0),s*(b[1]-y0),s*(b[2]-b[0]),s*(b[3]-b[1]))
    if e<1:
        c.drawImageRect(photo_img(),skia.Rect.MakeWH(1280*PX,959*PX),skia.Rect.MakeXYWH(-s*x0,-s*y0,1280*s,959*s),LIN,P())
        # dim everything except the service names and the discussed column
        a=.40*eio(prog(t,T_COL-.10,.34),2)*(1-e)
        if a>0:
            p=skia.Path(); p.addRect(skia.Rect.MakeWH(CW,CH)); p.setFillType(skia.PathFillType.kEvenOdd); X,Y,w,h=R((717.5,220.5,857.5,834.5)); p.addRRect(rr(X,Y,w,h,20))
            for ya,yb in ((297,364.5),(374,443.5),(453,521.5),(530,596.5),(604,669.5),(679.5,748.5),(758,827.5)): X,Y,w,h=R((27,ya,452.5,yb)); p.addRRect(rr(X,Y,w,h,15))
            c.drawPath(p,P((16,20,34),a))
        if e<.5: X,Y,w,h=R((717.5,220.5,857.5,834.5)); c.save(); c.saveLayerAlpha(None,int(255*(1-clamp(e*2.4)))); frame(c,X,Y,w,h,20,t,T_COL); c.restore(); c.restore()
    if e>0:
        c.drawImage(plate(),0,0,LIN,P(a=eio(clamp(e*1.7),2)))
        lab=eio(prog(t,T_LAB,.3),2); d9=eio(prog(t,T_D9-.08,.34),2)
        for n in ('logo','title','cal','h3','c3','h1','c1','h2','c2','label'):
            a0=R(SPR[n][:4]); B=[lerp(p,q2,e) for p,q2 in zip(a0,DST[n])]; cell=SPR[n][4]=='cell'; a=1.
            if n=='logo': a=clamp((e-.55)/.45)
            if cell: k=B[2]/(SPR[n][2]-SPR[n][0]); c.drawRRect(rr(B[0]+2,B[1]+4*k,B[2]-4,B[3]-2,13*k),P((60,70,110),.26*clamp(e*3),blur=5*k))
            im=sprite(n); c.drawImageRect(im,skia.Rect.MakeWH(im.width(),im.height()),skia.Rect.MakeXYWH(*B),LIN,P(a=a) if cell else P(a=a,mode=skia.BlendMode.kMultiply))
            dim={'h1':.17*lab*(1-d9)+.36*d9,'c1':.17*lab*(1-d9)+.36*d9,'h3':.17*lab*(1-d9)+.36*d9,'c3':.17*lab*(1-d9)+.36*d9,'h2':.17*lab*(1-d9),'c2':.17*lab*(1-d9),}.get(n,0)*clamp((e-.6)/.4)
            if dim>0 and cell: c.drawRRect(rr(*B,13*B[2]/126),P((16,20,34),dim))
            if n=='label' and e>.9:
                for key,t0,t1 in (('priem',wt(28)-.04,wt(30)),('vydacha',wt(33)-.02,wt(41)-.10),('priem',wt(48)-.04,wt(50)),('vydacha',wt(52)-.02,99)):
                    if t>=t0: marker(c,B,key,eio(prog(t,t0,.30),2),1-prog(t,t1,.22))
        if e>.8:
            L=DST['label']; C2=(DST['h2'][0]-10,DST['h2'][1]-10,DST['h2'][2]+20,ROW_B-DST['h2'][1]+20)
            if t<T_D9: frame(c,L[0]-5,L[1]-5,L[2]+10,L[3]+10,34,t,T_LAB)
            else:
                c.saveLayerAlpha(None,int(255*(1-prog(t,T_D9,.18)))); frame(c,L[0]-5,L[1]-5,L[2]+10,L[3]+10,34,t,T_LAB); c.restore(); frame(c,*C2,40,t,T_D9,7)
    c.restore()
    if v>5: c.restore()
    c.restore()
def table_rect(): return CX0,CY0,CX0+CW,CY0+CH
# ---------- WhatsApp ----------
class _Pen(BasePen):
    def __init__(s): super().__init__(None); s.p=skia.Path()
    def _moveTo(s,a): s.p.moveTo(*a)
    def _lineTo(s,a): s.p.lineTo(*a)
    def _curveToOne(s,a,b,d): s.p.cubicTo(*a,*b,*d)
    def _closePath(s): s.p.close()
@lru_cache(None)
def wa_path():
    import re; d=re.search(r' d="([^"]+)"',open(f'{ROOT}/work/npm/simple-icons-16.42.0/package/icons/whatsapp.svg').read()).group(1); pen=_Pen(); parse_path(d,pen); return pen.p
def wa_icon(c,x,y,size,a=1.):
    c.save(); c.translate(x,y); k=size/2; c.drawRRect(rr(-k,-k+10,size,size,size*.235),P((0,0,0),.40*a,blur=18))
    c.drawRRect(rr(-k,-k,size,size,size*.235),P(a=a,shader=vgrad(-k,k,(78,231,122),(24,190,84),a))); g=size*.66/24; c.translate(-12*g,-12*g); c.scale(g,g); c.drawPath(wa_path(),P(a=a)); c.restore()
WX,WY=930,468; AV=[(848,742),(931,766),(1014,742)]; AR=43
T_WA=wt(58)+.02; T_AV=wt(60)-.02; T_SEND=wt(61)-.02
def _curve(n):
    p=skia.Path(); x,y=AV[n]; p.moveTo(WX+(n-1)*34,WY+98); p.cubicTo(WX+(n-1)*36,WY+160,x,y-130,x,y-AR-6); return p
def whatsapp(c,t):
    end=SEG[5]['out']/FPS
    if t<T_WA or t>=end: return
    out=1-eio(prog(t,end-.16,.16),2); u=prog(t,T_WA,.46); z=back(u,1.9)*lerp(.9,1,out); pulse=1+.06*math.sin(math.pi*prog(t,T_SEND,.28))
    for n in range(3):                                      # lines to acquaintances
        q=eio(prog(t,T_AV+.05*n,.34),2)
        if q>0:
            m=skia.PathMeasure(_curve(n),False); L=m.getLength(); seg=skia.Path(); m.getSegment(0,L*q,seg,True); c.drawPath(seg,P((0,0,0),.28*out,stroke=8,blur=4)); c.drawPath(seg,P((255,255,255),.92*out,stroke=4.5))
    for n,(x,y) in enumerate(AV):                          # neutral silhouettes, nobody in particular
        a=prog(t,T_AV+.10+.07*n,.30); got=T_SEND+.34+.06*n
        if a<=0: continue
        zz=back(a,1.7)*(1+.10*math.sin(math.pi*prog(t,got,.22))); c.save(); c.translate(x,y); c.scale(zz,zz); al=clamp(a*2.5)*out
        c.drawCircle(0,7,AR,P((0,0,0),.38*al,blur=10)); c.drawCircle(0,0,AR,P((240,243,247),al)); c.save(); cp=skia.Path(); cp.addCircle(0,0,AR-4); c.clipPath(cp,True); c.drawCircle(0,0,AR,P((219,226,234),al)); c.drawCircle(0,-9,15.5,P((132,146,163),al)); c.drawOval(skia.Rect.MakeXYWH(-27,11,54,54),P((132,146,163),al)); c.restore()
        b=prog(t,got,.26)
        if b>0:
            c.save(); c.translate(31,30); bz=back(b,2.2); c.scale(bz,bz); c.drawCircle(0,0,18,P((255,255,255),al)); c.drawCircle(0,0,15.5,P(WA,al)); k=skia.Path(); k.moveTo(-7,.5); k.lineTo(-2,5.5); k.lineTo(7,-5); c.drawPath(k,P((255,255,255),al,stroke=4)); c.restore()
        c.restore()
    for n in range(3):                                      # the video travels along each line
        q=prog(t,T_SEND+.05*n,.36)
        if 0<q<1:
            m=skia.PathMeasure(_curve(n),False); pos,_=m.getPosTan(m.getLength()*eio(q,2)); al=min(1,q*6,(1-q)*6); c.save(); c.translate(pos.x(),pos.y()); c.drawRRect(rr(-19,-25,38,50,9),P((0,0,0),.35*al,blur=6)); c.drawRRect(rr(-19,-25,38,50,9),P((255,255,255),al)); c.drawRRect(rr(-16,-22,32,44,7),P(RED,al)); k=skia.Path(); k.moveTo(-5,-8); k.lineTo(9,0); k.lineTo(-5,8); k.close(); c.drawPath(k,P((255,255,255),al)); c.restore()
    c.save(); c.translate(WX,WY); c.rotate(lerp(-10,0,eout(u,3))); c.scale(z*pulse,z*pulse); wa_icon(c,0,0,196,clamp(u*3)*out); c.restore()
# ---------- calendar with a question mark (hook) ----------
def calendar(c,t):
    t0=wt(2)-.02; end=SEG[1]['out']/FPS
    if t<t0 or t>=end: return
    u=prog(t,t0,.46); z=back(u,1.8); a=clamp(u*3); w,h=212,226; c.save(); c.translate(932,470); c.rotate(lerp(12,4,eout(u,3))+1.6*math.sin((t-t0)*5)*math.exp(-1.2*(t-t0))); c.scale(z,z); c.translate(-w/2,-h/2)
    c.drawRRect(rr(0,14,w,h,30),P((0,0,0),.40*a,blur=20)); c.drawRRect(rr(0,0,w,h,30),P((252,253,255),a)); c.save(); c.clipRRect(rr(0,0,w,h,30),True); c.drawRect(skia.Rect.MakeWH(w,62),P(a=a,shader=vgrad(0,62,(247,26,48),(214,0,24),a))); c.drawRect(skia.Rect.MakeXYWH(0,62,w,3),P((150,0,16),.35*a)); c.restore()
    for x in (58,w-58): c.drawRRect(rr(x-8,-16,16,44,8),P((70,76,88),a)); c.drawRRect(rr(x-5,-13,5,36,3),P((205,212,222),.8*a))
    q=prog(t,t0+.14,.4); c.save(); c.translate(w/2,148); k=back(q,2.4)*(1+.05*math.sin(t*9)); c.scale(k,k); text(c,'?',0,50,'900Black',142,P(RED,clamp(q*3)*a),'c'); c.restore(); c.restore()
# ---------- running clock: "вақташонро беҳуда сарф накарда" ----------
def clock(c,t):
    t0=wt(77)-.04; end=SEG[6]['out']/FPS
    if t<t0 or t>=end: return
    u=prog(t,t0,.42); z=back(u,1.7); a=clamp(u*3); R0=100; c.save(); c.translate(932,500); c.scale(z,z); c.drawCircle(0,12,R0,P((0,0,0),.42*a,blur=18)); c.drawCircle(0,0,R0,P(a=a,shader=vgrad(-R0,R0,(250,44,60),(200,0,20),a))); c.drawCircle(0,0,R0-17,P((252,253,255),a)); c.drawCircle(0,0,R0-17,P((0,0,0),.10*a,stroke=3))
    for n in range(12):
        an=math.radians(30*n); r0,r1=(62,74) if n%3==0 else (67,74); c.drawLine(r0*math.sin(an),-r0*math.cos(an),r1*math.sin(an),-r1*math.cos(an),P(RED,a,stroke=6 if n%3==0 else 3.5))
    w=t-t0; m=360*(1.55*w); hh=-60+m/12; sweep=min(300,360*.18/ .2)
    for n in range(7): an=m-9*n; c.drawLine(0,0,56*math.sin(math.radians(an)),-56*math.cos(math.radians(an)),P(RED,.10*a*(1-n/7),stroke=9))
    c.drawLine(0,0,38*math.sin(math.radians(hh)),-38*math.cos(math.radians(hh)),P((40,44,54),a,stroke=10)); c.drawLine(0,0,56*math.sin(math.radians(m)),-56*math.cos(math.radians(m)),P((40,44,54),a,stroke=6.5)); c.drawCircle(0,0,8,P(RED,a)); c.restore()
# ---------- which service opens when: two cards in the style of the table ----------
def cards(c,t):
    t0=wt(85)-.02; t1=wt(94)-.16
    if t<t0 or t>t1+.22: return
    X,w=796,256
    for n,(spr,lines,y,hc) in enumerate((('h2',('Патент',),292,92),('h4',('РВП, ВНЖ,','гражданство'),568,126))):
        u=prog(t,t0+.34*n,.44); q=eio(prog(t,t1+.05*n,.20),2)
        if u<=0: continue
        hh=w*60.5/126.8; z=lerp(.86,1,back(u,1.5)); a=clamp(u*3)*(1-q); dx=lerp(70,0,eout(u,3))+50*q; c.save(); c.translate(X+w/2+dx,y+hh/2); c.scale(z,z); c.translate(-w/2,-hh/2)
        c.drawRRect(rr(4,12,w-8,hh+10+hc,30),P((0,0,0),.40*a,blur=20)); im=sprite(spr); c.drawImageRect(im,skia.Rect.MakeWH(im.width(),im.height()),skia.Rect.MakeXYWH(0,0,w,hh),LIN,P(a=a)); c.drawRRect(rr(0,hh+10,w,hc,27),P((253,253,255),a)); c.drawRRect(rr(1,hh+11,w-2,hc-2,26),P((150,158,184),.55*a,stroke=2)); fs=41 if len(lines)==1 else 32
        for m,l in enumerate(lines): text(c,l,w/2,hh+10+hc/2+fs*.35+(m-(len(lines)-1)/2)*fs*1.22,'700Bold',fs,P((14,16,22),a),'c')
        c.restore()
SPR['h4']=(1124.8,227.5,1253.5,288,'cell')
def side(c,t): calendar(c,t); whatsapp(c,t); clock(c,t); cards(c,t)
