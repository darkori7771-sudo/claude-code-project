# usage: analyze.py idx n : faces (YuNet + 478-pt mesh) and background feature motion for a chunk of frames
import sys,subprocess,numpy as np,cv2,onnxruntime as ort,json
cv2.setNumThreads(1); k,N=int(sys.argv[1]),int(sys.argv[2]); T=1744; a=T*k//N; b=min(T,T*(k+1)//N+1)
w,h=540,960
p=subprocess.Popen(["ffmpeg","-v","error","-threads","1","-ss",f"{a/30:.6f}","-i","work/clean.mkv","-frames:v",str(b-a),"-vf",f"scale={w}:{h}:flags=area:in_color_matrix=bt2020nc:in_range=tv:out_range=pc,format=gbrp16le,lut3d=file=work/v0.cube:interp=trilinear,format=bgr24","-f","rawvideo","-"],stdout=subprocess.PIPE,bufsize=10**7)
det=cv2.FaceDetectorYN.create("models/onnx/yunet.onnx","",(w,h),0.6,0.3,50)
so=ort.SessionOptions(); so.intra_op_num_threads=1
lm=ort.InferenceSession("models/onnx/landmarks.onnx",so,providers=["CPUExecutionProvider"]); inp=lm.get_inputs()[0]
if k==0: print([(i.name,i.shape,i.type) for i in lm.get_inputs()],[(o.name,o.shape) for o in lm.get_outputs()],flush=True)
faces=[];mesh=[];mot=[];prev=None;pts0=None
for i in range(a,b):
    f=np.frombuffer(p.stdout.read(w*h*3),np.uint8).reshape(h,w,3)
    _,d=det.detect(f)
    fc=max(d,key=lambda r:r[2]*r[3]) if d is not None else np.full(15,np.nan,np.float32)
    faces.append(fc)
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
    if prev is not None:
        # background mask: exclude a generous person region (face box + body)
        m=np.full((h,w),255,np.uint8)
        if np.isfinite(fc[0]):
            x,y,ww,hh=fc[:4]; m[int(max(0,y-.35*hh)):,int(max(0,x-.30*ww)):int(min(w,x+1.30*ww))]=0; m[int(y+.85*hh):]=0
        q=cv2.goodFeaturesToTrack(prev,300,.01,8,mask=m)
        A=None;nn=0
        if q is not None and len(q)>8:
            r,st,_=cv2.calcOpticalFlowPyrLK(prev,g,q,None,winSize=(21,21),maxLevel=3); ok=st[:,0]==1
            A,inl=cv2.estimateAffinePartial2D(q[ok],r[ok],ransacReprojThreshold=1.0); nn=int(inl.sum()) if inl is not None else 0
        mot.append([i]+(A.ravel().tolist() if A is not None else [1,0,0,0,1,0])+[nn])
    prev=g
np.savez(f"work/an_{k}.npz",a=a,faces=np.array(faces),mot=np.array(mot)); print("chunk",k,a,b,"faces",int(np.isfinite(np.array(faces)[:,0]).sum()),flush=True)
