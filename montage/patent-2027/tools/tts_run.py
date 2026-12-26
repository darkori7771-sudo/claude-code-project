# usage: tts_run.py tag refs(S3 or S2+S3) seed batch temp  -> work/tts/<tag>_<i>.wav
from tts_higgs import *
tag,refs,seed,B,temp=sys.argv[1],sys.argv[2].split("+"),int(sys.argv[3]),int(sys.argv[4]),float(sys.argv[5]); txt=sys.argv[6] if len(sys.argv)>6 else TEXT; src=os.environ.get("SRC","../work/voice_clean.wav")
cd=codec(); x,sr=sf.read(src); x=x if x.ndim==1 else x.mean(1); R=[(REF[k][2],refcodes(cd,x[int(REF[k][0]*sr):int(REF[k][1]*sr)],sr)) for k in refs]
m,ae,hd,tok=load(); out=generate(m,ae,hd,prompt(m,ae,tok,R,txt),B=B,temp=temp,seed=seed)
for i,c in enumerate(out):
    if c is None: print(i,"empty"); continue
    y=dec(cd,c); sf.write(f"../work/tts/{tag}_{i}.wav",y,24000); print(tag,i,"%.2fs"%(len(y)/24000),flush=True)
