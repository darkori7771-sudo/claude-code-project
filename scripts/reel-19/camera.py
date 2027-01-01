"""Camera path: gentle face-aware stabilisation + push-ins, all in 1080x1920 source coordinates."""
import numpy as np
from scipy.ndimage import gaussian_filter1d as gf
from timeline import *
LM=np.load(f'{ROOT}/work/lm.npy')[...,:2]*2.0                      # landmarks in 1080-wide px
FACE=np.load(f'{ROOT}/work/face.npy')[:,:2]*2.0
g=lambda v,s: gf(v,s,mode='nearest')
fx,tip=FACE[:,0],LM[:,152,1]+40                                     # face centre x, beard tip y
AX,AY=g(fx,70),g(tip,70); FXL,TYL=g(fx,12),g(tip,12)          # follow the head only slowly ...
STAB_X,STAB_Y=.32,.35
_bg=np.load(f'{ROOT}/work/bg.npy'); BX,BY=np.cumsum(_bg[:,0])*2,np.cumsum(_bg[:,1])*2
BXH,BYH=.9*(BX-g(BX,10)),.9*(BY-g(BY,10))                          # ... and cancel the fast hand tremor measured on the background
PX=AX+STAB_X*(FXL-AX); PY=AY+STAB_Y*(TYL-AY)
HEAD=np.load(f'{ROOT}/work/head_box.npy'); HL=g(np.minimum(HEAD[:,0],g(HEAD[:,0],14)),12)        # left edge of the hair
PXP=AX+.92*(g(fx,7)-AX); PYP=AY+.85*(g(tip,8)-AY)
ease=lambda t:(lambda u:u*u*(3-2*u))(np.clip(t,0,1))
def eio(t,p=3.2):
    t=np.clip(t,0,1); return np.where(t<.5,.5*(2*t)**p,1-.5*(2*(1-t))**p)
# (out start, out end, zoom from, zoom to, face centre x on screen)
S=lambda j:SEG[j]['out']/FPS
T_IN=(S(1)+2.16,S(1)+2.74)          # speaker shrinks into the window
T_OUT=(out_of(20.27),out_of(20.27)+.58)
T_S10=out_of(29.19)
SHOTS=[(0,S(1),1.07,1.145,425),(S(1),T_IN[1],1.07,1.085,418),(T_IN[1],T_OUT[0],1.08,1.08,418),(T_OUT[0],S(5),1.08,1.10,402),
       (S(5),S(6),1.14,1.18,402),(S(6),T_S10,1.20,1.21,420),(T_S10,S(7),1.08,1.095,400),(S(7),DUR+1,1.13,1.17,425)]
BEARD_Y=1382
def soft(v,lo,hi):
    c,h=(lo+hi)/2,(hi-lo)/2
    return c+h*np.tanh((v-c)/max(h,1e-6)) if h>0 else c
def smin(a,b,w=9.): return -w*np.logaddexp(-a/w,-b/w)
def _path():
    """whole camera path, smoothed inside every shot (never across a cut)"""
    Z,X0,Y0=np.zeros(NF),np.zeros(NF),np.zeros(NF); t=np.arange(NF)/FPS
    for a,b,z0,z1,xt in SHOTS:
        m=np.where((t>=a)&(t<b))[0]
        if not len(m): continue
        i=SRCI[m]; z=z0+(z1-z0)*ease((t[m]-a)/(b-a)); w,h=1080/z,1920/z
        c,hf=(1080-w)/2,(1080-w)/2; x=c+hf*np.tanh((PX[i]-xt/z-c)/hf); x=smin(x,np.maximum(HL[i]-22,3.)); y=PY[i]-BEARD_Y/z
        x,y=g(x,11),g(y,11); Z[m]=z; X0[m]=np.clip(x+BXH[i],0,1080-w); Y0[m]=np.clip(y+BYH[i],0,1920-h)
    return Z,X0,Y0
CZ,CX0,CY0=_path()
def full_cam(k): return float(CZ[k]),float(CX0[k]),float(CY0[k])
PIP=(400,1024,280,352,58)            # x,y,w,h,radius of the speaker window
PW,PH=843.,1060.
def pip_win(i):
    return float(np.clip(PXP[i]-PW/2,0,1080-PW)),float(np.clip(PYP[i]-1020,0,1920-PH)),PW,PH
def pip_amount(k):
    t=k/FPS
    if t<T_IN[0] or t>=T_OUT[1]: return 0.
    if t<T_IN[1]: return float(eio((t-T_IN[0])/(T_IN[1]-T_IN[0])))
    if t<T_OUT[0]: return 1.
    return 1-float(eio((t-T_OUT[0])/(T_OUT[1]-T_OUT[0])))
def view(k,i=None):
    """-> dest rect (x,y,w,h,r), scale and offset so that screen = s*(src-c)+o"""
    i=SRCI[k] if i is None else i; e=pip_amount(k); z,x0,y0=full_cam(k); w0=(x0,y0,1080/z,1920/z)
    if e<=0: return (0,0,1080,1920,0),z,x0,y0,0.
    w1=pip_win(i); W=[a+(b-a)*e for a,b in zip(w0,w1)]; D=[a+(b-a)*e for a,b in zip((0,0,1080,1920,0),PIP)]
    s=max(D[2]/W[2],D[3]/W[3]); cx,cy=W[0]+W[2]/2,W[1]+W[3]/2
    # keep the source covering the destination rectangle
    hw,hh=D[2]/s/2,D[3]/s/2; cx=min(max(cx,hw),1080-hw); cy=min(max(cy,hh),1920-hh)
    return tuple(D),s,cx-(D[0]+D[2]/2)/s,cy-(D[1]+D[3]/2)/s,e
def to_screen(k,pts):
    D,s,x0,y0,e=view(k); return (np.asarray(pts)-[x0,y0])*s
if __name__=='__main__':
    R=[]; HB=[]
    for k in range(NF):
        D,s,x0,y0,e=view(k); q=(LM[SRCI[k]]-[x0,y0])*s; HB.append(((HEAD[SRCI[k],0]-x0)*s,(HEAD[SRCI[k],1]-x0)*s,(HEAD[SRCI[k],2]-y0)*s,(HEAD[SRCI[k],3]-x0)*s)); R.append((q[:,0].min(),q[:,0].max(),q[10,1],q[152,1]+40*s,e,x0,y0,s))
    R=np.array(R); HB=np.array(HB); f=R[:,4]==0
    print('T_IN',T_IN,'T_OUT',T_OUT,'T_S10',T_S10)
    for a,b,*_ in SHOTS:
        m=(np.arange(NF)/FPS>=a)&(np.arange(NF)/FPS<b)&f
        if m.sum(): print('%.2f-%.2f face x %.0f..%.0f  forehead top %.0f..%.0f  beard tip %.0f..%.0f'+'  | head box left %.0f right %.0f top %.0f upper-right %.0f'%(HB[m,0].min(),HB[m,1].max(),HB[m,2].min(),HB[m,3].max()),) if 0 else print('%.2f-%.2f face x %.0f..%.0f  forehead top %.0f..%.0f  beard tip %.0f..%.0f'%(a,min(b,DUR),R[m,0].min(),R[m,1].max(),R[m,2].min(),R[m,2].max(),R[m,3].min(),R[m,3].max()),'| head left %.0f right %.0f top %.0f upper-right %.0f'%(HB[m,0].min(),HB[m,1].max(),HB[m,2].min(),HB[m,3].max()))
    c=FACE[SRCI,0]; on=(c-R[:,5])*R[:,7]; 
    for j in (0,5,7):
        a=SEG[j]['out'];b=a+SEG[j]['n']; print('seg',j,'face sway before (px p2p) %.0f after %.0f'%(np.ptp(c[a:b]),np.ptp(on[a:b]-np.polyval(np.polyfit(np.arange(b-a),on[a:b],1),np.arange(b-a)))))
