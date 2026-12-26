# Монтаж Reels «Патент 2027 / A-Mixuz»

Исходный код монтажа: 1080×1920, 30 fps, 80,5 с. Видео и исходник в репозиторий не входят.

| Шаг | Файл | Что делает |
|---|---|---|
| 1 | `tools/lut.py` | HDR (HLG, BT.2020) → SDR Rec.709 |
| 2 | `tools/matte.py` | маска ведущего (RVM), координаты лица, прокси |
| 3 | `tools/camera.py`, `tools/base.py` | виртуальная камера, motion blur, цветокоррекция, фон |
| 4 | `tools/textures.js`, `tools/b3d.py`, `tools/pack.py` | 3D-объекты (Blender Cycles) |
| 5 | `tools/voice.py`, `tools/music.py`, `tools/sfx.py`, `tools/mix.py` | голос, музыка, эффекты, мастер |
| 6 | `reel/src` | графика и субтитры (Remotion) |
| 7 | `reel/frames.mjs`, `tools/qc_frames.py`, `tools/encode.sh` | рендер, проверка кадров, H.264 |

`data/words_raw.json` — время каждого слова, `data/subs.json` — субтитры по фразам.

## Заменить вставку ФНС новой озвучкой автора

Сейчас фрагмент 00:16.7–00:28.7 идёт без голоса: на экране исправленный текст, под ним музыка.
Когда появится запись, её нужно добавить в `tools/mix.py` на 16,9 с и передвинуть
тайминги фраз в массиве `ST` (`reel/src/S1to4.tsx`).

## Права

- Музыка написана для этого ролика (`tools/music.py`), инструменты: MuseScore_General (MIT, рояль — public domain).
- Звуковые эффекты: собственный синтез и записи FSD50K с лицензией CC0.
- Шрифт Noto Sans: SIL OFL.
