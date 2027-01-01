"""Timeline of the reel: source <-> output mapping, words, subtitle chunks, camera moves."""
import json, numpy as np, os
ROOT=os.environ.get('REEL_ROOT',os.getcwd())          # work folder with src/, work/, models/, fonts/
FPS=60
PTS=np.array([float(x) for x in open(f'{ROOT}/work/pts.txt')])
SEG_SRC=[(0.600,2.900),(3.065,10.172),(10.305,14.457),(14.607,17.742),(17.875,23.700),(23.880,27.897),(28.080,31.990),(32.250,34.400)]
SEG=[]; _k=0
for a,b in SEG_SRC:
    i0=int(np.argmin(abs(PTS-a))); n=int(round((b-a)*FPS)); SEG.append(dict(src=float(PTS[i0]),i0=i0,n=n,out=_k)); _k+=n
NF=_k; DUR=NF/FPS
def src_of(k):
    """output frame -> (source time, source frame index, segment)"""
    for j,s in enumerate(SEG):
        if k<s['out']+s['n']:
            t=s['src']+(k-s['out'])/FPS; return t,int(np.argmin(abs(PTS-t))),j
def out_of(t):
    """source time -> output time (clamped to the kept material)"""
    for s in SEG:
        if t<s['src']: return s['out']/FPS
        if t<=s['src']+s['n']/FPS: return s['out']/FPS+t-s['src']
    return DUR
SRCI=np.array([src_of(k)[1] for k in range(NF)]); SEGI=np.array([src_of(k)[2] for k in range(NF)])
WORDS=json.load(open(f'{ROOT}/work/words.json'))
for w in WORDS: w['o0']=out_of(w['start']); w['o1']=out_of(w['end'])
if __name__=='__main__':
    for s in SEG: print({k:(round(v,3) if isinstance(v,float) else v) for k,v in s.items()}, 'out %.3f-%.3f'%(s['out']/FPS,(s['out']+s['n'])/FPS))
    print('frames',NF,'dur',DUR)
    print(' '.join(f"{i}:{w['sub']}@{w['o0']:.2f}" for i,w in enumerate(WORDS)))
