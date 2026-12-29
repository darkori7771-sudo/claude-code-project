import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import diags, identity
from scipy.sparse.linalg import splu
S='/work/avia'
F=np.load(S+'/work/plate/landmarks.npz')['face'][:,:,:2].astype(np.float64); n=len(F)
idx=[33,133,362,263,168,6,197,195,5,10,151,9,8,109,338,67,297,103,332,54,284,21,251,162,389,127,356,234,454]
P=F[:,idx]; ref=P.mean(0); ref=ref-ref.mean(0); par=[]
for i in range(n):
    q=P[i]; c=q.mean(0); qc=q-c; a=(ref*qc).sum()/(ref**2).sum(); b=(ref[:,0]*qc[:,1]-ref[:,1]*qc[:,0]).sum()/(ref**2).sum(); par.append([c[0],c[1],np.hypot(a,b),np.arctan2(b,a)])
par=np.array(par); c=gaussian_filter1d(par,0.6,axis=0)
def smooth_box(c,L,w1=1.,w2=40.,w3=400.,rho=0.02,it=3000):
    # smoothest path with |p-c|<=L  (ADMM)
    D1=diags([-1,1],[0,1],shape=(n-1,n),dtype=float); D2=diags([1,-2,1],[0,1,2],shape=(n-2,n),dtype=float); D3=diags([-1,3,-3,1],[0,1,2,3],shape=(n-3,n),dtype=float)
    Q=w1*D1.T@D1+w2*D2.T@D2+w3*D3.T@D3
    lu=splu((Q+rho*identity(n)).tocsc()); z=np.zeros(n); u=np.zeros(n)
    for k in range(it):
        p=lu.solve(rho*(c+z-u)); z=np.clip(p-c+u,-L,L); u=u+p-c-z
    return c+np.clip(p-c,-L,L)
px=smooth_box(c[:,0],15.); py=smooth_box(c[:,1],25.); ps=smooth_box(c[:,2]*1000,4.)/1000; pr=smooth_box(np.degrees(c[:,3]),.4)
M=[]
for i in range(n):
    cx,cy=c[i,0],c[i,1]; s=ps[i]/c[i,2]; r=np.radians(pr[i])-c[i,3]; ca,sa=np.cos(r)*s,np.sin(r)*s
    M.append([[ca,-sa,px[i]-ca*cx+sa*cy],[sa,ca,py[i]-sa*cx-ca*cy]])
M=np.array(M); np.save(S+'/work/plate/stab.npy',M)
a=np.stack([(P[i]@M[i,:,:2].T+M[i,:,2]).mean(0) for i in range(n)])
def hf(q): return (q-gaussian_filter1d(q,5,axis=0)).std(0)
print('hf shake before',hf(par[:,:2]).round(2),'after',hf(a).round(2)); print('accel before',np.diff(par[:,:2],2,axis=0).std(0).round(2),'after',np.diff(a,2,axis=0).std(0).round(2))
co=np.array([[0,0],[1080,0],[0,1920],[1080,1920]],float); o=np.stack([co@M[i,:,:2].T+M[i,:,2] for i in range(n)])
print('overshoot L/R/T/B',o[:,[0,2],0].max().round(1),(1080-o[:,[1,3],0].min()).round(1),o[:,:2,1].max().round(1),(1920-o[:,2:,1].min()).round(1))
lm=np.stack([F[i]@M[i,:,:2].T+M[i,:,2] for i in range(n)]); np.save(S+'/work/plate/lm_stab.npy',lm.astype(np.float32))
print('chin y',lm[:,152,1].min().round(),lm[:,152,1].max().round(),'chin x',lm[:,152,0].min().round(),lm[:,152,0].max().round())
