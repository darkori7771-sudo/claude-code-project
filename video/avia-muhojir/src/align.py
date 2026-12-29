import sys; sys.path.insert(0,'/work/avia/tools')
import numpy as np, onnxruntime as ort, json, soundfile as sf
from words import *
S='/work/avia'; V=json.load(open(S+'/models/mms/vocab.json'))
x,sr=sf.read(S+'/work/audio/voice16.wav',dtype='float32'); assert sr==16000
so=ort.SessionOptions(); so.intra_op_num_threads=2; m=ort.InferenceSession(S+'/models/mms/model_q.onnx',so); inp=[i.name for i in m.get_inputs()]; print(inp)
def run(sig): 
    sig=(sig-sig.mean())/np.sqrt(sig.var()+1e-7); f={inp[0]:sig[None].astype(np.float32)}
    if len(inp)>1: f[inp[1]]=np.ones((1,len(sig)),np.int64)
    return m.run(None,f)[0][0]
# overlapped chunks
hop=320; T=len(x)//hop; L=np.zeros((T,31),np.float32); W=np.zeros(T); c=16000*14; st=16000*10
for a in range(0,len(x),st):
    seg=x[a:a+c]; 
    if len(seg)<8000: break
    o=run(seg); o=o-np.log(np.exp(o-o.max(-1,keepdims=True)).sum(-1,keepdims=True))-o.max(-1,keepdims=True); n=len(o); w=np.minimum(np.minimum(np.arange(n)+1,n-np.arange(n)),50)/50.; k=a//hop; e=min(T,k+n); L[k:e]+=o[:e-k]*w[:e-k,None]; W[k:e]+=w[:e-k]
L/=np.maximum(W,1e-6)[:,None]; tok=[]; own=[]
for i,w in enumerate(SAY):
    for ch in w.replace('_',''):
        if ch in V: tok.append(V[ch]); own.append(i)
# CTC viterbi
N=len(tok); S2=2*N+1; lab=[0]*S2
for i,t in enumerate(tok): lab[2*i+1]=t
D=np.full((T,S2),-1e9); B=np.zeros((T,S2),np.int8); D[0,0]=L[0,0]; D[0,1]=L[0,lab[1]]; lab=np.array(lab); own2=np.array(own)
for t in range(1,T):
    p=D[t-1]; a=p; b=np.r_[-1e9,p[:-1]]; d=np.r_[-1e9,-1e9,p[:-2]].copy(); d[0::2]=-1e9; same=np.r_[False,False,lab[2:]==lab[:-2]]; d[same]=-1e9
    M=np.stack([a,b,d]); k=M.argmax(0); D[t]=M[k,np.arange(S2)]+L[t,lab]; B[t]=k
s=S2-1 if D[-1,-1]>D[-1,-2] else S2-2; path=[]
for t in range(T-1,-1,-1): path.append(s); s-=int(B[t,s])
path=path[::-1]; seg={}
for t,s in enumerate(path):
    if s%2: i=own[(s-1)//2]; seg.setdefault(i,[t,t]); seg[i][1]=t
sc=json.load(open(S+'/work/audio/scribe.json')); 
res=[(WORDS[i],seg[i][0]*.02,(seg[i][1]+1)*.02) for i in range(len(WORDS))]
json.dump(res,open(S+'/work/audio/mms_align.json','w'),ensure_ascii=False); print(' '.join(f'{w}[{a:.2f}-{b:.2f}]' for w,a,b in res)); print('score',D[-1].max()/T)
