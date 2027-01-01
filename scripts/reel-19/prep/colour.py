import numpy as np, cv2
# HLG (BT.2100) -> SDR BT.709 look. Float maths; baked to a 3D LUT later.
a,b,c=0.17883277,0.28466892,0.55991073
def hlg_inv_oetf(e):
    e=np.clip(e,0,1)
    return np.where(e<=0.5,(e*e)/3.0,(np.exp((e-c)/a)+b)/12.0)
M=np.array([[1.660491,-0.587641,-0.072850],[-0.124550,1.132900,-0.008349],[-0.018151,-0.100579,1.118730]])
Y2020=np.array([0.2627,0.6780,0.0593]); Y709=np.array([0.2126,0.7152,0.0722])
def to_lin709(e,gamma=1.2,Lw=1000.0):
    s=hlg_inv_oetf(e); Y=(s@Y2020)[...,None]
    L=s*np.power(np.maximum(Y,1e-9),gamma-1.0)*Lw/203.0      # 1.0 = HDR reference white
    return L@M.T
def filmic(x,A,white):   # extended Reinhard with exposure A, maps `white` to 1
    x=x*A; w=white*A
    return x*(1+x/(w*w))/(1+x)
def smooth(x,e0,e1):
    t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
def look(e,P):
    L=to_lin709(e)*np.array(P['wb'])
    Y=np.maximum(L@Y709,1e-6)
    g=lambda v: filmic(np.maximum(v,0),P['A'],P['white'])
    Yt=g(Y)
    lum=L*(Yt/Y)[...,None]                 # hue preserving
    ch=g(L)                                # per-channel (film-like desaturation in highlights)
    r=lum*(1-P['mix'])+ch*P['mix']
    Yr=r@Y709; mx=r.max(-1); mn=r.min(-1)
    f=np.ones_like(mx)
    o=mx>1; f[o]=np.minimum(f[o],(1-np.minimum(Yr[o],.999))/np.maximum(mx[o]-Yr[o],1e-6))
    o=mn<0; f[o]=np.minimum(f[o],Yr[o]/np.maximum(Yr[o]-mn[o],1e-6))
    r=Yr[...,None]+(r-Yr[...,None])*np.clip(f,0,1)[...,None]
    v=np.power(np.clip(r,0,1),1/2.2)
    # contrast S-curve around pivot, in display space
    k=P['contrast']; p=P['pivot']
    if k: 
        s=np.where(v<p,p*np.power(np.maximum(v,1e-6)/p,1+k),1-(1-p)*np.power(np.maximum(1-v,0)/(1-p),1+k*P.get('hi',0.6)))
        v=s
    # --- HSV-like selective colour (skin reds -> less magenta, slightly less saturated; cool shadows neutralised)
    y=(v@Y709)[...,None]; d=v-y
    R,G,B=v[...,0],v[...,1],v[...,2]
    mx=v.max(-1); mn=v.min(-1); C=np.maximum(mx-mn,1e-6)
    hue=np.where(mx==R,((G-B)/C)%6,np.where(mx==G,(B-R)/C+2,(R-G)/C+4))*60
    hs=(hue+180)%360-180       # -180..180, red=0, orange ~20
    sat=C/np.maximum(mx,1e-6)
    skin=smooth(hs,-40,-12)*(1-smooth(hs,28,48))*smooth(sat,.06,.16)*smooth(mx,.18,.35)
    v=v+skin[...,None]*(P['skin_shift']*np.array(P['skin_rgb'])*C[...,None]) - skin[...,None]*P['skin_desat']*(v-(v@Y709)[...,None])
    blue=smooth(hs,-180,-170)*0+np.where((hue>185)&(hue<265),1.0,0.0)*(1-smooth(y[...,0],P['cool_lo'],P['cool_hi']))
    v=v-blue[...,None]*P['cool_desat']*(v-(v@Y709)[...,None])
    y=(v@Y709)[...,None]; v=y+(v-y)*P['sat']
    return np.clip(v,0,1)
BASE=dict(wb=(1.0,1.0,1.0),A=0.62,white=4.9,mix=0.55,contrast=0.10,pivot=0.45,hi=0.5,skin_shift=0.0,skin_rgb=(-.3,.25,-.1),skin_desat=0.0,cool_desat=0.35,cool_lo=.45,cool_hi=.75,sat=1.0)
def clean_snow(v,amt=.65,lift=.035):
    y=(v@Y709); mx=v.max(-1); mn=v.min(-1); sat=(mx-mn)/np.maximum(mx,1e-6)
    w=smooth(y,.66,.84)*(1-smooth(sat,.10,.17))
    v=v-(w*amt)[...,None]*(v-y[...,None])
    return np.clip(v+(w*lift*(1-smooth(y,.90,1.0)))[...,None],0,1)
FINAL=dict(BASE); FINAL.update(A=.78,sat=1.04,mix=.65,contrast=.20,pivot=.5,hi=.35,skin_desat=.10,skin_shift=.10,skin_rgb=(-.10,.22,-.02),cool_desat=.45)
def final_look(e): return clean_snow(look(e,FINAL))
