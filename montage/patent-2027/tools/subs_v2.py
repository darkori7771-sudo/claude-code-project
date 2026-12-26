# subtitles of version 2: the voice-over phrases get word times from the alignment; nothing hangs over a cut
import json, sys
T0=float(sys.argv[1]); take=sys.argv[2]; T1=float(sys.argv[3]) if len(sys.argv)>3 else None; take2=sys.argv[4] if len(sys.argv)>4 else None
G=json.load(open("../work/v2/subs.v1.json")); CUTS=[211,412,502,859,1280,1459,1723,1908,2068]
A=json.load(open(take)); F=lambda t: round((t+T0)*30,2)
PH=[(4,{}),(4,{}),(4,{2:("ПЕШАКӢ",1,0)}),(4,{}),(2,{}),(3,{0:("ДОПЛАТА",1,0)})]   # words per phrase; {index: (display, key, number)}
PH[0]=(4,{}); W=[dict(t=a["w"],s=F(a["s"]),e=F(a["e"]),k=0,d=0) for a in A]; g=[]; i=0
SPLIT=[4,4,4,4,2,3]; assert sum(SPLIT)==len(W),(sum(SPLIT),len(W))
for n,(q,ch) in enumerate(zip(SPLIT,[p[1] for p in PH])):
    w=W[i:i+q]; i+=q
    for k,(t,ky,d) in ch.items(): w[k].update(t=t,k=ky,d=d)
    g.append(dict(w=w,s=w[0]["s"]-1.2,e=w[-1]["e"]))
for a,b in zip(g[:-1],g[1:]): a["x"]=round(min(b["s"],a["e"]+9),2)
g[-1]["x"]=round(g[-1]["e"]+9,2)
out=[]
for q in G:
    if q["s"]<g[0]["s"]<q["x"]: q["x"]=round(g[0]["s"]-.2,2)
    for c in CUTS:
        if q["s"]<c<q["x"] and q["e"]<=c+1.5 and c not in(502,): q["x"]=c
    out.append(q)
out+=g; out.sort(key=lambda q:q["s"]); json.dump(out,open("../reel/src/subs.json","w"),ensure_ascii=False); json.dump(out,open("../work/subs.json","w"),ensure_ascii=False)
for q in g: print(q["s"],q["e"],q["x"]," ".join(w["t"] for w in q["w"]))
print("still over a cut:",[(q["s"],q["x"],c," ".join(w["t"] for w in q["w"])) for q in out for c in CUTS if q["s"]<c<q["x"]])
