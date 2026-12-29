"""8: the whole cover is a boarding pass, the speaker steps out of its photo"""
from lib import *
bg=vgrad([(0,(0,86,112)),(500,(0,158,172)),(1050,(0,186,190)),(1920,(0,62,88))]); bg=scr(bg,rad(540,980,720,1.7)*V3(.10,.55,.55)*.55); bg=scr(bg,rays(540,980,21,16,5,22,100,420,1500)*V3(.55,1.,.98)*.22); bg=scr(bg,rad(1060,1880,560,1.5)*V3(1.,.42,.04)*.55); bg=scr(bg,rad(20,60,480,1.5)*V3(1.,.62,.2)*.30)
def patt(c):
    for j in range(16):
        for i in range(9): c.save(); c.translate(i*140+(j%2)*70-20,j*130+20); c.rotate(45); c.drawPath(plane_icon(54),P(WHITE,.055)); c.restore()
bg=put(bg,lay(patt)); ANG=-4.; OX,OY=540.,1128.; Wt,Ht=872.,1024.; PT,PB=-376.,128.
def tk(c):
    p=skia.Path(); p.addRRect(rr(-Wt/2,-Ht/2,Wt,Ht,46)); q=skia.Path()
    for x in (-Wt/2,Wt/2): q.addCircle(x,PB+34,30)
    return skia.Op(p,q,skia.PathOp.kDifference_PathOp)
def body(c):
    c.save(); c.translate(OX,OY); c.rotate(ANG); p=tk(c); c.save(); c.translate(-10,40); c.drawPath(p,blur(P((0,20,34),.75),34)); c.restore(); c.save(); c.translate(-6,12); c.drawPath(p,P((176,206,214))); c.restore(); c.drawPath(p,P(Shader=lg((0,-Ht/2),(0,Ht/2),[C((255,255,255)),C((238,246,250))]))); c.save(); c.clipPath(p,True)
    c.drawRect(skia.Rect.MakeLTRB(-Wt/2,-Ht/2,Wt/2,PT),P(Shader=lg((-Wt/2,0),(Wt/2,0),[C((4,46,84)),C((8,84,120))]))); c.drawRect(skia.Rect.MakeLTRB(-Wt/2,PT,Wt/2,PB),P(Shader=lg((0,PT),(0,PB),[C((255,188,40)),C((255,120,0))])))
    c.save(); c.clipRect(skia.Rect.MakeLTRB(-Wt/2,PT,Wt/2,PB)); 
    for i in range(24): an=i*15; c.save(); c.translate(0,-120); c.rotate(an); w_=skia.Path(); w_.moveTo(0,0); w_.lineTo(-62,900); w_.lineTo(62,900); w_.close(); c.drawPath(w_,P(WHITE,.13)); c.restore()
    c.drawCircle(0,-130,330,P(BlendMode=PLUS,Shader=rg((0,-130),330,[C((255,240,190),.55),C((255,220,120),0)]))); c.restore(); c.restore()
    brandmark(c,-Wt/2+30,-Ht/2+70,33,'l'); c.save(); c.translate(Wt/2-72,-Ht/2+68); c.drawPath(plane_icon(74),P(WHITE,.9)); c.restore()
    st=stroke((150,182,194),6); st.setPathEffect(skia.DashPathEffect.Make([1,17],0)); c.drawLine(-Wt/2+46,PB+34,Wt/2-46,PB+34,st); NV_=(6,40,78); gy=(110,140,156)
    text(c,'АЗ',-392,PB+92,MX,30,P(gy),'l',1); text(c,'БА',392,PB+92,MX,30,P(gy),'r',1); z=size_for('ТОҶИКИСТОН',MB,430,0,60); text(c,'ТОҶИКИСТОН',-394,PB+152,MB,z,P(NV_),'l',-.5); text(c,'РОССИЯ',392,PB+152,MB,z,P(NV_),'r',-.5); c.save(); c.translate(86,PB+134); c.rotate(90); c.drawPath(plane_icon(62),P((255,120,0))); c.restore()
    c.drawLine(-392,PB+184,392,PB+184,stroke((206,222,230),3)); text(c,'НАРХ',-392,PB+226,MX,30,P(gy),'l',1); word(c,'АРЗОН',-394,PB+296,MB,76,((0,(255,150,20)),(1,(244,84,0))),((190,70,0),(140,40,0)),3,sh=.2,shc=(120,50,0)); text(c,'ЗАНГ ЗАНЕД',392,PB+226,MX,30,P(gy),'r',1); text(c,PHONE,392,PB+286,MB,size_for(PHONE,MB,420),P(NV_),'r'); g_=np.random.default_rng(12); x=-392
    while x<388: b_=float(g_.choice([3,3,5,7,9])); c.drawRect(skia.Rect.MakeXYWH(x,PB+322,b_,34),P(NV_,.92)); x+=b_+float(g_.choice([3,4,5,7]))
    c.restore()
im=put(bg,lay(body)); m=Man(1035); a0=math.radians(ANG); ex,ey=34.,-122.; f,a,sk=m.place(.545,OX+ex*math.cos(a0)-ey*math.sin(a0),OY+ex*math.sin(a0)+ey*math.cos(a0),1.5)
ly=-(xx-OX)*math.sin(a0)+(yy-OY)*math.cos(a0); lx=(xx-OX)*math.cos(a0)+(yy-OY)*math.sin(a0); clip=np.clip((PB-ly)*SS+.5,0,1)*np.clip((Wt/2-np.abs(lx))*SS+.5,0,1); a=a*clip; sk=sk*clip
sh=shift(G(a,16),-14,20)*(1-a)*np.clip((PB-ly)*SS+.5,0,1)*np.clip((Wt/2-np.abs(lx))*SS+.5,0,1); im=im*(1-(sh*.42)[...,None]*V3(.55,.85,1.)); im=light(im,f,a,sk,R=((1.,.86,.56),1.0),L=((1.,.80,.46),1.0),Tp=((1.,.95,.8),.4),wrap=.12,shade=0.,bg=bg)
def head(c):
    c.save(); tilt(c,-3.); t='АВИАБИЛЕТ'; word(c,t,540,372,MB,size_for(t,MB,930,-.01,112),WT,((120,190,196),(0,60,78)),14,.4,-.01,align='c',shc=(0,30,40)); plate(c,150,404,780,130,36,((0,(255,176,30)),(.5,(255,132,0)),(1,(236,84,0))),[(0,(255,244,200)),(.5,(255,190,80)),(1,(255,236,190))],4.5,glow=(255,140,20),ga=.55,gs=22); row(c,[('ба нархи',N87,84,{}),('АРЗОН',N87,100,{})],540,504,660,26,edge=((230,180,140),(120,40,0)),ex=7,shc=(90,30,0)); flare(c,300,405,56,.8,(255,220,150)); c.restore()
im=put(im,lay(head)); im=drop(im,obj('sunset.png',330,890,1772,6,con=.7,tint=(1.04,1.04,1.06)),-10,24,14,.4); finish(im,sys.argv[1],.22,1.08,.4)
