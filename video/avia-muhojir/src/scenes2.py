import sys; sys.path.insert(0,'/work/avia/tools')
from scenes import *
# ================================================================== TAKE-OFF
def take(t):
    x=seq('sun',(t-8.04)*30,19).astype(np.float32)/255; r,g,b=x[...,0],x[...,1],x[...,2]; d=np.clip(r-g,0,1); g=g+d*.50; b=b+d*.10; x=np.stack([r,g,b],-1); L=x.mean(-1,keepdims=True); x=x*np.array([.90,.90,1.10])*(.60+.55*L); x=x+np.clip(.55-L,0,1)*np.array([.0,.03,.12]); u=(t-8.17)/.55; im=scale((np.clip(x,0,1)*255).astype(np.uint8),1.10+.10*u,540,700,0,int(60*(1-u))); fr=Fr(vig(im,.5)); c=fr.c; sx,sy=790,480
    c.drawCircle(sx,sy,760,P(BlendMode=skia.BlendMode.kPlus,Shader=rg((sx,sy),760,[C((255,214,140),.62),C((255,150,60),.20),C((255,120,40),0)],[0,.35,1]))); draw3d(c,'take',t)
    f=int(round(t*FPS)); 
    for k in range(4): v=.18+.32*k; c.drawCircle(lerp(sx,250,v*1.3),lerp(sy,1300,v*1.3),30+26*k,P((255,200,120),.05+.02*(k%2),BlendMode=skia.BlendMode.kPlus))
    return fr.a[...,:3]
# ================================================================== MAP
AR={}
def ringpath(cam,p0,deg,n=60):
    e=MS.norm(np.cross([0,0,1.],p0)); q=np.cross(p0,e); a=np.linspace(0,2*np.pi,n); r=math.radians(deg); X=math.cos(r)*p0+math.sin(r)*(np.cos(a)[:,None]*e+np.sin(a)[:,None]*q); Q,z,o=EA.project(cam,X*1.0005,W,H); return Q,o
def pin(c,cam,p0,t,t0,col,deg=1.4,seed=0):
    if t<t0: return
    for k in range(3):
        v=((t-t0)*1.05-k*.33)
        if v<0: continue
        v%=1; Q,o=ringpath(cam,p0,deg*(.25+2.1*v))
        if not o.any(): p=poly(Q); p.close(); c.drawPath(p,stroke(col,5*(1-v)+.6,.85*(1-v)))
    Q,z,o=EA.project(cam,p0[None],W,H); 
    if o[0]: return
    x,y=[float(v) for v in Q[0]]; k=back((t-t0)/.28,2.6); r=15*k; c.drawCircle(x,y,r*4.2,P(BlendMode=skia.BlendMode.kPlus,Shader=rg((x,y),max(r*4.2,.1),[C(col,.8),C(col,0)]))); c.drawCircle(x,y,r,P(col)); c.drawCircle(x,y,r*.48,P(WHITE))
def route(c,cam,a,b,h,u0,u1,col,w,al=1.,dash=True,n=70,phase=0.):
    if u1-u0<.01: return None
    s_=np.linspace(u0,u1,n); X=MS.arc(a,b,s_,h); Q,z,o=EA.project(cam,X,W,H); seg=[]; cur=[]
    for q,oc in zip(Q,o):
        if oc or not(-600<q[0]<1700 and -900<q[1]<2900):
            if len(cur)>1: seg.append(cur)
            cur=[]
        else: cur.append(q)
    if len(cur)>1: seg.append(cur)
    for g in seg:
        p=poly(g); glowline(c,p,w*.8,col,al*.55,.0); s1=stroke(col,w*1.05,.38*al); c.drawPath(p,s1); s2=stroke(mix(col,WHITE,.8),w*.95,al)
        if dash: s2.setPathEffect(skia.DashPathEffect.Make([w*2.2,w*2.4],phase))
        c.drawPath(p,s2)
    return Q[-1],Q[-3],o[-1]
def mapsc(t):
    f=int(cl(round(t*FPS),int(round(MS.T0*FPS)),int(round(MS.T1*FPS)))); im=rd(S+f'/work/globe/frames/{f:04d}.jpg')[:,:,::-1]; fr=Fr(floor_shade(vig(im,.25),.30,1180,1500)); c=fr.c; cam=MS.cam_at(t); A,B=MS.A,MS.B
    k3=ease((t-11.05)/.5)
    pin(c,cam,A,t,8.80,GOLD,1.4+2.4*k3); 
    if t<11.3: pin(c,cam,B,t,9.44,SKY,1.7)
    # shadow of the flight path + routes of both legs
    st=MS.plane_state(min(t,11.05)) if t<11.06 else None
    a1=1-ease((t-11.0)/.45)
    if t>8.92 and a1>0:
        u=st[2] if (st and st[3]==0) else 1.
        s_=np.linspace(0,u,60); Q,z,o=EA.project(cam,MS.norm(MS.arc(A,B,s_,MS.HA))*1.0004,W,H); g=[q for q,oc in zip(Q,o) if not oc]
        if len(g)>2: c.drawPath(poly(g),blur(stroke((0,8,30),9,.40*a1),7))
        route(c,cam,A,B,MS.HA,0,u,SKY,5.4,a1*(1 if t<9.95 else .55),phase=-t*90)
        if t>9.98 and st and st[3]==1: route(c,cam,B,A,MS.HA,0,st[2],GOLD,5.6,a1,phase=-t*110)
        elif t>=11.05: route(c,cam,B,A,MS.HA,0,1,GOLD,5.6,a1)
    # aircraft with ground shadow
    p=pass3d('map',t)
    if p and t<11.09:
        im3=sprite(p)
        if st:
            P0=st[0]; d=-MS.SUN; b=P0@d; q=b*b-(P0@P0-1); 
            if q>0: G=P0+d*(-b-math.sqrt(q)); Q,z,o=EA.project(cam,np.stack([P0,G]),W,H); v=Q[1]-Q[0]; pt=skia.Paint(ColorFilter=skia.ColorFilters.Blend(C((0,6,24)),skia.BlendMode.kSrcIn),ImageFilter=skia.ImageFilters.Blur(5,5)); pt.setAlphaf(.55); c.drawImage(im3,float(v[0]),float(v[1]),skia.SamplingOptions(),pt)
        c.drawImage(im3,0,0)
    # globe: fan of routes
    if t>11.5:
        R=[]
        for j,(la,lo) in enumerate(MS.DEST):
            D=MS.ll(la,lo); w0=math.acos(float(np.clip(A@D,-1,1))); t0=11.72+.045*j; u=ease((t-t0)/.62)
            if u<=0: continue
            col=GOLD if j%3==0 else SKY; h=.02+.13*w0; r=route(c,cam,A,D,h,0,u,col,3.5 if j%3 else 4.1,1.,dash=False)
            if u>=.99: Q,z,o=EA.project(cam,D[None],W,H); (not o[0]) and pin(c,cam,D,t,t0+.60,col,1.6)
            if r and not r[2]:
                s_=(((t-t0)*.75)%1.) if u>=.99 else u; X=MS.arc(A,D,np.array([max(s_-.02,0),min(s_+.001,1)]),h); Q,z,o=EA.project(cam,X,W,H)
                if not o.any(): dx,dy=Q[1]-Q[0]; c.save(); c.translate(float(Q[1][0]),float(Q[1][1])); c.rotate(math.degrees(math.atan2(dy,dx))+90); c.drawPath(K.plane_icon(44),blur(P(col,.9),6)); c.drawPath(K.plane_icon(38),P(WHITE)); c.restore()
        flash(c,.30*math.exp(-((t-ws(36))/.12)**2),GOLD_L,*[float(v) for v in EA.project(cam,A[None],W,H)[0][0]],700)
    return fr.a[...,:3]
# ================================================================== STOCK INSERTS (graded, no readable lettering)
def win(t): u=(t-CUT['win'])/.7; im=seq('win',(t-12.78)*30+1,34); im=brand(im,1.04,.30,1.12,1.,.6); return floor_shade(vig(scale(im,1.03+.10*u,560,800),.30),.62,1130,1420)
BM=(1-sm(668,742,yy))
def girl(t):
    u=(t-CUT['girl'])/.65; im=seq('girl',(t-13.46)*30,25); s=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA); b=cv2.resize(cv2.GaussianBlur(s,(0,0),9.5),(W,H),interpolation=cv2.INTER_CUBIC); s2=cv2.resize(cv2.GaussianBlur(s,(0,0),3.2),(W,H),interpolation=cv2.INTER_CUBIC)
    sx=1-np.exp(-((xx-505)/215)**4)*1.0; bm=np.clip(BM+ (sm(960,1040,yy)*(1-sm(1370,1450,yy)))*np.clip(sx,0,1)*.0,0,1)[...,None]; side=(np.clip(np.abs(xx-505)-235,0,120)/120*(1-sm(1480,1600,yy))*sm(700,760,yy))[...,None]
    x=im*(1-bm)+b*bm; x=x*(1-side)+s2*side; return floor_shade(vig(scale(brand(np.clip(x,0,255).astype(np.uint8),.98,.26,1.06),1.02+.05*u,500,1000),.36),.55,1120,1420)
def man(t): u=(t-CUT['man'])/.72; im=seq('man',(t-24.08)*30,25); im=brand(im,1.0,.36,1.30,1.25,.9); fr=Fr(im); c=fr.c; c.drawRect(skia.Rect.MakeWH(W,H),P(BlendMode=skia.BlendMode.kMultiply,Shader=lg((0,0),(0,1150),[C((74,140,236)),C((190,218,252)),C((255,250,240))],[0,.62,1]))); c.drawRect(skia.Rect.MakeWH(W,H),P(BlendMode=skia.BlendMode.kScreen,Shader=rg((760,1190),820,[C((255,190,96),.55),C((255,170,80),.16),C((255,160,70),0)],[0,.5,1]))); im=fr.a[...,:3]; return floor_shade(vig(scale(im,1.02+.055*u,520,900),.36),.45,1120,1420)
def walk(t): u=(t-CUT['walk'])/.72; im=seq('pass',(t-24.80)*30,25); im=brand(im,.96,.30,1.06,1.1,.8); return floor_shade(vig(scale(im,1.07-.05*u,470,1000),.36),.55,1120,1420)
def cloudsc(t):
    u=(t-CUT['cloud'])/.75; im=seq('cld',(t-26.20)*30+1,36); im=brand(im,.98,.30,1.10,1.,.4); fr=Fr(vig(scale(im,1.02+.05*u,540,960,0,int(-10+50*u)),.28)); c=fr.c; p=pass3d('cloud_w',t)
    if p:
        i3=sprite(p); ox=(W-i3.width())/2; pt=skia.Paint(ColorFilter=skia.ColorFilters.Blend(C((8,34,84)),skia.BlendMode.kSrcIn),ImageFilter=skia.ImageFilters.Blur(15,15)); pt.setAlphaf(.42); c.save(); c.translate(120+30*u,250); c.scale(.80,.80); c.drawImage(i3,60+ox,-90,skia.SamplingOptions(),pt); c.restore(); c.save(); c.translate(-18,-92); c.scale(.93,.93); c.drawImage(i3,ox,0,CUB); c.restore()
    leak(c,t,.22,-1,(255,214,150)); return floor_shade(fr.a[...,:3],.55,1130,1430)
# ================================================================== PHONE
def skyf(k):
    k=cl(k*.5,0,20.99); i=int(k); a=rd(BR+f'sky/{i:03d}.jpg')[:,:,::-1].astype(np.float32); b=rd(BR+f'sky/{i+1:03d}.jpg')[:,:,::-1].astype(np.float32); return a+(b-a)*(k-i)
def sky(k,dark=0.):
    """real cloud horizon re-lit into the brand sky"""
    x=skyf(k)/255; L=x@np.array([.3,.59,.11],np.float32); lo=cv2.resize(cv2.GaussianBlur(cv2.resize(L,(W//8,H//8),interpolation=cv2.INTER_AREA),(0,0),11),(W,H)); D=np.clip(.5+(L-lo)*2.6,0,1); br=cv2.GaussianBlur(x[...,2]-x[...,0],(0,0),1.6); Ls=cv2.GaussianBlur(L,(0,0),1.6)
    # cloud = departure from the clear-sky gradient (colour + brightness), so shaded cloud sides stay cloud
    ry=np.arange(300,830,10); q=lambda a: np.polyval(np.polyfit(ry,[float(np.median(a[r,650:1050])) for r in ry],2),np.arange(H)).astype(np.float32)[:,None]
    d=np.hypot((q(br)-br).clip(0)/.020,(Ls-q(Ls))/.030); cloud=np.maximum(cv2.GaussianBlur(sm(1.3,2.7,d)*sm(610,700,yy),(0,0),1.3),sm(850,935,yy)*np.ones((H,W),np.float32))
    y=yy/H; top=np.array([8,34,98],np.float32); mid=np.array([38,132,236],np.float32); hz=np.array([188,224,255],np.float32); skyc=np.where((y<.36)[...,None],top+(mid-top)*(y/.36)[...,None],mid+(hz-mid)*(np.clip((y-.36)/.14,0,1)**1.7)[...,None])
    lit=np.clip(D*1.15-.10,0,1)[...,None]; dep=sm(820,1900,yy)[...,None]; shc=np.array([122,172,232],np.float32)*(1-dep*.55)+np.array([28,72,160],np.float32)*dep*.55; hic=np.array([255,240,216],np.float32)*(1-dep*.6)+np.array([206,230,255],np.float32)*dep*.6; cc=shc+(hic-shc)*lit; o=skyc*(1-cloud[...,None])+cc*cloud[...,None]; o=o*(1-dark)
    return np.clip(o,0,255).astype(np.uint8)
@functools.lru_cache(4)
def pbg(k): 
    s_=cv2.resize(sky(k),(W//4,H//4),interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(s_,(0,0),7),(W,H),interpolation=cv2.INTER_CUBIC)
HAND=rd(S+'/work/ui/hand.png',-1); HIM=im4(HAND[...,2::-1],HAND[...,3]); HSH=im4(np.zeros_like(HAND[...,:3]),HAND[...,3])
UMASK=UI.mask()
def ui_state(t): 
    pr=bump(t,23.02,23.09,.045); sv=cl((t-23.09)/.72); return dict(open_=cl((t-21.60)/.42),name=cl((t-21.78)/.30),num=cl((t-21.97)/.26),press=pr if t<23.2 else 0.,saved=sv,ring=cl((t-23.10)/.60) if 23.10<t<23.72 else 0.,t=t)
def warpui(u,name,t,sub_=1):
    acc=0
    for j in range(sub_):
        tt=t+(j-(sub_-1)/2)/max(sub_,1)*.5/FPS; q=phone3d.corners(name,tt); M=cv2.getPerspectiveTransform(np.float32([[0,0],[UI.W,0],[UI.W,UI.H],[0,UI.H]]),np.float32(q)); ss=2; z=cv2.warpPerspective(u,np.diag([ss,ss,1.])@M,(W*ss,H*ss),flags=cv2.INTER_AREA); acc=acc+cv2.resize(z,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/sub_
    return acc
def phone_layer(base,name,t,ui,sub_=1):
    p=pass3d(name,t); im=rd(p,-1).astype(np.float32)/65535
    if im.shape[1]!=W: im=cv2.resize(im,(W,H),interpolation=cv2.INTER_CUBIC).clip(0,1)
    a=im[...,3:]; o=base.astype(np.float32)/255; o=o*(1-a)+im[...,2::-1]*a; u=np.dstack([ui[...,:3],UMASK]); z=warpui(u,name,t,sub_)/255; za=z[...,3:]; refl=np.clip(im[...,2::-1]-.010,0,1)*a; o=o*(1-za)+z[...,:3]*za*.985+refl*za*.50; return (np.clip(o,0,1)*255+.5).astype(np.uint8)
PHDY=42   # the phone sits lower, so the words above it stay clear of the Reels header
def btn(t): q=phone3d.corners('phone',t); M=cv2.getPerspectiveTransform(np.float32([[0,0],[UI.W,0],[UI.W,UI.H],[0,UI.H]]),np.float32(q)); v=M@np.array([UI.BTN[0],UI.BTN[1],1.]); return float(v[0]/v[2]),float(v[1]/v[2])
def phone(t):
    k=ease((t-21.46)/.34); bg=pbg(round((t-21.3)/3*20)*2)
    if k<1:
        pl=Plate(min(t,21.9)); fr0=Fr(pl.bg); fr0.c.drawImage(pl.fgim(),0,0); a=fr0.a[...,:3]; s_=cv2.resize(a,(W//4,H//4),interpolation=cv2.INTER_AREA); s_=cv2.GaussianBlur(s_,(0,0),.5+13*k); a=cv2.resize(s_,(W,H),interpolation=cv2.INTER_LINEAR) if k>.04 else a; bg=(a*(1-k)+bg*k).astype(np.uint8)
    fr=Fr(bg); c=fr.c; c.drawCircle(540,1100,900,P(BlendMode=skia.BlendMode.kPlus,Shader=rg((540,1100),900,[C((90,190,255),.45*k),C((60,140,255),.12*k),C(SKY,0)],[0,.5,1])))
    if t>=21.50:
        # contact shadow behind the body
        q=phone3d.corners('phone',t); c.drawPath(skia.Path().addPoly([skia.Point(float(x),float(y)+46) for x,y in q],True),blur(P((2,14,50),.55),60)); u=UI.arr(UI.screen(**ui_state(t))); o=phone_layer(fr.a[...,:3],'phone',t,u,25 if t<21.92 else (15 if t>24.02 else 1)); fr.a[...,:3]=o
    bx,by=btn(t)
    if t>23.08:
        g=bump(t,23.10,23.75,.25); c.drawCircle(bx,by,420,P(BlendMode=skia.BlendMode.kPlus,Shader=rg((bx,by),420,[C((90,255,160),.42*g),C((60,230,130),.12*g),C((60,230,130),0)],[0,.5,1]))); sparkles(c,t,23.16,bx-330,by-300,660,430,20,31,(150,255,190),.7,30)
    # the speaker's own finger taps the button
    if 22.55<t<23.85:
        i=out((t-22.60)/.38,3); o_=inn((t-23.26)/.46,2.2); d=(1-i)+o_; pr=bump(t,23.00,23.10,.05); s_=1.22*(1+.10*d-.035*pr); x=bx+8+d*430-10*pr; y=by+14+d*640-8*pr
        for im,dx,dy,a in((HSH,-26*(1-pr*.7)-20*d,44*(1-pr*.6)+30*d,.42),(HIM,0,0,1.)):
            c.save(); c.translate(x+dx,y+dy); c.rotate(-7+10*d); c.scale(s_,s_); p=skia.Paint(AntiAlias=True); p.setAlphaf(a)
            if a<1: p.setImageFilter(skia.ImageFilters.Blur(15,15))
            c.drawImage(im,-87.9,-45.5,CUB,p); c.restore()
        ripple(c,bx,by,(t-23.05)/.5,WHITE,170,2)
    return shift(fr.a[...,:3],0,PHDY*k) if k>.01 else fr.a[...,:3]
def tick(t):
    im=seq('girl',6+(t-25.5)*20,25); s_=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA); b=cv2.resize(cv2.GaussianBlur(s_,(0,0),11),(W,H),interpolation=cv2.INTER_CUBIC); fr=Fr(vig(brand(b,.80,.25,1.10,1.6,.8),.45)); c=fr.c; g=np.random.default_rng(3)
    for j in range(16): a,b_,d=g.random(3); c.drawCircle(W*a+30*math.sin(t*2+j),H*.75*b_,26+60*d,blur(P(mix((120,200,255),GOLD_L,float(d>.6)),.12+.10*d,BlendMode=skia.BlendMode.kPlus),5))
    q=phone3d.corners('phone2',t); c.drawPath(skia.Path().addPoly([skia.Point(float(x)-30,float(y)+60) for x,y in q],True),blur(P((1,8,34),.6),64)); u=UI.arr(UI.screen(open_=1,t=t,ticket=True)); return floor_shade(phone_layer(fr.a[...,:3],'phone2',t,u),.74,1120,1400)
# ================================================================== END CARD
def endc(t):
    t=t-.10; k=(t-36.6)/2.1*40; fr=Fr(vig(scale(sky(k),1.10-.05*ease((t-36.7)/2.2),540,900),.30)); c=fr.c; c.drawCircle(820,820,760,P(BlendMode=skia.BlendMode.kPlus,Shader=rg((820,820),760,[C((255,216,150),.40),C((255,190,110),.11),C((255,170,90),0)],[0,.4,1]))); draw3d(c,'end',t) if t<1127.5/30 else fly(c,'end',t,1127,1.,.22,wide=True)
    a=ease((t-37.02)/.30); m=skia.Matrix(); y=1100+(1-out((t-36.98)/.5))*150; m.setTranslate(518,y); s_=lerp(.93,1,out((t-36.98)/.5)); m.preScale(s_,s_); w,h=932,520
    if a>0:
        glass(fr,-w/2,-h/2,w,h,72,m,a,tint=(9,40,118),ta=.66,gl=.60*a,bl=30); c.save(); c.concat(m); 
        for j,ch in enumerate(NAME): pass
        fs=119; tw=width(NAME,'Mont-XB',fs); x=-tw/2; full=0
        q=t-37.06; u=out(q/.34); gx=lg((0,-150),(0,-60),[C(WHITE),C((190,226,255))]); by=-62+(1-u)*46
        text(c,NAME,0,by+10,'Mont-XB',fs,blur(P((2,14,60),.55*u),14)); text(c,NAME,0,by,'Mont-XB',fs,blur(P(SKY,.55*u),22)); pp=P(WHITE,u); pp.setShader(lg((0,by-90),(0,by),[C(WHITE,u),C((196,228,255),u)])); text(c,NAME,0,by,'Mont-XB',fs,pp)
        # route under the name with a small aircraft
        v=ease((t-37.22)/.55); p=skia.Path(); p.moveTo(-392,6); p.quadTo(0,-28,392,2); glowline(c,K.trim(p,0,v),5.5,GOLD,a); 
        if 0<v: me=skia.PathMeasure(p,False); pos,tan=me.getPosTan(me.getLength()*min(v,.999)); c.save(); c.translate(pos.x(),pos.y()); c.rotate(math.degrees(math.atan2(tan.y(),tan.x()))+90); c.drawPath(K.plane_icon(64),blur(P(GOLD,.9*a),8)); c.drawPath(K.plane_icon(58),P(WHITE,a)); c.restore()
        sheen(c,-w/2,-h/2,w,h,72,(t-37.62)/.75,.42); c.restore()
    return fr
def end_front(fr,t):
    c=fr.c; q=t-.10; e=ease((q-37.0)/.5); vapour(c,0,40-34*(q-37),1700,1.0,.72*e); vapour(c,1,1080+26*(q-37),1740,1.05,.70*e); vapour(c,2,540,1930,1.5,.70*e); numcard2(fr,t,None); sparkles(c,q,37.5,60,790,960,570,16,44,GOLD,1.1,24,(70,905,1010,1318))
# ================================================================== EDIT
SC=[('spk',0,spk),('take',CUT['take'],take),('map',CUT['map'],mapsc),('win',CUT['win'],win),('girl',CUT['girl'],girl),('spk',CUT['spkB'],spk),('phone',CUT['phone'],phone),('man',CUT['man'],man),('walk',CUT['walk'],walk),('tick',CUT['tick'],tick),('cloud',CUT['cloud'],cloudsc),('spk',CUT['spkC'],spk),('end',CUT['end'],None)]
TR={'take':('up',.24),'map':('cloud',.25),'win':('zoom',.26),'girl':('left',.22),'spkB':('right',.20),'phone':(None,0),'man':('zoom',.24),'walk':('left',.18),'tick':('zoom',.18),'cloud':('cloud',.22),'spkC':('cloud',.26),'end':('cloud',.46)}
CK=['0','take','map','win','girl','spkB','phone','man','walk','tick','cloud','spkC','end']
def scene(j,t):
    if SC[j][0]=='end': fr=endc(t); end_front(fr,t); return fr.a[...,:3]
    return SC[j][2](t)
def move(im,kind,p,enter):
    """p 0..1 through the transition half; directional blur + travel"""
    if kind in('left','right'):
        s_=-1 if kind=='left' else 1; d=(1-out(p,2.6))*-s_ if enter else inn(p,2.6)*s_; return hblur(shift(im,d*620,0),1+abs(d)*330)
    if kind=='up': d=-(1-out(p,2.6)) if enter else inn(p,2.6); return vblur(shift(im,0,d*760),1+abs(d)*380)
    if kind=='zoom': d=(1-out(p,2.4)) if enter else inn(p,2.2); return zblur(scale(im,1+.38*d if not enter else 1+.26*d,540,900),.24*d,8)
    return im
def base(t):
    j=max(i for i,s_ in enumerate(SC) if t>=s_[1]-1e-6); n=j+1
    for q,ent in((j,True),(n,False)):
        if 0<q<len(SC):
            kind,d=TR[CK[q]]; tc=SC[q][1]
            if kind and abs(t-tc)<d/2+1e-6:
                if kind=='cloud':
                    fr=Fr(scene(j,t)); cloudwipe(fr.c,(t-tc+d/2)/d,seed=q,dr=(0,1) if q==2 else ((.4,-1) if q!=12 else (0,-1))); return fr.a[...,:3]
                p=(t-tc)/(d/2) if ent else (t-tc+d/2)/(d/2); im=move(scene(j,t).copy(),kind,cl(p),ent)
                if kind=='zoom': fr=Fr(im); flash(fr.c,.16*(1-p if ent else p),WHITE,540,820,1400); im=fr.a[...,:3]
                return im
    return scene(j,t)
def cushion(c,t):
    """soft dark pad under the words on bright shots"""
    a=0.
    if a>.01: c.drawRRect(rr(-140,1300,W+280,250,110),blur(P((3,12,40),a),95))
GR=np.random.default_rng(5).normal(0,1,(6,H//1,W,1)).astype(np.float32)
def frame(i):
    t=i/FPS; fr=Fr(base(t)); c=fr.c
    if t>=1.02: cushion(c,t); subs(c,t)
    if 36.86<=t<CUT['end']+.24: 
        if t<CUT['end']: numcard2(fr,t,None)
        elif abs(t-CUT['end'])<.24: numcard2(fr,t,None)
    x=fr.a[...,:3].astype(np.float32); L=(x@np.array([.3,.59,.11],np.float32))[...,None]/255; g=GR[i%6]; g=np.roll(g,((i*37)%H,(i*61)%W),(0,1)); x=x+g*(1.5*(1-abs(L-.45)*1.2)); 
    if t>T.END-.10: x*=1.
    return np.clip(x+.5,0,255).astype(np.uint8)
if __name__=='__main__':
    fs=[int(round(float(q)*30)) if '.' in q else int(q) for q in sys.argv[2].split(',')]; k=float(sys.argv[3]) if len(sys.argv)>3 else .36; r=[]
    for f in fs:
        try: im=frame(f)
        except FileNotFoundError as e: print('missing',f,e); im=np.zeros((H,W,3),np.uint8)
        im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)[:,:,::-1].copy(); cv2.putText(im,f'{f} {f/30:.2f}',(6,18),0,.5,(0,255,255),1); r.append(im)
    n=int(sys.argv[4]) if len(sys.argv)>4 else 6
    while len(r)%n: r.append(np.zeros_like(r[0]))
    cv2.imwrite(sys.argv[1],np.vstack([np.hstack(r[a:a+n]) for a in range(0,len(r),n)]),[cv2.IMWRITE_JPEG_QUALITY,91])
