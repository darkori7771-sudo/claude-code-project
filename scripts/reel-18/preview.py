import sys,time; sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import comp; from comp import *
ts=[float(v) for v in sys.argv[1].split(",")]; out=sys.argv[2]; w=int(sys.argv[3]) if len(sys.argv)>3 else 360; S=Source(); L=[]
for t in ts:
    n=min(N-1,int(round(t*FPS))); q=time.time(); f=compose(n,S)[:,:,::-1].copy(); cv2.imwrite(R+f"work/pv_{t:.2f}.png",f) if len(ts)<=3 else None
    g=cv2.resize(f,(w,int(w*16/9)),interpolation=cv2.INTER_AREA); cv2.putText(g,f"{t:.2f}",(6,20),0,.6,(0,0,255),2); L.append(g)
S.close(); cv2.imwrite(out,np.hstack(L)); print("avg",round((time.time()-q),2),"s last frame")
