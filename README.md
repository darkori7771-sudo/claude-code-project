# claude-code-project
Матнҳои аудиоҳои тоҷикӣ (видеоҳо барои муҳоҷирон), ки бо Whisper large-v3 бардошта
ва аз рӯи маъно таҳрир шудаанд.

- `transcripts/matn-N-*.md` — матни таҳриршуда; `[ ]` — ҷойҳои норӯшан.
- `transcripts/matn-N-khom.txt` — матни хоми ASR бо тамғаи вақт (на барои ҳама аудиоҳо).
- `transcripts/matn-N.srt` — субтитрҳои ролики тайёр (вақташон ба ролики буридашуда мувофиқ).
- `scripts/transcribe.py` — скрипт: `python3 scripts/transcribe.py audio.wav`
  (16 kHz mono WAV; ду гузариш: beam 5 ва beam 10; `pip install faster-whisper`).
- `scripts/reel-19/` — лоиҳаи монтажи ролики №19 (камера, субтитр, графика, садо); тартиби кор
  дар `build.sh`. Видео, акс ва эффектҳои овозӣ дар ин ҷо нестанд.

Матнҳо бо гӯш санҷида нашудаанд.
