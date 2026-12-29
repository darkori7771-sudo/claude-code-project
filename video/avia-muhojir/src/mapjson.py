import sys,json; sys.path.insert(0,'/work/avia/tools')
from mapscene import *
J={'sun':SUN.tolist(),'fov':46,'frames':{}}
for i in range(int(8.80*FPS),int(11.10*FPS)+1):
    t=i/FPS; p,f,u,leg=plane_state(min(max(t,8.931),11.055)); up=norm(p); e=.02
    # bank with the curve
    a=plane_state(min(max(t-e,8.931),11.05)); b=plane_state(min(max(t+e,8.94),11.055)); turn=np.cross(a[1],b[1])@up if a[3]==b[3] else 0.; side=norm(np.cross(up,f)); up=norm(up+side*np.clip(turn*3.2,-.5,.5))
    if 9.78<t<10.02:
        k=ease((t-9.78)/.24); f0=plane_state(9.78)[1]; f1=plane_state(10.02)[1]; ang=k; f=norm(f0*(1-k)+f1*k+norm(np.cross(norm(p),f0))*1.2*math.sin(math.pi*k)); up=norm(norm(p)+norm(np.cross(norm(p),f))*.8*math.sin(math.pi*k))
    cam=cam_at(t); L=.105; L*=min(1,max(.05,(t-8.90)/.16)) if t<9.1 else 1; L*=min(1,max(.05,(11.06-t)/.10)) if t>10.9 else 1
    J['frames'][i]=dict(p=p.tolist(),f=f.tolist(),u=up.tolist(),L=L,cam={k:(cam[k].tolist() if hasattr(cam[k],'tolist') else cam[k]) for k in cam})
json.dump(J,open('/work/avia/work/3d/map.json','w'))
