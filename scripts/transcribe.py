import sys, wave, numpy as np
from faster_whisper import WhisperModel
wav=sys.argv[1]
w=wave.open(wav,"rb")
pcm=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768.0
m=WhisperModel("large-v3",device="cpu",compute_type="int8",cpu_threads=4)
print("model loaded",flush=True)
for tag,bs in [("PASS1 beam5",5),("PASS2 beam10",10)]:
    segs,_=m.transcribe(pcm,language="tg",beam_size=bs,vad_filter=False,
                        condition_on_previous_text=False,temperature=0.0)
    print("---",tag,flush=True)
    for s in segs: print(f"[{s.start:6.2f} -> {s.end:6.2f}] {s.text.strip()}",flush=True)
print("DONE",flush=True)
