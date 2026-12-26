# captions + file names of the CC0 instrumental collection, read by range requests (no audio is downloaded)
import pyarrow.parquet as pq, requests, io, json, sys, time
from concurrent.futures import ThreadPoolExecutor
U="https://huggingface.co/datasets/mrfakename/cc0-music-captioned/resolve/main/data/train-%05d-of-00591.parquet"
class R(io.RawIOBase):
    def __init__(s,u):
        s.s=requests.Session(); r=s.s.get(u,headers={"Range":"bytes=-262144"},timeout=60); r.raise_for_status(); s.u=r.url; s.n=int(r.headers["Content-Range"].split("/")[1]); s.t=r.content; s.p=0
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.n+o; return s.p
    def readinto(s,b): d=s.read(len(b)); b[:len(d)]=d; return len(d)
    def read(s,k=-1):
        k=s.n-s.p if k<0 else min(k,s.n-s.p); a=s.n-len(s.t)
        if s.p>=a: d=s.t[s.p-a:s.p-a+k]
        else: r=s.s.get(s.u,headers={"Range":f"bytes={s.p}-{s.p+k-1}"},timeout=60); r.raise_for_status(); d=r.content
        s.p+=len(d); return d
def one(i):
    for a in range(4):
        try:
            f=pq.ParquetFile(R(U%i)); t=f.read(columns=["text","audio.path"]); m=f.metadata; g=[]
            for k in range(m.num_row_groups): g+= [k]*m.row_group(k).num_rows
            return [dict(file=i,row=j,rg=g[j],path=(r["audio"] or {}).get("path"),text=r["text"]) for j,r in enumerate(t.to_pylist())]
        except Exception as e: err=e; time.sleep(2+3*a)
    print("fail",i,str(err)[:120],flush=True); return []
if __name__=="__main__":
    a,b=int(sys.argv[1]),int(sys.argv[2]); t=time.time()
    with ThreadPoolExecutor(24) as ex: L=sum(ex.map(one,range(a,b)),[])
    json.dump(L,open(f"../work/music/cc0_{a}_{b}.json","w"),ensure_ascii=False); print(len(L),"tracks",round(time.time()-t,1),"s")
