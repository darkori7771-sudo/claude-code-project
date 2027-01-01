# Forced alignment + hypothesis scoring on the Omnilingual CTC logits
import glob,json,sys,numpy as np,soundfile as sf,onnxruntime as ort
d=glob.glob("models/hf/hub/models--csukuangfj2--sherpa-onnx-omnilingual*1B*/snapshots/*")[0]
so=ort.SessionOptions(); so.intra_op_num_threads=2
s=ort.InferenceSession(glob.glob(d+"/model*.onnx")[0],so,providers=["CPUExecutionProvider"])
tok={}
for l in open(d+"/tokens.txt",encoding="utf-8"):
    l=l.rstrip("\n"); p=l.rsplit(" ",1)
    if len(p)==2: tok[p[0] if p[0]!="" else " "]=int(p[1])
x,sr=sf.read("work/a16k.wav",dtype="float32")
if __name__=="__main__" and len(sys.argv)>1 and sys.argv[1]=="info":
    print([(i.name,i.shape,i.type) for i in s.get_inputs()],[(o.name,o.shape) for o in s.get_outputs()]); print(s.get_modelmeta().custom_metadata_map)
    print({k:v for k,v in tok.items() if v<8 or k in(" ","▁","|")}, len(tok), [tok.get(c) for c in "абвгғдеёжзиӣйкқлмнопрстуӯфхҳчҷшъэюя"])
def logp(a,b,norm=True):
    y=x[int(a*sr):int(b*sr)].copy()
    if norm: y=(y-y.mean())/(y.std()+1e-7)
    o=s.run(None,{s.get_inputs()[0].name:y[None]})[0][0].astype(np.float64)
    o=o-np.logaddexp.reduce(o,axis=1,keepdims=True); return o
def ctc_score(lp,ids,blank=0):
    L=[blank]
    for i in ids: L+= [i,blank]
    n=len(L); A=np.full(n,-1e30); A[0]=lp[0,blank]; A[1]=lp[0,L[1]]
    for t in range(1,len(lp)):
        B=A.copy(); B[1:]=np.logaddexp(B[1:],A[:-1])
        for j in range(3,n,2):
            if L[j]!=L[j-2]: B[j]=np.logaddexp(B[j],A[j-2])
        A=B+lp[t,L]
    return np.logaddexp(A[-1],A[-2])
def viterbi(lp,ids,blank=0):
    L=[blank]
    for i in ids: L+=[i,blank]
    n=len(L);T=len(lp);A=np.full((T,n),-1e30);P=np.zeros((T,n),int);A[0,0]=lp[0,blank];A[0,1]=lp[0,L[1]]
    for t in range(1,T):
        for j in range(n):
            c=[(A[t-1,j],j)]
            if j>0: c.append((A[t-1,j-1],j-1))
            if j>1 and L[j]!=blank and L[j]!=L[j-2]: c.append((A[t-1,j-2],j-2))
            v,k=max(c); A[t,j]=v+lp[t,L[j]]; P[t,j]=k
    j=n-1 if A[-1,-1]>A[-1,-2] else n-2; path=[]
    for t in range(T-1,-1,-1): path.append(j); j=P[t,j]
    return path[::-1]
