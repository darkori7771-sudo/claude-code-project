"""Map sequence timing: camera path, routes, plane pose. Shared by the Earth renderer, Blender plane pass and the compositor."""
import numpy as np, math
from earth import *
FPS=30; T0,T1=8.55,13.10          # seconds on the master timeline
TJ=(38.56,68.77); MSK=(55.75,37.62); A=ll(*TJ); B=ll(*MSK)
SUN=norm(ll(20,6)+.10*ll(70,40))
DEST=[(55.75,37.62),(41.0,28.9),(25.2,55.3),(43.2,76.9),(39.9,116.4),(28.6,77.2),(52.5,13.4),(48.85,2.35),(51.5,-.1),(37.5,127.0),(13.75,100.5),(30.05,31.25),(59.9,30.3),(56.8,60.6),(1.35,103.8),(40.4,-3.7)]
def ease(t): t=np.clip(t,0,1); return t*t*t*(t*(6*t-15)+10)
def eio(t,p=2.4): t=np.clip(t,0,1); return t**p/(t**p+(1-t)**p)
def lerp(a,b,t): return a+(b-a)*t
def tang(p,q): return norm(q-(q@p)*p)
HA=.040
BUL=.075
def arc(p,q,t,h,b=None): 
    # great circle with altitude and a sideways bulge, so both legs read as separate curves
    t=np.asarray(t,float); g=slerp(p,q,t); b=(BUL if h==HA else 0.) if b is None else b; sd=norm(np.cross(p,q)); g=norm(g+sd*(b*4*t*(1-t))[...,None]); return g*(1+h*4*t*(1-t))[...,None]
def plane_state(t):
    """returns position (unit earth radii), forward, up, scale, visible"""
    if t<9.86:   u=eio((t-8.93)/(9.80-8.93),1.7); f=lambda s:arc(A,B,s,HA); d=1
    elif t<11.06: u=eio((t-9.98)/(10.98-9.98),1.7); f=lambda s:arc(B,A,s,HA); d=1
    else: return None
    u=min(max(u,1e-3),1-1e-3); p=f(np.array([u]))[0]; e=2e-3; fwd=norm(f(np.array([min(u+e,1)]))[0]-f(np.array([max(u-e,0)]))[0]); return p,fwd,u,(0 if t<9.86 else 1)
# camera keys: time, route fraction of target, tilt, dist, fov, shift y, heading blend(0 route,1 north), target lat/lon override weight
def cam_at(t):
    hr=lambda f:(tang(slerp(A,B,f),B))
    # phase 1: low over the Pamirs -> settle to see both ends
    k1=ease((t-8.55)/(9.75-8.55)); f1=lerp(.10,.30,k1); ti1=lerp(56,44,k1); d1=lerp(.34,.70,k1)
    # phase 2: slow push while plane returns
    k2=ease((t-9.70)/(11.05-9.70)); f=lerp(f1,.27,k2); ti=lerp(ti1,46.5,k2); d=lerp(d1,.63,k2)
    # phase 3: pull out to the globe
    k3=eio((t-10.95)/(12.55-10.95),2.6); f=lerp(f,.0,ease((t-10.95)/1.2)); ti=lerp(ti,3.0,ease((t-10.95)/1.25)); d=math.exp(lerp(math.log(d),math.log(3.62),k3)); d+=.16*max(0,t-12.4)
    T=slerp(A,B,max(f,1e-4)); h1=hr(max(f,1e-4)); nth=norm(np.array([0,0,1.])-T[2]*T); w=ease((t-10.95)/1.35); h=norm(h1*(1-w)+nth*w)
    # drift the globe a little so the routes wrap around it
    lon=lerp(0,-9,ease((t-11.2)/2.2)); a=math.radians(lon); Rz=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]); T2=norm(Rz@T*1.0+0*T); T=norm(T*(1-w)+T2*w); 
    roll=lerp(-3.5,2.5,ease((t-8.55)/2.5))*(1-w)
    sy=lerp(-.06,-.15,ease((t-8.55)/1.2)); sy=lerp(sy,-.09,w)
    return camera(T,h-(h@T)*T,ti,d,lerp(46,40,w),roll,(0,sy))
def params(t):
    pj=np.exp(-((t-8.86)/.10)**2)*.6
    return dict(tj=ease((t-8.62)/.3)*(1-.45*ease((t-11.6)/.8)),tje=ease((t-8.62)/.25)*(1+pj)*(1-.35*ease((t-11.8)/.8)),ru=ease((t-9.42)/.3)*(1-ease((t-11.1)/.7)),cloud=.80,cloudrot=(t-8.5)*.10)
