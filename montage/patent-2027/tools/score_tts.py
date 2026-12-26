# objective check of the voice-over takes: words (2 recognisers), likeness to the author, cleanliness, pace, pitch
import soundfile as sf, numpy as np, librosa, sherpa_onnx, sys, glob, difflib, json, re, os
from speechmos import dnsmos
tgt=os.environ.get("TGT","дар мактуби худ фаҳмондааст ки дар ҳолати зикршуда барои моҳҳои пешакӣ супоридашуда аз сабаби тағйир ёфтани коэффитсиенти дефлятор доплата лозим набуд")
nz=lambda s: re.sub(r"\s+"," ",re.sub(r"[^а-яёғӯқҳҷӣ ]"," ",s.lower())).strip()
def cer(a,b):
    a,b=nz(a).replace(" ",""),nz(b).replace(" ",""); d=np.arange(len(b)+1)
    for i,c in enumerate(a,1):
        p=d.copy(); d[0]=i
        for j,e in enumerate(b,1): d[j]=min(p[j]+1,d[j-1]+1,p[j-1]+(c!=e))
    return d[-1]/max(1,len(a))
d="models/vosk-tg"; rec=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d+"/am-onnx/encoder.onnx",decoder=d+"/am-onnx/decoder.onnx",joiner=d+"/am-onnx/joiner.onnx",tokens=d+"/lang/tokens.txt",num_threads=3,sample_rate=16000,feature_dim=80,decoding_method="modified_beam_search")
def vosk(x): s=rec.create_stream(); s.accept_waveform(16000,x.astype(np.float32)); rec.decode_stream(s); return s.result.text
EX=[sherpa_onnx.SpeakerEmbeddingExtractor(sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=f"models/spk/{m}",num_threads=3)) for m in ("wespeaker_en_voxceleb_resnet34_LM.onnx","3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx")]
def emb(x):
    o=[]
    for e in EX: s=e.create_stream(); s.accept_waveform(16000,x.astype(np.float32)); s.input_finished(); v=np.array(e.compute(s)); o.append(v/np.linalg.norm(v))
    return o
def load(f): x,sr=sf.read(f); x=x if x.ndim==1 else x.mean(1); x=librosa.resample(x,orig_sr=sr,target_sr=16000) if sr!=16000 else x; return x/np.abs(x).max()*.8
v=load("../work/voice_clean.wav"); seg=[(0,6.95),(7.0,13.68),(13.8,28.5),(28.8,35.95),(36.1,42.6),(48.7,56.3),(57.7,63.5),(63.8,68.9),(69.1,77.8)]; R=[emb(v[int(a*16000):int(b*16000)]) for a,b in seg]
cent=[np.mean([r[k] for r in R],0) for k in (0,1)]; cent=[c/np.linalg.norm(c) for c in cent]
def f0(x): f=librosa.yin(x,fmin=70,fmax=320,sr=16000,frame_length=1024,hop_length=160); e=librosa.feature.rms(y=x,frame_length=1024,hop_length=160)[0]; n=min(len(f),len(e)); f=f[:n][e[:n]>e.max()*.12]; f=f[(f>75)&(f<300)]; return np.percentile(f,[10,50,90])
def own():
    for i,(a,b) in enumerate(seg):
        c=[np.mean([R[j][k] for j in range(len(R)) if j!=i],0) for k in (0,1)]; print("author %5.1f-%5.1f"%(a,b),"likeness",[round(float(R[i][k]@c[k]/np.linalg.norm(c[k])),3) for k in (0,1)],"F0",f0(v[int(a*16000):int(b*16000)]).round().astype(int))
if __name__=="__main__":
    if "own" in sys.argv: own(); sys.argv.remove("own")
    for f in sys.argv[1:]:
        x=load(f); t=vosk(x); e=emb(x); q=dnsmos.run((x if len(x)>=16000*9.01 else np.pad(x,(0,int(16000*9.02)-len(x)),mode="wrap"))[:int(16000*9.01)].astype(np.float32),16000); yt,ix=librosa.effects.trim(x,top_db=38)
        print(json.dumps(dict(f=os.path.basename(f),dur=round(len(yt)/16000,2),cer=round(cer(tgt,t),3),spk=[round(float(e[k]@cent[k]),3) for k in (0,1)],sig=round(float(q["sig_mos"]),2),ovrl=round(float(q["ovrl_mos"]),2),p808=round(float(q["p808_mos"]),2),f0=f0(x).round().astype(int).tolist(),t=t),ensure_ascii=False),flush=True)
