"""Vertical mobile boarding pass without any lettering: livery header, route, perforation, barcode."""
import sys; sys.path.insert(0,'/work/avia/tools')
from skh import *
import cv2, functools
W,H=760,1500
def shape_path(w=W,h=H,r=64,notch=38,ny=1010):
    p=skia.Path(); p.addRRect(rr(0,0,w,h,r)); q=skia.Path(); q.addCircle(0,ny,notch); q.addCircle(w,ny,notch); return skia.Op(p,q,skia.PathOp.kDifference_PathOp)
@functools.lru_cache(8)
def ticket_surface(v=0):
    s=surf(W,H); c=s.getCanvas(); c.clear(0); sp=shape_path(); c.save(); c.clipPath(sp,True)
    pal=[dict(body=[(255,255,255),(232,242,254)],head=[(30,104,214),(9,34,92)],ac=GOLD,ink=NAVY,soft=(196,214,238)),
         dict(body=[(226,243,255),(178,222,255)],head=[(92,200,255),(20,120,226)],ac=WHITE,ink=NAVY,soft=(134,190,236)),
         dict(body=[(255,246,216),(255,226,150)],head=[(255,214,96),(240,160,20)],ac=NAVY,ink=(66,40,4),soft=(232,190,96))][v]
    c.drawRect(skia.Rect.MakeWH(W,H),P(Shader=lg((0,0),(W*.4,H),[C(q) for q in pal['body']])))
    # header with livery sweep
    hh=430; hp=skia.Path(); hp.moveTo(0,0); hp.lineTo(W,0); hp.lineTo(W,hh-60); hp.cubicTo(W*.66,hh+66,W*.34,hh-92,0,hh+6); hp.close(); c.drawPath(hp,P(Shader=lg((0,0),(W,hh),[C(q) for q in pal['head']])))
    for off,w_,col in((26,18,pal['ac']),(58,10,SKY if v!=1 else NAVY)):
        q=skia.Path(); q.moveTo(0,hh+6+off); q.cubicTo(W*.34,hh-92+off,W*.66,hh+66+off,W,hh-60+off); c.drawPath(q,stroke(col,w_))
    c.save(); c.translate(W/2,196); c.rotate(52); c.drawPath(plane_icon(250),blur(P((0,10,40),.35),14)); c.drawPath(plane_icon(250),P(Shader=lg((0,-120),(0,120),[C(WHITE),C((206,228,255))]))); c.restore()
    c.save(); c.translate(0,0); g=skia.Path(); g.addCircle(W*.86,-60,300); c.drawPath(g,P(WHITE,.08)); c.restore()
    # route: two pins and a dashed arc
    a,b=(130,820),(W-130,640); q=skia.Path(); q.moveTo(*a); q.quadTo(W*.40,560,*b); st=stroke(pal['head'][0],9); st.setPathEffect(skia.DashPathEffect.Make([4,24],0)); c.drawPath(q,st)
    for (x,y),col in((a,pal['head'][0]),(b,GOLD if v!=2 else NAVY)): c.drawCircle(x,y,40,P(col,.20)); c.drawCircle(x,y,24,P(col)); c.drawCircle(x,y,9,P(WHITE))
    m=skia.PathMeasure(q,False); pos,tan=m.getPosTan(m.getLength()*.55); c.save(); c.translate(pos.x(),pos.y()); c.rotate(math.degrees(math.atan2(tan.y(),tan.x()))+90); c.drawCircle(0,0,60,P(pal['body'][0])); c.drawPath(plane_icon(104),P(pal['ink'])); c.restore()
    # seat pictogram row (plain shapes)
    for i in range(6): x=150+i*92; c.drawRRect(rr(x-30,896,60,58,17),P(pal['soft'] if i!=4 else GOLD if v!=2 else NAVY)); c.drawRRect(rr(x-20,946,40,14,7),P(pal['soft'] if i!=4 else GOLD if v!=2 else NAVY,.7))
    # perforation
    st=stroke(pal['soft'],7); st.setPathEffect(skia.DashPathEffect.Make([2,21],0)); c.drawLine(62,1010,W-62,1010,st)
    # barcode
    r=np.random.default_rng(7+v); x=104
    while x<W-104:
        w_=float(r.choice([5,5,8,12,16])); w_=min(w_,W-104-x); c.drawRect(skia.Rect.MakeXYWH(x,1086,w_,300),P(pal['ink'],.94)); x+=w_+float(r.choice([5,7,10,13]))
    c.drawRect(skia.Rect.MakeWH(W,H),P(Shader=lg((0,0),(W,H),[C(WHITE,.26),C(WHITE,0),C(WHITE,0),C((0,20,70),.10)],[0,.30,.7,1]))); c.restore(); c.drawPath(sp,stroke(WHITE,3,.75)); return s.makeImageSnapshot()
if __name__=='__main__':
    s=surf(2500,1600); c=s.getCanvas(); c.clear(C((40,80,150)))
    for i in range(3): c.drawImage(ticket_surface(i),40+i*820,50)
    s.makeImageSnapshot().resize(1250,800).save(S+'/work/ui/tickets.png')
