import sys; a_,b_=int(sys.argv[1]),int(sys.argv[2])
from rank_music import *
Q=["confident powerful motivational hip hop beat","premium corporate hip hop instrumental beat, confident and modern, deep bass, crisp drums, piano","happy positive uplifting commercial music","professional modern music production","cinematic documentary soundtrack with a steady beat","catchy melody","cheap amateur midi music","boring repetitive music","singing voice","harsh noisy distorted music","video game chiptune music"]
q=T(Q); W=np.array([1.,1.,.8,1.,.5,.6,-1.,-.5,-.4,-.5,-.6])
F=sorted(glob.glob("../work/music/scan2/*.flac"))[a_::b_]; R=[]
for k in range(0,len(F),6):
    X=[];own=[]
    for f in F[k:k+6]:
        x,sr=sf.read(f,dtype="float32")
        for s in (2,15): X.append(x[s*sr:(s+10)*sr]); own.append(f)
    e=(A(X)@q.T).numpy()
    for f in F[k:k+6]: v=e[[j for j,o in enumerate(own) if o==f]].mean(0); R.append((round(float(v@W),3),os.path.basename(f)[:-5],[round(float(z),2) for z in v]))
json.dump(R,open(f"../work/music/rk2_{a_}.json","w"))
