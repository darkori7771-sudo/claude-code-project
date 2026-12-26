import sherpa_onnx, soundfile as sf
d="models/vosk-tg"
r=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=d+"/am-onnx/encoder.onnx",decoder=d+"/am-onnx/decoder.onnx",joiner=d+"/am-onnx/joiner.onnx",tokens=d+"/lang/tokens.txt",num_threads=1,sample_rate=16000,feature_dim=80,decoding_method="modified_beam_search")
x,sr=sf.read("../work/audio16k.wav",dtype="float32")
cuts=[0,6.95,13.68,18.45,24.0,28.7,36.02,42.62,48.48,56.38,63.6,68.98,len(x)/sr]
for a,b in zip(cuts[:-1],cuts[1:]):
    s=r.create_stream(); s.accept_waveform(sr,x[int(a*sr):int(b*sr)]); r.decode_stream(s)
    print(f"[{a:6.2f}-{b:6.2f}] {s.result.text}",flush=True)
