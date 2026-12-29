"""10: clean magazine cover, giant word behind the head"""
from lib import *
bg=vgrad([(0,(214,232,252)),(420,(240,247,255)),(1000,(255,255,255)),(1920,(206,224,246))]); bg=np.clip(bg-rad(1100,200,700,1.5)*V3(.12,.06,.0)-rad(-40,1200,620,1.5)*V3(.14,.08,.01),0,1); bg=over(bg,np.broadcast_to(V3(.04,.36,.94),(H,W,3)),np.clip((yy-(1150-(xx-540)*.16))*SS*.9+.5,0,1)*.0); n=noise(3,120)*.012; bg=np.clip(bg+n[...,None],0,1)
def back(c):
    c.drawCircle(540,980,520,P(Shader=lg((100,470),(980,1470),[C((70,170,255)),C((8,86,232)),C((4,44,160))],[0,.5,1]))); c.drawCircle(540,980,548,stroke((8,86,232),3,.55)); st=stroke((8,86,232),4,.35); st.setPathEffect(skia.DashPathEffect.Make([.1,16],0)); c.drawCircle(540,980,590,st)
    word(c,'БИЛЕТ',540,614,OSW,size_for('БИЛЕТ',OSW,1000,0,380),((0,(20,104,250)),(.55,(6,70,214)),(1,(4,36,140))),((190,212,244),(150,184,232)),12,.6,align='c',bw=6,sh=.22,shc=(10,50,140))
im=put(bg,lay(back)); im=drop(im,obj('front2.png',10,-400,-400),0,0,1,0.); m=Man(980); f,a,sk=m.place(.72,540,976,2.4); fr=lambda f,sk: f*1.04+.006
im=light(im,f,a,sk,R=((.80,.92,1.),.8),L=((.80,.92,1.),.8),Tp=((1.,1.,1.),.5),wrap=.16,shade=.34,shc=(1.,.8,.5),bg=bg,grade=fr); im=drop(im,obj('side.png' if os.path.exists(S+'/cv/3d/side.png') else 'sunset.png',330,914,764,-14,con=.75,black=.08),-14,34,18,.42,(1.,.75,.35))
def front(c):
    c.save(); tilt(c,-3.,540,1440); plate(c,-60,1334,1200,214,0.1,P_RED,None,lip=((120,0,16),(84,0,12)),lh=16,gloss=.12,sh=.55); word(c,'АРЗОН',540,1516,OSW,size_for('АРЗОН',OSW,900,.03,154),WT,((214,186,194),(96,0,14)),12,.4,.03,align='c',bw=4); c.save(); c.translate(250,1318); p_=P_NAV; plate(c,-190,-52,400,96,48,P_NAV,None,sh=.5,gloss=.15); word(c,'ба нархи',10,16,N87,68,WT,((150,170,214),(0,10,50)),4,align='c'); c.restore()
    plate(c,318,1558,700,92,46,P_WHT,None,lip=((36,140,255),(4,60,190)),lh=10,gloss=0,sh=.45); route(c,'Тоҷикистон','Россия',668,1624,N87,62,600,NV,((150,166,206),(190,202,226)),3,(8,86,232),(150,180,230),sh=0); c.restore()
im=im*(1-.0); fl=sm(1500,1640,yy)[...,None]; im=im*(1-fl)+(V3(.016,.10,.34)*(1.15-.5*sm(1600,1920,yy)[...,None]))*fl; im=put(im,lay(front)); im=put(im,lay(lambda c:(brandmark(c,540,176,52,'c',NAVY,True,0),telpill(c,540,1760,.98)))); finish(im,sys.argv[1],.08,1.08,.18)
