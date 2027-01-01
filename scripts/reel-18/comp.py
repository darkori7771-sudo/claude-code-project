# Compositor: base picture + inserts + subtitles, for any output frame
import sys; sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import os,math,numpy as np,cv2,skia
from base import *
from timeline import *
from gfx import *
from PIL import Image
t_=lambda s:o(s)                                     # source seconds -> output seconds
# ---------------------------------------------------------------- subtitles: (start, end, lines, options) in SOURCE seconds
SUB=[
 (2.72,3.46,[[("як видео карда,","n")]],{}),
 (3.46,4.97,[[("дар ","n"),("Инстаграми худам","a")],[("партофта будам,","n")]],{}),
 (4.97,7.50,[[("ва дар рӯи видео","n")],[("текст ","a"),("нависондагӣ будам,","n")]],{}),
 (7.50,8.42,[[("ки ман ","n"),("бовар дорам,","a"),(" ки","n")]],{}),
 (8.42,10.68,[[("то ","n"),("31 декабри","a")],[("соли 2026","a")]],{}),
 (10.68,12.25,[[("дар муддати ","n"),("якуним сол","a")]],{}),
 (12.30,13.68,[[("мову шумо зиёда аз","n")]],{"y":1545}),
 (13.68,15.20,[[("100 000","A"),(" обуначӣ мешем.","n")]],{"y":1545,"big":1.4}),
 (15.36,16.08,[[("Алҳамдулиллоҳ,","A")]],{"big":1.38}),
 (16.14,16.88,[[("то имрӯза","n")]],{"lift":1}),
 (16.88,18.02,[[("дар муддати ","n"),("якуним сол","n")]],{"lift":1}),
 (18.02,18.56,[[("мову шумо","n")]],{"lift":1,"fact":1}),
 (18.56,20.86,[[("61 000","a"),(" подписчик шудагем.","n")]],{"lift":1,"fact":1}),
 (21.08,23.02,[[("Ин ягон ҷои","n")],[("таърифаш нест,","n")]],{}),
 (23.02,25.66,[[("ва ягон ҷои","n")],[("худрафториаш нест.","n")]],{}),
 (26.72,28.74,[[("ки шумо маро то ҳозира","n")],[("дастгирӣ кардагед.","a")]],{}),
 (28.94,30.37,[[("Ва ман ","n"),("боварӣ дорам,","a"),(" ки","n")]],{}),
 (38.20,39.92,[[("Ман ба ","n"),("дастгирии шумо","a")],[("бовар дорам,","n")]],{}),
 (39.92,41.22,[[("ва бовар дорам, ки","n")]],{}),
 (41.22,42.44,[[("ҳамин видеоро","a")],[("тамошо карда,","n")]],{}),
 (42.44,43.63,[[("дар худи ҳамин видео","n")]],{}),
 (44.94,46.77,[[("подписчик дига ҷамъ мешавад.","n")]],{"y":1552,"size":53}),
 (49.14,50.56,[[("Шумо ҳамин хел","n")],[("дастгирӣ кунед,","a")]],{}),
 (50.56,52.04,[[("ман бошад, ","n")],[("видеои фоиданок","a")]],{}),
 (52.04,53.30,[[("барои мову шумо,","n")]],{}),
 (53.30,54.46,[[("ки фоидааш бирасад,","n")]],{}),
 (54.46,56.05,[[("ҳамин хел видео","n")],[("карда мепартоям.","n")]],{}),
 (56.10,56.86,[[("Ҳар ҷойда бошед,","n")]],{}),
 (56.86,99.0,[[("Худованд","a")],[("нигаҳбонатон бошад.","a")]],{}),
]
FS=60; LH=1.24; SUBY=1492
def sub_out():
    L=[]
    for a,b,l,op in SUB: L.append((t_(a),t_(b) if b<90 else N/FPS+1,l,op))
    return L
SUBO=sub_out()
def draw_sub(cv,t):
    for a,b,lines,op in SUBO:
        if a-1e-6<=t<b:
            if op.get('fact') and not HAVE_IG: continue
            i=(t-a)*FPS; k=float(eo((i+1)/6,3)); e=(b-t)*FPS; out=min(1,(e+.5)/3) if b<N/FPS else 1
            al=min(1,(i+1)/4)*out; big=op.get("big",1.55); yc=op.get("y",1546 if op.get("lift") and HAVE_IG else SUBY); size=op.get("size",56 if op.get("lift") and HAVE_IG else FS)
            H=[size*(big if any(s=="A" for _,s in l) else 1) for l in lines]; tot=sum(H)*LH; y=yc-tot/2
            cv.save(); cv.translate(540,yc); sc=.965+.035*k; cv.scale(sc,sc); cv.translate(-540,-yc+(1-k)*16)
            if k<.9: cv.saveLayer(None,skia.Paint(ImageFilter=skia.ImageFilters.Blur((1-k)*9,(1-k)*9)))
            for l,h in zip(lines,H):
                y+=h*LH; rich(cv,l,540,y-h*LH*.27,"Onest-800",size,big,al,bigfont="Onest-900")
            if k<.9: cv.restore()
            cv.restore()
# ---------------------------------------------------------------- hook: year behind the head
def hook_layer(t):
    if t>START["B"]/FPS-1e-6: return None
    a=np.zeros((H,W,4),np.uint8); s=skia.Surface(a); c=s.getCanvas(); k=1.0; u=t/(START["B"]/FPS)
    text(c,"31 декабри соли",540,262-(1-k)*10,"Onest-800",74,INK,min(1,k*1.3),align="c",shadow=0)
    k2=float(eo((t-t_(1.24))*FPS/11,3)) if t>t_(1.24) else 0.0
    if k2>0: text(c,"2025",540,578+(1-k2)*190-6*u,"Onest-900",420*(1+.03*u),INK,min(1,k2*1.5),track=-.02,align="c",shadow=0)
    return a
N0,N1=START["N"]/FPS,START["P"]/FPS
def ten_layer(t):
    if not (N0<=t<N1): return None
    a=np.zeros((H,W,4),np.uint8); s=skia.Surface(a); c=s.getCanvas(); k=float(eo(((t-t_(43.88))*FPS+1)/8,3)) if t>=t_(43.88) else 0
    if k>0: text(c,"зиёдаи",540,232-(1-k)*10,"Onest-800",70,INK,min(1,k*1.3),align="c",shadow=0)
    k2=float(eo((t-t_(44.42))*FPS/11,3)) if t>t_(44.42) else 0.0; u=(t-N0)/(N1-N0)
    if k2>0: text(c,"10 000",548,464+(1-k2)*170-5*u,"Onest-900",300*(1+.02*u),INK,min(1,k2*1.5),track=-.02,align="c",shadow=0)
    return a
# ---------------------------------------------------------------- photo card
PH=Image.open(R+"src/photo/photo2026.jpg").convert("RGBA"); PW,PHH=PH.size; PIMG=skia.Image.fromarray(np.array(PH)).withDefaultMipmaps()
P_IN=t_(3.42); P_DOCK=t_(7.40); P_ZOOM=t_(12.16); P_OUT=START["F"]/FPS
ST_FULL=(540.,972.,1690/PHH); ST_DOCK=(893.,590.,300/PW); ZS=1.27; ZY=600; ST_ZOOM=(540+(PW/2-898)*ZS,ZY+(PHH/2-1132)*ZS,ZS)
def mixs(A,B,u):
    s=A[2]*(B[2]/A[2])**u; q=(s-A[2])/(B[2]-A[2]) if abs(B[2]-A[2])>1e-6 else u; return (A[0]+(B[0]-A[0])*q,A[1]+(B[1]-A[1])*q,s)
def photo_state(t):
    "centre x,y, scale, rotation, alpha, backdrop amount, behind-head factor"
    if t<P_IN or t>=P_OUT: return None
    if t<P_DOCK:
        k=float(eo((t-P_IN)/.55,4)); g=(t-P_IN)/(P_DOCK-P_IN); x,y,s=ST_FULL; s*=1+.035*g
        return (x,y+(1-k)*1500,s*(.94+.06*k),(1-k)*-5,1.,float(ease((t-P_IN)/.35)),0.)
    F1=(ST_FULL[0],ST_FULL[1],ST_FULL[2]*1.035)
    if t<P_ZOOM:
        k=float(eio((t-P_DOCK)/.62)); x,y,s=mixs(F1,ST_DOCK,k); fl=math.sin((t-P_DOCK)*1.7)*3*k
        return (x,y+fl,s,1.6*k,1.,1-k,float(ease((k-.72)/.28)))
    k=float(eio((t-P_ZOOM)/.70)); D=(ST_DOCK[0],ST_DOCK[1]+math.sin((P_ZOOM-P_DOCK)*1.7)*3,ST_DOCK[2]); Z=(ST_ZOOM[0],ST_ZOOM[1],ZS*(1+.03*max(0,(t-P_ZOOM-.7)/2)))
    Z=(540+(PW/2-898)*Z[2],ZY+(PHH/2-1132)*Z[2],Z[2]); x,y,s=mixs(D,Z,k); return (x,y,s,1.6*(1-k),1.,k,1-float(ease(k/.25)))
def draw_photo(c,t):
    st=photo_state(t)
    if st is None: return
    x,y,s,rot,al,bd,bh=st; w,h=PW*s,PHH*s; r=min(44,w*.07)
    c.save(); c.translate(x,y); c.rotate(rot); rr=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w/2,-h/2,w,h),r,r)
    sh=max(12,min(46,w*.05)); c.drawRRect(rr.makeOffset(0,sh*.55),paint((0,0,0),.55*al,MaskFilter=blurf(sh)))
    c.save(); c.clipRRect(rr,True); c.translate(-w/2,-h/2); c.scale(s,s)
    smp=skia.SamplingOptions(skia.CubicResampler.Mitchell()) if s>1 else skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear)
    c.drawImage(PIMG,0,0,smp,skia.Paint(AntiAlias=True))
    # spotlight on the written text, later on the "+100к" line
    def spot(rect,amt,soft):
        if amt<=0: return
        c.saveLayer(); c.drawRect(skia.Rect.MakeWH(PW,PHH),paint((0,0,0),amt)); p=skia.Paint(AntiAlias=True,BlendMode=skia.BlendMode.kDstOut,MaskFilter=blurf(soft)); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(*rect),30,30),p); c.restore()
    a1=float(ease((t-t_(5.90))/.4))*(1-float(ease((t-P_DOCK)/.3)))
    spot((545,690,1262,1800),.24*a1,30)
    a2=float(ease((t-t_(12.95))/.35)) if t>P_ZOOM else 0
    spot((552,1086,1252,1176),.60*a2,16)
    u=float(eio((t-t_(13.66))/.42)) if t>t_(13.66) else 0
    if u>0:
        pa=skia.Path(); x0_,x1_=604,1226; pa.moveTo(x0_,1172)
        for i in range(1,41):
            q=i/40; pa.lineTo(x0_+(x1_-x0_)*q,1172-5*math.sin(q*math.pi)+2.2*math.sin(q*9))
        m=skia.PathMeasure(pa,False); d=skia.Path(); m.getSegment(0,m.getLength()*u,d,True)
        c.drawPath(d,paint(ACC,1,Style=skia.Paint.kStroke_Style,StrokeWidth=7,StrokeCap=skia.Paint.kRound_Cap))
    c.restore()
    c.drawRRect(rr,paint((255,255,255),.22*al*(1-min(1,max(0,(s-.8)/.3))),Style=skia.Paint.kStroke_Style,StrokeWidth=2)); c.restore()
# ---------------------------------------------------------------- "lift" camera: face up, dark jacket melts into a panel for numbers
LIFTS=[(t_(16.02 if os.path.exists(R+"work/ig_card.png") else 17.62),START["G2"]/FPS),(START["I"]/FPS-.40,START["L"]/FPS)]
LZ,LY=1.05,392.
def lift(t):
    for i,(a,b) in enumerate(LIFTS):
        if a<=t<b: return i,float(eio((t-a)/.60))
    return -1,0.0
def ramp(k):
    "the panel rises from the bottom together with the camera, so it never veils the mouth"
    y0=905+(1-k)*700; r=np.clip((np.arange(H,dtype=np.float32)-y0)/270,0,1); return (r*r*(3-2*r))[:,None,None]
PANEL=np.array([11,13,17],np.float32)/255
# ---------------------------------------------------------------- goal poster (second lift)
def draw_goal(c,t):
    a0=LIFTS[1][0]
    if not (a0<=t<LIFTS[1][1]): return
    def en(src,d=8): 
        v=(t-t_(src))*FPS; return float(eo((v+1)/d,3)) if v>=0 else 0.
    k=en(31.12); 
    if k: text(c,"то 31 декабри соли 2027",540,1172+(1-k)*18,"Onest-800",58,WHITE,k,align="c",shadow=.4)
    k=en(34.20)
    if k: text(c,"мову шумо зиёдаи",540,1244+(1-k)*18,"Onest-800",54,WHITE,k,align="c",shadow=.4)
    k=en(36.14,9)
    if k:
        c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(540,1350),470,[skia.Color(*ACC,int(46*k)),skia.Color(*ACC,0)])))
        c.save(); c.translate(540,1352); z=.86+.14*k; c.scale(z,z); c.translate(-540,-1352); text(c,"100 000",540,1420,"Onest-900",196,ACC,min(1,k*1.4),track=-.02,align="c",shadow=.45); c.restore()
    k=en(37.00)
    if k: text(c,"подписчик мешем.",540,1494+(1-k)*18,"Onest-800",54,WHITE,k,align="c",shadow=.4)
    # progress: what is already real is solid, the goal is only a dashed track
    k=float(eio((t-a0-.55)/.8)); L,Rr,y=150,930,1552
    if k>0:
        w=Rr-L; f=.61
        c.drawRoundRect(skia.Rect.MakeLTRB(L,y-6,L+w*min(1,k*1.4),y+6),6,6,paint((255,255,255),.20))
        c.drawRoundRect(skia.Rect.MakeLTRB(L,y-6,L+w*f*k,y+6),6,6,paint(ACC,1)); 
        c.drawCircle(L+w*f*k,y,13,paint(ACC,1)); c.drawCircle(L+w*f*k,y,6,paint(INK,1))
        g=en(36.14,12)
        if g:
            d=skia.DashPathEffect.Make([16,12],-(t*40)%28); c.drawLine(L+w*f+24,y,L+w*f+24+(w*(1-f)-24)*g,y,paint(ACC,.95,Style=skia.Paint.kStroke_Style,StrokeWidth=6,PathEffect=d)); c.drawCircle(Rr,y,13*g,paint(ACC,g,Style=skia.Paint.kStroke_Style,StrokeWidth=5))
        text(c,"61 000",L+w*f*k,y+52,"Onest-700",36,WHITE,min(1,k*1.2),align="c",shadow=.4)
IG=R+"work/ig_card.png"; HAVE_IG=os.path.exists(IG)
def draw_fact(c,t):
    a0,b0=LIFTS[0]
    if HAVE_IG or not (a0<=t<b0): return
    def en(src,d=8):
        v=(t-t_(src))*FPS; return float(eo((v+1)/d,3)) if v>=0 else 0.
    k=en(18.02)
    if k: text(c,"мову шумо",540,1200+(1-k)*18,"Onest-800",54,WHITE,k,align="c",shadow=.4)
    k=en(18.58,9)
    if k:
        c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(540,1330),470,[skia.Color(*ACC,int(46*k)),skia.Color(*ACC,0)])))
        c.save(); c.translate(540,1330); z=.86+.14*k; c.scale(z,z); c.translate(-540,-1330); text(c,"61 000",540,1398,"Onest-900",210,ACC,min(1,k*1.4),track=-.02,align="c",shadow=.45); c.restore()
    k=en(19.70)
    if k: text(c,"подписчик шудагем.",540,1480+(1-k)*18,"Onest-800",54,WHITE,k,align="c",shadow=.4)
# ---------------------------------------------------------------- real Instagram profile header (no view counters exist in this crop)
if HAVE_IG:
    _ig=Image.open(IG).convert("RGBA"); IW,IH=_ig.size; IIMG=skia.Image.fromarray(np.array(_ig)).withDefaultMipmaps(); CSS=6.0; IOFF=6
def draw_ig(c,t):
    a0,b0=LIFTS[0]
    if not HAVE_IG or not (a0<=t<b0): return
    k=float(eo((t-a0-.33)/.40,3))
    if t-a0-.33<=0: return
    g=(t-a0)/(b0-a0); w0=912; s=w0/IW*(.94+.06*k)*(1+.035*g); w,h=IW*s,IH*s; x,y=540,1279+(1-k)*36; al=min(1,k*1.5)
    c.save(); c.translate(x,y); rr=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w/2,-h/2,w,h),38,38)
    c.drawRRect(rr.makeOffset(0,22),paint((0,0,0),.60*al,MaskFilter=blurf(34))); c.clipRRect(rr,True); c.translate(-w/2,-h/2); c.scale(s,s)
    c.drawImage(IIMG,0,0,skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear),skia.Paint(AntiAlias=True,Alphaf=al))
    u=float(eio((t-t_(18.56))/.38)) if t>t_(18.56) else 0
    if u>0:
        L,T_0,Rr,B=92*CSS,62.5*CSS-IOFF,272*CSS,87*CSS-IOFF; c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(L,T_0,L+(Rr-L)*u,B),5*CSS,5*CSS),skia.Paint(Color=skia.Color(*ACC),AntiAlias=True,BlendMode=skia.BlendMode.kMultiply))
    c.restore()
# ---------------------------------------------------------------- gratitude line, hand-written
G_A,G_B=t_(25.84),t_(26.72)
def draw_thanks(c,t):
    if not(G_A<=t<G_B): return
    out=min(1,((G_B-t)*FPS+.5)/3)
    for tx,sz,x,y,d in (("Ҳазор",188,78,1462,0.),("раҳмати калон",124,76,1564,.20)):
        u=float(eo((t-G_A-d)/.42,2)); w=width(tx,"Caveat-700",sz)
        if t-G_A-d<=0: continue
        c.saveLayer(None,skia.Paint(Alphaf=out)); text(c,tx,x,y,"Caveat-700",sz,ACC,1,shadow=.75)
        e=x-30+(w+130)*u; sh=skia.GradientShader.MakeLinear([skia.Point(e-80,0),skia.Point(e,0)],[skia.ColorBLACK,skia.ColorTRANSPARENT]); c.drawPaint(skia.Paint(Shader=sh,BlendMode=skia.BlendMode.kDstIn)); c.restore()
# ---------------------------------------------------------------- frame assembly
Z,X0,Y0,_,_=crops()
def cam_raw(n):
    t=n/FPS; z,x,y=Z[n],X0[n],Y0[n]; i,k=lift(t)
    if t<START["B"]/FPS:                                  # hook: keep sky above the head for the year
        u=float(eo(t/(START["B"]/FPS),2.2)); z=1.06+.10*u; w,h=1080/z,1920/z; y=4+34*u+.5*(Y0[n]-np.median(Y0[:START["B"]])); x=min(max(x,0),1080-w); y=min(max(y,0),1920-h)
    if N0<=t<N1:                                          # low framing again: room above the head for the number
        q=(t-N0)/(N1-N0); z=1.05+.03*q; w,h=1080/z,1920/z; y=4+10*q+.5*(Y0[n]-np.median(Y0[START["N"]:START["P"]])); x=min(max(x,0),1080-w); y=min(max(y,0),1920-h)
    if k>0:
        zz=z+(LZ-z)*k; yy_=y+(LY+(Y0[n]-np.median(Y0[max(0,n-20):n+20]))*.6-y)*k; x=min(max(x,0),1080-1080/zz); return zz,x,yy_,k,i
    return z,x,y,k,i
TAILF={}
def tail_motion(S):
    if "f" not in TAILF:
        a,_=S.get(1740); a=a.copy(); b,m=S.get(1743); b,m=b.copy(),m.copy(); g=lambda q:cv2.resize((np.clip(q@LUMA,0,1)*255).astype(np.uint8),(W//4,H//4),interpolation=cv2.INTER_AREA)
        fl=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(g(b),g(a),None); fl=cv2.GaussianBlur(fl,(0,0),9)*4/3; TAILF["f"]=cv2.resize(fl,(W,H),interpolation=cv2.INTER_LINEAR); TAILF["i"]=(b,m)
    return TAILF["f"],TAILF["i"]
def source_at(n,S):
    k=n-(NB-1)
    if k<=0: return S.get(OUT[n])
    fl,(b,m)=tail_motion(S); q=sum(.80**j for j in range(1,k+1)); gx_,gy_=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32)); mx,my=gx_+fl[...,0]*q,gy_+fl[...,1]*q
    return cv2.remap(b,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),cv2.remap(m,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
# face lock: at cuts without a zoom change the camera absorbs the jump of the face and then relaxes
_fc=np.load(R+"work/faces.npy")[:,4:14].reshape(-1,5,2).mean(1); LOCK=np.zeros((N,2))
def _clampx(v,z): return min(max(v,0),1080-1080/z)
def cam_at(n):
    z,x,y,k,i=cam_raw(n); x=_clampx(x+LOCK[n,0],z); y=y+LOCK[n,1]
    return z,x,(y if k>.6 else min(max(y,0),1920-1920/z)),k,i
for _t in ("D","G1","I","J","K","O","Q"):
    _n=START[_t]
    def _scr(q): z,x,y,_,_=cam_at(q); p=_fc[OUT[q]]; return np.array([(p[0]-x)*z,(p[1]-y)*z]),z
    (_a,_),(_b,_z)=_scr(_n-1),_scr(_n); _j=(_b-_a)/_z; _m=np.arange(_n,min(N,_n+60)); LOCK[_m]+=_j[None]*np.exp(-((_m-_n)/13.0)**1.5)[:,None]
def compose(n,S):
    t=n/FPS; im,al=source_at(n,S); al=fix_matte(al); fg,al,bg=treat(im,al); A=al[...,None]; cc=fg*A+bg*(1-A); cc=clarity(cc,al)
    z,x,y,k,i=cam_at(n); ps=photo_state(t); full=ps is not None and ps[5]>.999
    c=warp(cc,z,x,y,border=cv2.BORDER_REFLECT_101); c=sharpen(c)*VIG
    hk=hook_layer(t); hk=ten_layer(t) if hk is None else hk; need=(hk is not None) or (ps is not None and ps[6]>0)
    if need: aw=np.clip(warp(al,z,x,y,flag=cv2.INTER_LINEAR),0,1)[...,None]; bgc=warp(bg*(1-A),z,x,y,flag=cv2.INTER_LINEAR)*VIG
    if k>0: r=ramp(k); c=c*(1-r)+PANEL*r
    if hk is not None: g=hk.astype(np.float32)/255; c=c-bgc*g[...,3:]+g[...,:3]*(1-aw)
    if ps is not None:
        bd=ps[5]
        if bd>0:
            s8=cv2.GaussianBlur(cv2.resize(c,(W//8,H//8),interpolation=cv2.INTER_AREA),(0,0),4.5); b=cv2.resize(s8,(W,H),interpolation=cv2.INTER_CUBIC)*.42; c=c*(1-bd)+b*bd
        mv=(0<=t-P_DOCK<.62) or (0<=t-P_ZOOM<.70); ns=7 if mv else 1; lay=np.zeros((H,W,4),np.float32)
        for j in range(ns):
            a=np.zeros((H,W,4),np.uint8); su=skia.Surface(a); tt=min(t+(j/ns-.5*(ns>1))*.6/FPS*1.0,P_OUT-1e-4); draw_photo(su.getCanvas(),max(tt,P_IN)); lay+=a.astype(np.float32)/ns
        if t-P_IN<.5:
            q0,q1=photo_state(max(t-.25/FPS,P_IN)),photo_state(t+.25/FPS); L=int(abs(q1[1]-q0[1]))//2*2+1
            if L>2: lay=cv2.blur(lay,(1,L))
        lay/=255; m=(1-ps[6]*aw) if ps[6]>0 else 1.0; c=c*(1-lay[...,3:]*m)+lay[...,:3]*m
    u=to8(c,n); rgba=np.dstack([u,np.full((H,W),255,np.uint8)]).copy(); s=skia.Surface(rgba); cv=s.getCanvas()
    if EXTRA: EXTRA(cv,t,n)
    draw_ig(cv,t); draw_fact(cv,t); draw_goal(cv,t); draw_thanks(cv,t); draw_sub(cv,t); return rgba[:,:,:3]
EXTRA=None
