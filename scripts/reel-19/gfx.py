"""Graphics layer: captions, schedule insert, WhatsApp icon and small helpers (Skia, RGBA)."""
import numpy as np, skia, uharfbuzz as hb, math
from functools import lru_cache
from timeline import *
import camera as cam
W,H=1080,1920
RED=(227,10,30); RED_HI=(255,62,74); WA=(37,211,102)
F={n:f'{ROOT}/fonts/Montserrat_{n}.ttf' for n in ('500Medium','600SemiBold','700Bold','800ExtraBold','900Black')}
clamp=lambda v,a=0.,b=1.: a if v<a else b if v>b else v
def prog(t,a,d): return clamp((t-a)/d)
def eout(u,p=3): return 1-(1-clamp(u))**p
def ein(u,p=3): return clamp(u)**p
def eio(u,p=3): u=clamp(u); return .5*(2*u)**p if u<.5 else 1-.5*(2*(1-u))**p
def back(u,s=1.5): u=clamp(u)-1; return u*u*((s+1)*u+s)+1
lerp=lambda a,b,u:a+(b-a)*u
mixr=lambda a,b,u:tuple(lerp(x,y,u) for x,y in zip(a,b))
def col(c,a=1.): return skia.Color(int(c[0]),int(c[1]),int(c[2]),int(round(255*clamp(a))))
def P(c=(255,255,255),a=1.,**k):
    p=skia.Paint(AntiAlias=True,Color=col(c,a))
    if 'stroke' in k: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(k['stroke']); p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if k.get('blur'): p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,k['blur']))
    if k.get('shader') is not None: p.setShader(k['shader'])
    if k.get('mode') is not None: p.setBlendMode(k['mode'])
    return p
def vgrad(y0,y1,c0,c1,a=1.): return skia.GradientShader.MakeLinear([skia.Point(0,y0),skia.Point(0,y1)],[col(c0,a),col(c1,a)])
def rr(x,y,w,h,r): return skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x,y,w,h),r,r)
# ---------- text ----------
@lru_cache(None)
def _hb(n):
    f=hb.Face(hb.Blob.from_file_path(F[n])); return hb.Font(f),f.upem
@lru_cache(None)
def _tf(n): return skia.Typeface.MakeFromFile(F[n])
@lru_cache(None)
def shape(text,n,size):
    font,upem=_hb(n); b=hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(font,b,{'kern':True,'liga':True})
    k=size/upem; x=0; g=[];p=[]
    for i,q in zip(b.glyph_infos,b.glyph_positions):
        assert i.codepoint!=0,('missing glyph',text); g.append(i.codepoint); p.append(skia.Point(x+q.x_offset*k,-q.y_offset*k)); x+=q.x_advance*k
    sf=skia.Font(_tf(n),size); sf.setSubpixel(True); sf.setEdging(skia.Font.Edging.kAntiAlias); sf.setHinting(skia.FontHinting.kNone)
    tb=skia.TextBlobBuilder(); tb.allocRunPos(sf,g,p); return tb.make(),x
def text(c,s,x,y,n,size,paint,align='l'):
    b,w=shape(s,n,size); x=x-(w/2 if align=='c' else w if align=='r' else 0); c.drawTextBlob(b,x,y,paint); return w
# ---------- captions ----------
SUB={8:'алайкум',11:'ва баракотуҳ,'}
wtxt=lambda i: SUB.get(i,WORDS[i]['sub'])
CHUNKS=[ # first,last word; second line starts at; key words: pill (dates / main claim) or red
 dict(w=(0,4),br=2,size=96),dict(w=(5,6),size=86,pill=(5,6)),
 dict(w=(7,10),br=9),dict(w=(11,12),br=12),
 dict(w=(13,15),br=14),dict(w=(16,17)),dict(w=(18,21),br=20,pill=(20,21)),dict(w=(22,24),br=23,red=(23,24)),
 dict(w=(25,29),br=28,red=(27,27)),dict(w=(30,33)),dict(w=(34,37),br=36),dict(w=(38,40),red=(39,39)),
 dict(w=(41,45),br=44,pill=(44,45)),dict(w=(46,49),br=48,red=(48,48)),dict(w=(50,53),br=53),dict(w=(54,55),red=(54,54)),
 dict(w=(56,58)),dict(w=(59,62),br=61,red=(61,62)),dict(w=(63,65)),dict(w=(66,68)),
 dict(w=(69,72),br=71,pill=(71,72)),dict(w=(73,75),br=74),dict(w=(76,80),br=78,red=(77,77)),
 dict(w=(81,82),red=(82,82)),dict(w=(83,86),br=85,pill=(85,86)),dict(w=(87,91),br=89),
 dict(w=(92,93)),dict(w=(94,96),br=95,red=(95,96))]
SIZE=72; CX,CY=540,1508; MAXW=800; FN='800ExtraBold'
def _layout(c):
    size=c.get('size',SIZE); a,b=c['w']; rows=[list(range(a,b+1))] if not c.get('br') else [list(range(a,c['br'])),list(range(c['br'],b+1))]
    lim=MAXW+(60 if size>80 else 0)
    while True:
        sp=size*.27; ws=[sum(shape(wtxt(i),FN,size)[1] for i in r)+sp*(len(r)-1) for r in rows]
        if max(ws)<=lim: break
        size-=1
    lh=size*1.20; y0=CY-(len(rows)-1)*lh/2+size*.355; c['size']=size; c['pos']={}; c['rows']=rows
    for n,(r,w) in enumerate(zip(rows,ws)):
        x=CX-w/2; dyh=12 if size>80 and len(rows)>1 else 0
        for i in r: ww=shape(wtxt(i),FN,size)[1]; c['pos'][i]=(x,y0+n*lh+dyh,ww); x+=ww+sp
for c in CHUNKS: _layout(c)
for n,c in enumerate(CHUNKS):
    a,b=c['w']; c['t0']=max(0.,WORDS[a]['o0']-.07); c['t1']=WORDS[b]['o1']+.24
for c,d in zip(CHUNKS,CHUNKS[1:]):
    if d['t0']-c['t1']<.30 or c['t1']>d['t0']: c['t1']=d['t0']
for c in CHUNKS:
    for sg in SEG[1:]:
        q=sg['out']/FPS
        if c['t0']<q<c['t1'] and WORDS[c['w'][1]]['o1']<=q+.02 and q-c['t0']>.2: c['t1']=q
CHUNKS[0]['t0']=-.2; CHUNKS[0]['dim']=.88; CHUNKS[-1]['t1']=DUR+1
@lru_cache(None)
def _shadow(n):
    c=CHUNKS[n]; s=skia.Surface(W,420); k=s.getCanvas(); k.translate(0,-(CY-210))
    for r in c['rows']:
        x0=c['pos'][r[0]][0]; y=c['pos'][r[0]][1]; x1=c['pos'][r[-1]][0]+c['pos'][r[-1]][2]; z=c['size']; k.drawRRect(rr(x0-6,y-z*.78,x1-x0+12,z*.92,z*.3),P((0,0,0),.30,blur=24))
    for sig,a,dy in ((16,.52,5),(5,.55,3)):
        for i,(x,y,w) in c['pos'].items(): k.drawTextBlob(shape(wtxt(i),FN,c['size'])[0],x,y+dy,P((0,0,0),a,blur=sig))
    return s.makeImageSnapshot()
def captions(k,t):
    for n,c in enumerate(CHUNKS):
        if not (c['t0']<=t<c['t1']): continue
        u=prog(t,c['t0'],.16); a=eout(u,2); out=prog(t,c['t1']-.07,.07) if c['t1']<DUR else 0; a*=1-.85*out
        z=lerp(.93,1,eout(u,3)); dy=lerp(16,0,eout(u,3)); k.save(); k.translate(CX,CY+dy); k.scale(z,z); k.translate(-CX,-CY)
        k.drawImage(_shadow(n),0,CY-210,skia.SamplingOptions(skia.FilterMode.kLinear),P(a=a)); size=c['size']
        if c.get('pill'):
            i0,i1=c['pill']; x0,y,_=c['pos'][i0]; x1=c['pos'][i1][0]+c['pos'][i1][2]; e=eio(prog(t,WORDS[i0]['o0']-.05,max(.22,min(.42,WORDS[i1]['o0']-WORDS[i0]['o0']+.12))),2.4)
            if e>0:
                px,py,ph=size*.30,y-size*.945,size*1.28; pw=x1-x0+2*px; r=size*.30
                k.save(); pw=max(2*r,pw*e); ea=min(1,e*5)
                k.drawRRect(rr(x0-px,py+6,pw,ph,r),P((0,0,0),.42*a*ea,blur=12)); k.drawRRect(rr(x0-px,py,pw,ph,r),P(a=a*ea,shader=vgrad(py,py+ph,(247,26,48),(214,0,24),a*ea))); k.restore()
        for i,(x,y,w) in c['pos'].items():
            l=eout(prog(t,WORDS[i]['o0']-.03,.11),2); cc=(255,255,255); al=lerp(c.get('dim',.74),1,l)*a
            if c.get('red') and c['red'][0]<=i<=c['red'][1]: cc=mixr((255,255,255),RED_HI,l)
            b=1+.045*math.sin(math.pi*prog(t,WORDS[i]['o0']-.02,.24)); k.save(); k.translate(x+w/2,y-size*.33); k.scale(b,b); k.translate(-x-w/2,-y+size*.33)
            k.drawTextBlob(shape(wtxt(i),FN,size)[0],x,y,P(cc,al)); k.restore()
        k.restore()
def caption_rect(t):
    for c in CHUNKS:
        if c['t0']<=t<c['t1']:
            xs=[(x,x+w) for x,y,w in c['pos'].values()]; ys=[y for x,y,w in c['pos'].values()]; s=c['size']; return min(a for a,b in xs)-s*.3,min(ys)-s*.95,max(b for a,b in xs)+s*.3,max(ys)+s*.34
if __name__=='__main__':
    for c in CHUNKS: print('%5.2f-%5.2f (%.2f) size %d  %s'%(c['t0'],c['t1'],c['t1']-c['t0'],c['size'],' / '.join(' '.join(wtxt(i) for i in r) for r in c['rows'])))
