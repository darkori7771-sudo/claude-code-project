import sys; sys.path.insert(0,'/work/avia/tools')
from dsp import *
S='/work/avia'
C={'typing':(1,.68,1.95),'ui_animation':(1,3.18,4.95),'riser':(1,5.15,8.32),'finger_snap':(1,9.08,10.9),'ui_riser':(1,11.80,13.95),'woosh':(1,14.70,15.92),
'low_rise':(2,.0,.90),'apply_keyboard':(2,.93,1.88),'gear_click':(2,1.89,2.75),'riser2':(2,2.85,4.09),'glass_shine':(2,4.11,5.11),'inertia_ramp':(2,5.13,6.75),
'bass_drop':(3,.03,.72),'camera_charge':(3,.72,1.93),'whoosh2':(3,1.92,2.53),'drum_roll':(3,2.97,4.12),
'bubble_pop':(4,.30,.62),'ui_counter':(4,1.60,2.66),'ui_gear':(4,3.10,4.72),'ui_opening':(4,4.90,5.40),'ui_sparkle':(4,6.31,7.46),
'hook4':(6,0,3.05),'hook5':(6,3.33,8.3),'cam_cuts':(6,9.15,9.98),'cam_cuts2':(6,10.62,11.95),'knife':(6,12.40,13.10),'knife2':(6,13.95,15.02),'blade':(6,15.40,18.40),
'rise_sweep':(7,.05,1.45),'snap_hit':(7,1.76,2.02),'low_pop':(7,3.06,3.30),'mid_pop':(7,4.73,4.98),'bass_thump':(7,6.17,6.52),'high_tick':(7,7.85,7.99),'high_tick2':(7,8.70,8.84),'click_series':(7,9.56,10.38),'sub_boom':(7,10.65,13.05),'click':(7,13.40,13.50)}
R={i:load(S+f'/in/refzip/reference_{i}.wav') for i in range(1,8)}
for n,(r,a,b) in C.items():
    x=R[r][int(a*SR):int(b*SR)]; x=fade(x,.0015,min(.06,(b-a)*.25)); e=np.abs(x).max(1); on=np.argmax(e>e.max()*.1)/SR; w=np.sqrt(uniform_filter1d((x**2).mean(1),int(.03*SR))); pk=w.argmax()/SR; sf.write(S+f'/work/audio/sfx/{n}.wav',x,SR,subtype='PCM_24'); print(f'{n:15s} ref{r} {b-a:.2f}s onset {on:.3f} peak {pk:.3f} maxRMS {db(w.max()):.1f}')
