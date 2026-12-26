# rows 1..K of every archive file: hop from WAV header to WAV header inside the snappy stream, re-sync on full 64 KB literals
import cc0_fetch as F, json, re, numpy as np, soundfile as sf, os, time, sys, librosa, struct
from concurrent.futures import ThreadPoolExecutor
L=json.load(open("../work/music/cc0_0_591.json")); K=int(sys.argv[1]); MB=5_000_000
bad=re.compile(r"ambient|melanchol|\bsad|eerie|haunting|horror|creepy|spooky|folk|celtic|classical|metal|noise|experimental|weird|christmas|waltz|chiptune|video game|jazz|sorrow|mournful|chaotic|glitch|country|bluegrass|reggae|opera|choir|relax|sleep|medit|sooth|lullab|harp|flute|solo piano|accordion|slow-paced|somber|nostalg|old|medieval|orchestra|violin|vocal|sing|dreamy|quirky|playful|children|kids|techno|rock|punk|blues|bossa|disco|ukulele|tribal|asian|chinese|japanese|arab|indian",re.I)
good=re.compile(r"hip[ -]hop|trap|beat|confident|cinematic|inspir|uplift|upbeat|motivat|corporate|modern|determin|hopeful|positive|electro|synth|piano|drum|bass|groov|funk|pop|suspense|tension|energetic|lively",re.I)
want={}; 
for r in L:
    if 1<=r["row"]<=K and good.search(r["text"]) and not bad.search(r["text"]): want.setdefault(r["file"],{})[r["row"]]=r["text"]
print(len(want),"files",sum(map(len,want.values())),"tracks",flush=True); O="../work/music/scan2/"; os.makedirs(O,exist_ok=True); PAT=b"\xf4\xff\xff"
def elements(b,p,limit):
    o=bytearray(); L_=len(b)
    while p<L_ and len(o)<limit:
        c=b[p]; p+=1; t=c&3
        if t==0:
            l=c>>2
            if l>=60: k=l-59; l=int.from_bytes(b[p:p+k],"little"); p+=k
            l+=1; o+=b[p:p+l]; p+=l
        else:
            if t==1: l=((c>>2)&7)+4; d=((c>>5)<<8)|b[p]; p+=1
            elif t==2: l=(c>>2)+1; d=b[p]|(b[p+1]<<8); p+=2
            else: l=(c>>2)+1; d=int.from_bytes(b[p:p+4],"little"); p+=4
            if d==0 or d>len(o): return None
            s=len(o)-d; o+=(bytes(o[s:s+l]) if d>=l else (bytes(o[s:])*(l//d+1))[:l])
    return bytes(o)
def file(i):
    out=[]
    try:
        _,nv,base,cs,us,ty=F.pages1(i); ratio=cs/us; h=F.unsnap(F.rng(i,base,70_000),1<<62); D=0; C=0; n=struct.unpack("<I",h[:4])[0]
        for row in range(1,max(want[i])+1):
            D+=4+n; est=C+(4+n); w0=int(min(est*1.0,C+(4+n)*min(ratio,1))-0.012*n-60_000); w1=int(est*1.0002+60_000)
            b=F.rng(i,base+w0,min(w1-w0,8_000_000)); p=b.find(b"WAVEfmt ")
            if p<8: return out+[(i,row,"lost")]
            n=struct.unpack("<I",b[p-4:p])[0]+8; C=w0+p-12
            if row in want[i]:
                hd=b[p+8:p+40]; ch=struct.unpack("<H",hd[6:8])[0]; sr=struct.unpack("<I",hd[8:12])[0]; bits=struct.unpack("<H",hd[18:20])[0]; bs=ch*bits//8; dur=n/(sr*bs)
                if dur<62 or bits!=16: out.append((i,row,"skip %.0fs %dbit"%(dur,bits))); continue
                q=F.rng(i,base+C+int(min(12,dur*.12)*sr*bs),MB); k=q.find(PAT)
                while k>=0 and q[k+65539:k+65542]!=PAT: k=q.find(PAT,k+1)
                if k<0: out.append((i,row,"nosync")); continue
                pcm=elements(q,k,1<<62)
                if pcm is None or len(pcm)<sr*bs*12: out.append((i,row,"bad")); continue
                off=(D+4+44)%bs; pcm=pcm[(off%bs):]; pcm=pcm[:len(pcm)//bs*bs]; x=np.frombuffer(pcm,"<i2").reshape(-1,ch).astype(np.float32)/32768; m=x.mean(1)
                y=librosa.resample(m,orig_sr=sr,target_sr=48000) if sr!=48000 else m; sf.write(O+f"{i}_{row}.flac",y[:48000*28],48000,subtype="PCM_16"); out.append((i,row,round(dur,1),want[i][row],round(float(np.abs(np.diff(m)).mean()/(np.abs(m).mean()+1e-6)),2)))
    except Exception as e: out.append((i,-1,"ERR "+str(e)[:70]))
    return out
t=time.time(); ks=sorted(want)[int(sys.argv[2])::int(sys.argv[3])]
with ThreadPoolExecutor(10) as ex: R=sum(ex.map(file,ks),[])
json.dump(R,open(f"../work/music/scan2_{sys.argv[2]}.json","w"),ensure_ascii=False); ok=[r for r in R if len(r)==5]; print(len(ok),"ok; others:",{k:sum(1 for r in R if len(r)==3 and str(r[2]).startswith(k)) for k in("lost","skip","nosync","bad","ERR")},[r for r in R if str(r[2]).startswith("ERR")][:2],round(time.time()-t),"s; roughness",np.percentile([r[4] for r in ok],[10,50,90]) if ok else "")
