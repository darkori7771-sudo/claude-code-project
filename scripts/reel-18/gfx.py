# Text and card drawing helpers (Skia raster + HarfBuzz shaping)
import skia,uharfbuzz as hb,numpy as np,functools
R=__import__("os").environ.get("REEL_DIR",".")+"/"
WHITE=(255,255,255); ACC=(255,200,61); INK=(14,16,20)
@functools.lru_cache(None)
def face(name):
    p=R+f"work/fonts/{name}.ttf"; b=hb.Blob.from_file_path(p); f=hb.Font(hb.Face(b)); return skia.Typeface.MakeFromFile(p),f,f.face.upem
@functools.lru_cache(4096)
def shape(text,name,size,track=0.0):
    tf,hf,upem=face(name); buf=hb.Buffer(); buf.add_str(text); buf.guess_segment_properties(); hb.shape(hf,buf,{"kern":True,"liga":False,"tnum":False})
    k=size/upem; x=0;g=[];pos=[]
    for i,p in zip(buf.glyph_infos,buf.glyph_positions):
        g.append(i.codepoint); pos.append(skia.Point(x+p.x_offset*k,-p.y_offset*k)); x+=p.x_advance*k+track*size
    w=x-track*size; f=skia.Font(tf,size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); f.setHinting(skia.FontHinting.kNone)
    bl=skia.TextBlobBuilder(); bl.allocRunPos(f,g,pos); return bl.make(),w
def paint(rgb,a=1.0,**k): return skia.Paint(Color=skia.Color(*[int(c) for c in rgb],int(round(255*max(0,min(1,a))))),AntiAlias=True,**k)
def blurf(s): return skia.MaskFilter.MakeBlur(skia.BlurStyle.kNormal_BlurStyle,s) if s>0 else None
def text(cv,t,x,y,name,size,rgb=WHITE,a=1.0,track=0.0,align="l",shadow=.55,stroke=None):
    b,w=shape(t,name,size,track); x-={"l":0,"c":w/2,"r":w}[align]
    if shadow:
        cv.drawTextBlob(b,x,y+size*.05,paint((0,0,0),a*shadow*.85,MaskFilter=blurf(size*.055))); cv.drawTextBlob(b,x,y+size*.10,paint((0,0,0),a*shadow*.75,MaskFilter=blurf(size*.24)))
    if stroke: cv.drawTextBlob(b,x,y,paint(rgb,a,Style=skia.Paint.kStroke_Style,StrokeWidth=stroke,StrokeJoin=skia.Paint.kRound_Join))
    else: cv.drawTextBlob(b,x,y,paint(rgb,a))
    return w
def width(t,name,size,track=0.0): return shape(t,name,size,track)[1]
# rich line: list of (text, style) where style: "n" normal, "a" accent colour, "A" accent colour + bigger
def line_w(runs,name,size,big): return sum(width(t,bf if s=="A" else name,size*(big if s=="A" else 1)) for t,s in runs for bf in [name])
def rich(cv,runs,cx,y,name,size,big=1.5,a=1.0,shadow=.6,bigfont=None):
    bf=bigfont or name; W=sum(width(t,bf if s=="A" else name,size*(big if s=="A" else 1)) for t,s in runs); x=cx-W/2
    for t,s in runs:
        f,sz=(bf,size*big) if s=="A" else (name,size); w=text(cv,t,x,y,f,sz,ACC if s in "aA" else WHITE,a,shadow=shadow); x+=w
    return W
def surf(arr): return skia.Surface(arr,colorType=skia.kBGRA_8888_ColorType,alphaType=skia.kPremul_AlphaType) if False else skia.Surface(arr)
