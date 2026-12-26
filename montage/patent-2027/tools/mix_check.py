# is every phrase still recognisable in the finished mix?
import soundfile as sf, numpy as np, librosa, sherpa_onnx, difflib, re
b,sb=sf.read("../work/master.wav"); b=librosa.resample(b.mean(1),orig_sr=sb,target_sr=16000); a,sa=sf.read("../work/audio_full.wav"); a=librosa.resample(a.mean(1),orig_sr=sa,target_sr=16000)
d="models/vosk-tg"
rec=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d+"/am-onnx/encoder.onnx",decoder=d+"/am-onnx/decoder.onnx",joiner=d+"/am-onnx/joiner.onnx",tokens=d+"/lang/tokens.txt",num_threads=1,sample_rate=16000,feature_dim=80,decoding_method="modified_beam_search")
def asr(x,s,e): st=rec.create_stream(); q=x[int(s*16000):int(e*16000)]; st.accept_waveform(16000,(q/np.abs(q).max()*.8).astype(np.float32)); rec.decode_stream(st); return st.result.text.split()
T=[];
for s,e in [(0,6.95),(6.95,13.68),(13.68,16.66),(28.75,36.02),(36.02,42.62),(42.62,48.48),(48.48,56.38),(56.38,63.6),(63.6,68.98),(68.98,77.86)]:
    x,y=asr(a,s,e),asr(b,s,e); m=difflib.SequenceMatcher(None,x,y); same=sum(k.size for k in m.get_matching_blocks()); T.append((same,len(x))); diff=[(" ".join(x[i1:i2])," ".join(y[j1:j2])) for tag,i1,i2,j1,j2 in m.get_opcodes() if tag!="equal"]; print(f"[{s:5.2f}-{e:5.2f}] {same}/{len(x)}",diff[:5])
print("words recognised identically: %d/%d = %.0f%%"%(sum(t[0] for t in T),sum(t[1] for t in T),100*sum(t[0] for t in T)/sum(t[1] for t in T)))
