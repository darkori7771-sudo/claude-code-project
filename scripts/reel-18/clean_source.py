# Repair the single frames whose colour planes are damaged (every 120th) from motion-compensated neighbours; write intra-only lossless 10-bit
import subprocess,numpy as np,cv2
W,H=1080,1920; cw,ch=W//2,H//2; n=W*H*3//2*2
bad=set(range(120,1744,120))
dec=subprocess.Popen(["ffmpeg","-v","error","-i","src/video/source.mov","-an","-pix_fmt","yuv420p10le","-f","rawvideo","-"],stdout=subprocess.PIPE,bufsize=10**8)
enc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","yuv420p10le","-s",f"{W}x{H}","-r","30","-i","-","-c:v","ffv1","-level","3","-g","1","-slices","16","-threads","4","-color_range","tv","-colorspace","bt2020nc","-color_trc","arib-std-b67","-color_primaries","bt2020","work/clean.mkv"],stdin=subprocess.PIPE)
def rd():
    b=dec.stdout.read(n); return np.frombuffer(b,np.uint16).copy() if len(b)==n else None
def planes(f): return f[:W*H].reshape(H,W),f[W*H:W*H+cw*ch].reshape(ch,cw),f[W*H+cw*ch:].reshape(ch,cw)
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def small(y): return cv2.resize((y>>2).astype(np.uint8),(cw,ch),interpolation=cv2.INTER_AREA)
gx,gy=np.meshgrid(np.arange(cw,dtype=np.float32),np.arange(ch,dtype=np.float32))
prev=None;cur=rd();i=0
while cur is not None:
    nxt=rd()
    if i in bad and prev is not None and nxt is not None:
        yc,uc,vc=planes(cur); a=small(yc); acc=[]
        for o in (prev,nxt):
            yo,uo,vo=planes(o); fl=dis.calc(a,small(yo),None); mx,my=gx+fl[...,0],gy+fl[...,1]
            acc.append([cv2.remap(q.astype(np.float32),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE) for q in (uo,vo)])
        uc[:]=np.round((acc[0][0]+acc[1][0])/2); vc[:]=np.round((acc[0][1]+acc[1][1])/2)
    enc.stdin.write(cur.tobytes()); prev,cur=cur,nxt; i+=1
enc.stdin.close(); enc.wait(); print("frames",i,"repaired",len([b for b in bad if b<i]))
