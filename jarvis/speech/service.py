"""HTTP wrapper around the local speech engines. Listens on localhost; put nothing else in front of it.

  JARVIS_STT=mms|whisper:large-v3  uvicorn service:app --host 127.0.0.1 --port 8790
"""
import numpy as np
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from engines import STT_RATE, MmsTts, make_stt

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
stt, tts = make_stt(), MmsTts()


class Speak(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    language: str = Field("tg", pattern="^(tg|ru|en)$")


@app.get("/health")
def health():
    return {"stt": stt.name, "tts": tts.name}


@app.post("/stt")
async def recognise(request: Request, language: str = "tg"):
    body = await request.body()
    if not body or len(body) % 2 or len(body) > STT_RATE * 2 * 60:
        raise HTTPException(400, "expected up to 60 s of 16 kHz mono PCM16")
    audio = np.frombuffer(body, dtype="<i2").astype(np.float32) / 32768
    return {"text": await run_in_threadpool(stt.transcribe, audio, language)}


@app.post("/tts")
async def speak(req: Speak):
    wav, rate = await run_in_threadpool(tts.synthesize, req.text, req.language)
    peak = float(np.abs(wav).max()) if len(wav) else 1.0
    pcm = (wav / max(peak, 1e-6) * 0.85 * 32767).astype("<i2").tobytes()
    return Response(pcm, media_type="application/octet-stream", headers={"x-sample-rate": str(rate)})
