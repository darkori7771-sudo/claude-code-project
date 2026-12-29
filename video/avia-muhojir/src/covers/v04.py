"""4: gold / blue split with speed light, 3D columns, aircraft head-on (reference: Ба праваи тоҷикӣ...)"""
from lib import *
vx,vy=540.,760.; side=sm(-120,120,xx-540+(yy-900)*.05); an=np.arctan2(yy-vy,xx-vx); d=np.hypot(xx-vx,yy-vy)
g_=np.random.default_rng(12); k=np.zeros(2048,np.float32); [k.__setitem__(int(i),v) for i,v in zip(g_.integers(0,2048,190),g_.uniform(.25,1.,190)**2)]; k=gaussian_filter1d(k,1.1,mode='wrap')*2.6+gaussian_filter1d(k,7,mode='wrap')*6; st=np.interp(((an+np.pi)/(2*np.pi)*2048).ravel(),np.arange(2048),k).reshape(H,W); ph=np.interp(((an+np.pi)/(2*np.pi)*2048).ravel(),np.arange(2048),gaussian_filter1d(g_.uniform(0,1,2048),3,mode='wrap')).reshape(H,W); st=st*(.35+.65*(np.sin(d/170.+ph*60)>.0))*sm(180,760,d); st=G(st.astype(np.float32),1.2)
bl=V3(.02,.10,.36)*(1.1-.6*sm(0,1900,yy))[...,None]; gl=V3(.30,.17,.02)*(1.1-.6*sm(0,1900,yy))[...,None]; bg=gl*(1-side[...,None])+bl*side[...,None]; bg=scr(bg,rad(60,900,620,1.4)*V3(1.,.62,.08)*.62); bg=scr(bg,rad(1030,900,620,1.4)*V3(.04,.36,1.)*.72); bg=scr(bg,st[...,None]*(V3(1.,.74,.18)*(1-side[...,None])+V3(.24,.62,1.)*side[...,None])*.85); bg=scr(bg,rad(540,500,330,1.6)*V3(.85,.90,1.)*.42)
def city(c):
    q=np.random.default_rng(3)
    for sd in (0,1):
        x=0 if sd==0 else 620
        for i in range(5): w_=q.integers(70,130); h_=q.integers(260,620); y=820-h_; col=(60,36,8) if sd==0 else (10,40,110); c.drawRect(skia.Rect.MakeXYWH(x,y,w_,h_+200),P(col,.85)); [c.drawRect(skia.Rect.MakeXYWH(x+10+a_*18,y+14+b_*22,9,11),P((255,206,110) if sd==0 else (130,200,255),q.uniform(.1,.8))) for a_ in range(int((w_-20)//18)) for b_ in range(int(h_//22)) if q.random()<.45]; x+=w_+q.integers(-8,18)
bg=over(bg,G(put(bg,lay(city)),3.4),sm(900,560,yy)*.0+(.75*(1-sm(560,860,yy)))); l=obj('front.png',960,540,420,0,con=1.,black=.16); tint=V3(1.12,.92,.56)*(1-side[...,None])+V3(.70,.90,1.22)*side[...,None]; l[...,:3]=np.clip(l[...,:3]*(.45+.55*tint),0,1)*1.; np.minimum(l[...,:3],l[...,3:],out=l[...,:3]); im=drop(bg,l,0,34,20,.55)
im=put(im,lay(lambda c:(flare(c,398,468,80,1.,(255,214,130)),flare(c,682,468,80,1.,(150,205,255)),flare(c,540,440,36,.3,(255,255,255)))))
# lettering columns, drawn flat, then turned in space
def column(fn,quad,w=720,h=1240):
    a=np.zeros((h*2,w*2,4),np.uint8); s=skia.Surface(a,skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType); c=s.getCanvas(); c.scale(2,2); fn(c); s.flushAndSubmit() if hasattr(s,'flushAndSubmit') else None; M=cv2.getPerspectiveTransform(np.float32([[0,0],[2*w,0],[2*w,2*h],[0,2*h]]),np.float32(quad)*SS); q=a.astype(np.float32)/255; q=cv2.GaussianBlur(q,(0,0),1.1 if SS<2 else .6); return np.clip(cv2.warpPerspective(q,M,(W,H),flags=cv2.INTER_CUBIC),0,1)
E1=((176,184,200),(40,44,58)); E2=((206,140,0),(80,46,0)); BX=((120,86,0),(80,50,0))
def box(c,x,y,w_,h_,sd): c.drawRRect(rr(x+8*sd,y+26,w_+8,h_+10,10),blur(P((0,0,0),.6),14)); c.drawRRect(rr(x+16*sd,y+14,w_,h_,8),P((150,104,0))); c.drawRRect(rr(x,y,w_,h_,8),P(Shader=lg((0,y),(0,y+h_),[C((255,226,56)),C((255,190,0))])))
def left(c):
    word(c,'АЗ',20,170,OSW,size_for('АЗ',OSW,300,0,150),WT,E1,20,.8,bw=4); word(c,'ТОҶИКИСТОН',20,360,OSW,size_for('ТОҶИКИСТОН',OSW,680,0,170),YL,E2,20,.8,bw=4); box(c,20,424,190,160,1); word(c,'БА',115,556,OSW,size_for('БА',OSW,140,0,104),BK,BX,3,align='c',sh=0); word(c,'РОССИЯ',246,580,OSW,size_for('РОССИЯ',OSW,454,0,170),WT,E1,20,.8,bw=4)
def right(c):
    word(c,'БИЛЕТ',700,170,OSW,size_for('БИЛЕТ',OSW,560,0,150),WT,E1,20,-.8,bw=4,align='r'); word(c,'БА НАРХИ',700,352,OSW,size_for('БА НАРХИ',OSW,560,0,124),YL,E2,18,-.8,bw=4,align='r'); box(c,112,412,588,188,-1); word(c,'АРЗОН',406,576,OSW,size_for('АРЗОН',OSW,520,0,140),BK,BX,4,align='c',sh=0,bw=3)
def low1(c): word(c,'ЁФТА',30,178,OSW,size_for('ЁФТА',OSW,420,0,132),WT,E1,18,.8,bw=4)
def low2(c): word(c,'МЕДИҲЕМ!',480,176,OSW,size_for('МЕДИҲЕМ!',OSW,470,0,170),WT,E1,18,-.8,bw=4,align='r')
im=put(im,column(left,[(24,604),(516,664),(516,1000),(24,1062)],720,640)); im=put(im,column(right,[(564,664),(1056,604),(1056,1062),(564,1000)],720,640))
im=put(im,column(low1,[(24,1090),(332,1104),(332,1262),(24,1290)],480,240)); im=put(im,column(low2,[(748,1104),(1056,1090),(1056,1290),(748,1262)],500,240))
m=Man(169); f,a,sk=m.place(.575,540,1322,2.6); im=light(im,f,a,sk,R=((.20,.58,1.),1.5),L=((1.,.72,.16),1.5),Tp=((1.,1.,1.),.35),wrap=.14,shade=.55,shc=(1.,1.,1.),bg=bg,halo=((.45,.55,.75),30,.35))
im=im*(1-.55*sm(1640,1920,yy))[...,None]; im=put(im,lay(lambda c: telpill(c,540,1716,.98))); finish(im,sys.argv[1],.25,1.10,.55)
