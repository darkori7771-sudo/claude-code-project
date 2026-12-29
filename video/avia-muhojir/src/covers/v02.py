"""2: daylight, face on the left, brush plates on the right, suitcase and ticket (reference: 1-сентябр...)"""
from lib import *
HZ=1330.; sx,sy=60.,150.
sky=vgrad([(0,(30,120,226)),(500,(86,176,250)),(900,(150,212,255)),(HZ,(222,242,255)),(1920,(200,226,250))]); sky=scr(sky,rad(sx,sy,460,1.2)*V3(1.,.90,.66)*.85); sky=scr(sky,rad(sx,sy,130,1.5)*V3(1.,1.,.94)); sky=scr(sky,rays(sx,sy,3,22,5,34,120,420,1100)*V3(1.,.96,.84)*.22)
r=cloudmap(1.12,850,HZ-20,1.4,.5); dk=np.clip(1-r,0,1)[...,None]; li=np.clip(r-1,0,1)[...,None]; base=vgrad([(0,(90,170,250)),(HZ-180,(196,228,255)),(HZ,(236,246,255)),(HZ+200,(196,220,248)),(1920,(150,190,236))]); cc=np.clip(base*(1-dk*V3(1.05,.72,.38)),0,1); cc=cc+(1-cc)*np.clip(li*2.6,0,1); bg=over(sky,cc,sm(HZ-300,HZ-100,yy+18*np.sin(xx/90.))); bg=G(bg,2.4)
im=drop(bg,obj('side.png' if os.path.exists(S+'/cv/3d/side.png') else 'away.png',400,846,150,-4),-6,20,12,.22,(1.,.8,.5))
m=Man(701); f,a,sk=m.place(.76,318,840,1.6); a=a*(1-sm(1500,1640,yy+noise(6,16.)*16+22*np.sin(xx/70.))); day=lambda f,sk: f*V3(1.04,1.02,.99)+.008
im=light(im,f,a,sk,R=((.80,.92,1.),.85),L=((1.,.90,.66),1.0),Tp=((1.,.96,.84),.45),wrap=.18,shade=.30,bg=bg,grade=day)
def head(c):
    c.save(); tilt(c,-4.6,810,760)
    paint(c,650,262,360,170,41,B_YEL,ends=.9); goldticket(c,830,338,286,-3,((255,255,255),(236,245,255),(196,220,248)),((232,20,44),(170,0,26)),(30,60,130))
    paint(c,560,424,506,196,42,B_YEL,ends=.55); word(c,'БИЛЕТ',813,577,'cv_firai',size_for('БИЛЕТ','cv_firai',400,0,140),BK,((160,120,10),(120,80,0)),7,align='c',sh=.30,shc=(80,50,0))
    paint(c,606,606,420,108,43,B_WHT,ends=.55); word(c,'ба нархи',814,684,'cv_firai',88,BK,((170,176,190),(120,126,140)),4,align='c',sh=.25)
    paint(c,548,698,530,214,44,B_RED,ends=.55); word(c,'АРЗОН',812,868,'cv_firai',size_for('АРЗОН','cv_firai',430,0,150),WT,((214,190,196),(92,0,14)),10,align='c')
    paint(c,556,900,516,150,45,B_BLK,ends=.55); row(c,[('ЁФТА','cv_firai',100,{}),('МЕДИҲЕМ','cv_firai',100,dict(cols=YL,edge=((190,130,0),(70,40,0))))],813,1008,420,20,ex=6)
    paint(c,548,1040,536,124,46,B_WHT,ends=.55); check(c,614,1098,38); a_,b_='Тоҷикистон','Россия'; route(c,a_,b_,846,1118,'cv_firai',62,372,RD,((210,170,176),(150,120,130)),3,(30,34,46),(255,255,255),sh=.2)
    for x,y,an in ((1044,404,-30),(560,1196,30)): c.save(); c.translate(x,y); c.rotate(an); [c.drawRRect(rr(16+j*2,-26+j*22,34,9,4),P(YEL if (x<800) else WHITE)) for j in range(3)]; c.restore()
    c.restore()
im=put(im,lay(head))
def puffs(c):
    for k,x,y,z,al,rot in ((0,150,1700,.95,1.,8),(1,470,1740,1.05,1.,-10),(2,760,1720,.95,1.,14),(0,160,1800,.92,1.,-8),(1,560,1850,1.0,1.,-10),(2,980,1800,.95,1.,4),(1,330,1900,1.1,1.,20),(0,820,1930,1.1,1.,-16),(2,40,1900,.9,1.,0)):
        q=cv2.imread(S+f'/work/ui/clouds/v{k}.png',-1); im_=premul(q[...,2::-1].astype(np.float32)/255,q[...,3].astype(np.float32)/255); p=skia.Paint(AntiAlias=True); p.setAlphaf(al); c.save(); c.translate(x,y); c.rotate(rot); c.scale(z*.62,z*.50); c.drawImage(im_,-im_.width()/2,-im_.height()/2,CUB,p); c.restore()
im=im*(1-(sm(1520,1660,yy)*a*.35)[...,None]); im=put(im,lay(puffs)); l=obj('bag_y.png',316,868,1560,3,con=.9,tint=(1.02,.86,.42),black=.10); im=drop(im,l,-22,30,20,.45); im=put(im,lay(lambda c: goldticket(c,1000,1700,214,-68,((255,255,255),(236,245,255),(196,220,248)),((30,110,230),(10,60,170)),(20,70,160))))
im=put(im,lay(lambda c: telpill(c,340,1764,.88))); finish(im,sys.argv[1],.10,1.10,.35)
