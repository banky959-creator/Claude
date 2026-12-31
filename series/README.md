# «من البداية» reel series, @cooperwear.eg

Intro on Fri 2027-01-01, episodes 1-12 from Sat 2027-01-02 to Wed 2027-01-13, about 21:00 Cairo, one a night.
Status lives in `queue/queue.json` under the key `series` (`review` -> `approved` -> `posted`). The `items` key is the normal post queue; leave it alone.

## Rules from the owner
- He sees every episode before it goes out. Only he can move an episode from `review` to `approved`.
- No faces (a hand alone is fine). No price in captions. Never name a supplier, a factory or his friend.
- Real logo only: `mark.png`, `word.png` (or its outline via `markline`). Garment photos are never cut out of their background and never invented; use only the images in `queue/` and `src/`.
- Never use Higgsfield. Narrator: **Omda** (ElevenLabs voice id fCbDHJoEtU6DEDqiP41q, model eleven_v4), chosen by the owner on 27 Dec 2026 after he rejected the first narrator. Never use another voice.
- Credits: he was upset that 12 takes were wasted. Record ONLY the episode being built, ONE take, and only after the previous episode is `approved` or `posted`. A second take needs his OK first.
- WARNING: `vo/02` to `vo/12` still hold the REJECTED narrator's takes until an episode is re-recorded. Never build from them; `getvo.py` overwrites the pair. A `vo/NN` pair is Omda's only if `ep01.py`-style file `epNN.py` exists too.
- Episodes that show Gemini close-ups (8 to 12) get `"ai_label": true`. Line-drawing episodes get `false`.
- Never invent facts about his life. Everything on screen comes from the voiceover.

## Look
Thin technical lines that draw themselves on charcoal, 1080x1920, 30 fps. BG #151515, text and logo #F1EAD9 (IV), lines #D6D0C1 (LN), gold #B9A37E (GD) for ONE thing per scene, #867E70 (DEAD) for what died or failed, #4A4743 (DM) for faint detail. Amiri = headlines, Readex Pro Light = subtitles, Bodoni Moda = numbers.
Hook readable alone within 3 s and visible from frame 0. Something new at least every 5 s and no scene that sits still for more than about 1.5 s. Every episode closes its own question and opens the next one. The line "next episode tomorrow at 9" is only on the end card, never spoken.

## Voice for an episode
1. Generate the text from `scripts.md` with creative_generate_speech (generations_count 1, voice and model above, with the tag).
2. Get the finished run with creative_get_flow_run_status saved to a file, then `python3 getvo.py NN that-file.json`.
3. `python3 check.py NN` (pip install faster-whisper soundfile) and compare word by word. Do not use the ElevenLabs transcription: it copies the script back and proves nothing. Report doubtful words to him; don't re-record on your own.
4. If the episode says هودي: `pip install torch transformers`, then `python3 phones.py vo/NN.mp3 vo/NN.json x`. It prints the phonemes heard. Every هودي must read h + u/uː + d + i. `aʊ` or `oʊ` means "hawdi", which the owner has already rejected twice. Fix it BEFORE showing him: always written هُودي in the text; if one still comes out wrong, tell him and offer to redo only that sentence (about 50 credits) and splice it in at the pauses. Don't judge this word by formants.py or by check.py; both missed it.

## How to build an episode
`pip install --break-system-packages pycairo` (numpy, opencv, Pillow and ffmpeg are normally there).
1. Copy the structure of `ep01.py` (the approved-style reference): `CH` = chunks covering the whole voiceover word for word (same word count as `vo/NN.json`; `H` = Amiri headline with `|` for the line break, `S` = subtitle), scene functions `fn(s,g,t,a)` timed with `s.c(k)` chunk start, `s.e(k)` chunk end, `s.wd(k,j)` word start, then `EP=Ep(n,CH,scenes,(line1,title,line3))`.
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
**12 · الدور الأول** last episode, end card: «ده الدور الأول بس» / «اكتبلنا الدور الجاي». Carton opens; route, dead samples, half mark, قوم rise out of it one by one; first piece = h05-hanger-black; عاش headline; the 12-window building completes and dashed new floors appear on top. The script is the «أول قطعة خرجت» version. BEFORE recording, ask him whether he has a real customer message with permission; if not, record as written.

## Pronunciation to flag to him
Ep 1: first word مبنى. For later episodes, whatever `check.py` hears differently from the script.
Ep 5: both paid takes said the first محل as "mahel" (the second one had full diacritics, so they do not help); the owner caught it on 31 Dec 2026. `fixword.py` replaces the word with the clean "mahal" of محلات from the same take (original in `vo/05_take.mp3`). `check.py` missed it.
