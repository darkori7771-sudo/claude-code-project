"""3D flight paths shared by Blender (plane passes) and the compositor (route lines). Camera space: x right, y up, z = depth in front of the lens."""
import numpy as np, math, json, sys
from scipy.interpolate import PchipInterpolator, CubicSpline
FPS=30
def nrm(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
class Path:
    """keys: t,x,y,z(depth) ; fov vertical"""
    def __init__(s,keys,fov,length,bank=1.0,up=(0,1,0),t0=None,t1=None,smooth=True):
        k=np.array(keys,float); s.t=k[:,0]; s.f=CubicSpline(k[:,0],k[:,1:4],bc_type='natural') if smooth else PchipInterpolator(k[:,0],k[:,1:4]); s.fov=fov; s.L=length; s.bank=bank; s.up=np.array(up,float); s.t0=t0 if t0 is not None else k[0,0]; s.t1=t1 if t1 is not None else k[-1,0]
    def pos(s,t): return s.f(np.asarray(t,float))
    def pose(s,t):
        e=.02; p=s.pos(t); v=(s.pos(t+e)-s.pos(t-e))/(2*e); a=(s.pos(t+e)-2*p+s.pos(t-e))/e**2; f=nrm(v); g=np.array([0,9.0,0.])*1.0; lat=a-(a@f)*f; u=nrm(s.up*4.0+lat*s.bank); u=nrm(u-(u@f)*f); return p,f,u
    def proj(s,P,W=1080,H=1920):
        P=np.asarray(P,float); tv=math.tan(math.radians(s.fov/2)); x=P[...,0]/(P[...,2]*tv*W/H); y=P[...,1]/(P[...,2]*tv); return np.stack([(x+1)/2*W,(1-y)/2*H],-1)
SH={}
# hook: sweeps across the chest, climbs on the right, passes behind the head, leaves top-left
SH['hook']=Path([(-.10,-1.52,-.66,2.05),(.12,-.32,-.60,1.80),(.34,.33,-.40,2.20),(.60,.56,.20,3.05),(.88,.36,.92,4.10),(1.16,-.34,1.42,5.30),(1.48,-1.60,2.05,7.2),(1.80,-3.4,2.9,10.)],46,1.02,bank=.050,t0=-.10,t1=1.60)
# small plane coming out from behind the name card, up the free space on the right
SH['card']=Path([(5.40,-.10,-.50,3.4),(5.75,.10,-.37,3.35),(6.12,.36,.0,3.45),(6.55,.50,.55,3.8),(7.05,.55,1.28,4.6),(7.6,.78,2.6,6.4)],40,.95,bank=.35,t0=5.40,t1=7.45)
# slow pass far behind the speaker while he talks about the price
SH['back']=Path([(29.2,-2.9,1.02,6.2),(30.4,-1.1,1.28,6.0),(31.6,.75,1.62,6.1),(32.9,2.9,2.05,6.6)],40,2.5,bank=.25,t0=29.2,t1=32.9)
# end card hero: drifts in from the left-bottom and floats
SH['end']=Path([(36.4,-3.3,.02,8.4),(36.95,-1.15,.66,7.3),(37.5,-.20,.93,6.8),(38.4,.06,1.02,6.65),(39.4,.24,1.08,6.5)],36,2.32,bank=.12,t0=36.5,t1=39.0)
# take-off: low camera, the jet climbs over the lens against the sunset
SH['take']=Path([(8.10,1.35,-1.05,11.0),(8.28,.80,-.10,7.6),(8.48,.10,.72,4.8),(8.66,-.75,1.42,3.0),(8.84,-2.1,2.2,1.9)],44,2.6,bank=.02,t0=8.14,t1=8.78)
# above the clouds: chase view from high behind-right, clouds from the aerial plate below
SH['cloud']=Path([(26.2,.62,-.92,7.2),(26.6,.20,-.36,7.0),(27.0,-.18,.22,6.9),(27.4,-.55,.80,6.9)],40,3.1,bank=.10,up=(.10,.55,-.83),t0=26.30,t1=27.18)
def frames(n): p=SH[n]; return list(range(int(math.ceil(p.t0*FPS-1e-6)) if p.t0>0 else 0,int(p.t1*FPS)+1))
def export(n):
    p=SH[n]; out={'fov':p.fov,'frames':{}}
    for i in range(frames(n)[0]-1,frames(n)[-1]+2):
        q,f,u=p.pose(i/FPS); out['frames'][i]=dict(p=q.tolist(),f=f.tolist(),u=u.tolist(),L=p.L)
    return out
if __name__=='__main__':
    for n in SH: 
        json.dump(export(n),open(f'/work/avia/work/3d/{n}.json','w')); P=SH[n]; print(n,frames(n)[0],frames(n)[-1],[P.proj(P.pos(t)).round().tolist() for t in np.linspace(P.t0,P.t1,8)])
