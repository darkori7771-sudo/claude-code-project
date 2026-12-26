import sys, struct, numpy as np, soundfile as sf
ARG=sys.argv[1:]; sys.argv=["x","1","0","99999"]
import cc0_fetch as F
PAT=b"\xf4\xff\xff"
src=open("cc0_scan2.py").read(); a=src.index("def elements("); b=src.index("def file(i):"); exec(src[a:b])
def full(i,row):
    _,nv,base,cs,us,ty=F.pages1(i); ratio=cs/us; h=F.unsnap(F.rng(i,base,70_000),1<<62); D=0; C=0; n=struct.unpack("<I",h[:4])[0]
    for r in range(1,row+1):
        D+=4+n; est=C+(4+n); w0=int(min(est,C+(4+n)*min(ratio,1))-0.012*n-60_000); w1=int(est*1.0002+60_000); q=F.rng(i,base+w0,min(w1-w0,8_000_000)); p=q.find(b"WAVEfmt "); n=struct.unpack("<I",q[p-4:p])[0]+8; C=w0+p-12
    hd=q[p+8:p+40]; ch=struct.unpack("<H",hd[6:8])[0]; sr=struct.unpack("<I",hd[8:12])[0]; bs=ch*2
    need=int(n*1.0002)+200_000; z=b"".join(F.rng(i,base+C+k,min(12_000_000,need-k)) for k in range(0,need,12_000_000)); k=z.find(PAT)
    while z[k+65539:k+65542]!=PAT: k=z.find(PAT,k+1)
    pcm=elements(z,k,n); off=(D+4+44)%bs; pcm=pcm[off:]; pcm=pcm[:len(pcm)//bs*bs]; x=np.frombuffer(pcm,"<i2").reshape(-1,ch).astype(np.float32)/32768; x=x[:int((n-k)/bs)]; f=f"../work/music/full_{i}_{row}.flac"; sf.write(f,x,sr,subtype="PCM_16"); print(f,x.shape,sr,"%.1fs"%(len(x)/sr),"lost at start %.2fs"%(k/bs/sr),"peak %.2f"%np.abs(x).max(),flush=True)
for a in ARG: full(*map(int,a.split("_")))
