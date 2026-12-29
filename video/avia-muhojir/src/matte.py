import onnxruntime as ort, numpy as np, cv2, time, sys, os
S='/work/avia'
a,b,ds=int(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3]); out=sys.argv[4]; warm=int(sys.argv[5]) if len(sys.argv)>5 else 0
so=ort.SessionOptions(); so.intra_op_num_threads=int(os.environ.get('NT','4')); so.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_ALL
s=ort.InferenceSession(S+'/models/rvm_resnet50_fp32.onnx',so,providers=['CPUExecutionProvider'])
rec=[np.zeros([1,1,1,1],np.float32)]*4; dsr=np.array([ds],np.float32)
os.makedirs(out,exist_ok=True); t=time.time()
for i in range(max(0,a-warm),b):
    im=cv2.imread(f'sdr/{i:04d}.jpg')[:,:,::-1].astype(np.float32).transpose(2,0,1)[None]/255
    fgr,pha,*rec=s.run([],{'src':im,'r1i':rec[0],'r2i':rec[1],'r3i':rec[2],'r4i':rec[3],'downsample_ratio':dsr})
    if i>=a: cv2.imwrite(f'{out}/{i:04d}.png',(pha[0,0]*255+.5).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,2])
    if (i-a)%100==0: print(i,round(time.time()-t,1),flush=True)
print('done',a,b,round(time.time()-t,1))
