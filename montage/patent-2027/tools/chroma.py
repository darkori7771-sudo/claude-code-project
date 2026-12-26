import soundfile as sf, numpy as np, librosa
x,sr=sf.read("../work/music.wav"); y=librosa.resample(x.mean(1),orig_sr=sr,target_sr=22050)
C=np.abs(librosa.cqt(y,sr=22050,hop_length=512,fmin=librosa.note_to_hz("C2"),n_bins=60,bins_per_octave=12)); names="C C# D D# E F F# G G# A A# B".split()
G=dict(s1=(.40,.6030),s2=(7.0333,.6),s3=(28.6333,.6245),drop=(39.25,.6212),s4=(42.6667,.61416),s4d=(62.32,.6012),s5=(68.9333,.6369))
exp=[("s1",0,4,"Am"),("s1",4,4,"F"),("s1",8,2.6,"E7b9")]+[("s2",4*i,4,c) for i,c in enumerate("Am9 Fmaj9 Cmaj9 G6 Am9 Fmaj9 Dm9 E7sus-E7 Fmaj7#11".split())]+[("s3",4*i,4,c) for i,c in enumerate("Am G6 F Esus-E".split())]+[("drop",0,2.5,"Am"),("drop",2.5,1.5,"F"),("drop",4,1.5,"G")]+[("s4",4*i,4,c) for i,c in enumerate("Fmaj7 G6 Am7 C/E Fmaj7 G6 Am7 F6/9".split())]+[("s4d",0,4,"Cmaj7"),("s4d",4,2,"Am7"),("s4d",6,2,"Fmaj7"),("s4d",8,3,"G7"),("s5",0,4,"Fmaj9"),("s5",4,4,"G6"),("s5",8,2,"Am7"),("s5",10,2,"Em7"),("s5",12,1,"Fmaj7"),("s5",13,1,"G7"),("s5",14,3,"Cadd9")]
for s,b,l,c in exp:
    t0,q=G[s]; a,e=(int((t0+z*q)*22050/512) for z in (b,b+l)); v=C[:,a:e].mean(1); pc=np.zeros(12)
    for i,k in enumerate(v): pc[i%12]+=k**2
    pc=np.sqrt(pc); o=np.argsort(-pc)[:5]; print(f"{t0+b*q:6.2f}s {c:11s}"," ".join(f"{names[i]}:{pc[i]/pc.max():.2f}" for i in o)," | out of key:", " ".join(f"{names[i]}:{pc[i]/pc.max():.2f}" for i in (1,3,6,8,10) if pc[i]/pc.max()>.22))
