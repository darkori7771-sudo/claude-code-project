# CTC forced alignment on saved MMS (Tajik) emissions. Each token: display word | phonetic form used for matching
import numpy as np, json, sys
meta=json.load(open("../work/mms_meta.json")); vocab=meta["vocab"]; blank=meta["pad"]
npz=np.load("../work/mms_emissions.npz")
def toks(s): return [vocab[c] for c in s if c in vocab]
def ctc_align(lp, seq):
    # seq: list of token ids. returns per-token (start,end) frames and score
    T=lp.shape[0]; L=len(seq); S=2*L+1
    ext=[blank]*S
    for i,t in enumerate(seq): ext[2*i+1]=t
    D=np.full((T,S),-1e30); B=np.zeros((T,S),np.int8)
    D[0,0]=lp[0,blank]; D[0,1]=lp[0,ext[1]]
    for t in range(1,T):
        for s in range(S):
            best=D[t-1,s]; b=0
            if s>=1 and D[t-1,s-1]>best: best=D[t-1,s-1]; b=1
            if s>=2 and ext[s]!=blank and ext[s]!=ext[s-2] and D[t-1,s-2]>best: best=D[t-1,s-2]; b=2
            D[t,s]=best+lp[t,ext[s]]; B[t,s]=b
    s=S-1 if D[T-1,S-1]>=D[T-1,S-2] else S-2
    score=D[T-1,s]; path=[]
    for t in range(T-1,-1,-1):
        path.append(int(s)); s=int(s)-int(B[t,s])
    path=path[::-1]
    spans=[[None,None] for _ in range(L)]
    for t,s in enumerate(path):
        if s%2==1:
            i=s//2
            if spans[i][0] is None: spans[i][0]=t
            spans[i][1]=t
    return spans,score/T
if __name__=="__main__":
    # variant scoring for the unclear spots
    def crop(k,a,b):
        A,Bn,T=meta["chunks"][k]; lp=npz[f"e{k}"]; f=T/(Bn-A)
        return lp[int((a-A)*f):int((b-A)*f)]
    def best(k,a,b,variants):
        lp=crop(k,a,b); r=[]
        for v in variants:
            seq=toks(v.replace(" ","|")); sp,sc=ctc_align(lp,seq); r.append((round(sc*lp.shape[0],2),v))
        for x in sorted(r,reverse=True): print("   ",x)
    # greedy text with times for chunk 8, 7
    for k in (8,7,10,11,2,5):
        A,Bn,T=meta["chunks"][k]; lp=npz[f"e{k}"]; inv={v:c for c,v in vocab.items()}
        ids=lp.argmax(-1); prev=-1; out=[]
        for t,i in enumerate(ids):
            if i!=prev and i!=blank: out.append((round(A+t*(Bn-A)/T,2),inv[int(i)]))
            prev=i
        s="";
        for tm,c in out:
            if c=="|": s+=" "
            else: s+=c
        words=[];cur=None
        for tm,c in out:
            if c=="|": cur=None; continue
            if cur is None: cur=[tm,""]; words.append(cur)
            cur[1]+=c
        print(k," ".join(f"{w[0]:.2f}:{w[1]}" for w in words))
