import sys, json, wave, numpy as np
from faster_whisper import WhisperModel
wav, a, b, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
w=wave.open(wav,"rb"); sr=w.getframerate()
pcm=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768.0
pcm=pcm[int(a*sr):int(b*sr)]
m=WhisperModel("models/whisper-large-v3",device="cpu",compute_type="int8",cpu_threads=2)
res=[]
for tag,bs in [("b5",5)]:
    segs,_=m.transcribe(pcm,language="tg",beam_size=bs,vad_filter=False,condition_on_previous_text=False,temperature=0.0,word_timestamps=True)
    for s in segs:
        ws=[(round(x.start+a,2),round(x.end+a,2),x.word) for x in (s.words or [])]
        res.append(dict(tag=tag,start=s.start+a,end=s.end+a,text=s.text,words=ws))
        print(tag,f"[{s.start+a:6.2f}->{s.end+a:6.2f}] {s.text}",flush=True)
json.dump(res,open(out,"w"),ensure_ascii=False,indent=1)
print("DONE",flush=True)
