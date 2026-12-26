# frame QC on the rendered sequence: missing files, one-frame glitches, graphics over the face
import cv2, numpy as np, sys, os
from concurrent.futures import ProcessPoolExecutor
sys.argv=["x","0","1"]
from camera import matrix, FACE, CUTS
D=os.environ.get("FR","../reel/out/fr"); N=2414
def small(n):
    im=cv2.imread(f"{D}/f-{n:04d}.jpeg")
    if im is None: return None
    return cv2.resize(im,(270,480),interpolation=cv2.INTER_AREA).astype(np.int16)
def work(r):
    out=[]; a=small(r[0]-1) if r[0] else None; b=small(r[0])
    for n in range(r[0],r[1]):
        c=small(n+1) if n+1<N else None
        if b is None: out.append((n,"missing",0))
        elif a is not None and c is not None:
            ab=np.abs(a-b).max(2); bc=np.abs(b-c).max(2); ac=np.abs(a-c).max(2); g=((ab>26)&(bc>26)&(ac<14)).mean()*100       # appears / vanishes for a single frame
            out.append((n,"g",round(float(g),3)))
        if b is not None and n<2318 and not 498<=n<866 and n%6==0:
            base=cv2.imread(f"../work/base/{n:05d}.jpg"); full=cv2.imread(f"{D}/f-{n:04d}.jpeg"); M=matrix(n); x,y,w,h=FACE[min(n,2335)]; p=M@np.array([[x+w*.08,x+w*.92],[y+h*.02,y+h*.98],[1,1]]); x0,y0,x1,y1=[int(v) for v in (p[0,0],p[1,0],p[0,1],p[1,1])]
            if 0<=x0<x1<=1080 and 0<=y0<y1<=1920:
                q=np.abs(base[y0:y1,x0:x1].astype(int)-full[y0:y1,x0:x1]).max(2); cov=(q>30).mean()*100
                if cov>1.5: out.append((n,"over face",round(float(cov),1)))
        a,b=b,c
    return out
if __name__=="__main__":
    k=[(i*N//8,(i+1)*N//8) for i in range(8)]
    with ProcessPoolExecutor(4) as ex: R=sum(ex.map(work,k),[])
    G=np.zeros(N); 
    for n,t,v in R:
        if t=="g": G[n]=v
    np.save("../work/flicker.npy",G); miss=[r[0] for r in R if r[1]=="missing"]; face=[(r[0],r[2]) for r in R if r[1]=="over face"]
    iso=[(n,round(float(G[n]),2),round(float(max(G[max(n-2,0):n].max(initial=0),G[n+1:n+3].max(initial=0))),2)) for n in range(1,N-1) if G[n]>.12 and G[n]>3.0*max(G[n-1],G[n+1],.02)]
    print("frames",N,"missing",miss,"| isolated one-frame spikes:",iso,"| graphics over the face (frame, % of face):",face)
