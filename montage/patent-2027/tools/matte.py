# per-scene person matte (RVM), half-res proxies and face boxes
import subprocess, numpy as np, cv2, onnxruntime as ort, sys, json, time
a,b,ratio,thr,out=int(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
W,H=1080,1920
vf=f"select='between(n,{a},{b-1})',scale=in_color_matrix=bt2020nc:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int,format=gbrp10le,lut3d=../work/hlg709.cube:interp=trilinear,format=rgb24"
p=subprocess.Popen(["ffmpeg","-v","error","-threads","1","-ss",f"{max(a/30-2,0):.4f}","-copyts","-i","../src/source.mov","-vf",vf.replace(f"select='between(n,{a},{b-1})'",f"select='between(t,{a/30-0.005},{(b-1)/30+0.005})'"),"-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
so=ort.SessionOptions(); so.intra_op_num_threads=thr
matte=len(sys.argv)<=6 or sys.argv[6]!="nomatte"
if matte: s=ort.InferenceSession("models/rvm/rvm_resnet50_fp32.onnx",so,providers=["CPUExecutionProvider"])
det=cv2.FaceDetectorYN.create("models/yunet/face_detection_yunet_2023mar.onnx","",(540,960),0.6,0.3,50)
r=[np.zeros((1,1,1,1),np.float32)]*4; dr=np.array([ratio],np.float32); faces={}; t0=time.time(); n=a
while True:
    buf=p.stdout.read(W*H*3)
    if len(buf)<W*H*3: break
    im=np.frombuffer(buf,np.uint8).reshape(H,W,3)
    half=cv2.resize(im,(540,960),interpolation=cv2.INTER_AREA); hb=cv2.cvtColor(half,cv2.COLOR_RGB2BGR)
    cv2.imwrite(f"../work/proxy/{n:05d}.jpg",hb,[cv2.IMWRITE_JPEG_QUALITY,92])
    _,fc=det.detect(hb)
    if fc is not None: faces[n]=[[round(float(v)*(2 if i<14 else 1),2) for i,v in enumerate(f)] for f in fc]
    if matte:
        x=im.astype(np.float32).transpose(2,0,1)[None]/255
        if n==a:                                   # warm up the recurrent state on the first frame
            for _ in range(3): _,_,*r=s.run(None,{"src":x,"r1i":r[0],"r2i":r[1],"r3i":r[2],"r4i":r[3],"downsample_ratio":dr})
        fgr,pha,*r=s.run(None,{"src":x,"r1i":r[0],"r2i":r[1],"r3i":r[2],"r4i":r[3],"downsample_ratio":dr})
        cv2.imwrite(f"../work/matte/{n:05d}.png",(np.clip(pha[0,0],0,1)*255+0.5).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,1])
    n+=1
    if (n-a)%50==0: print(n,round(time.time()-t0,1),flush=True)
json.dump(faces,open(f"../work/faces_{out}.json","w")); print("DONE",out,a,b,n-a,round(time.time()-t0,1),flush=True)
