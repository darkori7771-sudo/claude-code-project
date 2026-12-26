import soundfile as sf, numpy as np, librosa, sherpa_onnx
from speechmos import dnsmos
a,sa=sf.read("../work/audio_full.wav"); a=a.mean(1); a=librosa.resample(a,orig_sr=sa,target_sr=16000)
b,sb=sf.read("../work/voice_clean.wav"); b=librosa.resample(b,orig_sr=sb,target_sr=16000)
for n,x in (("source",a),("processed",b)):
    x=x/np.abs(x).max()*0.9
    r=[dnsmos.run(x[int(s*16000):int((s+9)*16000)].astype(np.float32),16000) for s in (0,16,29,45,60,68)]
    print(n,{k:round(float(np.mean([q[k] for q in r])),2) for k in ("sig_mos","bak_mos","ovrl_mos","p808_mos")})
d="models/vosk-tg"
rec=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d+"/am-onnx/encoder.onnx",decoder=d+"/am-onnx/decoder.onnx",joiner=d+"/am-onnx/joiner.onnx",tokens=d+"/lang/tokens.txt",num_threads=2,sample_rate=16000,feature_dim=80,decoding_method="modified_beam_search")
for s,e in [(0,6.95),(6.95,13.68),(28.7,36.02),(36.02,42.62),(48.48,56.38),(68.98,77.86)]:
    st=rec.create_stream(); st.accept_waveform(16000,(b/np.abs(b).max()*0.8)[int(s*16000):int(e*16000)].astype(np.float32)); rec.decode_stream(st); print(f"[{s}-{e}]",st.result.text)
