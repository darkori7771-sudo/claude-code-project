"""Measure Tajik speech quality on real recordings (Google FLEURS, tg_tj test split).

  python bench.py stt --engine mms --n 100
  python bench.py stt --engine whisper:large-v3 --n 100
  ELEVENLABS_API_KEY=... python bench.py stt --engine elevenlabs --n 100
  python bench.py tts --engine mms --judge mms --n 40        # synthesis -> recognition round trip
  ELEVENLABS_API_KEY=... python bench.py tts --engine elevenlabs --voice <id> --judge mms --n 40

The round trip is a proxy for intelligibility only. It does not measure naturalness:
that needs native listeners.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import pathlib
import random
import tarfile
import time
import wave

import jiwer
import numpy as np
import requests
import soundfile as sf

from engines import STT_RATE, MmsTts, make_stt, normalize_tajik

FLEURS = "https://huggingface.co/datasets/google/fleurs/resolve/main/data/tg_tj"
CACHE = pathlib.Path(os.environ.get("JARVIS_BENCH_CACHE", pathlib.Path(__file__).parent / ".cache"))


def fetch(url: str, path: pathlib.Path) -> pathlib.Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        tmp.rename(path)
    return path


def load_fleurs(n: int, seed: int = 42):
    tsv = fetch(f"{FLEURS}/test.tsv", CACHE / "test.tsv").read_text(encoding="utf-8").splitlines()
    rows = [r.split("\t") for r in tsv]  # id, file, raw, normalized, chars, samples, gender
    random.Random(seed).shuffle(rows)
    wanted = {r[1]: r for r in rows[:n]}
    out = []
    with tarfile.open(fetch(f"{FLEURS}/audio/test.tar.gz", CACHE / "test.tar.gz")) as tar:
        for member in tar:
            name = pathlib.PurePosixPath(member.name).name
            if member.isfile() and name in wanted:
                audio, rate = sf.read(io.BytesIO(tar.extractfile(member).read()), dtype="float32")
                assert rate == STT_RATE
                row = wanted[name]
                out.append({"audio": audio, "raw": row[2], "ref": row[3], "gender": row[-1]})
    return out


def to_wav(audio: np.ndarray, rate: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    return buf.getvalue()


def resample(audio: np.ndarray, src: int, dst: int) -> np.ndarray:
    if src == dst:
        return audio
    from math import gcd
    from scipy.signal import resample_poly
    g = gcd(src, dst)
    return resample_poly(audio, dst // g, src // g).astype(np.float32)


class ElevenStt:
    name = "elevenlabs scribe_v3"

    def transcribe(self, audio, language="tg"):
        r = post(
            "https://api.elevenlabs.io/v1/speech-to-text",
            data={"model_id": "scribe_v3", "language_code": language, "tag_audio_events": "false"},
            files={"file": ("a.wav", to_wav(audio, STT_RATE), "audio/wav")},
        )
        return r.json()["text"]


class ElevenTts:
    name = "elevenlabs eleven_v4_turbo"

    def __init__(self, voice):
        if not voice:
            raise SystemExit("--voice <voice_id> is required for ElevenLabs")
        self.voice = voice

    def synthesize(self, text, language="tg"):
        r = post(
            "https://api.elevenlabs.io/v1/text-to-dialogue/stream?output_format=pcm_24000",
            json={"model_id": "eleven_v4_turbo", "language_code": language, "inputs": [{"text": text, "voice_id": self.voice}]},
        )
        return np.frombuffer(r.content, dtype="<i2").astype(np.float32) / 32768, 24000


def post(url, **kw):
    """Small plans allow two parallel requests, so wait out 429s."""
    for attempt in range(6):
        r = requests.post(url, headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}, timeout=120, **kw)
        if r.status_code != 429:
            break
        time.sleep(1 + attempt)
    if not r.ok:
        raise SystemExit(f"ElevenLabs HTTP {r.status_code}: {r.text[:300]}")
    return r


def score(refs, hyps):
    refs, hyps = [normalize_tajik(r) for r in refs], [normalize_tajik(h) for h in hyps]
    return {"wer": round(100 * jiwer.wer(refs, hyps), 2), "cer": round(100 * jiwer.cer(refs, hyps), 2)}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["stt", "tts"])
    p.add_argument("--engine", default="mms")
    p.add_argument("--judge", default="mms")
    p.add_argument("--voice")
    p.add_argument("--n", type=int, default=100)
    p.add_argument("--out", help="write per-utterance results as JSON")
    p.add_argument("--save-wav", help="directory for synthesized samples")
    a = p.parse_args()
    items = load_fleurs(a.n)
    hyps, seconds, spent = [], 0.0, 0.0

    if a.mode == "stt":
        engine = ElevenStt() if a.engine == "elevenlabs" else make_stt(a.engine)
        for i, it in enumerate(items):
            t = time.time()
            hyps.append(engine.transcribe(it["audio"], "tg"))
            spent += time.time() - t
            seconds += len(it["audio"]) / STT_RATE
            if (i + 1) % 20 == 0:
                print(f"{i+1}/{len(items)} {score([x['ref'] for x in items[:i+1]], hyps)}", flush=True)
        label = engine.name
    else:
        engine = ElevenTts(a.voice) if a.engine == "elevenlabs" else MmsTts()
        judge = ElevenStt() if a.judge == "elevenlabs" else make_stt(a.judge)
        items = [it for it in items if not any(c.isdigit() for c in it["ref"])]
        for i, it in enumerate(items):
            t = time.time()
            wav, rate = engine.synthesize(it["raw"], "tg")
            spent += time.time() - t
            seconds += len(wav) / rate
            if a.save_wav:
                d = pathlib.Path(a.save_wav); d.mkdir(parents=True, exist_ok=True)
                (d / f"{i:03d}.wav").write_bytes(to_wav(wav, rate))
            hyps.append(judge.transcribe(resample(wav, rate, STT_RATE), "tg"))
        label = f"{engine.name} judged by {judge.name}"

    result = {"mode": a.mode, "engine": label, "utterances": len(items), "audio_seconds": round(seconds, 1),
              **score([x["ref"] for x in items], hyps), "real_time_factor": round(spent / seconds, 3),
              # Scribe sometimes writes Tajik in Persian script; those utterances count as errors above.
              "persian_script": sum(any("\u0600" <= c <= "\u06ff" for c in h) for h in hyps)}
    print(json.dumps(result, ensure_ascii=False))
    if a.out:
        result["items"] = [{"ref": x["ref"], "hyp": h, "gender": x["gender"]} for x, h in zip(items, hyps)]
        pathlib.Path(a.out).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
