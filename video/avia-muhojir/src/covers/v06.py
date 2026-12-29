"""6: dark tech blue, hologram board, metal headline low left, speaker on the right (reference: Сабаби дар РЕЕСТР...)"""
from lib import *
bg=vgrad([(0,(3,8,24)),(700,(6,20,56)),(1300,(4,12,36)),(1920,(2,5,16))]); bg=scr(bg,rad(800,760,560,1.5)*V3(.10,.42,1.)*.85); bg=scr(bg,rad(800,700,230,1.5)*V3(.75,.88,1.)*.55); bg=scr(bg,rad(60,1250,460,1.5)*V3(.02,.28,.85)*.5); bg=scr(bg,rays(800,740,14,30,6,60,140,360,760)*V3(.36,.66,1.)*.32)
def board(c):
    c.drawRRect(rr(0,0,900,820,26),P(Shader=lg((0,0),(900,820),[C((30,120,255),.34),C((8,40,130),.42),C((4,20,70),.55)],[0,.5,1]))); st=stroke((120,210,255),5,.95); c.drawRRect(rr(0,0,900,820,26),blur(stroke((40,150,255),16,.8),12)); c.drawRRect(rr(0,0,900,820,26),st); c.drawRect(skia.Rect.MakeXYWH(0,0,900,96),P((40,140,255),.35)); [c.drawCircle(38+i*34,48,10,P((160,220,255),.9)) for i in range(3)]
    c.save(); c.translate(120,176); c.rotate(45); c.drawPath(plane_icon(110),blur(P((60,180,255),.9),14)); c.drawPath(plane_icon(104),P((190,234,255))); c.restore(); t='АВИАБИЛЕТ'; z=size_for(t,OSW,346,.02,110); b,_=blob(t,OSW,z,.02*z); c.drawTextBlob(b,196,212,blur(P((20,130,255),1.),22)); c.drawTextBlob(b,196,212,blur(P((90,200,255),1.),7)); c.drawTextBlob(b,196,212,P((210,242,255)))
    for i,(a_,b_) in enumerate((('ТОҶИКИСТОН','РОССИЯ'),('РОССИЯ','ТОҶИКИСТОН'),('ТОҶИКИСТОН','ҲАМАИ ДАВЛАТҲО'))):
        y=300+i*158; c.drawRRect(rr(36,y,828,128,18),P((90,180,255),.20)); c.drawRRect(rr(36,y,828,128,18),stroke((120,210,255),2.5,.7)); z=min(size_for(a_,N62,238,0,42),size_for(b_,N62,238,0,42)); text(c,a_,54,y+80,N62,z,P((226,244,255)),'l'); w1=width(a_,N62,z); c.save(); c.translate(54+w1+34,y+66); c.rotate(90); c.drawPath(plane_icon(46),P((90,200,255))); c.restore(); text(c,b_,54+w1+68,y+80,N62,z,P((255,214,90)),'l'); c.drawCircle(800,y+64,34,P((30,200,120),.95)); c.drawPath(check_path(800,y+64,30),stroke(WHITE,8))
a_=np.zeros((1700,1840,4),np.uint8); s_=skia.Surface(a_,skia.kRGBA_8888_ColorType,skia.kPremul_AlphaType); c=s_.getCanvas(); c.scale(2,2); c.translate(10,14); board(c); s_.flushAndSubmit() if hasattr(s_,'flushAndSubmit') else None
M=cv2.getPerspectiveTransform(np.float32([[0,0],[1840,0],[1840,1700],[0,1700]]),np.float32([(-24,300),(740,372),(700,930),(0,1010)])*SS); L=np.clip(cv2.warpPerspective(cv2.GaussianBlur(a_.astype(np.float32)/255,(0,0),1.),M,(W,H),flags=cv2.INTER_CUBIC),0,1); im=put(scr(bg,G(L[...,:3],22)*.6),L)
def ring(c,x,y,r,a=1.): c.drawCircle(x,y,r,blur(stroke((40,140,255),r*.16,a),r*.14)); c.drawCircle(x,y,r,P((20,90,220),.35*a)); c.drawCircle(x,y,r,stroke((120,210,255),r*.07,a)); c.drawPath(check_path(x,y,r*.95),blur(stroke((90,180,255),r*.24,.8*a),8)); c.drawPath(check_path(x,y,r*.95),stroke(WHITE,r*.18,a))
im=put(im,G(lay(lambda c:(ring(c,1000,330,60,.8),ring(c,560,300,34,.5))),1.6)); m=Man(1061); f,a,sk=m.place(.77,772,742,2.2); cold=lambda f,sk: f*V3(.98,.99,1.03)
im=light(im,f,a,sk,R=((.45,.72,1.),1.35),L=((.40,.70,1.),1.35),Tp=((.8,.92,1.),.45),wrap=.18,shade=.30,shc=(1,1,1),bg=bg,grade=cold,halo=((.30,.60,1.),34,.75))
fl=sm(1090,1500,yy)[...,None]; im=im*(1-fl*.93)+V3(.010,.035,.110)*fl*.93; im=scr(im,rad(380,1420,520,1.6,1,1.5)*V3(.02,.22,.70)*.55)
ICE=[(0,(255,255,255)),(.35,(226,238,250)),(.62,(150,176,206)),(1,(232,244,255))]
def skew(c,x,y,w_,h_,cols,al=1.,edge=(255,255,255)): p=skia.Path(); k=h_*.16; p.addPoly([skia.Point(*q) for q in ((x+k,y),(x+w_+k,y),(x+w_-k*.2,y+h_),(x-k*.2,y+h_))],True); c.save(); c.translate(6,14); c.drawPath(p,blur(P((0,0,0),.7),14)); c.restore(); c.drawPath(p,P(Shader=lg((x,y),(x,y+h_),[C(q[1],al) for q in cols],[q[0] for q in cols]))); c.drawPath(p,stroke(edge,2.4,.65))
def head(c):
    c.save(); tilt(c,-5.,400,1400); skew(c,40,1140,590,104,P_RED,1.,(255,150,150)); word(c,'БИЛЕТ ДАРКОР?',342,1218,'cv_firai',size_for('БИЛЕТ ДАРКОР?','cv_firai',530,0,66),WT,((200,186,192),(70,0,10)),6,align='c'); word(c,'АРЗОН',48,1444,'cv_firai',size_for('АРЗОН','cv_firai',760,0,190),ICE,((96,126,164),(8,24,58)),18,.6,shc=(0,0,0),glow=(30,130,255))
    skew(c,40,1468,700,112,((0,(14,30,74)),(1,(4,10,34))),.92,(120,200,255)); word(c,'ЁФТА МЕДИҲЕМ',398,1552,'cv_firai',size_for('ЁФТА МЕДИҲЕМ','cv_firai',640,0,74),YL,((190,130,0),(60,34,0)),7,align='c'); skew(c,330,1592,690,94,P_BLU,1.,(160,215,255)); route(c,'ТОҶИКИСТОН','РОССИЯ',690,1660,'cv_firai',62,620,WT,((180,196,226),(0,14,70)),5)
    flare(c,420,1356,84,.9,(90,180,255)); flare(c,770,1590,56,.8,(120,190,255)); c.restore()
hl=lay(head); im=put(im,hl); g=np.random.default_rng(9)
def cracks(c):
    for _ in range(16):
        x,y=g.uniform(60,800),g.uniform(1236,1450); an=g.uniform(0,6.28); p=skia.Path(); p.moveTo(x,y)
        for _ in range(g.integers(4,9)): an+=g.normal(0,.6); x+=math.cos(an)*g.uniform(8,24); y+=math.sin(an)*g.uniform(8,24); p.lineTo(x,y)
        c.drawPath(p,stroke((30,48,78),g.uniform(1.,2.6),.75,False))
ck=lay(cracks); wm=((hl[...,3]>.98)&(hl[...,2]>hl[...,0]-.02)&(hl[...,0]>.56)&(yy>1180)&(yy<1500))[...,None].astype(np.float32); im=im*(1-ck[...,3:]*wm)+ck[...,:3]*wm; im=im*(1-.05*np.clip(noise(31,.9,1.4)+noise(32,14.,22.)*.6,0,2.4)[...,None]*wm)
im=np.clip(im+lay(lambda c: sparks(c,54,11,(0,1080,200,1700)))[...,:3]*(1-np.clip(G(sk,10)*3,0,1)*(yy<1130))[...,None],0,1); fg=G(lay(lambda c:(goldticket(c,170,1846,470,-24,((236,244,255),(196,216,244),(140,170,214)),((20,80,190),(8,40,120)),(20,60,140),.8),goldticket(c,900,1850,460,16,sh=.8))),5.); im=put(im,fg,.96); im=put(im,lay(lambda c: brandmark(c,540,172,50,'c'))); finish(im,sys.argv[1],.30,1.08,.6,.10)
