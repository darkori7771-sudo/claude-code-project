"""Local speech engines. Tajik first; Russian and English also work.

STT: Meta MMS (`facebook/mms-1b-all`, per-language adapters) or Whisper large-v3.
TTS: Meta MMS-TTS (VITS), one checkpoint per language.

Licence note: MMS weights are CC-BY-NC 4.0 (non-commercial use only).
Whisper weights are MIT.
"""
from __future__ import annotations

import os
import re
import threading

import numpy as np

ISO3 = {"tg": "tgk", "ru": "rus", "en": "eng"}
STT_RATE = 16000


class MmsStt:
    name = "mms-1b-all"

    def __init__(self) -> None:
        import torch
        from transformers import AutoProcessor, Wav2Vec2ForCTC

        self.torch = torch
        repo = "facebook/mms-1b-all"
        self.processor = AutoProcessor.from_pretrained(repo, target_lang="tgk")
        self.model = Wav2Vec2ForCTC.from_pretrained(repo, target_lang="tgk", ignore_mismatched_sizes=True)
        self.model.eval()
        self.lang = "tgk"
        self.lock = threading.Lock()

    def transcribe(self, audio: np.ndarray, language: str = "tg") -> str:
        lang = ISO3.get(language, "tgk")
        with self.lock:
            if lang != self.lang:
                self.processor.tokenizer.set_target_lang(lang)
                self.model.load_adapter(lang)
                self.lang = lang
            inputs = self.processor(audio, sampling_rate=STT_RATE, return_tensors="pt")
            with self.torch.inference_mode():
                logits = self.model(**inputs).logits
            return self.processor.decode(self.torch.argmax(logits, dim=-1)[0]).strip()


class WhisperStt:
    def __init__(self, size: str = "large-v3") -> None:
        from faster_whisper import WhisperModel

        self.name = f"whisper-{size}"
        self.model = WhisperModel(size, device="auto", compute_type="int8")
        self.lock = threading.Lock()

    def transcribe(self, audio: np.ndarray, language: str = "tg") -> str:
        with self.lock:
            segments, _ = self.model.transcribe(
                audio.astype(np.float32),
                language=language if language in ISO3 else None,
                beam_size=5,
                temperature=0.0,
                condition_on_previous_text=False,
            )
            return " ".join(s.text.strip() for s in segments).strip()


class MmsTts:
    name = "mms-tts"

    def __init__(self) -> None:
        self.cache: dict[str, tuple] = {}
        self.lock = threading.Lock()

    def _load(self, lang: str):
        if lang not in self.cache:
            from transformers import AutoTokenizer, VitsModel

            repo = f"facebook/mms-tts-{lang}"
            self.cache[lang] = (AutoTokenizer.from_pretrained(repo), VitsModel.from_pretrained(repo).eval())
        return self.cache[lang]

    def synthesize(self, text: str, language: str = "tg") -> tuple[np.ndarray, int]:
        import torch

        with self.lock:
            tokenizer, model = self._load(ISO3.get(language, "tgk"))
            inputs = tokenizer(text.lower(), return_tensors="pt")
            if inputs["input_ids"].shape[-1] < 2:
                return np.zeros(0, dtype=np.float32), model.config.sampling_rate
            torch.manual_seed(7)
            with torch.inference_mode():
                wav = model(**inputs).waveform[0].cpu().numpy()
            return wav, model.config.sampling_rate


def make_stt(kind: str | None = None):
    kind = kind or os.environ.get("JARVIS_STT", "mms")
    if kind == "mms":
        return MmsStt()
    if kind.startswith("whisper"):
        return WhisperStt(kind.partition(":")[2] or "large-v3")
    raise ValueError(f"unknown STT engine: {kind}")


def normalize_tajik(text: str) -> str:
    """Fold case, punctuation and apostrophes so WER measures words, not typography."""
    text = text.lower().replace("ё", "ё").replace("’", "").replace("'", "")
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE).replace("_", " ")
    return re.sub(r"\s+", " ", text).strip()
