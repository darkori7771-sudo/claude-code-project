"""Compose the reel.  render.py stills t1,t2,...   |   render.py range K0 K1 out.mkv"""
import sys, subprocess, numpy as np, cv2, skia, time
from footage import *
import camera as cam, gfx, scenes
CUTS=[SEG[j]['out'] for j in (2,3,4)]
def block(f,D,s,x0,y0,e,k):
    """speaker picture inside the destination rectangle"""
    X,Y,w,h=D[:4]; ix,iy=int(np.floor(X)),int(np.floor(Y)); w2,h2=int(np.ceil(X+w))-ix,int(np.ceil(Y+h))-iy
    o=warp(f,s,x0,y0,w2,h2,ix,iy); yr=(np.arange(h2,dtype=np.float32)+iy-Y)/h*1919; t=np.clip((yr-1290)/610,0,1); o=o*(1-.24*(1-e)*t*t*(3-2*t))[:,None,None]
    if e<1:                                                 # calm the bright zip pull behind the captions
        q=lambda a,b:(lambda u:u*u*(3-2*u))(np.clip((yr-a)/(b-a),0,1)); band=(q(1395,1440)*(1-q(1650,1720))*(1-e))[:,None]; r0=np.where(band[:,0]>0)[0]
        if len(r0):
            A,B=r0[0],r0[-1]+1; Y=o[A:B]@np.float32([.2126,.7152,.0722]); Y=cv2.GaussianBlur(Y,(0,0),1.5); w=np.clip((Y-.34)/.30,0,1); o[A:B]*=(1-.52*band[A:B]*w*w*(3-2*w))[...,None]
    a,b=(k*37)%64,(k*23)%64; return ix,iy,np.clip(o*255+NOISE[a:a+h2,b:b+w2]+.5,0,255).astype(np.uint8)
def backdrop(f,k):
    s=cv2.resize(f,(54,96),interpolation=cv2.INTER_AREA); s=cv2.GaussianBlur(s,(0,0),3.4,borderType=cv2.BORDER_REPLICATE); y=s.mean(2,keepdims=True); s=(y+(s-y)*.75)
    b=cv2.resize(s,(1080,1920),interpolation=cv2.INTER_CUBIC)*np.float32([.40,.425,.48]); a,c=(k*29)%64,(k*41)%64
    return np.clip(b*255+NOISE[a:a+1920,c:c+1080]+.5,0,255).astype(np.uint8)
class Renderer:
    def __init__(s): s.m=Mezz(); s.m2=Mezz()
    def frame(s,k):
        i=int(SRCI[k]); f=prepare(s.m.get(i),i); D,sc,x0,y0,e=cam.view(k); A=np.empty((1920,1080,4),np.uint8); A[...,3]=255; t=k/FPS
        if e<=0:
            A[...,:3]=block(f,D,sc,x0,y0,0.,k)[2]; S=skia.Surface(A); c=S.getCanvas()
        else:
            A[...,:3]=backdrop(f,k); S=skia.Surface(A); c=S.getCanvas(); ix,iy,b=block(f,D,sc,x0,y0,e,k)
            for kc in CUTS:                                 # hide the trimmed pauses with a short face-aligned dissolve
                if kc-3<=k<=kc+3:
                    j=int(SEGI[kc]); i2=SEG[j]['i0']+(k-kc) if k<kc else int(SRCI[kc-1])+(k-kc+1); wB=(k-kc+3.5)/7; w2=wB if k<kc else 1-wB
                    f2=prepare(s.m2.get(i2),i2); D2,s2,xx,yy,_=cam.view(k,i2); b2=block(f2,D2,s2,xx,yy,e,k)[2]; b=np.clip(b*(1-w2)+b2*w2+.5,0,255).astype(np.uint8)
            r=D[4]; rect=gfx.rr(*D[:4],r); g=min(1.,e*3)
            c.drawRRect(gfx.rr(D[0]+4,D[1]+14,D[2]-8,D[3]-6,r),gfx.P((0,0,0),.55*g,blur=24)); c.save(); c.clipRRect(rect,True)
            im=skia.Image.fromarray(np.ascontiguousarray(np.dstack([b,np.full(b.shape[:2],255,np.uint8)])),colorType=skia.kRGBA_8888_ColorType,copy=True); c.drawImage(im,ix,iy); c.restore()
            c.drawRRect(gfx.rr(D[0]+1.5,D[1]+1.5,D[2]-3,D[3]-3,max(r-1.5,0)),gfx.P((255,255,255),.92*gfx.clamp((e-.25)/.5),stroke=5))
        scenes.table(c,t); scenes.side(c,t); gfx.captions(c,t); S.flushAndSubmit(); return A
if __name__=='__main__':
    R=Renderer()
    if sys.argv[1]=='stills':
        for q in sys.argv[2].split(','):
            k=min(NF-1,int(round(float(q)*FPS))); A=R.frame(k); cv2.imwrite(f'{ROOT}/work/stills/s_{float(q):05.2f}.png',A[...,2::-1])
    else:
        k0,k1,out=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; t=time.time()
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1080x1920','-r','60','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+lanczos,format=yuv420p','-c:v','libx264','-qp','0','-preset','ultrafast','-threads','1','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',out],stdin=subprocess.PIPE)
        for k in range(k0,k1):
            p.stdin.write(R.frame(k).tobytes())
            if (k-k0)%60==59: print(k,round((time.time()-t)/(k-k0+1),3),'s/frame',flush=True)
        p.stdin.close(); p.wait(); print('done',out,round(time.time()-t,1),flush=True)
