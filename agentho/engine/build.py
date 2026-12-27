#!/usr/bin/env python3
"""Makes the big files of this folder (they are not kept in git):

  ear-1.txt ear-2.txt ear-dec.txt ear-join.txt   Tajik speech to text   Vosk Tajik 0.63, Alpha Cephei, Apache-2.0
  vad.txt                                        speech detector        Silero VAD 6.3, MIT
  voice-1.txt voice-2.txt                        Tajik text to speech   Silero TTS v5_cis_base_nostress, MIT
  ort.js ort-wasm-simd.wasm                      runtime                ONNX Runtime Web 1.17.3, MIT
  engine.json                                    their names and sizes

The artifact service does not serve .onnx or .bin files, so the models are written as base64 text.
Run:  pip install onnx onnx_ir onnxruntime numpy  &&  python3 build.py [cache folder]
"""
import base64, io, json, os, sys, tarfile, urllib.request, zipfile
import numpy as np, onnx
from onnx import TensorProto, helper, numpy_helper as nh
from onnxruntime.quantization import QuantType, matmul_nbits_quantizer as nb, quantize_dynamic

HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '.cache'); os.makedirs(CACHE, exist_ok=True)
VOSK = 'https://huggingface.co/alphacep/vosk-model-tajik/resolve/main/'; SILERO = 'https://huggingface.co/LeCogito/tts-silero-v5-cis-base/resolve/main/'
MAX = 24_000_000                                                       # a published file holds at most 32 MiB


def get(name, url):
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        print('loading', url); urllib.request.urlretrieve(url, p + '.part'); os.replace(p + '.part', p)
    return p


def four_bit(src, dst):
    """The encoder: 65 million weights, 4 bits each. 12.9% word errors on FLEURS instead of 14.8% to 13.0%."""
    q = nb.MatMulNBitsQuantizer(onnx.load(src), block_size=128, is_symmetric=True); q.process(); onnx.save(q.model.model, dst); return dst


def eight_bit(src, dst, least=20000):
    """The voice: weights kept as int8 with a scale per channel; the runtime turns them back into floats when it loads."""
    m = onnx.load(src); g = m.graph; use, keep, new, nodes = {}, [], [], []
    for n in g.node:
        for i in n.input: use.setdefault(i, set()).add(n.op_type)
    for t in g.initializer:
        a = nh.to_array(t)
        if a.dtype != np.float32 or a.size < least or a.ndim < 2: keep.append(t); continue
        ax = 0 if use.get(t.name, set()) & {'Conv', 'FusedConv'} else a.ndim - 1
        s = np.abs(a).max(axis=tuple(i for i in range(a.ndim) if i != ax), keepdims=True) / 127; s[s == 0] = 1
        new += [nh.from_array(np.clip(np.round(a / s), -127, 127).astype(np.int8), t.name + '_q'), nh.from_array(s.astype(np.float32), t.name + '_s')]
        nodes += [helper.make_node('Cast', [t.name + '_q'], [t.name + '_c'], to=TensorProto.FLOAT), helper.make_node('Mul', [t.name + '_c', t.name + '_s'], [t.name])]
    old = list(g.node); del g.node[:], g.initializer[:]; g.node.extend(nodes + old); g.initializer.extend(keep + new)
    dom = {n.domain for n in g.node}; ops = [(o.domain, o.version) for o in m.opset_import if o.domain in dom | {''}]; del m.opset_import[:]      # the browser runtime refuses a model that names newer sets, even unused
    m.opset_import.extend(helper.make_opsetid(d, v) for d, v in ops); m.ir_version = min(m.ir_version, 8); onnx.save(m, dst); return dst


def text(path, *names):
    """bytes -> base64 text files, cut into as many parts as there are names"""
    b = open(path, 'rb').read(); k = -(-len(b) // len(names)); out = []; assert k <= MAX, (path, k)
    for i, n in enumerate(names):
        c = b[i * k:(i + 1) * k]; open(os.path.join(HERE, n), 'w').write(base64.b64encode(c).decode()); out.append([n, len(c)])
    return out


c = lambda n: os.path.join(CACHE, n)
ear = get('encoder.onnx', VOSK + 'am-onnx/encoder.onnx'), get('decoder.onnx', VOSK + 'am-onnx/decoder.onnx'), get('joiner.onnx', VOSK + 'am-onnx/joiner.onnx')
quantize_dynamic(ear[2], c('joiner8.onnx'), op_types_to_quantize=['MatMul'], weight_type=QuantType.QInt8)
tok = [l.rsplit(' ', 1) for l in open(get('tokens.txt', VOSK + 'lang/tokens.txt'), encoding='utf-8').read().splitlines()]
E = text(four_bit(ear[0], c('encoder4.onnx')), 'ear-1.txt', 'ear-2.txt') + text(ear[1], 'ear-dec.txt') + text(c('joiner8.onnx'), 'ear-join.txt')

whl = get('silero_vad.whl', next(u['url'] for u in json.load(urllib.request.urlopen('https://pypi.org/pypi/silero-vad/6.3/json'))['urls'] if u['filename'].endswith('.whl')))
open(c('vad.onnx'), 'wb').write(zipfile.ZipFile(whl).read('silero_vad/data/silero_vad_16k_op15.onnx')); E += text(c('vad.onnx'), 'vad.txt')

V = text(eight_bit(get('acoustic.onnx', SILERO + 'acoustic.opt.onnx'), c('acoustic8.onnx')), 'voice-1.txt') + text(eight_bit(get('vocoder.onnx', SILERO + 'vocoder.opt.onnx'), c('vocoder8.onnx')), 'voice-2.txt')
F = json.load(open(get('frontend.json', SILERO + 'frontend.json'), encoding='utf-8'))

ort = tarfile.open(get('ort.tgz', 'https://registry.npmjs.org/onnxruntime-web/-/onnxruntime-web-1.17.3.tgz'))
for a, b in (('ort.wasm.min.js', 'ort.js'), ('ort-wasm-simd.wasm', 'ort-wasm-simd.wasm')): open(os.path.join(HERE, b), 'wb').write(ort.extractfile('package/dist/' + a).read())
wasm = ['ort-wasm-simd.wasm', os.path.getsize(os.path.join(HERE, 'ort-wasm-simd.wasm'))]
json.dump({'v': 1, 'wasm': wasm, 'ear': E, 'voice': V, 'tokens': [t for t, _ in sorted(tok, key=lambda x: int(x[1]))], 'symbols': F['symbol_to_id'], 'speakers': F['speaker_to_id']}, open(os.path.join(HERE, 'engine.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('ear', sum(n for _, n in E) // 1000, 'KB; voice', sum(n for _, n in V) // 1000, 'KB')
