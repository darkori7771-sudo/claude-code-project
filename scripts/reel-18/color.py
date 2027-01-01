# HLG/BT.2020 -> SDR/BT.709 tone mapping + gentle grade, as a function and as a 3D LUT (.cube)
import numpy as np
M2020_709=np.array([[1.660491,-0.587641,-0.072850],[-0.124550,1.132900,-0.008349],[-0.018151,-0.100579,1.118730]],np.float32)
a,b,c=0.17883277,0.28466892,0.55991073
def hlg_inv(e):
    e=np.clip(e,0,1); return np.where(e<=.5,e*e/3,(np.exp((e-c)/a)+b)/12)
def lum709(x): return x@np.array([.2126,.7152,.0722],np.float32)
def smoothstep(x,e0,e1):
    t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
def curve(x,toe=0.0,knee=.55,peak=4.9):
    # linear up to knee, then a smooth shoulder that reaches 1.0 at peak (Reinhard-extended on the excess)
    y=x.copy(); m=x>knee
    s=(x[m]-knee)/(1-knee); p=(peak-knee)/(1-knee)
    y[m]=knee+(1-knee)*(s*(1+s/p**2)/(1+s)); return y
def convert(rgb,exp=1.0,knee=.45,wb=(1,1,1),contrast=1.0,pivot=.42,sat=1.0,black=0.0,gamma=2.2,hi_desat=.35,shadow_lift=0.0,skin=None):
    sh=rgb.shape; x=hlg_inv(rgb.reshape(-1,3).astype(np.float32))
    ys=x@np.array([.2627,.6780,.0593],np.float32)
    L=x*np.maximum(ys,1e-6)[:,None]**0.2*1000.0         # display nits, system gamma 1.2
    v=(L@M2020_709.T)/203.0*exp*np.array(wb,np.float32)
    # gamut: pull negatives toward luminance
    y=np.maximum(lum709(v),1e-6)[:,None]; mn=v.min(1,keepdims=True)
    k=np.where(mn<0,y/(y-mn+1e-6),1.0); v=y+(v-y)*np.clip(k,0,1)
    # tone curve on a max/luma blend keeps hue, plus slight highlight desaturation
    mx=v.max(1); n=.5*mx+.5*y[:,0]; nt=curve(n,knee=knee,peak=4.9*exp); r=(nt/np.maximum(n,1e-6))[:,None]; o=v*r
    yo=lum709(o)[:,None]; d=hi_desat*smoothstep(nt,.75,1.0)[:,None]; o=yo+(o-yo)*(1-d)
    o=np.clip(o,0,None)
    over=o.max(1,keepdims=True); o=np.where(over>1,yo+(o-yo)*np.clip((1-yo)/np.maximum(over-yo,1e-6),0,1),o)
    e=np.clip(o,0,1)**(1/gamma)
    # grade in gamma space: filmic S-curve around pivot, saturation (vibrance-like), black point
    ye=lum709(e)[:,None]
    def s(t):
        u=np.clip(t,0,1); lo=pivot*np.power(u/pivot,contrast); hi=1-(1-pivot)*np.power((1-u)/(1-pivot),contrast); return np.where(u<pivot,lo,hi)
    yn=s(ye); yn=yn+shadow_lift*(1-yn)**4*yn*4
    e=yn+(e-ye)*(yn/np.maximum(ye,1e-4))**.6
    ye=lum709(e)[:,None]; ch=np.abs(e-ye).max(1,keepdims=True); e=ye+(e-ye)*(1+(sat-1)*(1-np.clip(ch*2.5,0,1)))
    e=np.clip((e-black)/(1-black),0,1)
    return e.reshape(sh)
def write_cube(path,n=49,**kw):
    g=np.linspace(0,1,n,dtype=np.float32); B,G,R=np.meshgrid(g,g,g,indexing="ij"); rgb=np.stack([R,G,B],-1).reshape(-1,3)
    o=convert(rgb,**kw)
    with open(path,"w") as f:
        f.write(f"LUT_3D_SIZE {n}\n"); np.savetxt(f,o,fmt="%.6f")
