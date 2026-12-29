# Avia Muhojir — ролики рекламавӣ (Reels / TikTok / Shorts)

Дар ин папка танҳо код ҳаст. Худи ролик, садоҳо ва рақами телефон дар ин ҷо нестанд,
зеро репозиторий оммавӣ аст.

Натиҷа: 1080×1920, 30 кадр/с, 38,8 с, H.264 20 Мбит/с, AAC 48 кГц, −14,7 LUFS.

## Файлҳои асосӣ
- `src/words.py` — матни ролик, калима ба калима (106 калима). Рақам аз тағйирёбандаи
  `AVIA_PHONE` гирифта мешавад.
- `src/tl.py` — вақти ҳар ибора, саҳна ва ҳаракати камера.
- `src/scenes.py`, `src/scenes2.py`, `src/comp.py` — графика, субтитрҳо, гузаришҳо.
- `src/plane.py`, `src/plane_render.py`, `src/shots.py` — ҳавопаймои 3D (Blender).
- `src/earth.py`, `src/mapscene.py` — харита ва кураи Замин.
- `src/voice.py`, `src/marr2.py`, `src/mix2.py` — овоз, мусиқӣ (буриш аз рӯи тактҳо), эффектҳо ва баландӣ.
- `src/facecheck.py` — месанҷад, ки графика ба рӯйи гӯянда нагузарад.

## Аз нав сохтан
Скриптҳо папкаи `/work/avia`-ро интизоранд: `in/` — видео ва садоҳои аслӣ, `tools/` — ин скриптҳо,
`work/` — файлҳои мобайнӣ.

1. `analyze.py`, `matte.py`, `stab.py`, `stats.py`, `grade.py`, `fixchroma.py`, `hand.py`, `handcut.py` — тасвири гӯянда ва ангушт.
2. `align.py` — вақти калимаҳо; `voice.py` — тоза кардани овоз.
3. `python shots.py`, баъд `plane_render.py <саҳна> <sampl>` ва `phone_render.py` — 3D.
   Барои саҳнаҳое, ки ҳавопаймо дар кадр мекӯчад (`back`, `cloud`, `end`), `PAD=260…420` лозим аст,
   вагарна болу дум аз канор бурида мешавад.
4. `geoprep.py`, `geoprep2.py`, `mapjson.py`, `map_render.py` — харита.
5. `marr2.py D`, `mix2.py D` — садо. Файли FLAC-и мусиқӣ бояд дар `mus/hq/1378638.flac` бошад.
   Барои мусиқии худи фармоишгар: `marr3.py U1 U2`, баъд `mix2.py U1` / `mix2.py U2`. Бе мусиқӣ: `mix2.py N`.
6. `render_all.py 0 4 … 3 4` — кадрҳо, баъд `encode.sh natija.mp4`.

## Обложка (Instagram, 1080×1920)
`cover_fonts.py` → `cover_frame.py` (кадри 1112) → `cover_matte.py` (бурриши мӯй) → `cover_person.py` (ранг, ретуш) →
`cover_plane.py /work/avia/cover/3d/hero_ 2300 160 m` (Blender) → `cover.py cover.png 2`.
Матн, рӯй ва самолёт дар маркази 3:4 (y 240–1680) мемонанд, рақами телефон берун аз он: дар сетка бурида мешавад.

### Обложка 2 — услуби фармоишгар (лавҳаҳои моил)
`cover2_frame.py` (кадри 219) → `cover2_matte.py` → `cover2_person.py` → `cover2.py cover2.png 2`.
Сарлавҳа дар боло дар се лавҳа (мӯқалами сурх, лавҳаи сафед бо лабаи сурх, мӯқалами кабуди тира), рӯй калон дар поён,
тирча ба чорчӯбаи неон бо самолёту билет, телефон бо саҳифаи тамос. Матн: `l1a l1b l2a l2b l3a l3b`.
Сарлавҳа аз y=250 сар мешавад, то дар сеткаи 3:4 бурида нашавад.

### 10 варианти обложка (`src/covers/`)
1. `plate.py КАДР` — як кадри видео: бурриши мӯй, ранг, ретуш. `extend.py КАДР` — китфҳо берун аз кадр (LaMa).
2. `planes.py ном андоза sampl`, `suitcase.py` — самолёт аз кунҷҳои гуногун ва чамадон (Blender).
3. `fonts_merge.py` — шрифтҳои кирилликӣ бо ҳарфҳои тоҷикӣ. `SS=2 python v01.py cover.png` … `v10.py` — худи обложкаҳо.

`lib.py` — асбобҳои умумӣ: мӯқалам, лавҳа, матни 3D, нур, шахс, телефон.
Кадрҳо: 1→74, 2→701, 3→843, 4→169, 5→614, 6→1061, 7→493, 8→1035, 9→308, 10→980.

## Манбаъҳо ва литсензияҳо
| Чӣ | Манбаъ | Литсензия |
|---|---|---|
| Видеовставкаҳо | Pexels 8044791, 8044778, 4684101, 20386651, 8953708, 14136790, 8253263 | Pexels License |
| Садои ҳавопаймо ва фурудгоҳ | Freesound (FSD50K) 251962, 251961, 219466, 331680, 121877, 178460, 418385 | CC0 |
| Эффектҳои овозӣ | архиви фармоишгар (дар ин ҷо нест) | — |
| Мусиқӣ | Art East — «Subtropic», jamendo.com/track/1378638 (бурида шуд) | CC BY 3.0: номи муаллиф ҳатмист |
| Харита | Natural Earth, Natural Earth III (Tom Patterson) | public domain |
| Рельеф | AWS Terrain Tiles: USGS SRTM / GMTED2010, NOAA ETOPO1 | манбаъ нишон дода шавад |
| Чароғҳои шабона | NASA (three-globe) | public domain |
| Шрифтҳо | Noto Sans, Montserrat, Oswald, Fira Sans Extra Condensed, Rubik | OFL |

Асбобҳо: Blender, RVM, MediaPipe, DeepFilterNet3, Real-ESRGAN, ViTMatte, PyMatting, LaMa, skia-python, FFmpeg.
