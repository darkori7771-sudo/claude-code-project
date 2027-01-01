# Монтажи видеои №18 (Reels, 52.97 с)

Скриптҳое, ки роликро месозанд. Медиа (видео, акс, мусиқӣ, эффектҳо) дар репозиторий нест.

Папкаи корӣ (`REEL_DIR`): `src/video/source.mov`, `src/photo/photo2026.jpg`, `src/music/45.m4a`,
`src/sfx_zip/reference_1..7.wav`, `models/` (RVM, YuNet, DeepFilterNet3), `tools/fonts/`, `work/`.

- `timeline.py` — рӯйхати буришҳо (`EDL`) ва камера; `comp.py` — субтитрҳо (`SUB`, вақт аз рӯи
  видеои аслӣ), акс, скриншот, рақамҳо; `audio.py` — овоз, мусиқӣ, эффектҳо (`CUES`).
- Тартиб: `clean_source` → `analyze`, `matte` → `mkfonts` → `audio` → `render_all.sh` → `encode.sh`.
- `preview.py 1.5,17.9 out.png` — кадрҳоро бе рендери пурра нишон медиҳад.
