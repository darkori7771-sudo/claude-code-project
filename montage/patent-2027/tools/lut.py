# HLG / BT.2020 -> SDR BT.709 3D LUT with highlight roll-off (luminance-preserving), 65^3
import numpy as np, sys
a,b,c=0.17883277,0.28466892,0.55991073
def inv_oetf(e):
    return np.where(e<=0.5,(e**2)/3,(np.exp((e-c)/a)+b)/12)
M=np.array([[1.660491,-0.587641,-0.072850],[-0.124550,1.132900,-0.008349],[-0.018151,-0.100579,1.118730]])
def shoulder(x,k=0.62,wmax=1.94):
    # perceptual-domain roll-off: identity below k, smooth hermite to 1.0 at wmax
    t=np.clip((x-k)/(wmax-k),0,1)
    h=(2*t**3-3*t**2+1)*k+(t**3-2*t**2+t)*(wmax-k)+(-2*t**3+3*t**2)*1.0
    return np.where(x<k,x,h)
def convert(rgb,exposure=1.0,gamma=1.12):
    E=inv_oetf(np.clip(rgb,0,1))
    Y=(0.2627*E[...,0]+0.6780*E[...,1]+0.0593*E[...,2])[...,None]
    L=E*np.power(np.maximum(Y,1e-6),gamma-1.0)
    ref=0.26496**gamma
    L=L/ref*exposure                      # diffuse white = 1
    L=L@M.T
    lum=(0.2126*L[...,0]+0.7152*L[...,1]+0.0722*L[...,2])[...,None]
    lum=np.maximum(lum,1e-6)
    mx=np.maximum(L.max(-1,keepdims=True),1e-6)
    n=0.55*mx+0.45*lum
    p=np.power(n,1/2.4); q=shoulder(p); s=(q/p)**2.4
    L=L*s
    lum2=np.clip(lum*s,0,1)
    # soft gamut compression towards luminance
    mn=L.min(-1,keepdims=True); mx=L.max(-1,keepdims=True)
    k1=np.where(mn<0,lum2/np.maximum(lum2-mn,1e-6),1.0); k2=np.where(mx>1,(1-lum2)/np.maximum(mx-lum2,1e-6),1.0)
    k=np.clip(np.minimum(k1,k2),0,1); L=lum2+(L-lum2)*k
    return np.clip(L,0,1)**(1/2.3)
if __name__=="__main__":
    N=65; g=np.linspace(0,1,N)
    B,G,R=np.meshgrid(g,g,g,indexing="ij")
    out=convert(np.stack([R,G,B],-1),exposure=float(sys.argv[2]) if len(sys.argv)>2 else 1.0)
    with open(sys.argv[1],"w") as f:
        f.write(f"LUT_3D_SIZE {N}\n"); np.savetxt(f,out.reshape(-1,3),fmt="%.6f")
