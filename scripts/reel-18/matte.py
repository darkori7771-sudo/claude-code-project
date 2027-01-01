# Robust Video Matting for a chunk (with warm-up), writes 8-bit alpha as lossless gray video
import sys,subprocess,numpy as np,onnxruntime as ort,time
k,N=int(sys.argv[1]),int(sys.argv[2]); T=1744; a=T*k//N; b=T*(k+1)//N; wa=max(0,a-12)
W,H=1080,1920
p=subprocess.Popen(["ffmpeg","-v","error","-threads","1","-ss",f"{wa/30:.6f}","-i","work/clean.mkv","-frames:v",str(b-wa),"-vf","scale=in_color_matrix=bt2020nc:in_range=tv:out_range=pc,format=gbrp16le,lut3d=file=work/v0.cube:interp=trilinear,format=rgb24","-f","rawvideo","-"],stdout=subprocess.PIPE,bufsize=10**7)
e=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","gray","-s",f"{W}x{H}","-r","30","-i","-","-c:v","ffv1","-g","1","-threads","1",f"work/matte_{k}.mkv"],stdin=subprocess.PIPE)
so=ort.SessionOptions(); so.intra_op_num_threads=1; so.inter_op_num_threads=1
s=ort.InferenceSession("models/onnx/rvm.onnx",so,providers=["CPUExecutionProvider"])
r=[np.zeros((1,1,1,1),np.float32)]*4; d=np.array([0.3],np.float32); t=time.time()
for i in range(wa,b):
    f=np.frombuffer(p.stdout.read(W*H*3),np.uint8).reshape(H,W,3).astype(np.float32).transpose(2,0,1)[None]/255
    o=s.run(["pha","r1o","r2o","r3o","r4o"],{"src":f,"r1i":r[0],"r2i":r[1],"r3i":r[2],"r4i":r[3],"downsample_ratio":d}); r=o[1:]
    if i>=a: e.stdin.write((np.clip(o[0][0,0],0,1)*255+.5).astype(np.uint8).tobytes())
    if (i-wa)%50==49: print(k,i,round((time.time()-t)/(i-wa+1),3),"s/frame",flush=True)
e.stdin.close(); e.wait(); print("chunk",k,"done",flush=True)
