"""Sound design + mix. Every cue is tied to a picture event (seconds on the master timeline)."""
import sys, os, json; sys.path.insert(0,'/work/avia/tools')
from dsp import *; import pyloudnorm as pyln
K=sys.argv[1]; HIT=dict(U1=37.04,U2=37.45).get(K,37.33); EG=dict(U1=-1.5,U2=-3.).get(K,.5); PG=dict(N=(1318.5,1760.,1318.5),U1=(1479.98,1864.66,1479.98),U2=(1357.3,1815.7,1357.3),A=(1174.66,1760.,1479.98),D=(1174.66,1567.98,1174.66),C=(1098.8,1646.4,1098.8))[K]   # map pings tuned to the key of the track
import tl as T, shots
from tl import ws,we,CUT
S=T.S; A=S+'/work/audio/'; X=A+'sfx/'; FS=S+'/in/fsd/'; DUR=T.END; N=int(DUR*SR); t_=np.arange(N)/SR
voice=load(A+'voice_clean.wav'); v=np.zeros((N,2)); v[:min(N,len(voice))]=voice[:N]
def rms(x,ms): n=int(SR*ms/1000); return np.sqrt(np.maximum(uniform_filter1d((x**2).mean(1),n),1e-12))
vr=rms(v,400)[::480]; VREF=float(np.percentile(db_:=20*np.log10(vr[vr>10**(-50/20)]),70)); print('voice ref',round(VREF,1))
bus=np.zeros((N,2)); LOG=[]
def sfx(n): return load(X+n+'.wav')
def lvl(x): return db(rms(x,50).max())
def rate(x,r):
    """varispeed; r scalar or curve"""
    n=len(x)
    if np.isscalar(r): p=np.arange(0,n-1,r)
    else: p=np.cumsum(r); p=p[p<n-1]
    return np.stack([np.interp(p,np.arange(n),x[:,c]) for c in(0,1)],1)
def put(x,at,rel,anchor='on',p=None,name=''):
    """at = time of the picture event; anchor: 'on' first transient, 'pk' loudest point, 'end' last sample, or seconds"""
    e=np.abs(x).max(1); a={'on':np.argmax(e>e.max()*.12)/SR,'pk':rms(x,30).argmax()/SR,'end':len(x)/SR}.get(anchor,anchor if not isinstance(anchor,str) else 0)
    y=x*lin(VREF+rel-lvl(x)); y=pan(y,p) if p is not None and np.isscalar(p) else y; s=int(round((at-a)*SR)); 
    if s<0: y=y[-s:]; s=0
    y=y[:max(0,N-s)]; y=y.copy(); k=min(len(y),int(.004*SR)); 
    if s==0 and a>0 and k: y[:k]*=np.linspace(0,1,k)[:,None]
    bus[s:s+len(y)]+=y; LOG.append((round(at,2),name,rel))
def cue(n,at,rel,anchor='on',p=None,r=None,f=None,rv=0.,g=None):
    x=sfx(n); 
    if r: x=rate(x,r)
    if f: x=filt(x,*f)
    if g: x=x[:int(g*SR)]; x=fade(x,0,min(.08,g*.4))
    if rv: x=reverb(x,1.3,rv)
    put(x,at,rel,anchor,p,n)
def jet(src,pk,t0,tp_,t1,rel,panf,speed=2.0,dop=.22,hp=70,seed=0,name='jet'):
    """real aircraft recording: varispeed doppler glide through the closest point, picture-locked stereo"""
    n=int((t1-t0)*SR); t=np.arange(n)/SR+t0; r=speed*(1-dop*np.tanh((t-tp_)/.28)); pos=np.cumsum(r); k=int((tp_-t0)*SR); pos=pos-pos[min(max(k,0),n-1)]+pk*SR; x=src.mean(1); y=np.interp(pos,np.arange(len(x)),x,left=0,right=0); y=np.stack([y,y],1); y=filt(y,'high',hp); f=np.minimum(1,(t-t0)/min(.12,max(tp_-t0,.02)))*np.minimum(1,(t1-t)/max(.05,(t1-tp_)*.75)); y=y*np.clip(f,0,1)[:,None]**1.3
    P_=np.clip(panf(t),-1,1); y=pan(y,gaussian_filter1d(P_,SR*.02)); y=y*lin(VREF+rel-lvl(y)); s=int(t0*SR); y=y[:N-s]; bus[s:s+len(y)]+=y; LOG.append((round(tp_,2),name,rel))
def pathpan(n,w=1.): P=shots.SH[n]; return lambda t: w*(P.proj(P.pos(np.clip(t,P.t0,P.t1)))[...,0]-540)/540
def ping(f0,at,rel,p=0.):
    n=int(1.1*SR); t=np.arange(n)/SR; x=(np.sin(2*np.pi*f0*t)+.42*np.sin(2*np.pi*f0*2.005*t)*np.exp(-t*9)+.16*np.sin(2*np.pi*f0*3.01*t)*np.exp(-t*16))*np.exp(-t*7.5)*np.minimum(1,t/.004); x=reverb(st(x),1.2,.35); put(x,at,rel,'on',p,'ping')
# ---------------------------------------------------------------- recordings
J1=load(FS+'air/251962.wav'); J2=load(FS+'air/251961.wav'); TO=load(FS+'air/219466.wav'); CH=load(FS+'air/331680.wav')[:int(1.6*SR)]; CH=fade(filt(CH,'high',250),.002,.5); HALL=load(FS+'amb/121877.wav'); HALL2=load(FS+'amb/178460.wav'); CAB=load(FS+'air/418385.wav')
pkt=lambda x: rms(x,200).argmax()/SR
# ================= 1 hook
jet(J1,pkt(J1),0.0,.17,1.75,-7.5,pathpan('hook'),2.6,.26,name='flyby hook')
cue('hook4',0.0,-13,'on',f=('high',150),g=1.55); cue('whoosh2',.10,-11,'pk'); cue('bass_drop',.16,-9,'pk')
cue('low_pop',ws(4),-11); cue('high_tick',ws(5),-14); cue('finger_snap',ws(6),-10,p=.15); cue('bass_thump',ws(6),-12)
# ================= 2 ticket, board, tickets
put(reverb(CH,1.8,.30),3.70,-13,'on',-.25,'airport chime'); cue('woosh',3.92,-13,'pk',p=.55); cue('ui_opening',4.18,-13,p=.45)
cue('low_rise',5.20,-14,'end'); cue('gear_click',5.27,-15); cue('ui_animation',5.24,-15,g=.42)
import scenes as SCN
for j,ts in enumerate(SCN.SET):
    if ts is None: continue
    q=-.75+1.5*j/11; cue(('high_tick','click','high_tick2')[j%3],ts,-15-(j%2),p=q,r=1+.03*((j*7)%5-2)); cue('high_tick2',ts-.078,-19,p=q,r=.86); cue('high_tick',ts-.156,-20,p=q,r=.80)
cue('glass_shine',6.06,-12.5); cue('ui_sparkle',6.14,-15,p=.2); jet(J2,pkt(J2),5.40,6.45,7.5,-17,pathpan('card',.8),1.7,.18,200,name='small plane')
cue('bubble_pop',ws(16),-13,p=.45); cue('mid_pop',ws(17),-13,p=.6); cue('snap_hit',ws(18)-.02,-12.5,p=.5); cue('glass_shine',7.42,-17,p=.5,r=1.25)
cue('woosh',CUT['take'],-11,'pk',r=1.15)
# ================= 3 take-off, map, globe
jet(TO,pkt(TO),8.05,8.50,9.6,-4.5,pathpan('take',.6),1.7,.30,40,name='take-off'); cue('sub_boom',8.56,-12,'pk',g=1.1)
cue('whoosh2',CUT['map']+.02,-12,'pk',r=.85); ping(PG[0],8.80,-14,0.); cue('woosh',9.34,-16,'pk',p=-.35,r=1.1); ping(PG[1],9.46,-15,.1); cue('whoosh2',9.92,-15,'pk',p=.2,r=.8); cue('woosh',10.55,-15,'pk',p=.4,r=.95); ping(PG[2],10.97,-15,0.)
cue('riser2',11.90,-13,'pk'); cue('inertia_ramp',11.72,-14,'pk'); cue('bass_drop',ws(36),-11,'pk'); cue('ui_counter',11.95,-16); cue('ui_sparkle',ws(37),-15,p=.3)
cue('woosh',CUT['win'],-13,'pk',r=1.2); put(fade(CAB[int(4*SR):int(4.85*SR)],.05,.15),CUT['win']-.05,-17,0.,None,'cabin'); cue('knife',CUT['girl'],-14,'pk'); put(fade(HALL[int(2*SR):int(2.9*SR)],.06,.18),CUT['girl']-.08,-15,0.,None,'hall')
cue('drum_roll',14.52,-19,'end',g=.9); cue('whoosh2',CUT['spkB'],-12,'pk',p=.4)
# ================= 4 the number
T1=14.58; cue('low_pop',T1,-9,p=.4); cue('sub_boom',T1+.03,-8.5,'pk'); cue('bubble_pop',T1+.02,-11,p=.3); cue('glass_shine',T1+.12,-11); put(reverb(sfx('ui_sparkle'),1.4,.3),T1+.30,-15,'on',.2,'ui notification')
cue('whoosh2',15.16,-15,'pk',p=-.5,r=.9); cue('click',15.50,-12,p=.5); cue('ui_sparkle',ws(47),-13); cue('glass_shine',ws(48),-16,r=1.2); cue('ui_opening',18.90,-15,r=.8)
cue('mid_pop',ws(58),-13,p=.5); cue('low_pop',ws(60)+.05,-14,p=.5,r=.85); cue('whoosh2',21.44,-16,'pk',p=.5,r=.9)
# ================= 5 contact saved
cue('woosh',21.50,-14,'pk',r=1.05); cue('ui_opening',21.46,-17); cue('ui_gear',21.90,-15,g=.75); cue('mid_pop',ws(63),-12); cue('whoosh2',22.76,-17,'pk',p=.6,r=1.15)
cue('snap_hit',23.05,-13); put(filt(sfx('bass_thump'),'low',150),23.05,-11,'on',None,'haptic'); cue('glass_shine',23.40,-10.5); cue('ui_sparkle',23.62,-12.5,p=.15); cue('low_rise',24.14,-14,'end')
# ================= 6 stock inserts
cue('cam_cuts',CUT['man'],-13,g=.5); a,b=CUT['man']-.05,CUT['cloud']+.10; n=int((b-a)*SR); h=.6*HALL[int(3*SR):int(3*SR)+n]+.5*HALL2[int(8*SR):int(8*SR)+n]; put(fade(reverb(h,1.6,.25)[:n],.12,.30),a,-17,0.,None,'airport ambience'); put(reverb(CH,2.2,.5),24.42,-19,'on',.4,'airport chime far')
cue('knife2',CUT['walk'],-15,'pk'); cue('whoosh2',CUT['tick'],-13,'pk',r=1.1); cue('mid_pop',ws(73),-14,p=.2); jet(J1,pkt(J1),26.14,26.64,27.6,-9,lambda t:np.interp(t,[26.2,27.4],[.7,-.7]),2.2,.22,90,name='above clouds'); cue('woosh',CUT['spkC'],-13,'pk')
cue('bubble_pop',ws(79)-.06,-14,p=.5); cue('high_tick',ws(80)+.04,-12,p=.5); cue('snap_hit',ws(82)-.05,-13.5,p=.5); cue('glass_shine',28.36,-17,p=.5,r=1.2)
# ================= 7 price
cue('bass_thump',ws(85),-10); cue('inertia_ramp',ws(85)+.05,-17,'pk'); jet(J2,pkt(J2),29.3,31.2,33.0,-19,pathpan('back',.8),1.1,.10,160,name='distant plane'); cue('whoosh2',30.55,-14,'pk',p=.5); cue('ui_riser',31.06,-15,'end',g=1.0); cue('ui_sparkle',ws(90),-12.5,p=.35); cue('glass_shine',ws(91),-15,p=.3,r=1.2); cue('woosh',32.80,-15,'pk',p=.6,r=1.2)
# ================= 8 pointing at the number, finale
r_=sfx('riser'); r_=r_[int(1.35*SR):int(3.02*SR)]; put(fade(r_,.35,.02),33.30,-12,'pk',None,'riser'); T2=33.32; cue('sub_boom',T2+.02,-6.5,'pk'); cue('bass_drop',T2,-8.5,'pk'); cue('snap_hit',T2,-11,p=.4); cue('glass_shine',T2+.14,-11); put(reverb(sfx('ui_sparkle'),1.6,.35),T2+.36,-13,'on',-.2,'notification ding')
cue('ui_opening',ws(100),-13,p=.6); ty=sfx('typing'); put(fade(ty,.01,.1),ws(100)+.22,-19,'on',.6,'typing'); cue('bubble_pop',ws(101),-15,p=.6)
cue('bass_thump',ws(103),-9); cue('whoosh2',ws(103),-15,'pk'); cue('snap_hit',ws(104),-13); cue('glass_shine',ws(105),-13)
cue('riser2',CUT['end']-.02,-12,'pk'); jet(TO,pkt(TO),36.65,37.35,38.75,-9,lambda t: pathpan('end',.9)(t-.10),1.25,.22,45,name='take-off end'); cue('sub_boom',HIT,-8,'pk'); cue('woosh',CUT['end'],-12,'pk',r=.9); put(reverb(sfx('ui_sparkle'),2.0,.4),37.52,-12,'on',.15,'final ding'); cue('glass_shine',37.76,-16,r=1.15)
# ---------------------------------------------------------------- music
mf=A+f'music/track_{K}.wav'; mus=np.zeros((N,2))
if os.path.exists(mf): m=load(mf); mus[:min(N,len(m))]=m[:N]
if np.abs(mus).max()>0: mus=mus*lin(-16-pyln.Meter(SR).integrated_loudness(mus))
# side-chain: voice envelope + picture automation
ve=rms(v,60); on=np.clip((20*np.log10(ve+1e-9)+44)/14,0,1); L=int(.40*SR); 
from scipy.ndimage import maximum_filter1d
hold=maximum_filter1d(on,int(.30*SR)); duck=gaussian_filter1d(hold,int(.075*SR))
def aut(pts): a=np.array(pts); return np.interp(t_,a[:,0],a[:,1])
mg=aut([(0,-1.5),(.3,-4),(8.2,-4),(8.35,-2),(8.62,-3.5),(9.71,-1.5),(12.0,-.5),(14.29,-.5),(14.56,-.5),(14.58,0),(15.3,-3.5),(18.7,-3.5),(18.95,-2.5),(24.1,-3.5),(24.25,-2),(27.0,-3.5),(33.30,-3.5),(33.32,0),(34.0,-3.5),(36.75,-3),(37.0,-2.5+EG),(37.29,-2+EG),(37.6,-1.5+EG),(38.2,-1+EG),(38.8,-3)])
MUS_UNDER=-8.5; MUP=float(sys.argv[2]) if len(sys.argv)>2 else 3.4; mus=mus*lin(MUP)*(10**((mg+MUS_UNDER*duck)/20))[:,None]
# make room for the voice in the music (2-4 kHz) while he speaks
mb=filt(mus,'band',(1500,4200)); mus=mus-mb*(.42*duck)[:,None]
# word-level guard: wherever the music comes closer than 11 dB to a word (speech band), it steps back for that word only
_b=lambda x: filt(x,'band',(300,5000)).mean(1)
for _ in range(3):
    V0,M0=_b(v),_b(mus); G=np.zeros(N)
    for i in range(len(T.WORDS)):
        a_,b_=int(ws(i)*SR),int(max(we(i),ws(i)+.08)*SR); d_=10*np.log10((V0[a_:b_]**2).mean()+1e-12)-10*np.log10((M0[a_:b_]**2).mean()+1e-12); q_=int(.07*SR); G[max(0,a_-q_):b_+q_]=np.maximum(G[max(0,a_-q_):b_+q_],np.clip(11.3-d_,0,8))
    mus=mus*10**(-gaussian_filter1d(G,SR*.045)/20)[:,None]
# effects also bow slightly to the voice
bg_=10**((-2.2*duck)/20); bus*=bg_[:,None]
def end(x): f=np.ones(N); n=int(.32*SR); f[-n:]=np.cos(np.linspace(0,np.pi/2,n))**1.4; return x*f[:,None]
mix=end(v+bus+mus); 
# bus glue + loudness + true peak
from pedalboard import Pedalboard, Compressor
g=Pedalboard([Compressor(-13,1.6,20,160)])(mix.T.astype(np.float32),SR).T.astype(np.float64); M=pyln.Meter(SR)
TG=-14.7
for _ in range(3): g=limiter(g*lin(TG-M.integrated_loudness(g)),-1.15)
print('MIX LUFS',round(M.integrated_loudness(g),2),'TP',round(db(tp(g)),2),'voice',round(M.integrated_loudness(v),1),'sfx',round(M.integrated_loudness(bus),1),'music',round(M.integrated_loudness(mus),1) if np.abs(mus).max()>0 else None)
sf.write(A+f'mix_{K}.wav',g,SR,subtype='PCM_24'); [sf.write(A+f'stem_{n}_{K}.wav',end(x),SR,subtype='PCM_24') for n,x in(('voice',v),('sfx',bus),('music',mus))]; json.dump(sorted(LOG),open(A+f'cues_{K}.json','w'),ensure_ascii=False,indent=0); print(len(LOG),'cues')
# per-second check
print('per-second dB',' '.join(f'{db(np.sqrt((g[i*SR:(i+1)*SR]**2).mean())):.0f}' for i in range(int(DUR))))

from tl import WORDS
bd=lambda x: filt(x,'band',(300,5000)).mean(1)
V_,S__,M_=bd(v),bd(bus),bd(mus); q=[]
for i,w in enumerate(WORDS):
    a_,b_=int(ws(i)*SR),int(max(we(i),ws(i)+.08)*SR); e_=lambda x: 10*np.log10((x[a_:b_]**2).mean()+1e-12); q.append((round(float(e_(V_)-10*np.log10(10**(e_(S__)/10)+10**(e_(M_)/10))),1),round(float(e_(V_)-e_(M_)),1),w))
q.sort(); print('voice over everything: min',q[:4],'median',q[len(q)//2][0],'| voice over music alone: min',min(x[1] for x in q),'median',sorted(x[1] for x in q)[len(q)//2])
