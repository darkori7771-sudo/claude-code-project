"""7: globe from space, routes from Tajikistan to every direction ('ба тамоми давлатҳо' is said in the reel)"""
from lib import *
g=cv2.imread(S+'/work/globe/frames/0364.jpg')[...,::-1].astype(np.float32)/255; k=1.03; tx,ty=624.,978.; M=np.float32([[k*SS,0,(tx-605*k)*SS],[0,k*SS,(ty-872*k)*SS]]); bg=np.clip(cv2.warpAffine(g,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE),0,1); L=lum(bg)[...,None]; bg=np.clip(L+(bg-L)*1.18,0,1); bg=np.clip(bg*1.10,0,1)
cxg,cyg,R=tx+(545-605)*k,ty+(902-872)*k,640*k; dg=np.hypot(xx-cxg,yy-cyg); bg=scr(bg,(np.exp(-np.abs(dg-R)/34)*.55)[...,None]*V3(.20,.62,1.)); out=(dg>R).astype(np.float32); st=np.random.default_rng(4)
def stars(c): [c.drawCircle(st.uniform(0,1080),st.uniform(0,1920),st.uniform(.5,2.),P(WHITE,st.uniform(.15,.9))) for _ in range(260)]
s_=lay(stars); bg=np.clip(bg+s_[...,:3]*out[...,None]*sm(R+10,R+60,dg)[...,None],0,1); dkt=(1-sm(560,800,yy))*.80; bg=bg*(1-dkt[...,None])+V3(.010,.040,.130)*dkt[...,None]; bg=scr(bg,rad(540,430,520,1.6,1,1.8)*V3(.02,.16,.55)*.5)
Pt=lambda x,y: (tx+(x-605)*k,ty+(y-872)*k); TJ=Pt(603,872); D=dict(ru=Pt(300,612),ist=Pt(176,800),dub=Pt(404,1034),bej=Pt(905,742),delh=Pt(664,1008),eu=Pt(58,640),nov=Pt(640,560))
def arcs(c):
    for n,(x,y) in D.items():
        a_=TJ; mx,my=(a_[0]+x)/2,(a_[1]+y)/2; L_=math.hypot(x-a_[0],y-a_[1]); up=.30*L_; q=skia.Path(); q.moveTo(*a_); q.quadTo(mx,my-up,x,y); col=(255,200,60) if n=='ru' else (90,210,255); w_=7 if n=='ru' else 4.2
        for m_,al,b in ((4.,.35,13),(2.,.6,5)): s2=stroke(col,w_*m_,al); s2.setBlendMode(PLUS); c.drawPath(q,blur(s2,b))
        s2=stroke(tuple(.35*v+165 for v in col),w_); s2.setPathEffect(skia.DashPathEffect.Make([w_*2.4,w_*2.0],0)) if n!='ru' else None; c.drawPath(q,s2); pm=skia.PathMeasure(q,False); pos,tan=pm.getPosTan(pm.getLength()*(.56 if n=='ru' else .62)); c.save(); c.translate(pos.x(),pos.y()); c.rotate(math.degrees(math.atan2(tan.y(),tan.x()))+90); z=64 if n=='ru' else 36; c.drawPath(plane_icon(z*1.2),blur(P(col,.9),8)); c.drawPath(plane_icon(z),P(WHITE)); c.restore()
        c.drawCircle(x,y,20,P(BlendMode=PLUS,Shader=rg((x,y),20,[C(col,.9),C(col,0)]))); c.drawCircle(x,y,8,P(WHITE)); c.drawCircle(x,y,5,P(col))
    for r_ in (66,42): c.drawCircle(*TJ,r_,stroke((255,214,90),4,.5 if r_>50 else .9))
    c.drawCircle(*TJ,40,P(BlendMode=PLUS,Shader=rg(TJ,40,[C(WHITE,.9),C((255,200,60),.7),C((255,190,40),0)],[0,.35,1]))); c.drawCircle(*TJ,13,P((255,196,30))); c.drawCircle(*TJ,6,P(WHITE))
def tags(c):
    def tag(t,x,y,cols,al): z=40; w_=width(t,N87,z); x0=x if al=='l' else x-w_-44; c.drawRRect(rr(x0,y-30+8,w_+44,60,18),blur(P((0,4,30),.7),9)); c.drawRRect(rr(x0,y-30,w_+44,60,18),P(Shader=lg((0,y-30),(0,y+30),[C(q) for q in cols]))); text(c,t,x0+22,y+14,N87,z,P(WHITE if cols[0][0]<200 or cols[0][1]<100 else NAVY_D),'l')
    tag('Тоҷикистон',TJ[0]+46,TJ[1]+4,((255,224,90),(250,180,20)),'l'); tag('Россия',D['ru'][0]-22,D['ru'][1]+2,((255,64,80),(190,0,28)),'r')
im=put(bg,lay(arcs)); im=drop(im,obj('away.png',250,900,830,4),-8,18,10,.35)
def head(c):
    t='АВИАБИЛЕТ'; c.save(); tilt(c,-2.); word(c,t,540,414,OSW,size_for(t,OSW,900,.0,142),GD,((214,120,6),(96,42,0)),14,.4,align='c',bw=5,glow=(255,140,20),sh=.7); row(c,[('аз ТОҶИКИСТОН ба',N87,72,{})],540,502,700,edge=((160,180,215),(0,10,50)),ex=6)
    plate(c,70,528,940,134,40,P_BLU,[(0,(200,235,255)),(.5,(40,130,255)),(1,(170,220,255))],5.,glow=(0,110,255),ga=.95,gs=30); word(c,'ТАМОМИ ДАВЛАТҲО',540,634,N87,size_for('ТАМОМИ ДАВЛАТҲО',N87,836,0,82),WT,((180,200,236),(0,20,90)),8,align='c'); flare(c,240,529,64,.95,(120,210,255)); flare(c,860,662,54,.8,(120,210,255)); c.restore()
im=put(put(im,lay(head)),lay(tags)); m=Man(493); f,a,sk=m.place(.575,540,1400,1.8); im=light(im,f,a,sk,R=((.36,.62,1.),1.2),L=((.36,.74,1.),1.35),Tp=((.7,.9,1.),.4),wrap=.16,shade=.55,shc=(1,1,1),bg=bg,halo=((.10,.40,.95),32,.55))
im=im*(1-.35*sm(1690,1920,yy))[...,None]; im=put(im,lay(lambda c:(brandmark(c,540,172,52,'c'),telpill(c,540,1760,.94)))); finish(im,sys.argv[1],.24,1.08,.55)
