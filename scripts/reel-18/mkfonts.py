# Build single static TTFs (latin+cyrillic+cyrillic-ext) from the web-font subsets, keeping kerning
import glob,sys,os,tempfile
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.merge import Merger
base="tools/fonts/node_modules/@fontsource-variable"
jobs=[("onest","Onest",[500,600,700,800,900],"normal"),("montserrat","Montserrat",[600,700,800,900],"normal"),("caveat","Caveat",[700],"normal"),("inter-tight","InterTight",[600,700,800,900],"normal"),("lora","LoraItalic",[600,700],"italic")]
need="ғӣқӯҳҷҒӢҚӮҲҶабвгдеёжзийклмнопрстуфхцчшщъыьэюяАБВ0123456789 ,.@+%–«»"
for slug,name,ws,st in jobs:
    for w in ws:
        parts=[]
        for sub in ("latin","cyrillic","cyrillic-ext"):
            p=f"{base}/{slug}/files/{slug}-{sub}-wght-{st}.woff2"
            f=TTFont(p); f.flavor=None
            f=instantiateVariableFont(f,{"wght":w},inplace=False)
            for t in ("STAT","meta","MVAR","HVAR","avar","fvar","gvar","DSIG","prep","fpgm","cvt ","gasp"): 
                if t in f: del f[t]
            # unique glyph names per subset
            o=f"work/fonts/_{name}{w}_{sub}.ttf"; f.save(o); parts.append(o)
        m=Merger().merge(parts)
        for n in m["name"].names:
            if n.nameID in(1,4,6,16): n.string=f"{name}{w}"
        out=f"work/fonts/{name}-{w}.ttf"; m.save(out)
        cov=TTFont(out).getBestCmap(); print(out,"glyphs",len(m.getGlyphOrder()),"missing",[c for c in need if ord(c) not in cov],"GPOS" in m)
        for p in parts: os.remove(p)
