# Sound design of version 2: only the author's own library (reference_audio_7_videos.zip), placed by the real peak of every sound.
import numpy as np, soundfile as sf, json
from scipy.signal import resample_poly, butter, sosfiltfilt, sosfilt
from scipy.ndimage import uniform_filter1d
SR=48000; DUR=81.0; N=int(DUR*SR); out=np.zeros((N,2)); LOG=[]; D="../assets/sfx_user/"; _c={}; db=lambda g:10**(g/20)
_hp=butter(2,60/(SR/2),"highpass",output="sos"); _hs=butter(1,1800/(SR/2),"highpass",output="sos")
def kw(x): m=x.mean(1) if x.ndim>1 else x; y=sosfilt(_hp,m); return y+.55*sosfilt(_hs,y)
def level(x): return 20*np.log10(np.sqrt(uniform_filter1d(kw(x)**2,int(.06*SR),mode="constant").max())+1e-9)
def load(n):
    if n not in _c: x,sr=sf.read(D+n+".wav"); assert sr==44100; _c[n]=resample_poly(x,160,147,axis=0)
    return _c[n]
def peak(x): e=np.sqrt(uniform_filter1d(kw(x)**2,int(.012*SR))); return int(e.argmax())/SR
def put(n,fr,lv,what="",at=None,cut=None,pan=0.,fo=.03,semi=0.,hp=None):
    """fr: video frame of the visual event; lv: K-weighted 60 ms level in dBFS; at: None = own peak, "end" = the sound ends there, number = seconds inside the sound"""
    x=load(n); 
    if cut: x=x[int(cut[0]*SR):int(cut[1]*SR)].copy(); k=int(min(fo,(cut[1]-cut[0])/2)*SR); x[-k:]*=np.cos(np.linspace(0,np.pi/2,k))[:,None]; j=int(.002*SR); x[:j]*=np.linspace(0,1,j)[:,None]
    if semi: r=2**(semi/12); i=np.arange(0,len(x)-1,r); a=i.astype(int); w=(i-a)[:,None]; x=x[a]*(1-w)+x[a+1]*w
    if hp: x=sosfiltfilt(butter(2,hp/(SR/2),"highpass",output="sos"),x,axis=0)
    x=x*db(lv-level(x)); pk=np.abs(x).max(); x=x if pk<.89 else x*.89/pk
    if pan: x=x*np.array([min(1,1-pan),min(1,1+pan)])
    an=len(x)/SR if at=="end" else peak(x) if at is None else at; a=int(round((fr/30-an)*SR)); y=x
    if a<0: y=y[-a:].copy(); j=int(.004*SR); y[:j]*=np.linspace(0,1,j)[:,None]; a=0
    m=min(len(y),N-a); out[a:a+m]+=y[:m]; LOG.append((round(fr/30,2),what or n,n,round(a/SR,2),lv))
BOOM,HIT,WH,RISE,POP,CLK,TYPE,TONE=-10.5,-13,-18,-17,-20,-21,-22.3,-20
def typing(f0,f1,n,k0=1,name="typing",lv=TYPE):
    r=np.random.default_rng(int(f0)); t=np.sort(r.uniform(0,1,n)); t=(np.arange(n)+.35*t)/n
    for i in range(n): put(f"{name}_{(k0+i-1)%(8 if name=='typing' else 5)+1}",f0+(f1-f0)*t[i],lv+r.uniform(-1.5,1),"typing",pan=float(r.uniform(-.2,.2)))
# ================================================================ 00:00 hook
put("whoosh_2",7,WH+2,"camera rush"); put("impact_boom",9,BOOM,"opening hit"); put("bass_drop",9,-15,"opening hit low",at=.03)
put("bubble_1",11,POP,"calendar left",pan=-.4); put("bubble_3",15,POP,"calendar right",pan=.4); put("ui_anim_2",28,CLK+1,"calendar flips",pan=.3)
put("low_rise",58,-24,"price arrow grows",at=.80,pan=.25); put("click_22",59,CLK+1,"arrow locks",pan=.3)
put("ui_anim_1",71,CLK+1,"question slides in"); put("click_23",169,HIT-2,"ДОПЛАТА"); put("ui_opening",174,TONE-2,"ДОПЛАТА shines")
put("bubble_2",186,POP+3,"ҲА?",pan=-.45); put("bubble_4",191,POP+3,"НЕ?",pan=.45,semi=-5); put("riser_short",206,RISE,"into the next shot",at="end")
# ================================================================ 00:07 115-ФЗ
put("whoosh_2",212,WH+3,"whip"); put("ui_opening",232,TONE-1,"document opens",pan=.15); typing(236,250,7); typing(277,287,5,name="key")
put("ui_gear",309,-22,"article number runs",cut=(0.,.50),at="end"); put("click_26",310,CLK+2,"number locks"); put("ui_anim_3",322,CLK,"marker 1",pan=-.2); put("ui_anim_5",331,CLK,"marker 2",pan=.2)
put("ui_anim_6",358,CLK-1,"document leaves"); put("click_24",392,HIT-1,"МУМКИН АСТ"); put("ui_sparkle",396,TONE+1,"green check",at=.02,hp=180)
put("woosh_deep",411,-16,"dive into the next place"); put("knife_1",411,WH-1,"air of the dive",hp=300)
# ================================================================ 00:13 ФНС
put("camera_charge",424,TONE-2,"card charges",at=.04); put("click_24",434,HIT-1,"ФНС РОССИИ lands"); typing(467,486,8,3); put("ui_anim_4",444,CLK-1,"line")
put("whoosh_2",504,WH+2,"into the letter"); put("impact_boom",506,BOOM-1,"letter"); put("bubble_2",512,POP,"label")
put("ui_counter",529,-25,"scanner",cut=(0.,.78)); put("ui_anim_1",549,CLK,"marker 1",pan=-.2); put("ui_anim_5",557,CLK-1,"marker 2",pan=.1); put("click_21",567,CLK+1,"НЕ ИМЕЕТСЯ",pan=.2)
put("ui_opening",586,TONE-1,"receipt"); put("gear_click",591,-21.5,"receipt prints",at=.02,pan=-.3)
for k,(a,b) in enumerate(((617,"bubble_1"),(624,"bubble_2"),(631,"bubble_3"))): put(b,a,POP-1,"month paid",pan=-.3)
put("click_22",639,CLK,"calendar",pan=.35); put("ui_anim_4",651,CLK-1,"title"); put("ui_anim_2",666,CLK+1,"2026 -> 2027",pan=.3); put("click_25",683,CLK-1,"2027",pan=.3,cut=(0,.12))
put("click_23",738,HIT,"stamp"); put("bass_drop",738,-17,"stamp low",at=.03); put("ui_sparkle",740,TONE,"paid",at=.02,hp=180)
put("whoosh_2",764,WH-1,"attention card"); put("finger_snap",773,-17,"attention"); put("bubble_1",778,POP-1,"row 1",pan=-.2); put("bubble_3",789,POP-3,"row 2",pan=.2); put("click_26",805,CLK-3,"ШАРТҲОИ НАВРО")
# ================================================================ 00:28 2027, +50 %
put("whoosh_2",860,WH+2,"whip up"); put("click_23",909,HIT-1,"АЗ 1 ЯНВАРИ"); put("ui_gear",917,-21.5,"counter",cut=(0.,1.10),at=0.)
for a,b in ((932,"click_25"),(937,"click_26"),(943,"click_25")): put(b,a,CLK-2,"digit locks",cut=(0,.11))
put("finger_snap",951,-18,"2027"); put("ui_opening",1007,TONE,"family card"); put("bubble_4",1048,POP+1,"18"); put("click_24",1049,HIT-3,"18 low"); put("bubble_1",1087,POP-1,"condition 1"); put("bubble_2",1099,POP-1,"condition 2"); typing(1120,1130,5,2); put("ui_anim_6",1160,CLK-1,"card leaves")
put("riser",1171,-15,"tension before +50%",at="end",fo=.01)
put("impact_boom",1178.6,-8,"+50% impact"); put("bass_drop",1178.2,-11,"+50% bass",at=.02); put("glass_shine",1184,TONE,"gold shines",hp=220,at=.30)
put("whoosh_2",1201,WH-3,"number moves"); put("bubble_4",1211,POP+2,"1 ФАРЗАНД"); put("ui_anim_1",1213,CLK-1,"pill")
# ================================================================ 00:42 services
put("whoosh_2",1281,WH+2,"whip")
for k,(a,b) in enumerate(((1308,"bubble_1"),(1318,"bubble_2"),(1335,"bubble_3"),(1357,"bubble_4"),(1409,"bubble_2"))): put(b,a,POP+3,"service icon",pan=-.35+.17*k); put(("ui_anim_1","ui_anim_3","ui_anim_4","ui_anim_5","ui_anim_6")[k],a+2,CLK-4,"icon lands",pan=-.35+.17*k)
put("click_run",1376,-21,"not there yet x4",at=.04,cut=(0,.62)); put("click_21",1442,CLK+1,"not there yet"); put("ui_opening",1430,TONE-4,"tiles join"); put("ui_anim_5",1456,CLK-2,"tiles leave")
# ================================================================ 00:48 route
put("camera_charge",1468,TONE-3,"map opens",at=.04); put("bubble_2",1472,POP+1,"МОСКВА"); put("knife_1",1548,WH-3,"map flies",hp=300); put("click_24",1556,HIT-1,"metro pin lands"); put("ui_sparkle",1558,TONE-2,"location found",at=.02,hp=250)
put("whoosh_2",1587,WH-4,"next stop",pan=.2); put("finger_snap",1593,-20.5,"exit 1"); put("ui_anim_6",1616,CLK,"next stop",pan=-.2); put("bubble_3",1633,POP+1,"ПАРУС",pan=.2)
put("low_rise",1673,-26,"lift to floor 2",at=.80,semi=2); put("click_26",1674,CLK,"floor 2")
put("whoosh_2",1698,WH,"the shop flies in"); put("impact_boom",1702,-13.5,"A-MIXUZ"); put("bubble_4",1711,POP+2,"golden bow"); put("glass_shine",1716,TONE-1,"golden bow shines",hp=220,at=.30)
# ================================================================ 00:58 offer
put("ui_riser",1768,TONE-1,"3D SIM card",cut=(0,1.5),fo=.7,at=.06); put("whoosh_2",1772,WH-1,"3D SIM card flies"); put("click_22",1787,CLK,"SIM card settles",pan=-.2)
for a,b in ((1817,"bubble_1"),(1827,"bubble_2"),(1844,"bubble_3")): put(b,a,POP+2,"confirmed",pan=.2)
put("riser_short",1864.5,-16,"before БЕПУЛ",at="end")
put("impact_boom",1870.6,-8.5,"БЕПУЛ impact"); put("bass_drop",1870.2,-12,"БЕПУЛ bass",at=.02); put("ui_sparkle",1873,TONE+2,"sparkle",at=.02); put("glass_shine",1882,TONE-1,"gold shines",hp=220,at=.30); put("ui_anim_5",1901,CLK-1,"leaves")
# ================================================================ 01:03 bank card
put("whoosh_2",1919,WH,"card spins in"); put("click_23",1935,HIT-2,"БАНКОВСКАЯ КАРТА"); put("glass_shine",1973,TONE-3,"card reflection",hp=260,at=.30); put("click_25",1989,CLK+4,"contactless tap",pan=.3); put("ui_anim_4",1997,CLK-1,"button")
# ================================================================ 01:09 translations
put("inertia_ramp",2069,-19,"whip"); put("ui_anim_3",2103,CLK+1,"ПРАВА"); put("whoosh_2",2106,WH-3,"licence turns"); put("ui_anim_2",2128,CLK+1,"ПАСПОРТ"); put("click_22",2135,CLK,"passport lands"); put("cam_cuts_1",2162,-23,"stack of documents",cut=(0.,.62),hp=250)
put("whoosh_2",2247,WH-2,"documents gather"); put("impact_boom",2267.5,-12,"stamp",cut=(.18,1.2),fo=.5); put("click_24",2267,HIT,"stamp body"); put("ui_sparkle",2271,TONE-1,"notarised",at=.02,hp=200)
put("riser_short",2333,-18,"to the final card",at="end"); put("impact_boom",2338.6,-10.5,"final card"); put("ui_sparkle",2342,TONE+1,"A-MIXUZ",at=.02); put("bubble_1",2333,POP-2,"address"); put("bubble_3",2340,POP-2,"address"); put("click_26",2348,CLK+2,"save button"); put("glass_shine",2364,TONE-3,"shine",hp=260,at=.30)
g=np.ones(N); a,b=int(79.6*SR),int(80.4*SR); g[a:b]=np.linspace(1,0,b-a); g[b:]=0; out*=g[:,None]; out=sosfiltfilt(butter(2,28/(SR/2),"highpass",output="sos"),out,axis=0)
sf.write("../work/sfx_v2.wav",out.astype(np.float32),SR,subtype="FLOAT"); LOG.sort(); json.dump(LOG,open("../work/sfx_v2_log.json","w"),ensure_ascii=False)
print(len(LOG),"events,",len({l[2] for l in LOG}),"different sounds of the author's library; peak %.2f"%np.abs(out).max())
