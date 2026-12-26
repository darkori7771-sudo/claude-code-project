# claude-code-project
Матнҳои аудиоҳои тоҷикӣ (видеоҳо барои муҳоҷирон), ки бо Whisper large-v3 бардошта
ва аз рӯи маъно таҳрир шудаанд.

- `transcripts/matn-N-*.md` — матни таҳриршуда; `[ ]` — ҷойҳои норӯшан.
- `transcripts/matn-N-khom.txt` — матни хоми ASR бо тамғаи вақт (на барои ҳама аудиоҳо).
- `montage/patent-2027/` — коди пурраи монтажи Reels «Патент 2027 / A-Mixuz» (графика, субтитр,
  мусиқӣ, эффектҳо, ранг). Худи видео дар репозиторий нест.
- `scripts/transcribe.py` — скрипт: `python3 scripts/transcribe.py audio.wav`
  (16 kHz mono WAV; ду гузариш: beam 5 ва beam 10; `pip install faster-whisper`).

Матнҳо бо гӯш санҷида нашудаанд.
