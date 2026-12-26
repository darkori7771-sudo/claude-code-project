# MMS CTC with the Tajik adapter: greedy text + saved emissions for forced alignment
import torch, numpy as np, soundfile as sf, json, sys, time
from transformers import Wav2Vec2ForCTC, AutoProcessor
torch.set_num_threads(3)
t=time.time()
d="models/mms"
proc=AutoProcessor.from_pretrained(d, target_lang="tgk")
model=Wav2Vec2ForCTC.from_pretrained(d, target_lang="tgk", ignore_mismatched_sizes=True).eval()
print("loaded",round(time.time()-t,1),flush=True)
x,sr=sf.read("../work/audio16k.wav",dtype="float32"); assert sr==16000
# chunk by scene pauses to keep memory low
cuts=[0,6.95,13.68,18.45,24.0,28.7,36.02,42.62,48.48,56.38,63.6,68.98,len(x)/sr]
E=[];T=[]
vocab=proc.tokenizer.get_vocab(); inv={v:k for k,v in vocab.items()}
for a,b in zip(cuts[:-1],cuts[1:]):
    seg=x[int(a*sr):int(b*sr)]
    inp=proc(seg,sampling_rate=16000,return_tensors="pt")
    with torch.no_grad(): lo=model(inp.input_values).logits[0]
    lp=torch.log_softmax(lo,-1).numpy()
    ids=lp.argmax(-1); prev=-1; s=""
    for i in ids:
        if i!=prev and i!=proc.tokenizer.pad_token_id: s+=inv[int(i)]
        prev=i
    print(f"[{a:6.2f}-{b:6.2f}] {s.replace('|',' ')}",flush=True)
    E.append(lp); T.append((a,b,lp.shape[0]))
np.savez_compressed("../work/mms_emissions.npz",**{f"e{i}":e for i,e in enumerate(E)})
json.dump(dict(chunks=T,vocab=vocab,pad=proc.tokenizer.pad_token_id),open("../work/mms_meta.json","w"),ensure_ascii=False)
print("DONE",round(time.time()-t,1))
