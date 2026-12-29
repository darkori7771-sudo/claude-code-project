import numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfilt, sosfiltfilt, fftconvolve
from scipy.ndimage import minimum_filter1d, uniform_filter1d, gaussian_filter1d
SR=48000
def db(v): return 20*np.log10(max(float(v),1e-9))
def lin(d): return 10**(d/20)
def st(x): x=np.asarray(x,np.float64); return np.stack([x,x],1) if x.ndim==1 else (np.repeat(x,2,1) if x.shape[1]==1 else x)
def load(f,sr=SR):
    x,r=sf.read(f,always_2d=True); 
    if r!=sr:
        from math import gcd; g=gcd(r,sr); x=resample_poly(x,sr//g,r//g,axis=0)
    return st(x)
def tp(x): return np.abs(resample_poly(x,4,1,axis=0)).max()
def limiter(x,ceil=-1.0,look=.004,rel=.090):
    """transparent look-ahead true-peak limiter (no make-up gain)"""
    x=st(x); c=lin(ceil-.15); up=np.abs(resample_poly(x,4,1,axis=0)).max(1); pk=up[:len(up)//4*4].reshape(-1,4).max(1)[:len(x)]; pk=np.pad(pk,(0,len(x)-len(pk)))
    g=np.minimum(1,c/np.maximum(pk,1e-9)); L=int(look*SR); g=minimum_filter1d(g,2*L+1); a=np.exp(-1/(rel*SR)); y=1-g; o=np.empty_like(y); e=0.
    for i in range(len(y)): e=max(y[i],e*a); o[i]=e
    return x*(1-uniform_filter1d(o,L))[:,None]
def fade(x,i=.002,o=.01):
    x=x.copy(); n=int(i*SR); m=int(o*SR)
    if n: x[:n]*=np.linspace(0,1,n)[:,None]**1.2
    if m: x[-m:]*=(np.cos(np.linspace(0,np.pi,m))*.5+.5)[:,None]
    return x
def pan(x,p):
    """constant-power pan; p scalar or curve -1..1 per sample"""
    m=x.mean(1); th=(np.broadcast_to(np.asarray(p,float),m.shape)+1)*np.pi/4; return np.stack([m*np.cos(th),m*np.sin(th)],1)*1.19
def filt(x,kind,f,o=2): return sosfiltfilt(butter(o,f,kind,fs=SR,output='sos'),x,axis=0)
def reverb(x,t=1.6,wet=.2,pre=.018,seed=1,bright=7000):
    n=int(t*SR); r=np.random.default_rng(seed).normal(size=(n,2))*np.exp(-6.9*np.arange(n)/n)[:,None]; r=filt(r,'low',bright,1); r=filt(r,'high',180,1); r/=np.sqrt((r**2).sum(0)); w=np.stack([fftconvolve(x[:,c],r[:,c]) for c in(0,1)],1); w=np.pad(w,((int(pre*SR),0),(0,0))); o=np.zeros((max(len(w),len(x)),2)); o[:len(x)]+=x; o[:len(w)]+=w*wet; return o
