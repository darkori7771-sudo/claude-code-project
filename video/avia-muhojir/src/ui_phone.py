"""Phone screen: contact page. The only lettering is the brand name and the number."""
import sys; sys.path.insert(0,'/work/avia/tools')
from skh import *
import cv2, os
from words import PHONE
W,H=1040,2256
def ez(t): t=max(0,min(1,t)); return 1-(1-t)**3
def back(t,s=1.7): t=max(0,min(1,t))-1; return t*t*((s+1)*t+s)+1
SKYIMG=None
def bgimg():
    global SKYIMG
    if SKYIMG is None:
        im=cv2.imread(S+'/work/broll/test_sky/000.jpg')[:,:,::-1].astype(np.float32)/255; im=cv2.resize(im,(W+200,int((W+200)*1920/1080)))[:H]; im=cv2.copyMakeBorder(im,0,max(0,H-im.shape[0]),0,0,cv2.BORDER_REPLICATE)[:H]; y=np.linspace(0,1,H)[:,None,None]
        L=im.mean(-1,keepdims=True); L=np.clip((L-.35)/.45,0,1); top=np.array([18,64,150])/255; mid=np.array([70,160,245])/255; bot=np.array([168,214,255])/255; g=np.where(y<.5,top+(mid-top)*(y/.5),mid+(bot-mid)*((y-.5)/.5)); im=g*(.80+.34*L)+.12*L; SKYIMG=(np.clip(im,0,1)*255).astype(np.uint8)
    return SKYIMG
AV=None
def avatar():
    global AV
    if AV is None:
        a=cv2.imread(S+('/work/3d/cloud/0802.png' if os.path.exists(S+'/work/3d/cloud/0802.png') else '/work/3d/cloud/test_0802.png'),-1).astype(np.float32)/65535; ys,xs=np.where(a[...,3]>.02); a=a[ys.min():ys.max()+1,xs.min():xs.max()+1]; AV=(np.dstack([a[...,2::-1],a[...,3]]).clip(0,1)*255).astype(np.uint8)
    return AV
def screen(open_=1.,name=1.,num=1.,press=0.,saved=0.,ring=0.,t=0.,ticket=False):
    s=surf(W,H); c=s.getCanvas(); b=bgimg(); dx=int(60+40*np.sin(t*.9)); c.drawImage(img(np.dstack([b[:,dx:dx+W],np.full((H,W),255,np.uint8)])),0,0)
    c.drawRect(skia.Rect.MakeWH(W,H),P(Shader=lg((0,0),(0,H),[C(NAVY_D,.55),C(NAVY_D,.05),C(NAVY_D,.0),C(NAVY_D,.16)],[0,.28,.6,1])))
    # status icons only: signal, wifi, battery (no clock, no digits)
    for i in range(4): c.drawRRect(rr(770+i*17,84-10-i*8,11,20+i*8,4),P(WHITE,.95))
    for k,r in enumerate((10,21,32)): p=skia.Path(); p.addArc(skia.Rect.MakeXYWH(868-r,92-r,2*r,2*r),225,90); c.drawPath(p,stroke(WHITE,7,.95))
    c.drawRRect(rr(912,62,62,32,11),stroke(WHITE,4,.7)); c.drawRRect(rr(918,68,50,20,6),P(WHITE,.95)); c.drawRRect(rr(977,72,5,12,2),P(WHITE,.7))
    if ticket: return ticket_ui(c,s,open_,t)
    # avatar
    k=back(open_,1.4)*.86; cx,cy=W/2,440
    c.save(); c.translate(cx,cy); c.scale(max(k,.001),max(k,.001))
    c.drawCircle(0,14,232,blur(P(NAVY_D,.45),38)); c.drawCircle(0,0,226,P(Shader=lg((0,-226),(0,226),[C((250,253,255)),C((176,214,252))]))); c.drawCircle(0,0,212,P(Shader=rg((0,-90),360,[C((92,186,255)),C((22,92,200)),C((9,40,110))],[0,.6,1])))
    c.save(); c.clipPath(skia.Path().addCircle(0,0,212),True); A=avatar(); h_=470; w_=h_*A.shape[1]/A.shape[0]; c.rotate(62); c.drawImageRect(img(A),skia.Rect.MakeXYWH(-w_/2,-h_/2-6,w_,h_),skia.SamplingOptions(skia.CubicResampler.Mitchell())); c.restore(); c.drawCircle(0,0,219,stroke(WHITE,9)); c.drawCircle(0,0,234,stroke(GOLD,5,.95)); c.restore()
    # name + number
    a=ez(name); y=782; p=P(WHITE,a); sh=blur(P(NAVY_D,.5*a),14); fs=118; w=width('Avia Muhojir','Mont-XB',fs)
    if w>W-120: fs*= (W-120)/w
    text(c,'Avia Muhojir',W/2,y+10+(1-a)*50,'Mont-XB',fs,sh); text(c,'Avia Muhojir',W/2,y+(1-a)*50,'Mont-XB',fs,p)
    # action row: icons only
    for i,ic in enumerate((msg_icon(96),phone_icon(92),cam_icon(104))):
        q=ez(open_*1.6-.25*i); x=W/2+(i-1)*250; c.save(); c.translate(x,952+(1-q)*60); c.drawRRect(rr(-104,-76,208,152,48),P(WHITE,.26*q)); c.drawRRect(rr(-104,-76,208,152,48),stroke(WHITE,2.5,.45*q)); c.drawPath(ic,P(WHITE,q)); c.restore()
    # number plate
    a=ez(num); c.save(); c.translate(W/2,1214); sc=.94+.06*back(num); c.scale(sc,sc); c.drawRRect(rr(-470,-108+16,940,216,62),blur(P(NAVY_D,.34*a),30)); c.drawRRect(rr(-470,-108,940,216,62),P(WHITE,.95*a)); c.drawCircle(-374,0,62,P(Shader=lg((-374,-62),(-374,62),[C((86,190,255),a),C((14,104,224),a)]))); c.save(); c.translate(-374,0); c.drawPath(phone_icon(62),P(WHITE,a)); c.restore(); fs=86; w=width(PHONE,'Mont-XB',fs); fs*=min(1,690/w); text(c,PHONE,74,fs*.355,'Mont-XB',fs,P(NAVY,a)); c.restore()
    # save button -> green check
    g=ez(saved); bw=900-(900-300)*ez(saved*1.25); bh=214+(300-214)*ez(saved*1.25); y=1570; k=1-.055*press+.10*np.sin(np.pi*min(1,saved*1.15))*(saved>0); c.save(); c.translate(W/2,y); c.scale(k,k)
    if ring>0: c.drawCircle(0,0,150+330*ez(ring),stroke((120,255,170),26*(1-ring)+1,.8*(1-ring)))
    col0=[GOLD_L[i]*(1-g)+(120,240,150)[i]*g for i in range(3)]; col1=[(247,170,26)[i]*(1-g)+(20,176,84)[i]*g for i in range(3)]
    c.drawRRect(rr(-bw/2,-bh/2+20,bw,bh,bh/2),blur(P(col1,.55),34)); c.drawRRect(rr(-bw/2,-bh/2,bw,bh,bh/2),P(Shader=lg((0,-bh/2),(0,bh/2),[C(col0),C(col1)]))); c.drawRRect(rr(-bw/2+6,-bh/2+6,bw-12,bh-12,bh/2),stroke(WHITE,4,.55))
    ia=1-ez(saved*2.2)
    if ia>0: c.save(); c.translate(-30,0); c.drawPath(person_plus(150),P(NAVY,ia)); st=stroke(NAVY,17,ia); c.drawLine(74,-26,74,34,st); c.drawLine(44,4,104,4,st); c.restore()
    if saved>.18: c.drawPath(trim(check_path(0,4,120),0,ez((saved-.18)/.5)),stroke(WHITE,34))
    c.restore()
    if press>0: c.drawCircle(W/2,y,90+80*press,P(WHITE,.22*press))
    c.drawRRect(rr(W/2-170,H-44,340,12,6),P(WHITE,.8)); island(c); return s
def island(c): c.drawRRect(rr(W/2-158,36,316,92,46),P((2,3,6)))
def mask():
    s=surf(W,H); s.getCanvas().drawRRect(rr(0,0,W,H,142),P(WHITE)); return arr(s)[...,3]
BTN=(W/2,1570)
def ticket_ui(c,s,open_,t):
    from tickets import ticket_surface
    T=ticket_surface(0); w=820; h=w*T.height()/T.width(); k=back(open_,1.1); c.save(); c.translate(W/2,H*.53); c.scale(.9+.1*k,.9+.1*k); c.drawRRect(rr(-w/2+10,-h/2+40,w-20,h-20,60),blur(P(NAVY_D,.5),46)); c.drawImageRect(T,skia.Rect.MakeXYWH(-w/2,-h/2,w,h),skia.SamplingOptions(skia.CubicResampler.Mitchell())); c.restore(); c.drawRRect(rr(W/2-170,H-44,340,12,6),P(WHITE,.8)); island(c); return s
if __name__=='__main__':
    r=[arr(screen(1,1,1)),arr(screen(1,1,1,press=1)),arr(screen(1,1,1,saved=.45,ring=.4)),arr(screen(1,1,1,saved=1))]; cv2.imwrite(S+'/work/ui/screen.jpg',cv2.resize(np.hstack(r)[:,:,2::-1],None,fx=.42,fy=.42,interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,92])
