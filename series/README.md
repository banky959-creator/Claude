> **HOLD (27 Dec 2026): the owner rejected the narrator's voice.** The takes in `vo/` are not usable. Build no episode and approve nothing until this note is removed. If a scheduled run finds this note: do nothing except tell him once that the series is waiting for him to pick a voice.

# «من البداية» reel series, @cooperwear.eg

Intro on Fri 2027-01-01, episodes 1-12 from Sat 2027-01-02 to Wed 2027-01-13, about 21:00 Cairo, one a night.
Status lives in `queue/queue.json` under the key `series` (`review` -> `approved` -> `posted`). The `items` key is the normal post queue; leave it alone.

## Rules from the owner
- He sees every episode before it goes out. Only he can move an episode from `review` to `approved`.
- No faces (a hand alone is fine). No price in captions. Never name a supplier, a factory or his friend.
- Real logo only: `mark.png`, `word.png` (or its outline via `markline`). Garment photos are never cut out of their background and never invented; use only the images in `queue/` and `src/`.
- Never use Higgsfield. No new voice takes: all 12 are recorded in `vo/`. If a word must be redone, ask him first.
- Episodes that show Gemini close-ups (8 to 12) get `"ai_label": true`. Line-drawing episodes get `false`.
- Never invent facts about his life. Everything on screen comes from the voiceover.

## Look
Thin technical lines that draw themselves on charcoal, 1080x1920, 30 fps. BG #151515, text and logo #F1EAD9 (IV), lines #D6D0C1 (LN), gold #B9A37E (GD) for ONE thing per scene, #867E70 (DEAD) for what died or failed, #4A4743 (DM) for faint detail. Amiri = headlines, Readex Pro Light = subtitles, Bodoni Moda = numbers.
Hook readable alone within 3 s and visible from frame 0. Something new at least every 5 s and no scene that sits still for more than about 1.5 s. Every episode closes its own question and opens the next one. The line "next episode tomorrow at 9" is only on the end card, never spoken.

## How to build an episode
`pip install --break-system-packages pycairo` (numpy, opencv, Pillow and ffmpeg are normally there).
1. Copy the structure of `ep01.py` (the approved-style reference): `CH` = chunks covering the whole voiceover word for word (same word count as `vo/NN.json`; `H` = Amiri headline with `|` for the line break, `S` = subtitle), scene functions `fn(s,g,t,a)` timed with `s.c(k)` chunk start, `s.e(k)` chunk end, `s.wd(k,j)` word start, then `EP=Ep(n,CH,scenes,(line1,title,line3),)`.
2. `python3 epNN.py sheet sNN.png 0 1 2 ...` and LOOK at the sheet: overlaps, clipping, empty or frozen moments, more than one gold thing, text legibility. Art area y 440-1180, headlines at 1262/1392, subtitles at 1330, logo 1590.
3. `./build.sh NN 'cover|title'` renders the mp4 and cover to `out/` and prints levels (about -14 LUFS, peak under -1). Then look at frames of the final mp4.
4. Copy to `queue/sNN.mp4` and `queue/sNN-cover.jpg`, add the `series` entry with status `review`, commit, push.

Useful pieces in `lib.py`: building, tower (12 windows), axes, dimv/dimh, hood (sag 0..1, kind 'hoodie'/'crew'), barrel (bend, spread, hoops), factory, shop, swatch, drum, box, markline, photo (close-up melted into charcoal), ground, dash, plate.

## Storyboards (visual per spoken beat)
**2 · السؤال** end card next: «كوبر». Hook headline: ليه اللبس ما بيتبنيش زي المباني؟ over building + hoodie. أساس = footings, أعمدة = columns, حسابات = gold dimensions. يتباع = hoodie in DEAD with a blank swing tag, sliding away. قطعة تتبني = hoodie on axes with a foundation under it. محتاجة اسم = empty dashed nameplate, gold cursor. ميّات السنين = barrel staves start to draw.
**3 · يعني إيه كوبر** next: «العلامة». COOPER letters in Bodoni; straight planks, then bend, then hoops drop (last hoop gold); water stays in; متجمعة/متربطة = barrel beside hoodie, ribbing echoes hoops; close on the real mark with only the W outlined in gold.
**4 · العلامة** next: «اللف». Huge real mark outline. C alone with construction circles; the two strokes with a gold slant angle; strokes become two staves, then two columns holding a slab; tiny mark on the chest with a locator ring; name + mark done; last beat = empty plot with dashed building.
**5 · اللف** next: «كفاية كده». Shops then factories scrolling by; schematic map with a gold route and pins جسر السويس، العاشر من رمضان، العبور that fade to DEAD (area names only); stitches for sewing factories; swatch wall; هتعيش؟ big; each swatch struck out on لأ; a level line sinking on بتقل.
**6 · الإحباط** next: «صاحبي». Gold line draws and stops mid-way. Rejected samples pile up in DEAD; routes that loop to nowhere; one lit window at night; dotted hoodie dissolves; on أقف هنا the half-drawn mark from the intro returns. Then a second dot appears beside the first. Set `EP.music` to a low-pass (e.g. `lowpass=f=420`) enabled for the middle so it thins out, back to full on حكيت.
**7 · صاحبي** next: «لقيتها». Two dots, two set squares, two dead hoodies; quote as headline; a field of factories, one turns gold on لأ… فيه; قوم huge; the map again with two parallel lines; last beat = a swatch that is different, gold edge.
**8 · لقيتها** next: «سنة». `src/hang.jpg` with the gold touch ring (see the approved look in the handoff: line down the sleeve). تقيلة = h04-pocket-black, ناعمة من جوه = h02-hood-black, ماسكة شكلها = d05-cuff-black; شديتها/سبتها = drawn fabric grid stretching and springing back; الأساس اتلقى = foundation; last beat = 12 empty month boxes.
**9 · سنة** next: «الرسم التنفيذي». 12 months flipping around a hoodie that never changes; drum for washing; three checks: sleeve (cuff photo), colour, collar (d03-label-black; d07 has printed text, avoid); ولا حاجة; هي دي in gold; last beat = a seam starts running.
**10 · الرسم التنفيذي** next: «تفصيلتين». Hoodie as a construction sheet with axes and dimensions; flat pattern pieces; nested size outlines; foundation / columns / design labels; assembled into h05-hanger-black; last beat = two small rings.
**11 · التفاصيل** next: «الكرتونة وصلت». d10-logo-black macro; مش عايزها تزعّق… عايزها تتعرف as headline; h03-cords-black cropped BELOW the neck, gold width dimension on the flat cord; 12 ticks; last beat = closed carton.
**12 · الدور الأول** last episode, end card: «ده الدور الأول بس» / «اكتبلنا الدور الجاي». Carton opens; route, dead samples, half mark, قوم rise out of it one by one; first piece = h05-hanger-black; عاش headline; the 12-window building completes and dashed new floors appear on top. Recorded in the «أول قطعة خرجت» version; if he supplies a real customer message with permission before 10 January, ask whether to re-record.

## Pronunciation to flag to him (an independent transcription heard these oddly)
Ep 2: بيتبنيش / تتبني. Ep 3: ما يسرّبش, عايزه. Ep 4: مبنى, هيبنيها. Ep 7: بمصانعها. Ep 9: الياقة. Ep 10: يقف صح. The rest matched.
