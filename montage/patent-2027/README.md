# Монтаж Reels «Патент 2027 / A-Mixuz»

Исходный код монтажа: 1080×1920, 30 fps, 80,5 с. Видео, голос, музыка и звуковые эффекты в репозиторий не входят.

| Шаг | Файл | Что делает |
|---|---|---|
| 1 | `tools/lut.py` | HDR (HLG, BT.2020) → SDR Rec.709 |
| 2 | `tools/matte.py` | маска ведущего (RVM), координаты лица, прокси |
| 3 | `tools/camera.py`, `tools/base.py` | виртуальная камера, motion blur, цветокоррекция, фон |
| 4 | `tools/textures.js`, `tools/b3d.py`, `tools/b3d_v2.py`, `tools/pack.py`, `tools/pack_v2.py` | 3D-объекты (Blender Cycles) |
| 5 | `tools/voice.py` | обработка голоса автора |
| 6 | `tools/tts_run.py`, `tools/score_tts.py`, `tools/vo_align.py`, `tools/vo.py` | озвучка вставки ФНС голосом автора |
| 7 | `tools/cc0_index.py`, `tools/cc0_scan2.py`, `tools/rank2.py`, `tools/cc0_full2.py`, `tools/music_v2.py` | поиск CC0-музыки и монтаж по сетке 100 BPM |
| 8 | `tools/cut_sfx.py`, `tools/sfx_v2.py`, `tools/mix_v2.py`, `tools/mix_check2.py` | эффекты из библиотеки автора, мастер, проверка разборчивости |
| 9 | `reel/src`, `tools/subs_v2.py` | графика и субтитры (Remotion) |
| 10 | `reel/frames2.mjs`, `tools/qc_frames.py`, `tools/encode.sh` | рендер, проверка кадров, H.264 |

`data/words_raw.json` — время каждого слова, `data/subs.json` — субтитры по фразам, `data/sfx_v2_log.json` — время каждого эффекта.

## Озвучка вставки ФНС

Начало фразы «ФНС-и Россия аз 22-юми январи соли 2018» — запись автора. Продолжение создано по образцу
голоса автора из этого же ролика, по его просьбе:

- 16,6 с: «дар мактуби худ фаҳмондааст, ки дар ҳолати зикршуда барои моҳҳои пешакӣ супоридашуда аз сабаби тағйир ёфтани коэффитсиенти дефлятор доплата лозим набуд»;
- 25,3 с: «Барои соли 2027 шартҳои навро аниқ кунед».

Чтобы поставить настоящую запись, замените `work/vo1.wav` и `work/vo2.wav`, обновите время слов
(`tools/vo_align.py`, `tools/subs_v2.py`) и таблицы `KL`, `KA`, `KW` в `reel/src/S1to4.tsx`.

## Права

- **Озвучка:** Higgs TTS 3, Boson AI, Creator Use Grant. При публикации в описании нужна строка:
  `This audio was created with Boson AI's Higgs Audio — https://www.boson.ai/higgs-audio`
- **Музыка:** трек `1870.wav` из набора CC0 `mrfakename/cc0-music-captioned` (Hugging Face). Указывать автора не требуется.
- **Звуковые эффекты:** библиотека автора ролика (`reference_audio_7_videos.zip`).
- **Шрифт** Noto Sans: SIL OFL.
