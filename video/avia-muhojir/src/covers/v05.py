"""5: cinematic night take-off, grunge gold headline (reference: Ҳатто кӯдаконро ГРАНИЦА...)"""
from lib import *
HZ=1236.; sky=vgrad([(0,(3,5,12)),(520,(8,13,28)),(960,(22,30,54)),(1120,(70,54,60)),(HZ-16,(214,120,48)),(HZ,(255,176,92)),(1920,(10,10,14))]); sky=scr(sky,rad(820,HZ-10,420,1.3,.7,1.8)*V3(1.,.52,.14)*.75); r=cloudmap(1.2,760,HZ-120,3.,.3); sky=np.clip(sky*(1+(r-1)[...,None]*V3(.5,.42,.4)*sm(500,1000,yy)[...,None]),0,1)
gd=np.clip((yy-HZ)/(1920-HZ),0,1); gr=V3(.045,.045,.055)*(1.2-.5*gd)[...,None]*(1+.10*noise(4,1.1,20)[...,None]); vx=760.; depth=1/np.maximum(gd,.004); gr=gr+V3(1.,.50,.16)*(np.exp(-((xx-820)/(120+560*gd))**2)*np.exp(-gd*3.2)*.55)[...,None]; bg=over(sky,gr,(yy>HZ).astype(np.float32))
def lights(c):
    for sd,cl in ((-1,(255,214,140)),(1,(255,214,140))):
        for i in range(17): t=(i+1)/17.; y=HZ+4+(1920-HZ)*t**2.4; x=vx+sd*(6+650*t**2.4); r_=1.6+15*t**1.9; c.drawCircle(x,y,r_*4.2,P(BlendMode=PLUS,Shader=rg((x,y),r_*4.2,[C(cl,.9),C((255,150,50),.25),C((255,140,40),0)],[0,.3,1]))); c.drawCircle(x,y,r_*.8,P((255,250,235)))
    for i in range(12): t=(i+1)/12.; y=HZ+4+(1920-HZ)*t**2.4; w_=1+11*t**2; c.drawRRect(rr(vx-w_/2,y,w_,3+40*t**2.4,2),P((250,250,255),.75))
    g_=np.random.default_rng(6)
    for i in range(120): x=g_.uniform(0,1080); y=HZ-g_.uniform(0,34)*g_.uniform(0,1); r_=g_.uniform(1.2,4.2); cl=((255,190,100),(255,230,180),(120,190,255),(255,120,70))[g_.integers(4)]; c.drawCircle(x,y,r_*2.4,P(BlendMode=PLUS,Shader=rg((x,y),r_*2.4,[C(cl,.8),C(cl,0)])))
bg=G(np.clip(bg+lay(lights)[...,:3],0,1),2.2); bg=bokeh(bg,18,8,[(1.,.68,.30),(1.,.82,.5),(.4,.65,1.)],(0,1080,1040,1360),(10,40),(.08,.32),2.6)
l=obj('below.png',610,770,985,0,con=.35,black=.02); im=drop(bg,l,0,10,20,.2); fl=lambda c:(flare(c,672,930,64,1.,(255,224,170)),flare(c,866,1010,64,1.,(255,224,170)),flare(c,1010,1062,26,.9,(80,255,120)),flare(c,512,862,26,.9,(255,70,50))); im=np.clip(im+lay(fl)[...,:3],0,1)
GY=[(0,(255,214,40)),(.5,(255,190,0)),(1,(232,150,0))]
hl=lay(lambda c:(c.save(),c.translate(0,10),tilt(c,-3.4),word(c,'КУШОДАГЕМ!',540,560,OSW,size_for('КУШОДАГЕМ!',OSW,960,0,214),GY,((120,74,0),(40,22,0)),9,align='c',sh=.8,shc=(0,0,0),bw=3),c.restore()))
n1=noise(21,.9,1.5); n2=noise(22,16.,26.); n3=noise(23,.7,34.); wear=np.clip(sm(1.35,2.3,n1*.95+n2*.62)+.7*sm(2.3,2.9,n3),0,1)*.72; g_=lum(hl[...,:3])>.18; im=put(im,hl); base=put(bg,hl*0+hl*V3(0,0,0,1)*.62); tx=(wear*g_)[...,None]; im=im*(1-tx)+(im*V3(.22,.16,.10))*tx
def head(c):
    c.save(); c.translate(0,10); tilt(c,-3.4); word(c,'Авиакассаи худмона',540,322,N87,size_for('Авиакассаи худмона',N87,780,0,64),WT,((150,156,170),(20,22,30)),5,align='c',shc=(0,0,0)); y=616; R=rr(180,y,720,96,6); c.drawRRect(R,blur(stroke((255,190,40),7,.8),8)); c.drawRRect(R,P((0,0,0),.45)); c.drawRRect(R,stroke((255,206,70),3.4)); word(c,'билет ба нархи арзон',540,y+66,N87,size_for('билет ба нархи арзон',N87,650,0,52),WT,((150,156,170),(20,22,30)),4,align='c',shc=(0,0,0))
    flare(c,820,362,62,.95,(255,196,80)); flare(c,250,612,54,.9,(255,190,70)); g=np.random.default_rng(5)
    for _ in range(150): x=abs(g.normal(0,34)); y_=g.normal(478,52); r_=g.uniform(.7,3.4)*math.exp(-x/60); c.drawRect(skia.Rect.MakeXYWH(74-x,y_,r_*1.8,r_),P((255,196,20),g.uniform(.25,.95)*math.exp(-x/70)))
    c.restore()
im=put(im,lay(head)); m=Man(614); f,a,sk=m.place(.66,330,1300,1.8); nt=lambda f,sk: (f**1.06)*V3(.96,.92,.92)*.92
im=light(im,f,a,sk,R=((1.,.60,.22),1.75),L=((.26,.50,1.),1.15),Tp=((.7,.8,1.),.2),wrap=.12,shade=.45,shc=(1,1,1),bg=bg,grade=nt); im=im*(1-.45*sm(1660,1920,yy))[...,None]; im=np.clip(im+lay(lambda c: sparks(c,46,3,(420,1080,760,1700)))[...,:3]*.9*(1-np.clip(G(a,6)*1.4,0,1)*(yy<1640))[...,None],0,1)
im=put(im,lay(lambda c:(brandmark(c,540,166,54,'c'),telpill(c,730,1752,.9)))); finish(im,sys.argv[1],.34,1.06,.6,.12)
