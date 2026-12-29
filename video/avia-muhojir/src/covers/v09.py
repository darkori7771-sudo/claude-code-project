"""9: view through an aircraft window (Pexels plate used in the reel), rounded plates"""
from lib import *
g=cv2.imread(S+'/work/broll/win/001.jpg')[...,::-1].astype(np.float32)/255; g=cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC); L=lum(g)[...,None]; g=np.clip(L+(g-L)*1.30,0,1); bg=np.clip(g*1.22+.012,0,1); bg=G(bg,1.2); bg=scr(bg,rad(900,360,520,1.4)*V3(1.,.90,.70)*.30)
glass=sm(.10,.22,G(lum(g),3.)).astype(np.float32); pl=obj('sunset.png',360,760,840,2,con=.6,tint=(1.02,1.02,1.05),blur_=.5); im=drop(bg,pl,-4,14,10,.15); im=scr(im,rays(980,220,17,20,4,26,80,360,1100)*V3(1.,.95,.85)*.14)
def head(c):
    c.save(); tilt(c,-2.6,540,480); plate(c,96,266,888,136,68,P_WHT,None,lip=((36,140,255),(4,60,190)),lh=14,glow=(20,110,255),ga=.8,gs=28,gloss=0); row(c,[('Ба',N87,96,dict(cols=NV)),('РОССИЯ',N87,96,dict(cols=RD,edge=((236,150,160),(214,170,176)))),('меравед?',N87,96,dict(cols=NV))],540,368,800,24,edge=((150,166,206),(190,202,226)),ex=4,sh=.18,shc=(20,30,80))
    plate(c,60,424,960,192,64,P_YEL,[(0,(255,250,214)),(.4,(255,214,70)),(1,(255,240,170))],5.,lip=((214,130,0),(150,82,0)),lh=16,glow=(255,190,40),ga=.55,gs=26,gloss=.30); word(c,'БИЛЕТИ АРЗОН',540,580,OSW,size_for('БИЛЕТИ АРЗОН',OSW,850,.004,136),BK,((150,108,6),(196,150,20)),5,.2,.004,align='c',bw=4,sh=.25,shc=(90,56,0))
    plate(c,214,644,652,118,59,P_RED,[(0,(255,200,196)),(.5,(255,70,80)),(1,(255,180,170))],4.,lip=((120,0,16),(80,0,10)),lh=12,glow=(255,30,40),ga=.45,gs=22); word(c,'ёфта медиҳем!',540,724,N87,size_for('ёфта медиҳем!',N87,540,0,64),WT,((214,190,196),(84,0,12)),7,align='c'); flare(c,250,267,52,.8,(120,200,255)); flare(c,880,604,54,.8,(255,220,130)); c.restore()
im=put(im,lay(head)); m=Man(308); f,a,sk=m.place(.665,462,1262,2.8); im=light(im,f,a,sk,R=((.62,.84,1.),1.35),L=((.40,.70,1.),.85),Tp=((.8,.92,1.),.45),wrap=.18,shade=.46,shc=(1.,.95,.85),bg=bg)
im=phone(im,.40,905,1392,3.) ; im=put(im,lay(lambda c: brandmark(c,540,172,52,'c'))); finish(im,sys.argv[1],.22,1.06,.45)
