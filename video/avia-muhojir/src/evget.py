import sys; sys.path.insert(0,'/work/avia/tools')
from evtar import *
F=json.load(open(D+'evfirst.json')); names=[f[1] for f in F]; import bisect
def find(name):
    i=max(0,bisect.bisect_right(names,name)-1); u=B%F[i][0]; lo,hi=0,F[i][2]; CH=5*1024*1024
    for step in range(60):
        mid=(lo+hi)//2//512*512
        if hi-lo<CH*2: mid=lo//512*512
        a=mid; got=None
        while a<hi+CH and got is None:
            buf,_=rng(u,a,min(a+CH-1,F[i][2]-1)); hs=[h for h in headers_in(buf,a) if h[1].endswith('.mp4')]
            for h in hs:
                if h[1]==name: return u,h
            if hs: got=hs
            else: a+=CH
        if not got: return None
        if got[0][1]>name: hi=mid
        elif got[-1][1]<name: lo=got[-1][0]+512+(got[-1][2]+511)//512*512
        else: return None
        if lo>=hi: return None
def get(n):
    fn=D+'ev/'+n
    if os.path.exists(fn): return n,'have'
    r=find(n)
    if not r: return n,'NOT FOUND'
    u,(o,_,s)=r; b,_=rng(u,o+512,o+512+s-1); open(fn,'wb').write(b); return n,s
os.makedirs(D+'ev',exist_ok=True)
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(get,sys.argv[1:]): print(r,flush=True)
