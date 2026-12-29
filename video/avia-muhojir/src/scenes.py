import sys; sys.path.insert(0,'/work/avia/tools')
from comp import *
import mapscene as MS, ui_phone as UI, tickets as TK, earth as EA
def brand(rgb,exp=1.,con=.22,sat=1.04,cool=1.,warm=1.):
    x=rgb.astype(np.float32)/255*exp; L=(x@np.array([.3,.59,.11],np.float32))[...,None]; x=L+(x-L)*sat; x=np.clip(x,0,1); s=x*x*(3-2*x); x=x*(1-con)+s*con; lo=np.clip(1-L/.5,0,1); hi=np.clip((L-.55)/.45,0,1); x=x+lo*np.array([-.012,.004,.042],np.float32)*cool+hi*np.array([.022,.008,-.020],np.float32)*warm
    return (np.clip(x,0,1)*255+.5).astype(np.uint8)
def vig(rgb,a=.34):
    v=((xx-540)/760)**2+((yy-900)/1250)**2; return np.clip(rgb.astype(np.float32)*(1-a*sm(.35,1.6,v))[...,None]+.5,0,255).astype(np.uint8)
def floor_shade(rgb,a=.34,y0=1080,y1=1560): return np.clip(rgb.astype(np.float32)*(1-a*sm(y0,y1,yy))[...,None]+.5,0,255).astype(np.uint8)
def seq(n,i,mx): return rd(BR+f'{n}/{int(cl(i,0,mx)):03d}.jpg')[:,:,::-1]
# ================================================================== HOOK
def trail(c,path,t0,t1,w0=7.,a=1.,col=SKY,zr=3.,n=80,head=None,tail=1.5):
    if t1-t0<.02: return
    head=t1 if head is None else head
    ts=np.linspace(t0,t1,n); X=path.pos(ts); Q=path.proj(X); z=X[:,2]
    for m,q,b in((5.2,.34,15),(2.3,.6,5),(1.,1.,0)):
        lay=skia.Paint(BlendMode=skia.BlendMode.kPlus); lay.setAlphaf(cl(a)*q)
        if b: lay.setImageFilter(skia.ImageFilters.Blur(b,b))
        c.saveLayer(None,lay)
        for k in range(n-1):
            f=cl(1-(head-ts[k])/tail)**.8; s_=stroke(col if m>1 else mix(col,WHITE,.75),max(.8,w0*m*(zr/z[k])**.75*(.35+.65*f)),f,cap=True); s_.setBlendMode(skia.BlendMode.kSrc); c.drawLine(*[float(v) for v in Q[k]],*[float(v) for v in Q[k+1]],s_)
        c.restore()
HK=shots.SH['hook']; TS=.60       # path time where the jet goes behind the head
def hook_back(c,t):
    if t<TS-.02 or t>2.5: return
    fade=1-ease((t-1.55)/.75); trail(c,HK,TS,min(t-.05,1.62),9,fade,head=min(t,1.62)); 
    if t<=1.60: draw3d(c,'hook',t)
def hook_line(c,t):
    if t<2.5: trail(c,HK,-.08,min(t-.075,TS+.01),9,1-ease((t-1.50)/.75),head=min(t,1.62))
def hook_jet(c,t):
    if t<TS: draw3d(c,'hook',t)
# ================================================================== TICKETS + BOARD (scene 2)
def tick_one(c,t):
    if not 3.66<t<5.42: return
    k=spring(t-3.70,1.15,5.2); e=ease((t-4.86)/.34); ex=ease((t-5.02)/.28); im=TK.ticket_surface(0)
    x=lerp(lerp(1420,914,k),512,ex); y=lerp(lerp(1560,640,k)+10*math.sin(t*2.6),1330,e); s=lerp(.375,.15,e); yaw=lerp(-190,-18,k)+6*math.sin(t*1.9)+ex*108; card3d(c,im,x,y,s,yaw,lerp(20,5,k)+3*math.sin(t*1.5),lerp(42,6,k)-6*e+ex*70,1-ease((t-5.24)/.08),gloss=(t-3.95)/1.05 if 3.95<t<5.0 else None)
def tick_fan(c,t):
    if not 6.64<t<8.42: return
    ex=inn((t-7.92)/.40,2.2)
    for j,(v,tw,ang,dx) in enumerate(((1,ws(16),-10,-44),(2,ws(17),11,46),(0,ws(18),0,0))):
        q=t-(tw-.06)
        if q<=0: continue
        k=spring(q,1.35,6.); x=lerp(1330,936+dx*k,min(1,k)); y=lerp(1250,640+abs(dx)*.22,k)+8*math.sin(t*2.3+j); pop=1+.05*math.exp(-((t-we(18))/.12)**2)*(v==0)
        card3d(c,TK.ticket_surface(v),x+ex*620,y-ex*1300,.298*pop,lerp(-120,-13,k)+4*math.sin(t*1.7+j)-ex*40,6,lerp(40,ang,k)-ex*30,1,gloss=(t-7.36)/.7 if v==0 and 7.36<t<8.06 else None)
BX,BY,BW,BH=512,1332,936,174; CW,CG=71,7; NAME='Avia Muhojir'
def _settle():
    a,b=ws(12),ws(13); r=[]; 
    for j,ch in enumerate(NAME): r.append(a+.02+.045*j if j<4 else (None if ch==' ' else b+.0+.047*(j-5)))
    return r
SET=_settle()
def flap(c,x,y,w,h,A,B,u):
    """one split-flap cell, u: flip progress 0..1 from A to B"""
    def half(ch,top,sy=1.,dark=0.):
        c.save(); c.translate(x+w/2,y+h/2); c.scale(1,max(sy,.001)); c.clipRect(skia.Rect.MakeLTRB(-w/2-1,-h/2-1 if top else 0,w/2+1,0 if top else h/2+1),True)
        c.drawRRect(rr(-w/2,-h/2,w,h,11),P(Shader=lg((0,-h/2),(0,h/2),[C((46,78,142)),C((22,44,96)),C((15,31,74)),C((24,48,102))],[0,.49,.51,1]))); c.drawRRect(rr(-w/2+1,-h/2+1,w-2,h-2,10),stroke((150,196,255),1.6,.40))
        if ch.strip():
            fs=h*.74; text(c,ch,0,h*.265,'Mont-XB',fs,blur(P(SKY,.55),9)); text(c,ch,0,h*.265,'Mont-XB',fs,P(WHITE))
        if dark>0: c.drawRect(skia.Rect.MakeLTRB(-w/2,-h/2,w/2,h/2),P((2,6,20),dark))
        c.restore()
    half(B,True); half(A,False)
    if u<.5: half(A,True,math.cos(u*math.pi),u*1.1)
    else: half(B,False,-math.cos(u*math.pi),(1-u)*1.1)
    c.drawRect(skia.Rect.MakeXYWH(x,y+h/2-1.2,w,2.4),P((3,8,24),.85)); c.drawRect(skia.Rect.MakeXYWH(x-3,y+h/2-7,5,14),P((40,64,122),.9)); c.drawRect(skia.Rect.MakeXYWH(x+w-2,y+h/2-7,5,14),P((40,64,122),.9))
def board(fr,t):
    if not 5.20<t<8.24: return
    k=back((t-5.22)/.34,1.5); e=inn((t-7.96)/.24,2); c=fr.c; m=skia.Matrix(); cy=BY+e*300; m.setTranslate(BX,cy); m.preScale(max(.02,lerp(.10,1,k)),lerp(.35,1,cl(k)))
    rot=(1-out((t-5.22)/.5))*10; m.preRotate(-rot*.25); al=cl(k*1.4)*(1-e); gl=.45+.55*math.exp(-((t-6.06)/.22)**2)+.10*math.sin(t*4); glass(fr,-BW/2,-BH/2,BW,BH,44,m,al,gl=gl*al,ta=.50); c.save(); c.concat(m); 
    if al<1: lp=skia.Paint(); lp.setAlphaf(al); c.saveLayer(None,lp)
    n=len(NAME); tot=n*CW+(n-1)*CG-30; x=-tot/2; FD=.078
    for j,ch in enumerate(NAME):
        if ch==' ': x+=CW+CG-30; continue
        ts=SET[j]; q=(t-(ts-3*FD))/FD
        if q<0: A=B=' ';u=0.
        elif q<3: f=int(q); u=q-f; A=' '; B=ch if f==2 else ' '
        else: A=B=ch; u=0.
        flap(c,x,-59,CW,118,A,B,u); x+=CW+CG
    if al<1: c.restore()
    sheen(c,-BW/2,-BH/2,BW,BH,44,(t-6.08)/.62,.55); sheen(c,-BW/2,-BH/2,BW,BH,44,(t-7.2)/.62,.35); c.restore(); sparkles(c,t,6.02,BX-BW/2,BY-BH/2-30,BW,BH+60,16,3,SKY_L,1.0,22,(BX-BW/2+20,BY-66,BX+BW/2-20,BY+66))
def card_plane(c,t):
    p=shots.SH['card']; c.save(); c.translate(52*bump(t,6.02,7.05,.30),0)   # keep the wing off the cheek
    if 5.45<t<8.2: trail(c,p,5.40,min(t-.07,7.45),6.5,1-ease((t-6.75)/.7),SKY,3.4)
    if t<7.45: draw3d(c,'card',t)
    c.restore()
# ================================================================== PHONE NUMBER CARDS
def numrow(c,cx,cy,fs,al=1.,col=((255,255,255),(214,234,255)),icon=(SKY_L,(20,116,232)),ring=0.,t=0.,isz=1.,font='Mont-XB'):
    """icon + full number, centred"""
    w=width(PHONE,font,fs); r=fs*.60*isz; gap=fs*.34; tot=2*r+gap+w; x=cx-tot/2; ix=x+r
    for k in range(3):
        v=(ring*1.5-k*.33)%1 if ring>0 else 0
        if ring>0 and v>0: c.drawCircle(ix,cy,r+r*.75*v,stroke(icon[0],5*(1-v)+.5,.8*(1-v)*al*min(1,ring*4)))
    c.drawCircle(ix,cy+6,r,blur(P(icon[1],.6*al),14)); c.drawCircle(ix,cy,r,P(Shader=lg((ix,cy-r),(ix,cy+r),[C(icon[0],al),C(icon[1],al)]))); c.drawCircle(ix,cy,r-1.5,stroke(WHITE,3,.55*al)); c.save(); c.translate(ix,cy); c.rotate(12*math.sin(t*46)*(1 if (t*1.6)%1<.42 else 0)); c.drawPath(K.phone_icon(r*1.02),P(WHITE if icon[0]!=GOLD_L else NAVY,al)); c.restore()
    tx=x+2*r+gap; by=cy+fs*.355; text(c,PHONE,tx,by+5,font,fs,blur(P((2,8,26),.55*al),7),'l'); text(c,PHONE,tx,by,font,fs,P(Shader=lg((0,by-fs*.75),(0,by),[C(col[0],al),C(col[1],al)])),'l'); return tx,by,w
def under(c,t,t0,x0,x1,y,col=(SKY,GOLD),src=((-80,980),(20,1190))):
    """flight route sweeps in and turns into the underline of the number"""
    if t<t0: return
    p=skia.Path(); p.moveTo(*src[0]); p.cubicTo(src[1][0],src[1][1],x0-130,y,x0,y); p.lineTo(x1,y); m=skia.PathMeasure(p,False); L=m.getLength(); L0=L-(x1-x0); u=ease((t-t0)/.62); hd=L*u; tl_=max(0,min(L0,L0*ease((t-t0-.26)/.46)))
    if hd>tl_+2:
        q=skia.Path(); m.getSegment(tl_,hd,q,True); 
        for w_,a,b in((22,.35,14),(12,.6,5)): s_=stroke(col[0],w_,a); s_.setBlendMode(skia.BlendMode.kPlus); blur(s_,b); c.drawPath(q,s_)
        s_=stroke(WHITE,6.5); s_.setShader(lg((x0,0),(x1,0),[C(mix(col[0],WHITE,.35)),C(mix(col[1],WHITE,.1))])); c.drawPath(q,s_)
    if u<1 or t<t0+.95:
        pos,tan=m.getPosTan(min(hd,L-.1)); e=out((t-t0-.60)/.42,2) if t>t0+.60 else 0; px,py=pos.x()+e*230,pos.y()-e*170; an=math.degrees(math.atan2(tan.y(),tan.x()))+90-34*e; a=1-ease((e-.35)/.6); c.save(); c.translate(px,py); c.rotate(an); c.drawPath(K.plane_icon(74),blur(P(SKY,.9*a),10)); c.drawPath(K.plane_icon(66),P(WHITE,a)); c.restore()
    v=((t-t0-.8)/1.5)%1
    if t>t0+.8: xs=x0+(x1-x0)*v; c.drawLine(max(x0,xs-70),y,min(x1,xs+70),y,P(BlendMode=skia.BlendMode.kPlus,Style=skia.Paint.kStroke_Style,StrokeWidth=7,Shader=lg((xs-70,0),(xs+70,0),[C(WHITE,0),C(WHITE,.9),C(WHITE,0)])))
def numcard1(fr,t,pl):
    T0=14.56
    if not T0-.02<t<19.12: return
    c=fr.c; tip=pl.pt(806,1530); ripple(c,tip[0],tip[1],(t-T0)/.62,SKY,230); q=t-T0
    if q<=0: return
    k=spring(q,1.75,8.6); e=inn((t-18.84)/.26,2); mv=out(q/.30,3); cx,cy=lerp(tip[0],512,mv),lerp(tip[1],1334,mv)+e*260; s_=max(.04,lerp(.08,1,k)); m=skia.Matrix(); m.setTranslate(cx,cy); m.preScale(s_,s_*(1-.25*e)); m.preRotate(8*(1-out(q/.4))); al=cl(q/.05)*(1-e); w,h=944,176; gl=.35+.65*math.exp(-q*3.2)+.45*bump(t,15.40,15.60,.2); glass(fr,-w/2,-h/2,w,h,50,m,al,gl=gl*al,ta=.46); c.save(); c.concat(m); tx,by,tw=numrow(c,0,-10,85,al,ring=cl(q*1.2) if t<17.2 else max(0,1-(t-17.2)),t=t); sheen(c,-w/2,-h/2,w,h,50,(t-15.02)/.60,.5); c.restore()
    if al>.99: under(c,t,14.90,512+tx,512+tx+tw,1334+58)
    elif e>0: pass
    if q<.5: sparkles(c,t,T0,cx-440,cy-130,880,260,16,5,SKY_L,.35,24,(0,cy-86,1080,cy+86))
# ================================================================== SPEAKER
def rays(c,x,y,a,rot=0.,col=GOLD_L,R=1100,n=18):
    if a<=0: return
    g=np.random.default_rng(4); c.save(); c.translate(x,y); c.rotate(rot); p=skia.Path()
    for k in range(n): th=2*math.pi*(k+g.random()*.6)/n; d=.018+.05*g.random(); p.moveTo(0,0); p.lineTo(math.cos(th-d)*R,math.sin(th-d)*R); p.lineTo(math.cos(th+d)*R,math.sin(th+d)*R); p.close()
    c.drawPath(p,blur(P(BlendMode=skia.BlendMode.kPlus,Shader=rg((0,0),R,[C(col,.60*a),C(col,.16*a),C(col,0)],[0,.45,1])),9)); c.restore()
def bubble(fr,t):
    """comment bubble pictogram, dots only"""
    t0=ws(100)-.05
    if not t0<t<35.62: return
    c=fr.c; k=back((t-t0)/.30,2.0); e=inn((t-35.40)/.2); m=skia.Matrix(); m.setTranslate(884,742+8*math.sin(t*3)); m.preScale(max(.01,k)*(1-e),max(.01,k)*(1-e)); m.preRotate(-5+3*math.sin(t*2)); p=skia.Path(); p.addRRect(rr(-130,-96,260,180,64)); q=skia.Path(); q.moveTo(-70,60); q.quadTo(-84,120,-118,138); q.quadTo(-46,136,-10,76); q.close(); p=skia.Op(p,q,skia.PathOp.kUnion_PathOp)
    c.save(); c.concat(m); c.drawPath(p,blur(P((2,8,28),.5),22)); c.drawPath(p,P(Shader=lg((0,-96),(0,130),[C((120,206,255)),C((22,112,232))]))); c.drawPath(p,stroke(WHITE,4,.7)); c.drawRRect(rr(-112,-82,224,64,40),P(Shader=lg((0,-82),(0,-18),[C(WHITE,.38),C(WHITE,0)])))
    for j in range(3): u=(t*2.1-j*.16)%1; d=14*math.sin(math.pi*cl(u*2)) if u<.5 else 0; c.drawCircle(-58+58*j,-6-d,19,P(WHITE))
    c.restore()
def numcard2(fr,t,pl=None,hold=False):
    T0=33.30
    if t<T0-.02: return
    c=fr.c; q=t-T0; tip=pl.pt(786,1512) if pl else (786,1400)
    if q<.7: ripple(c,tip[0],tip[1],q/.62,GOLD,260)
    if q<=0: return
    # morph towards the end card
    g=ease((t-36.92)/.50); k=spring(q,1.55,7.8); mv=out(q/.32,3); cx=lerp(lerp(tip[0],512,mv),518,g); cy=lerp(lerp(tip[1],1318,mv),1218,g); s_=max(.04,lerp(.08,1,k)); m=skia.Matrix(); m.setTranslate(cx,cy); m.preScale(s_,s_); m.preRotate(-9*(1-out(q/.42))); al=cl(q/.05); w,h=lerp(956,884,g),lerp(182,170,g); beat=.10*bump(t,ws(95),we(95)+.25,.1)+.06*math.exp(-((t-we(98))/.12)**2)
    gl=.55+.45*math.exp(-q*2.4)+beat*3+.12*math.sin(t*5); glass(fr,-w/2,-h/2,w,h,lerp(54,60,g),m,al*(1-.0*g),tint=(8,24,72),ta=lerp(.56,.90,g),gl=gl*(1-.30*g),gc=GOLD,edge=GOLD_L); c.save(); c.concat(m); numrow(c,0,0,lerp(86,82,g),al,((255,255,255),(255,236,190)),(GOLD_L,(250,176,24)),cl(q*1.4) if t<36.7 else .001,t); sheen(c,-w/2,-h/2,w,h,54,(t-33.80)/.55,.6); sheen(c,-w/2,-h/2,w,h,54,(t-35.72)/.55,.5); c.restore()
    if q<1.0: sparkles(c,t,T0+.02,cx-470,cy-140,940,280,20,9,GOLD,.55,28,(0,cy-92,1080,cy+92))
def gpose(t): k=spring(t-30.40,1.05,5.0); e=inn((t-32.62)/.34,2); return k,e,lerp(1400,918,k)+e*420,lerp(900,640,k)+9*math.sin(t*2.4)-e*1100
def goldglow(c,t):
    """light of the gold ticket falls on the background only, behind the speaker"""
    if t>ws(90)-.05 and t<33: k,e,x,y=gpose(t); a=bump(t,ws(90),we(91)+.35,.18); c.drawCircle(x,y,430,P(BlendMode=skia.BlendMode.kPlus,Shader=rg((x,y),430,[C(GOLD,.50*a),C(GOLD,.14*a),C(GOLD,0)],[0,.5,1])))
def goldticket(fr,t):
    if not 30.36<t<32.98: return
    c=fr.c; k,e,x,y=gpose(t); pop=1+.07*bump(t,ws(90),we(91)+.1,.16)
    card3d(c,TK.ticket_surface(2),x,y,.360*pop,lerp(210,-17,k)+8*math.sin(t*1.8)-e*50,6+3*math.sin(t*1.4),lerp(-30,7,k)+e*20,1,gloss=((t-ws(90))/.8 if ws(90)<t<ws(90)+.8 else None)); sparkles(c,t,ws(90),x-170,y-300,340,600,16,12,GOLD,.8,30)
def noticket(c,t):
    """«билет даркор набошад»: the pass turns grey and drops out of frame"""
    t0=ws(58)-.06
    if not t0<t<21.95: return
    k=spring(t-t0,1.25,5.6); g=ease((t-ws(60)+.02)/.22); f=inn((t-21.30)/.42,2.2); im=TK.ticket_surface(0); x=lerp(1400,946,k)+f*70; y=lerp(980,650,k)+8*math.sin(t*2.6)+f*1500
    if g>0: lp=skia.Paint(); m=[0]*20; w=[.30*g,.59*g,.11*g]; 
    if g>0:
        q=.60*g; M=[1-g+.30*g,.59*g,.11*g,0,-.10*g, .30*g,1-g+.59*g,.11*g,0,-.08*g, .30*g,.59*g,1-g+.11*g,0,-.02*g, 0,0,0,1-.12*g,0]; lp=skia.Paint(ColorFilter=skia.ColorFilters.Matrix(M)); c.saveLayer(None,lp)
    card3d(c,im,x,y,.345,lerp(170,-16,k)+6*math.sin(t*1.9)+f*60,5,lerp(36,6,k)-f*46,1.); 
    if g>0: c.restore()
def calendar(c,t):
    """«ягон руз»: a day gets picked in a calendar made of dots, then becomes a ticket"""
    t0=ws(79)-.10; t1=ws(82)-.10
    if not t0<t<29.35: return
    k=back((t-t0)/.34,1.9); e=ease((t-t1)/.24); x,y=904,660+8*math.sin(t*2.5)
    if e<1:
        c.save(); c.translate(x,y); c.concat(homog(260,280,quad3d(260,280,0,0,max(.02,k)*1.02,-16+6*math.sin(t*2)+e*95,6,-4))); c.drawRRect(rr(6,24,248,272,46),blur(P((2,8,28),.5),24)); c.drawRRect(rr(0,0,260,280,46),P(Shader=lg((0,0),(120,280),[C(WHITE),C((214,232,255))]))); c.save(); c.clipRRect(rr(0,0,260,280,46),True); c.drawRect(skia.Rect.MakeWH(260,78),P(Shader=lg((0,0),(260,78),[C((70,176,255)),C((14,92,214))]))); c.restore()
        for q in(70,190): c.drawRRect(rr(q-9,-20,18,52,9),P(Shader=lg((q-9,0),(q+9,0),[C((214,226,244)),C((140,162,200))])))
        pk=ease((t-ws(80))/.16)
        for r_ in range(4):
            for q in range(5):
                hit=(r_==2 and q==3); cx,cy=38+46*q,112+42*r_; c.drawCircle(cx,cy,11 if not hit else 11+8*pk,P(mix((172,194,226),GOLD,pk if hit else 0)))
                if hit and pk>0: c.drawCircle(cx,cy,24+4*math.sin(t*9),stroke(GOLD,5,.75*pk)); c.drawPath(check_path_(cx,cy,17*pk),stroke(NAVY,4.5,pk))
        c.restore()
    if e>.35: q=back((t-t1-.09)/.34,1.6); f=inn((t-28.98)/.34,2.2); card3d(c,TK.ticket_surface(1),914+f*380,650+8*math.sin(t*2.5)-f*700,.345*(.7+.3*q),lerp(-95,-16,cl(q))+5*math.sin(t*1.8),5,lerp(-10,6,cl(q))+f*24,1.,gloss=(t-28.3)/.6 if 28.3<t<28.9 else None)
check_path_=K.check_path
def goldspark(c,t):
    if 16.0<t<17.6: sparkles(c,t,ws(47),110,1426,800,170,18,8,GOLD,.9,20,(60,1452,960,1568))
def spk(t):
    pl=Plate(t); fr=Fr(pl.bg); c=fr.c
    if t<2.5: hook_back(c,t)
    if 29.0<t<33.1:
        bp=shots.SH['back']; trail(c,bp,29.2,min(t-.62,32.9),7,.85*(1-ease((t-32.4)/.6)),SKY,6.); fly(c,'back',t,930,1.,b=1.2,wide=True)
    if t>33.2: a=.55*ease((t-33.25)/.4)+.35*bump(t,35.66,36.9,.3); c.drawCircle(470,760,880,P(BlendMode=skia.BlendMode.kPlus,Shader=rg((470,760),880,[C((60,150,255),.34*a),C((40,110,230),.14*a),C((40,110,230),0)],[0,.5,1])))
    if 33.28<t<34.0: tp_=pl.pt(786,1512); q=t-33.30; rays(c,tp_[0],tp_[1]-260,1.15*(1-ease(q/.68)),q*40,R=1500)
    if 30.3<t<33: goldglow(c,t)
    c.drawImage(pl.fgim(),0,0)
    if t<.40: fr.a[...,:3]=zblur(fr.a[...,:3].copy(),.075*(1-out(t/.38,2.2)),9)
    if t<2.5: hook_line(c,t)
    if t<1.02:
        T_=[k for k,p in enumerate(T.P) if p['t0']-.02<=t<p['t1']]; [phrase(c,t,k) for k in T_]
    if t<1.02:
        hook_jet(c,t)
        if .40<=t<TS: c.save(); c.clipPath(pl.headclip(),True); c.drawImage(pl.fgim(),0,0); c.restore()   # the wing passes behind the head
    if 1.95<t<2.42:   # the route line underlines the word (below the baseline, never through the letters)
        w_=layout(2)[-1]; u=(t-ws(6)-.05)/.24; zx,zy=ZONE['kin']; y=zy+w_['y']+31; x0,x1=zx+w_['x']-w_['w']/2-4,zx+w_['x']+w_['w']/2+4; p=skia.Path(); p.moveTo(x0,y+5); p.quadTo((x0+x1)/2,y-7,x1,y-2); a=1-ease((t-2.27)/.07); u>0 and glowline(c,K.trim(p,0,out(u)),6,SKY,a)
    if 5.3<t<8.3:
        card_plane(c,t)
        if t>5.95: c.save(); c.clipPath(poly([(0,0),(W,0),(W,935),(650,935),(596,1125),(0,1125)]),True); c.drawImage(pl.fgim(),0,0); c.restore()   # the aircraft passes behind the head, never over the face
    if t<9: tick_one(c,t); board(fr,t); tick_fan(c,t)
    if 14.5<t<19.2: 
        numcard1(fr,t,pl); h=pl.hand()
        if h is not None and t<14.86: c.drawImage(h,0,0)
        goldspark(c,t)
    if 20.3<t<22: noticket(c,t)
    if 27.1<t<29.4: calendar(c,t)
    if 30.3<t<33: goldticket(fr,t)
    if 33.2<t: 
        if t<36.86: numcard2(fr,t,pl)
        h=pl.hand()
        if h is not None and t<33.62: c.drawImage(h,0,0)
        bubble(fr,t)
        if t>35.6: sparkles(c,t,35.70,70,1424,890,200,18,21,GOLD,1.1,22,(50,1438,980,1604))
    leak(c,t,.16*bump(t,28.95,30.2,.4),1,(90,180,255)); return fr.a[...,:3]
