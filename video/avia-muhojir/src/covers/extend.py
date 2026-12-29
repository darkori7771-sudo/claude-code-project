"""Continue the jacket beyond the footage frame so the shoulders are complete (LaMa). usage: extend.py FRAME[,FRAME]"""
import sys, time, numpy as np, cv2, onnxruntime as ort; S='/work/avia'; W,H=1080,1920; PL,PR=300,380
so=ort.SessionOptions(); so.intra_op_num_threads=2; net=ort.InferenceSession(S+'/models/lama_fp32.onnx',so,providers=['CPUExecutionProvider']); names=[i.name for i in net.get_inputs()]
def lama(im,mk):
    h,w=im.shape[:2]; a=cv2.resize(im,(512,512),interpolation=cv2.INTER_AREA); m=(cv2.resize(mk.astype(np.float32),(512,512),interpolation=cv2.INTER_LINEAR)>.02).astype(np.float32); o=net.run(None,{names[0]:a.transpose(2,0,1)[None].astype(np.float32),names[1]:m[None,None]})[0][0].transpose(1,2,0); o=o/255. if o.max()>2 else o; return cv2.resize(o.astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC).clip(0,1)
def contour(pts,n=400):
    p=np.array(pts,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; from scipy.interpolate import PchipInterpolator as Pc; s=np.linspace(0,d[-1],n); return np.stack([Pc(d,p[:,0])(s),Pc(d,p[:,1])(s)],1)
for I in map(int,sys.argv[1].split(',')):
    t=time.time(); z=np.load(S+f'/cv/p{I}.npz'); f=z['rgb'].astype(np.float32)/65535; a=z['a'].astype(np.float32)/65535; sk=z['skin']; yl=int(np.argmax(a[1000:,4]>.5))+1000; yr=int(np.argmax(a[1000:,1075]>.5))+1000; WW=W+PL+PR
    F=np.zeros((H,WW,3),np.float32); F[:,PL:PL+W]=f; A=np.zeros((H,WW),np.float32); A[:,PL:PL+W]=a
    Lc=contour([(PL+6,yl-2),(PL-60,yl+30),(PL-124,yl+84),(PL-178,yl+168),(PL-214,yl+290),(PL-236,yl+440),(PL-246,yl+600),(PL-250,yl+900)]); Rc=contour([(PL+W-6,yr-2),(PL+W+66,yr+30),(PL+W+132,yr+80),(PL+W+196,yr+160),(PL+W+246,yr+280),(PL+W+280,yr+430),(PL+W+298,yr+590),(PL+W+306,yr+900)])
    m=np.zeros((H,WW),np.uint8); cv2.fillPoly(m,[np.round(np.vstack([Lc,[(PL+6,H+200)]])*16).astype(np.int32)],255,cv2.LINE_AA,4); cv2.fillPoly(m,[np.round(np.vstack([Rc,[(PL+W-6,H+200)]])*16).astype(np.int32)],255,cv2.LINE_AA,4); new=m.astype(np.float32)/255; new[:,PL+6:PL+W-6]=0
    bgc=np.array([.42,.55,.70],np.float32); C=F*A[...,None]+bgc*(1-A[...,None]); hole=np.maximum(new,0)>.02; out=F.copy()
    for x0,x1,y0 in ((PL-270,PL+300,yl-70),(PL+W-300,PL+W+330,yr-70)):
        y1=H; im=C[y0:y1,x0:x1].copy(); hm=(A[y0:y1,x0:x1]<.97); ed=PL-x0 if x0<PL else PL+W-x0
        # hide the last pixels of the footage edge as well, they are darkened by the lens
        if x0<PL: hm[:,ed:ed+7]|=(A[y0:y1,PL:PL+7]>.5)
        else: hm[:,ed-7:ed]|=(A[y0:y1,PL+W-7:PL+W]>.5)
        r=lama(im,hm); hn=hole[y0:y1,x0:x1].copy(); hn=(hn|hm)&(np.arange(x0,x1)[None]<PL+8 if x0<PL else np.arange(x0,x1)[None]>=PL+W-8); g=cv2.GaussianBlur(hn.astype(np.float32),(0,0),2.); g=np.maximum(g,hn)[...,None]; hm=hn; q=im*(1-g)+r*g; out[y0:y1,x0:x1]=np.where((hm|(A[y0:y1,x0:x1]>.02))[...,None],np.where(g>0,q,out[y0:y1,x0:x1]),out[y0:y1,x0:x1])
    A2=np.maximum(A,cv2.GaussianBlur(new,(0,0),1.1)); SK=np.zeros((H,WW),np.uint8); SK[:,PL:PL+W]=sk
    np.savez(S+f'/cv/e{I}.npz',rgb=(out.clip(0,1)*65535+.5).astype(np.uint16),a=(A2*65535+.5).astype(np.uint16),skin=SK,lm=z['lm']+np.array([PL,0],np.float32)); o=(out*A2[...,None]+np.array([.16,.47,.80])*(1-A2[...,None]))*255; cv2.imwrite(S+f'/cv/e{I}.jpg',cv2.resize(o[150:],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA).clip(0,255).astype(np.uint8)[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,92]); print(I,'extended',yl,yr,round(time.time()-t,1),flush=True)
