"""Phone poses (shared by Blender and the compositor). Camera space: x right, y up, z depth."""
import numpy as np, math, json
FPS=30; PW,PH,PT=.715,1.47,.080; SW,SH=.667,1.422          # body and screen size (1 unit = 10 cm)
def ease(t): t=np.clip(t,0,1); return t*t*t*(t*(6*t-15)+10)
def out(t,p=3): t=np.clip(t,0,1); return 1-(1-t)**p
def spring(t,f=2.2,d=5.2): return 1-math.exp(-d*t)*math.cos(2*math.pi*f*t) if t>0 else 0.
def lerp(a,b,t): return a+(b-a)*t
def pose_a(t):
    """21.50-24.35 : contact page, tap, saved"""
    k=out((t-21.50)/.62,3.4); s=spring(t-21.56,1.25,5.0); x=lerp(.55,.0,k); y=lerp(-2.7,-.212,k); z=lerp(4.3,3.376,k); yaw=lerp(-62,-15,s); pit=lerp(34,7,s); rol=lerp(24,2.6,s)
    d=ease((t-22.0)/2.2); yaw+=22*d; pit-=3.5*d; rol-=4.0*d; z-=.10*d
    tap=t-23.04
    if tap>0: q=math.exp(-tap*16)*math.sin(tap*52); z+=.050*q; pit+=2.6*q; y-=.010*q
    p=np.exp(-((t-23.04)/.045)**2); z+=.040*p; pit+=1.6*p
    e=ease((t-24.02)/.32); z-=1.15*e; yaw+=26*e
    return (x,y,z),(yaw,pit,rol)
def pose_b(t):
    """25.60-26.45 : ticket insert, close dutch angle"""
    d=(t-25.60)/.85; return (lerp(.10,-.02,d),lerp(-.16,-.02,d),lerp(2.75,2.52,d)),(lerp(34,20,d),lerp(17,11,d),lerp(-17,-11,d))
FOV={'phone':30.,'phone2':34.}
def mat(rot):
    y,p,r=[math.radians(v) for v in rot]; Ry=np.array([[math.cos(y),0,math.sin(y)],[0,1,0],[-math.sin(y),0,math.cos(y)]]); Rx=np.array([[1,0,0],[0,math.cos(p),-math.sin(p)],[0,math.sin(p),math.cos(p)]]); Rz=np.array([[math.cos(r),-math.sin(r),0],[math.sin(r),math.cos(r),0],[0,0,1]]); return Ry@Rx@Rz
def corners(name,t,w=SW,h=SH,zf=PT/2+.0045,W=1080,H=1920):
    """projected screen corners TL,TR,BR,BL ; model space: x right, y up, z towards the viewer"""
    p,r=(pose_a if name=='phone' else pose_b)(t); M=mat(r); q=np.array([[-w/2,h/2,zf],[w/2,h/2,zf],[w/2,-h/2,zf],[-w/2,-h/2,zf]])@M.T; X=q[:,0]+p[0]; Y=q[:,1]+p[1]; Z=p[2]-q[:,2]; tv=math.tan(math.radians(FOV[name]/2)); return np.stack([(X/(Z*tv*W/H)+1)/2*W,(1-Y/(Z*tv))/2*H],1)
RANGE={'phone':(int(21.50*FPS),int(24.36*FPS)+1),'phone2':(int(25.58*FPS),int(26.46*FPS)+1)}
if __name__=='__main__':
    for n in RANGE:
        o={'fov':FOV[n],'frames':{}}
        for i in range(RANGE[n][0]-1,RANGE[n][1]+2): p,r=(pose_a if n=='phone' else pose_b)(i/FPS); o['frames'][i]=dict(p=[float(v) for v in p],m=mat(r).tolist())
        json.dump(o,open(f'/work/avia/work/3d/{n}.json','w')); print(n,RANGE[n],corners(n,(sum(RANGE[n])/2)/FPS).round().tolist())
