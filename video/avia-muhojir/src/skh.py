"""Skia helpers: fonts with real kerning (HarfBuzz), gradients, glass, icons."""
import skia, numpy as np, uharfbuzz as hb, functools, math
S='/work/avia'; F=S+'/fonts/'
NAVY=(10,31,78); NAVY_D=(5,16,42); SKY=(56,178,255); SKY_L=(140,214,255); GOLD=(255,200,61); GOLD_L=(255,224,130); WHITE=(255,255,255)
def C(c,a=1.): return skia.Color(int(c[0]),int(c[1]),int(c[2]),int(max(0,min(1,a))*255+.5))
@functools.lru_cache(None)
def face(n):
    b=hb.Blob.from_file_path(F+n+'.ttf'); f=hb.Face(b); return skia.Typeface.MakeFromFile(F+n+'.ttf'),hb.Font(f),f.upem
@functools.lru_cache(4096)
def shape(txt,font,size,track=0.):
    tf,hf,upem=face(font); buf=hb.Buffer(); buf.add_str(txt); buf.guess_segment_properties(); hb.shape(hf,buf,{'kern':True,'liga':False}); k=size/upem; x=0.; g=[];p=[]
    for i,q in zip(buf.glyph_infos,buf.glyph_positions): g.append(i.codepoint); p.append((x+q.x_offset*k,-q.y_offset*k)); x+=q.x_advance*k+track
    return g,p,x-(track if g else 0)
def width(txt,font,size,track=0.): return shape(txt,font,size,track)[2]
def blob(txt,font,size,track=0.):
    g,p,w=shape(txt,font,size,track); f=skia.Font(face(font)[0],size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); f.setHinting(skia.FontHinting.kNone); b=skia.TextBlobBuilder(); b.allocRunPos(f,g,[skia.Point(*q) for q in p]); return b.make(),w
def text(c,txt,x,y,font,size,paint,align='c',track=0.):
    b,w=blob(txt,font,size,track); x0=x-(w/2 if align=='c' else (w if align=='r' else 0)); c.drawTextBlob(b,x0,y,paint); return x0,w
def P(color=None,a=1.,**k): 
    p=skia.Paint(AntiAlias=True); 
    if color is not None: p.setColor(C(color,a))
    for n,v in k.items(): getattr(p,'set'+n)(v)
    return p
def stroke(color,w,a=1.,cap=True): p=P(color,a); p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(w); p.setStrokeCap(skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap); p.setStrokeJoin(skia.Paint.kRound_Join); return p
def lg(p0,p1,cols,pos=None,mat=None): return skia.GradientShader.MakeLinear([skia.Point(*p0),skia.Point(*p1)],cols,pos or [])
def rg(c,r,cols,pos=None): return skia.GradientShader.MakeRadial(skia.Point(*c),r,cols,pos or [])
def rr(x,y,w,h,r): return skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x,y,w,h),r,r)
def blur(p,s): p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,s)); return p
def surf(w,h): return skia.Surface(np.zeros((h,w,4),np.uint8),colorType=skia.kRGBA_8888_ColorType,alphaType=skia.kPremul_AlphaType) if False else skia.Surface.MakeRasterN32Premul(w,h)
def arr(s): return s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
def img(a): return skia.Image.fromarray(np.ascontiguousarray(a),colorType=skia.kRGBA_8888_ColorType)
# --- icons (vector, no lettering) ---------------------------------------------------------
def plane_icon(size=100):
    """top-view airliner glyph pointing up, centred at 0,0"""
    p=skia.Path(); s=size/100.; pts=[(0,-50),(5.5,-42),(7,-30),(7,-12),(46,14),(46,22),(7,10),(5.6,32),(18,42),(18,48),(0,43.5)]
    p.moveTo(0,-50*s); p.cubicTo(3.4*s,-50*s,6.6*s,-42*s,7*s,-30*s); p.lineTo(7*s,-13*s); p.lineTo(45*s,11*s); p.cubicTo(47*s,12.4*s,47.6*s,15*s,47*s,20*s); p.lineTo(7*s,9*s); p.lineTo(5.2*s,31*s); p.lineTo(17.5*s,40*s); p.cubicTo(18.6*s,41*s,18.8*s,44*s,18.4*s,47*s); p.lineTo(0,42.5*s)
    q=skia.Path(); m=skia.Matrix(); m.setScale(-1,1); p2=skia.Path(p); p2.transform(m); p.addPath(p2); return p
def svg(d,scale=1.,ox=0.,oy=0.):
    """tiny SVG path parser (M L H V C S Z, absolute + relative)"""
    import re
    T=re.findall(r'[MmLlHhVvCcSsZz]|-?(?:\d+\.\d*|\.\d+|\d+)',d); p=skia.Path(); i=0; x=y=sx=sy=0.; lc=None; cmd=None
    f=lambda a,b:((a+ox)*scale,(b+oy)*scale)
    def num():
        nonlocal i; v=float(T[i]); i+=1; return v
    while i<len(T):
        if T[i].isalpha(): cmd=T[i]; i+=1
        r=cmd.islower(); k=cmd.upper(); bx,by=(x,y) if r else (0.,0.)
        if k=='M': x,y=bx+num(),by+num(); p.moveTo(*f(x,y)); sx,sy=x,y; cmd='l' if r else 'L'; lc=None
        elif k=='L': x,y=bx+num(),by+num(); p.lineTo(*f(x,y)); lc=None
        elif k=='H': x=bx+num(); p.lineTo(*f(x,y)); lc=None
        elif k=='V': y=by+num(); p.lineTo(*f(x,y)); lc=None
        elif k in 'CS':
            if k=='C': a,b=bx+num(),by+num()
            else: a,b=(2*x-lc[0],2*y-lc[1]) if lc else (x,y)
            c_,d_=bx+num(),by+num(); x2,y2=bx+num(),by+num(); p.cubicTo(*f(a,b),*f(c_,d_),*f(x2,y2)); lc=(c_,d_); x,y=x2,y2
        elif k=='Z': p.close(); x,y=sx,sy; lc=None
    return p
CALL='M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z'
MSG='M4 3h16c1.660 0 3 1.340 3 3v9c0 1.660-1.340 3-3 3H9.500L4.600 21.600C4 22.100 3 21.700 3 20.900V18C1.900 17.700 1 16.500 1 15V6c0-1.660 1.340-3 3-3z'
CAM='M4 6h10c1.100 0 2 .900 2 2v8c0 1.100-.900 2-2 2H4c-1.100 0-2-.900-2-2V8c0-1.100.900-2 2-2zM18 10.500l4-3v9l-4-3z'
def phone_icon(size=100): return svg(CALL,size/20.,-12,-12)
def msg_icon(size=100): return svg(MSG,size/24.,-12,-12)
def cam_icon(size=100): return svg(CAM,size/24.,-12,-12)
def check_path(cx,cy,r): p=skia.Path(); p.moveTo(cx-r*.46,cy+r*.02); p.lineTo(cx-r*.12,cy+r*.36); p.lineTo(cx+r*.50,cy-r*.34); return p
def person_plus(size=100):
    s=size/100.; p=skia.Path(); p.addCircle(-10*s,-20*s,19*s); q=skia.Path(); q.addArc(skia.Rect.MakeLTRB(-46*s,8*s,26*s,80*s),180,180); q.close(); p.addPath(q); return p
def trim(path,a,b):
    m=skia.PathMeasure(path,False); o=skia.Path(); L=m.getLength(); m.getSegment(a*L,b*L,o,True); return o
