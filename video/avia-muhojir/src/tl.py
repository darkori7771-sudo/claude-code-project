"""Master timeline: words, phrases, scene ranges, camera."""
import json, math, numpy as np, sys
sys.path.insert(0,'/work/avia/tools')
from words import WORDS, PHONE
S='/work/avia'; FPS=30; W,H=1080,1920
AL=[(w,a,b) for w,a,b in json.load(open(S+'/work/audio/mms_align.json'))]; assert [a[0] for a in AL]==WORDS
END=38.80; N=int(END*FPS)
def ws(i): return AL[i][1]
def we(i): return AL[i][2]
def cl(x,a=0.,b=1.): return a if x<a else b if x>b else x
def ease(t): t=cl(t); return t*t*t*(t*(6*t-15)+10)
def out(t,p=3): return 1-(1-cl(t))**p
def inn(t,p=3): return cl(t)**p
def back(t,s=1.7): t=cl(t)-1; return t*t*((s+1)*t+s)+1
def spring(t,f=2.4,d=6.5): return 1-math.exp(-d*t)*math.cos(2*math.pi*f*t) if t>0 else 0.
def lerp(a,b,t): return a+(b-a)*t
def mix(a,b,t): return tuple(lerp(x,y,t) for x,y in zip(a,b))
def bump(t,a,b,r=.25): return ease((t-a)/r)*(1-ease((t-b)/r))
# scene cuts (seconds)
CUT=dict(take=8.13,map=8.66,win=12.90,girl=13.60,spkB=14.27,phone=21.52,man=24.16,walk=24.87,tick=25.58,cloud=26.28,spkC=26.99,end=37.08)
def lift(t): return 160*(bump(t,4.98,7.98,.40)+bump(t,14.50,18.92,.42)+bump(t,33.18,99,.42))
def zoom(t):
    if t<4: return 1.0+.030*out(t/.42,3)-.018*ease((t-.5)/2.2)+.012*math.exp(-((t-2.10)/.10)**2)
    if t<9: return 1.012+.012*ease((t-4)/3.5)
    if t<19: return 1.022+.0*t+.010*bump(t,16.0,17.2,.35)
    if t<22: return 1.0+.030*ease((t-18.9)/2.6)
    if t<33: return 1.004+.010*ease((t-27)/1.8)+.017*ease((t-29.05)/.75)-.004*ease((t-31)/1.5)
    return 1.022+.008*ease((t-35.4)/.8)
# --- phrases ------------------------------------------------------------------------------
# lines: word index lists ; k: {index:(colour,scale)} keyword styling ; pos: zone ; an: entrance
P=[]
def ph(lines,size=80,k=None,pos='sub',an='pop',t0=None,t1=None,ac='s'): P.append(dict(lines=lines,size=size,k=k or {},pos=pos,an=an,t0=t0,t1=t1,ac=ac,i0=lines[0][0],i1=lines[-1][-1]))
ph([[0,1]],84,{},an='rise',ac='s')
ph([[2,3]],92,{},an='pop',ac='g')
ph([[4,5],[6]],156,{4:('w',1.),5:('g',.62),6:('s',1.16)},pos='kin',an='kin')
ph([[7,8]],88,{8:('g',1.08)},an='rise')
ph([[9],[10,11]],80,{9:('g',1.16)},an='pop')
ph([[12,13]],80,{},pos='board',an='board')
ph([[14,15],[16,17,18]],67,{18:('g',1.22)},pos='low',an='rise')
ph([[19,20]],78,{},pos='low',an='pop')
ph([[21,22],[23,24]],88,{22:('g',1.14),24:('s',1.14)},pos='map',an='rise')
ph([[25,26,27,28]],88,{28:('s',1.16)},pos='map',an='slide')
ph([[29,30]],92,{30:('g',1.16)},pos='map',an='pop')
ph([[31,32,33],[34]],88,{34:('g',1.20)},pos='map',an='rise')
ph([[35,36,37]],92,{36:('s',1.10),37:('g',1.12)},pos='map',an='big')
ph([[38,39,40]],84,{38:('g',1.14)},pos='map',an='rise')
ph([[41,42,43]],84,{43:('s',1.10)},pos='low',an='pop')
ph([[44,45]],88,{44:('g',1.12)},pos='low',an='rise')
ph([[46,47,48]],94,{47:('g',1.12),48:('g',1.12)},pos='low',an='gold')
ph([[49,50],[51,52]],67,{49:('s',1.12)},pos='low',an='pop')
ph([[53,54,55]],84,{},an='rise')
ph([[56,57,58],[59,60]],82,{58:('g',1.12)},an='pop')
ph([[61,62,63]],80,{63:('s',1.08)},pos='top',an='rise')
ph([[64,65]],88,{65:('s',1.10)},pos='top',an='pop')
ph([[66],[67,68]],74,{66:('g',1.28)},pos='top',an='big')
ph([[69,70],[71,72]],84,{72:('s',1.10)},pos='map',an='rise')
ph([[73],[74,75]],84,{73:('g',1.26)},pos='map',an='pop')
ph([[76,77,78],[79,80]],82,{80:('s',1.08)},an='rise')
ph([[81,82],[83,84]],80,{82:('g',1.18)},an='pop')
ph([[85],[86,87]],86,{85:('s',1.08),86:('g',1.16)},an='big')
ph([[88],[89,90,91]],80,{88:('s',1.12),90:('g',1.16),91:('g',1.16)},an='rise')
ph([[92,93,94]],82,{},an='pop')
ph([[95,96],[97,98]],67,{95:('g',1.20),98:('s',1.12)},pos='low',an='rise')
ph([[99,100],[101,102]],67,{101:('s',1.12)},pos='low',an='pop')
ph([[103],[104,105]],84,{103:('g',1.30),104:('s',1.06),105:('w',1.06)},pos='fin',an='fin')
# every word exactly once, in order
assert [i for p in P for l in p['lines'] for i in l]==list(range(len(WORDS)))
for a,p in enumerate(P):
    # run-on speech: the next phrase waits for its first word, so the last word of the previous one stays readable
    tight=a>0 and ws(p['i0'])-we(P[a-1]['i1'])<.12; p['t0']=ws(p['i0'])-(-.036 if p['i0']==81 else .010 if tight else .05) if p['t0'] is None else p['t0']
for a,p in enumerate(P):
    nx=P[a+1]['t0'] if a+1<len(P) else 37.12; p['t1']=min(we(p['i1'])+.85,nx) if p['t1'] is None else p['t1']; p['fx']=.048 if p['t1']>=nx-1e-6 else .085
P[12]['t1']=12.95; P[13]['t1']=14.27; P[20]['t1']=min(P[20]['t1'],P[21]['t0']); P[22]['t1']=24.14; P[7]['t1']=8.42; P[24]['t1']=26.95; P[33-1]['t1']=37.12
for p in P:
    assert p['t1']-p['t0']>.3,(p,'too short')
    assert p['t1']>=max(we(i) for i in range(p['i0'],p['i1']+1))-.07,([WORDS[i] for l in p['lines'] for i in l],p['t1'],'cut before the last word ends')
if __name__=='__main__':
    for p in P: print(f"{p['t0']:.2f}-{p['t1']:.2f}",p['pos'],' | '.join(' '.join(WORDS[i] for i in l) for l in p['lines']))
