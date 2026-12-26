# fetch the beginning (or all) of single tracks from the CC0 collection: walk the parquet pages, range-read one page, partial snappy decode
import sys,struct,json,os,re,time,numpy as np,io,soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from cc0_index import U,requests
S_=requests.Session(); URL={}
def rng(i,a,n):
    for t in range(4):
        try:
            u=URL.get(i)
            r=S_.get(u or U%i,headers={"Range":f"bytes={a}-{a+n-1}"},timeout=60); r.raise_for_status(); URL[i]=r.url; return r.content
        except Exception as e: err=e; URL.pop(i,None); time.sleep(1.5+2*t)
    raise err
def varint(b,p):
    r=s=0
    while True:
        c=b[p]; p+=1; r|=(c&127)<<s; s+=7
        if c<128: return r,p
zz=lambda v:(v>>1)^-(v&1)
def thrift(b,p=0):
    """compact-protocol struct -> dict of ints / nested dicts; returns (dict, position)"""
    d={}; last=0
    while True:
        h=b[p]; p+=1
        if h==0: return d,p
        t=h&15; k=h>>4
        if k: last+=k
        else: v,p=varint(b,p); last=zz(v)
        if t in(1,2): d[last]=(t==1)
        elif t==3: d[last]=b[p]; p+=1
        elif t in(4,5,6): v,p=varint(b,p); d[last]=zz(v)
        elif t==7: p+=8
        elif t==8: n,p=varint(b,p); p+=n
        elif t==12: d[last],p=thrift(b,p)
        else: raise ValueError("type %d"%t)
def pages(i):
    """[(row, data offset, compressed size)] of the audio column; PLAIN pages, one track per page"""
    a=4; row=0; out=[]
    while row<16:
        b=rng(i,a,400); h,p=thrift(b); cs=h[3]; ty=h[1]; dp=h.get(5) or h.get(8) or {}; nv=dp.get(1,0)
        if ty==2: a+=p+cs; continue
        out.append((row,nv,a+p,cs,h[2],ty)); row+=nv; a+=p+cs
        if cs<=0: break
    return out
def unsnap(b,limit):
    n,p=varint(b,0); o=bytearray(); L=len(b)
    while p<L and len(o)<min(n,limit):
        c=b[p]; p+=1; t=c&3
        if t==0:
            l=c>>2
            if l>=60: k=l-59; l=int.from_bytes(b[p:p+k],"little"); p+=k
            l+=1; o+=b[p:p+l]; p+=l
        else:
            if t==1: l=((c>>2)&7)+4; d=((c>>5)<<8)|b[p]; p+=1
            elif t==2: l=(c>>2)+1; d=b[p]|(b[p+1]<<8); p+=2
            else: l=(c>>2)+1; d=int.from_bytes(b[p:p+4],"little"); p+=4
            s=len(o)-d
            if d>=l: o+=o[s:s+l]
            else:
                q=bytes(o[s:]); o+=(q*(l//d+1))[:l]
    return bytes(o)
def pages1(i):
    """the audio column is dictionary encoded: the first page holds the WAV files one after another"""
    b=rng(i,4,400); h,p=thrift(b); dp=h.get(7) or h.get(5) or h.get(8); return 0,dp[1],4+p,h[3],h[2],h[1]
def wav(w,us=1<<60):
    fmt=w.find(b"fmt "); tag,ch,sr,_,_,bits=struct.unpack("<HHIIHH",w[fmt+8:fmt+24]); q=w.find(b"data",fmt,20000); dl=struct.unpack("<I",w[q+4:q+8])[0]; d=w[q+8:q+8+dl]; bs=bits//8*ch; d=d[:len(d)//bs*bs]
    if bits==16: x=np.frombuffer(d,"<i2").astype(np.float32)/32768
    elif bits==24: z=np.frombuffer(d,np.uint8).reshape(-1,3).astype(np.int32); x=((z[:,0]|(z[:,1]<<8)|(z[:,2]<<16))<<8>>8).astype(np.float32)/8388608
    elif bits==32 and tag in(3,65534): x=np.frombuffer(d,"<f4").astype(np.float32)
    else: x=np.frombuffer(d,"<i4").astype(np.float32)/2147483648
    return x.reshape(-1,ch),sr,min(dl,us)/bs/sr
if __name__=="__main__":
    import sys
    t=time.time(); _,nv,a,cs,us,ty=pages1(int(sys.argv[1])); print("values in page",nv,"MB",cs/1e6); w=unsnap(rng(int(sys.argv[1]),a,6_000_000),1<<62); k=w.find(b"RIFF",0,200); x,sr,d=wav(w[k:],us); print(x.shape,sr,"full %.1fs"%d,"%.1fs"%(time.time()-t),np.abs(x).max())
