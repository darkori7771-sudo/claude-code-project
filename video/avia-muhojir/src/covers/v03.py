"""3: blue / amber studio, office desk, black-gold plate (reference: РЕЕСТР чхел заявления партоем?)"""
from lib import *
u=(xx/1080.)[...,None]; wall=V3(.03,.33,.92)*np.clip(1-u*1.75,0,1)**1.1+V3(.58,.62,.80)*np.exp(-((u-.52)/.26)**2)+V3(.98,.66,.30)*np.clip(u*1.75-.80,0,1)**1.15; wall=wall*(1.05-.50*sm(300,1700,yy))[...,None]*(.72+.28*sm(0,500,yy))[...,None]; bg=np.clip(wall,0,1).astype(np.float32)
bg=scr(bg,rad(90,1050,420,1.4)*V3(.05,.45,1.)*.55); bg=scr(bg,rad(1010,1000,360,1.4)*V3(1.,.62,.20)*.5)
def shelf(c):
    for y in (1000,1290): c.drawRect(skia.Rect.MakeXYWH(826,y,300,26),P((46,40,48))); c.drawRect(skia.Rect.MakeXYWH(826,y+26,300,9),P((255,214,120))); c.drawRect(skia.Rect.MakeXYWH(826,y+35,300,80),P(Shader=lg((0,y+35),(0,y+115),[C((255,190,90),.75),C((255,170,70),0)])))
    c.drawRect(skia.Rect.MakeXYWH(826,760,22,900),P((40,36,46))); g=(966,905); c.drawCircle(*g,82,P(Shader=rg((940,875),130,[C((120,200,255)),C((30,110,220)),C((8,40,110))],[0,.55,1]))); 
    for q in ((930,880,40,24),(990,930,34,20),(970,860,26,14),(1000,890,18,24)): c.drawOval(skia.Rect.MakeXYWH(*q),P((90,190,110),.9))
    c.drawRect(skia.Rect.MakeXYWH(958,984,16,16),P((190,150,60)))
    for i,(w_,h_,cl) in enumerate(((26,150,(200,60,50)),(22,170,(40,90,180)),(30,140,(230,190,70)),(24,160,(60,60,80)),(28,146,(210,210,220)))): c.drawRect(skia.Rect.MakeXYWH(866+i*34,1290-h_,w_,h_),P(cl))
    g_=np.random.default_rng(2); c.drawRRect(rr(60,1440,150,190,20),P((232,236,244)))
    for i in range(20): an=math.radians(-90+(i-9.5)*8.5); L=g_.uniform(300,520); x,y=135,1450; p=skia.Path(); ex,ey=x+math.cos(an)*L,y+math.sin(an)*L+abs(i-9.5)*13; mx,my=x+math.cos(an)*L*.55,y+math.sin(an)*L*.72; p.moveTo(x-7,y); p.quadTo(mx-26,my,ex,ey); p.quadTo(mx+26,my,x+7,y); c.drawPath(p,P((20+g_.integers(30),110+g_.integers(70),80+g_.integers(50))))
bg=G(put(bg,lay(shelf)),7.); bg=bokeh(bg,10,6,[(.4,.75,1.),(1.,.8,.45)],(0,1080,760,1500),(18,50),(.05,.16),4.)
GB=[(0,(255,244,170)),(.25,(255,190,40)),(.55,(255,240,170)),(1,(236,140,10))]
def head(c):
    c.save(); c.translate(0,18); tilt(c,-4.); plate(c,56,250,968,214,38,P_BLK,GB,6.5,glow=(255,170,30),ga=.55,gs=26,gloss=.10)
    c.save(); c.clipRRect(rr(64,258,952,198,32),True); [c.drawCircle(64+i*13+(j%2)*6.5,262+j*11,1.5,P((120,140,200),.35)) for i in range(75) for j in range(19)]; c.restore()
    word(c,'БИЛЕТ',540,424,RUB,size_for('БИЛЕТ',RUB,840,.01,146),GD,((226,132,8),(120,56,0)),17,.55,.01,align='c',rim=2.5)
    plate(c,36,476,1008,138,34,P_BLU,[(0,(190,225,255)),(.5,(30,110,255)),(1,(140,200,255))],4.,glow=(0,90,255),ga=.8,gs=26); row(c,[('чхел',N87,106,{}),('АРЗОН',N87,122,{})],540,574,820,34,edge=((170,186,220),(0,14,70)),ex=8)
    plate(c,236,608,608,134,34,P_RED,[(0,(255,200,190)),(.5,(255,60,60)),(1,(255,170,150))],4.,glow=(255,30,30),ga=.6,gs=22); word(c,'ёбем?',540,704,N87,130,WT,((210,190,196),(84,0,12)),9,align='c')
    flare(c,300,252,70,.95,(255,200,90)); flare(c,880,464,56,.8,(255,190,80)); flare(c,470,612,50,.7,(90,180,255)); flare(c,660,738,46,.6,(255,190,120)); c.restore()
im=put(bg,lay(head)); m=Man(843); f,a,sk=m.place(.56,540,1130,2.6)
im=light(im,f,a,sk,R=((1.,.74,.38),1.0),L=((.22,.60,1.),1.15),Tp=((.8,.9,1.),.25),wrap=.18,shade=.42,bg=bg)
# desk
dy=1636.; t=np.clip((yy-dy)/(1920-dy),0,1); gr=noise(7,2.2,150)*.5+noise(8,.9,80)*.35; wood=V3(.86,.62,.38)*(1+.07*gr)[...,None]*(.72+.42*t)[...,None]; wood=scr(wood,rad(120,dy+40,420,1.5,1,1.6)*V3(.05,.35,.9)*.35); wood=scr(wood,rad(980,dy+60,420,1.5,1,1.6)*V3(1.,.7,.3)*.25); refl=cv2.flip(im,0); refl=shift(refl,0,2*dy-1920); refl=G(refl,9.); wood=wood*(1-.22*(1-t))[...,None]+refl*(.22*(1-t))[...,None]; im=im*(1-(sm(dy-46,dy,yy)*(yy<dy)*.45)[...,None]); im=over(im,np.clip(wood,0,1),np.clip((yy-dy)*SS+.5,0,1)); im=scr(im,(np.exp(-np.abs(yy-dy-1.5)/1.8)*.5)[...,None])
def desk(c):
    # brass name plate of the office
    x,y,w_,h_=270,1668,540,112; c.drawOval(skia.Rect.MakeXYWH(x-10,y+h_-8,w_+20,34),blur(P((20,8,0),.7),12)); p=skia.Path(); p.addPoly([skia.Point(*q) for q in ((x+26,y),(x+w_-26,y),(x+w_,y+h_),(x,y+h_))],True); c.drawPath(p,P(Shader=lg((x,y),(x,y+h_),[C((22,60,160)),C((8,26,84))]))); st=stroke(GOLD,5); st.setShader(lg((x,y),(x+w_,y+h_),[C(q[1]) for q in GB],[q[0] for q in GB])); c.drawPath(p,st); brandmark(c,540,y+76,54,'c')
    c.save(); c.translate(940,1800); c.scale(1,.62); goldticket(c,0,0,330,-14); c.restore(); c.save(); c.translate(905,1842); c.scale(1,.62); goldticket(c,0,0,330,8,((255,255,255),(226,240,255),(170,206,246)),((36,130,240),(10,70,190)),(20,70,160)); c.restore()
im=put(im,lay(desk)); l=obj('front2.png' if os.path.exists(S+'/cv/3d/front2.png') else 'front.png',300,168,1640,0)
def stand(c): c.drawOval(skia.Rect.MakeXYWH(92,1806,150,34),blur(P((20,8,0),.7),9)); c.drawOval(skia.Rect.MakeXYWH(98,1786,140,36),P(Shader=lg((98,0),(238,0),[C((90,98,112)),C((236,240,248)),C((110,118,134))]))); c.drawRRect(rr(163,1660,10,142,5),P(Shader=lg((163,0),(173,0),[C((120,128,140)),C((246,248,252)),C((120,128,140))])))
im=put(im,lay(stand)); im=drop(im,l,6,30,14,.30); finish(im,sys.argv[1],.22,1.08,.5)
