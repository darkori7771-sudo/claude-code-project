# the author's own sound library: single effects cut from the seven files of reference_audio_7_videos.zip
import soundfile as sf, numpy as np, json
from scipy.signal import butter, sosfiltfilt
D="../downloads/user_sfx/reference_%d.wav"; O="../assets/sfx_user/"; C={}
CUT=[ # name, file, from, to, fade-out s, fade-in ms, high-pass Hz
("typing_1",1,.700,.800,.02,1,120),("typing_2",1,.868,.955,.02,1,120),("typing_3",1,.970,1.060,.02,1,120),("typing_4",1,1.136,1.226,.02,1,120),("typing_5",1,1.302,1.392,.02,1,120),("typing_6",1,1.500,1.592,.02,1,120),("typing_7",1,1.636,1.726,.02,1,120),("typing_8",1,1.802,1.894,.02,1,120),
("ui_anim_1",1,3.200,3.412,.03,2,0),("ui_anim_2",1,3.430,3.700,.04,2,0),("ui_anim_3",1,3.800,3.985,.03,2,0),("ui_anim_4",1,3.990,4.200,.03,2,0),("ui_anim_5",1,4.225,4.485,.04,2,0),("ui_anim_6",1,4.525,4.930,.08,2,0),
("riser",1,5.140,8.262,.012,60,0),("finger_snap",1,9.100,10.95,.5,2,0),("ui_riser",1,11.815,13.92,.12,2,0),("woosh_deep",1,14.720,15.900,.12,20,0),
("low_rise",2,.005,.862,.015,8,0),("key_1",2,.945,1.020,.02,1,100),("key_2",2,1.112,1.200,.02,1,100),("key_3",2,1.386,1.470,.02,1,100),("key_4",2,1.645,1.722,.02,1,100),("key_5",2,1.796,1.874,.02,1,100),
("gear_click",2,1.910,2.700,.05,1,150),("riser_short",2,2.845,4.052,.012,40,0),("glass_shine",2,4.140,5.070,.10,1,0),("inertia_ramp",2,5.150,6.740,.30,2,0),
("bass_drop",3,.045,.682,.10,2,0),("camera_charge",3,.955,1.865,.10,2,300),("whoosh_2",3,1.935,2.480,.05,8,0),("drum_roll",3,2.990,4.055,.25,2,0),
("bubble_1",4,.322,.392,.02,1,200),("bubble_2",4,.388,.452,.02,1,200),("bubble_3",4,.450,.516,.02,1,200),("bubble_4",4,.514,.640,.05,1,200),("ui_counter",4,1.632,2.640,.05,4,700),("ui_gear",4,3.225,4.690,.04,1,500),("ui_opening",4,4.920,5.390,.06,3,300),("ui_sparkle",4,6.325,7.240,.25,1,0),
("hook_4",6,.000,2.900,.5,3,0),("hook_5",6,3.385,8.150,.6,3,0),("cam_cuts_1",6,9.185,9.995,.05,2,120),("cam_cuts_2",6,10.705,11.950,.05,2,160),("knife_1",6,12.570,13.180,.15,3,160),("knife_2",6,14.160,14.990,.05,3,160),("blade_cam",6,15.640,18.300,.05,3,60),("hook_6",6,18.450,25.300,1.0,3,0),
("intro_ui_riser",7,.090,1.420,.10,1,0),("click_21",7,1.775,2.000,.04,1,0),("click_22",7,3.085,3.275,.04,1,0),("click_23",7,4.750,4.968,.04,1,0),("click_24",7,6.190,6.478,.05,1,0),("click_25",7,7.862,8.115,.04,1,0),("click_26",7,8.698,8.955,.04,1,0),("click_run",7,9.570,10.345,.05,1,0),("impact_boom",7,10.660,13.000,.6,3,0),("impact_boom_2",7,13.420,15.690,.6,3,0)]
for n,i,a,b,fo,fi,hp in CUT:
    if i not in C: C[i]=sf.read(D%i)
    x,sr=C[i]; y=x[int(a*sr):int(b*sr)].copy()
    if hp: y=sosfiltfilt(butter(2,hp/(sr/2),"highpass",output="sos"),y,axis=0)
    k=max(1,int(fi/1000*sr)); y[:k]*=np.linspace(0,1,k)[:,None]; k=int(fo*sr); y[-k:]*=(np.cos(np.linspace(0,np.pi,k))*.5+.5)[:,None]; y=y/np.abs(y).max()
    sf.write(O+n+".wav",y.astype(np.float32),sr,subtype="FLOAT")
print(len(CUT),"effects")
