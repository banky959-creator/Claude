# The Unsaid (@the.unsaid.eg): content playbook

Notes for running the page: making the daily reels, publishing them, and replying to comments.

## Voice and style
- Egyptian Arabic (عامية مصرية), short lines, quiet and honest. Topics: overthinking, late nights, the things people don't say.
- Visuals: navy night palette (`#090D20` to `#18203E`), white line-art stick figures, accent yellow `#F5B942`, Cairo font.
- 1080x1920, 30 fps, 18 to 25 seconds.

## Scenes
Rotate the setting. Don't use the bedroom again unless the owner asks for it, and never use the same setting two reels in a row. Keep the same night palette and stick-figure style, but build a new background each time:
- A car at night in the rain: wipers, a wet windshield, city lights blurred outside, the phone glowing on the wheel. This one matches the page's profile picture.
- A balcony over the city, with Cairo Tower in the distance, apartment windows lighting up and going dark, maybe tea steaming.
- A café table at the end of the night: an empty chair across, two cups, staff stacking chairs.
- A metro or microbus window, with lights streaking past and the reflection showing in the glass.
- A street walk under streetlights, the figure passing light to light, shadow stretching and shrinking.
- A rooftop: a water tank, laundry lines moving, the skyline.
- An office desk after hours: one lamp on, the rest of the office dark.
- The kitchen at 3am: only the fridge light on.
- The Nile bridge (Qasr El Nil vibe), with boats' lights on the water.
Pick whichever setting serves the story, and say which one you picked when sending the reel for approval.

## Rules every reel follows
1. The hook is fully readable on frame 0. No fade-in on the first line.
2. Something moves on screen at all times: camera drift, the character breathing, particles, text pops.
3. The strongest line lands before about 15 seconds.
4. It ends on a "send it to someone" line, because shares are what drive reach.
5. Audio sits around -14 LUFS integrated (measure it with `ffmpeg -af ebur128`). The music ducks under the voiceover.
6. The caption has a hook line and a question or a send prompt, then 3 to 5 niche Arabic hashtags.

## Voiceover
ElevenLabs, model `eleven_v4`, voice "Genzahgh Egypt voice" (`K8FOFikqnvN14gWsgd9R`), one take per reel.
Find where the phrases fall with `silencedetect`, then time the scenes to them.

## Mixing the audio (music track from make.py plus the voiceover)
```
ffmpeg -i video_music.mp4 -i voiceover.mp3 -filter_complex "[1:a]aresample=44100,loudnorm=I=-14:TP=-2,adelay=200|200,apad[vo];[0:a]volume=0.22[mu];[vo]asplit[vo1][vo2];[mu][vo1]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=300[duck];[duck][vo2]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-13:TP=-1.5,volume=1.7dB,alimiter=limit=0.85[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest reel.mp4
```

## Publishing
- The video has to be at a public URL. It gets committed here, and Instagram downloads it from
  `https://raw.githubusercontent.com/banky959-creator/Claude/<commit-sha>/unsaid/posts/<folder>/reel.mp4`.
  (Until 15 Dec this used jsDelivr. Since 16 Dec jsDelivr answers 403 "Package size exceeded the configured limit of 50 MB" for this repo, so use raw GitHub.)
- Publishing goes through the Composio Instagram tools: `INSTAGRAM_POST_IG_USER_MEDIA` (with `share_to_feed: true`), then `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH`.
- Reels published through the API go to everyone, followers included. The API can't post trial reels or share a trial reel to followers, so the owner does those in the app.
- YouTube Shorts go to channel `UCLF44Avgk1MKiC7NZAitMlQ` ("The Unsaid", @theunsaideg).
  To post one, stage the file with `upload_local_file` in the Composio workbench and upload it with `YOUTUBE_MULTIPART_UPLOAD_VIDEO` (not `YOUTUBE_UPLOAD_VIDEO`, whose uploads fail with "Can't process file"), title ending in `#shorts`, category 22. **Since 6 Dec (owner's call): upload it as `public` straight away when the owner approves**, so the Short goes live on YouTube hours before the 23:00 Instagram post. This avoids the evening quota running out before the 23:00 flip, which happened 3 nights in a row.
- Since 6 Dec the owner handed the channel over ("كمل كأن الشانل دي بتاعتك"): publish without waiting for approval, then report. Go back to approvals if the owner asks.
- The YouTube API has a daily quota and each upload uses a lot of it, which resets around 10:00 Cairo. Upload at most one or two videos a day.
- Post at **20:30 Cairo time (18:30 UTC)** since 19 Dec (the 23:00 slot stalled two reels near 200 reach; the first 20:30 reel reached 1,059). Before that the slot was 23:00. If the owner approves after 23:00 has already passed, publish right away (owner's call, 5 Dec); don't hold it for the next night.

## Comments
Reply briefly and warmly, in the page's voice. If a comment mentions self-harm or suicide, don't reply. Flag it to the owner straight away.

## Experiment: short format (started 2 Dec, owner approved)
Why: across the first five reels, reach stayed at roughly 115-190 per reel, average watch time was 4.6-7.2s, and there were no comments. Viewers leave in the first few seconds.
Rules for the test:
- 7-8 seconds, one line, one scene.
- The core line is fully on screen within 0.5s, and it opens with a direct question or a punchy statement aimed at the viewer.
- The voiceover is optional, one sentence at most.
- The end card is about 1.5s, with an easy comment prompt (one word or an emoji).
Baseline for regular reels (Instagram reach / avg watch): 187/6.7s, 118/4.8s, 164/6.4s, 138/4.6s.
Compare the [SHORT] reels against that baseline after about 5 of them. Note (9 Dec): Instagram does not let you add or swap audio on a published Reel, so a trending sound can only go in before posting. The owner chose to keep API publishing as is.

**Result after 5 shorts (6 Dec):** completion improved (50-60% of the reel vs 25-30%), but Instagram reach did not (average about 137 vs 152), and there were zero comments, shares or saves on all five. YouTube is about the same.
**Decision from 7 Dec: alternate by day.** [SHORT] is 8-10s with one line. [STORY] is 12-15s with a tiny story and a turn, in the style of the typed-then-deleted message reel. Seed comments by having the page post the end-card question as the first comment after each post.

- 12 Dec: first Format v2 reel (metro, IG) reached 1,061 accounts with 1,341 views and 10.2s avg watch in about 13h, against roughly 115-170 reach and 3.7-7.3s for every v1 reel. That's one data point, but a big jump. Keep v2.
- 13 Dec: second v2 reel (cold tea, SHORT 12.4s) reached 1,114 on IG in about 14h with 5.4s avg watch (~44%), so v2 is holding at about 1.1k reach vs ~140 for v1. First organic «أنا» comment came in on YouTube.
- 14 Dec: the street-sent STORY v2 (share CTA «ابعت الريل ده لصاحبك…») got **20 shares** in about 14h (every earlier reel had 0-1), plus 1,342 reach, 24 likes, 3 saves and 10.0s avg watch. The send-to-a-friend CTA plus a hopeful turn clearly beats the «اكتب أنا» CTA for shares. Default CTA from now on: send it to a specific person.
- 15 Dec: the café SHORT v2 (send CTA, no hopeful turn) got 1,117 reach, 5.6s avg watch, 14 likes and 5 shares in about 14h. Shares beat every non-send CTA but stay well below the street STORY's 20. A STORY with a payoff plus a send CTA is still the strongest mix.
- 16 Dec: the office STORY v2 got 1,249 reach and 8.7s avg watch (~40%) but **0 shares**. Its CTA asked you to send it to «the one who always leaves the office last», which reads like labelling a friend a workaholic. The street reel (20 shares) and café reel (5) worked because sending the reel *was* the caring act. Rule: the CTA should make sending the reel itself say something kind to the person who gets it. Today's rooftop SHORT tests this directly: «لو حد بعتلك الريل ده… يبقى فاكرك».
- 17 Dec: the rooftop SHORT v2 («لو حد بعتلك الريل ده… يبقى فاكرك», where sending the reel is the message) got **20 shares** in about 14h, plus 1,207 reach, 25 likes, 3 saves and 5.4s avg watch (~51%). That ties the street reel and confirms the 16 Dec rule. The office STORY stayed at 0 shares. Today's bridge STORY folds the same mechanic into a story: his friend sends him the reel with no words.
- 18 Dec: the bridge STORY had only **201 IG reach** after ~14h (8.6s avg watch, 5 shares), far below the usual ~1,200, while its YouTube Short hit 1,947 views, the best of the week. Rooftop reached 26 shares. Possible causes: normal variance, slower distribution, or IG reading the repeated explicit «ابعت» line as engagement bait. Today's car SHORT keeps the send mechanic but softens it: the voice says «ابعتهوله، وقوله: خد وقتك» once, and the caption doesn't ask for a share at all. Compare reach after 24h.
- 19 Dec: the car SHORT used the softer CTA and still reached only **165** on IG after ~14h (0 shares, 7.3s avg watch). The bridge reel is stuck at 205 after ~38h. Two reels in a row near 200, against ~1,100–1,400 for every reel 12–16 Dec, with the same hosting, posting time and API flow. So the CTA wording is not the cause; it looks account-level (recommendation eligibility) or a distribution dip. The owner checked Instagram Settings → Account status: all green, nothing restricted. Next test: publish time. The kitchen reel goes out at 20:30 Cairo instead of 23:00 (the 12–16 Dec reels went out at 23:00 too, so this only tests whether an earlier, busier slot helps the first-hour push). Note: IG insights for the 17 and 18 Dec reels returned identical numbers 10:44 and later on 19 Dec, so the API values may lag. YouTube is unaffected: bridge 3,116 views, car 855 in 22h.
- 20 Dec: the kitchen STORY published at **20:30** reached **1,059** in ~16h, with 7 shares, 8.8s avg watch (~37%) and 9 likes. The two 23:00 reels before it are frozen at 165 and 206. That is one data point, but it's the only variable we changed, so 20:30 is now the default slot (README Publishing, HANDOFF and the daily task were updated). YouTube: kitchen 1,098 views in 22h, car 1,014, bridge 3,122.
- 21 Dec: the metro SHORT, also at 20:30, reached only **157** in ~16h (0 shares, 5.0s avg watch, ~38%). So the time slot alone doesn't explain it: since 17 Dec it's bridge 206, car 165, kitchen 1,064, metro 157. The one that broke out is the only one about family (mom). The three that stalled are all a lone figure in transit or a car at night, with the same dark look. Working idea, not proven: the seed audience responds to family and relationship stories, and the lone-in-transit look has worn out. Today's STORY is about dad, with a bright wallpaper close-up in the middle. Keep 20:30 for now (no evidence it hurts). YouTube is steady at ~1,000 per Short (metro 967).
- 22 Dec: the dad STORY (20:30) also stalled: **139** reach in ~16h (0 shares, 7.4s avg watch, about 31% of 23.7s). That breaks yesterday's family idea. Four of the last five reels (17-21 Dec) are stuck at 139-206, whatever the topic or time slot. Only kitchen broke out (1,064). YouTube holds steady at 870-1,100 per Short, so the content itself isn't the issue there; the IG drop looks like distribution (the first ~150 test viewers aren't passing it on). What all five shared visually: the same dark navy palette. Today's café SHORT changes the look on purpose: a warm amber/brown palette, two people in frame, and a friend theme (the share CTA sends it to a specific person, like rooftop's 26 shares). If warm also stalls, next try a different opening: an on-screen question in the first frame instead of a scene.

## Log
| Date | Folder | Hook | Status |
|---|---|---|---|
| 2026-11-28 | posts/2026-11-28-deleted-messages | كام مرة كتبت رسالة… ومسحتها؟ | IG published 2026-11-28 23:00 Cairo: https://www.instagram.com/reel/DgSFqTLhOjU/ · YT Short https://youtube.com/shorts/R-Y48FxcZ30 (public 29 Nov; the first upload okxBjNDePQ8 failed) |
| 2026-11-29 | posts/2026-11-29-strong-friend | إنت الصاحب اللي الكل بيكلمه لما يتعب | IG published 2026-11-29 23:00 Cairo: https://www.instagram.com/reel/DgVsBo4hKq_/ · YT Short https://youtube.com/shorts/XmIYbbf54_M (public; owner made it public on 29 Nov) |
| 2026-11-30 | posts/2026-11-30-car-downstairs (setting: car in the rain) | بتوصل تحت البيت… وبتفضل قاعد في العربية | IG published 2026-11-30 23:00 Cairo: https://www.instagram.com/reel/DgYEQliB44f/ · YT Short https://youtube.com/shorts/gEOrrbyOgXU (public 1 Dec) |
| 2026-12-01 | posts/2026-12-01-balcony-windows (setting: balcony, Cairo Tower) | كل شباك منوّر قدامك… فاكر إن اللي جواه مرتاح | IG published 2026-12-01 23:00 Cairo: https://www.instagram.com/reel/DgaOdl0qmPu/ · YT Short https://youtube.com/shorts/v5X-lDmrz2U (public 2 Dec) |
| 2026-12-02 | [SHORT] posts/2026-12-02-fridge-3am (setting: kitchen at 3am, 8s) | بتفتح التلاجة الساعة 3… ومش جعان؟ | IG published 2026-12-02 23:00 Cairo: https://www.instagram.com/reel/DgcYGACTiVb/ · YT Short https://youtube.com/shorts/1oOcPAjLwks (public 2 Dec) |
| 2026-12-03 | [SHORT] posts/2026-12-03-metro-earphones (setting: metro window at night, 8s) | حاطط السماعات… ومفيش حاجة شغالة؟ | IG published 2026-12-03 23:00 Cairo: https://www.instagram.com/reel/DgesfjEuXSz/ · YT Short https://youtube.com/shorts/VylU_XayJ0I (public by 4 Dec 10:20 Cairo; the 23:00 flip hit quotaExceeded) |
| 2026-12-04 | [SHORT] posts/2026-12-04-long-way-home (setting: street walk under streetlights, 8s) | بتاخد الطريق الطويل للبيت… وإنت عارف الأقصر؟ | IG published 2026-12-05 01:06 Cairo (approved late, after the 23:00 slot): https://www.instagram.com/reel/Dgi2II3hIeK/ · YT Short https://youtube.com/shorts/yQf2k-toWQc (public by 5 Dec 10:20 Cairo; the first flip hit quotaExceeded) |
| 2026-12-05 | [SHORT] posts/2026-12-05-office-late (setting: office desk after hours, 8s) | آخر واحد في المكتب… ومش عشان الشغل؟ | IG published 2026-12-05 23:00 Cairo: https://www.instagram.com/reel/DgkmJ-KA-59/ · YT Short https://youtube.com/shorts/-JLCq9a0HfM (public by 6 Dec 10:20 Cairo; the 23:00 flip hit quotaExceeded) |
| 2026-12-06 | [SHORT] posts/2026-12-06-cafe-absent (setting: café table at the end of the night, 8s) | بتضحك معاهم… وإنت مش هنا خالص؟ | YT Short https://youtube.com/shorts/Ep8EcAo4Jf8 (public 6 Dec 20:14) · IG published 6 Dec 23:00 Cairo: https://www.instagram.com/reel/DgneVQPxpL0/ (seed comment posted by the page) |
| 2026-12-07 | [STORY] posts/2026-12-07-rooftop-tamam (setting: rooftop at night, laundry lines, a far rooftop for the reveal, 14s) | بتقول «تمام»… وإنت مش تمام؟ | YT Short https://youtube.com/shorts/J_b87VfhGmM (public 7 Dec 12:48) · IG published 7 Dec 23:00 Cairo: https://www.instagram.com/reel/DgpQGnFTpsa/ (seed comment posted by the page) |
| 2026-12-08 | [SHORT] posts/2026-12-08-nile-replay (setting: Nile bridge at night, feluccas, 9s) | لسه بتعيد كلام النهارده في دماغك؟ | YT Short https://youtube.com/shorts/YlATIXwob2E (public 8 Dec 12:46) · IG published 8 Dec 23:00 Cairo: https://www.instagram.com/reel/Dgr0qLOPHZf/ (seed comment posted by the page) |
| 2026-12-09 | [STORY] posts/2026-12-09-car-call (setting: car parked in the rain, mum calling, 14s) | بتعرف تخلّي صوتك عادي… وإنت مش عادي خالص؟ | YT Short https://youtube.com/shorts/b3k-CJozLuE (public 9 Dec 12:47) · IG published 9 Dec 23:00 Cairo: https://www.instagram.com/reel/DguZd9HpoBi/ (seed comment posted by the page) |
| 2026-12-10 | [SHORT] posts/2026-12-10-balcony-online (setting: balcony at night, apartment block across, 9s) | بتفتح الشات… وتلاقيه «متصل الآن»؟ | YT Short https://youtube.com/shorts/Xa3qi5Kw1x4 (public 10 Dec 12:46) · IG published 10 Dec 23:00 Cairo: https://www.instagram.com/reel/Dgw-KnFz40N/ (seed comment posted by the page) |
| 2026-12-11 | [STORY v2] posts/2026-12-11-metro-stories (setting: metro car at night, 21.8s; first Format v2 reel, rebuilt same evening at owner request) | بتقلّب في الستوريز… وكله مبسوط إلا إنت؟ | YT Short https://youtube.com/shorts/DWTcGztVjjY = v1 cut (public 11 Dec 12:47, kept to preserve its views) · IG = v2, published 11 Dec 23:01 Cairo: https://www.instagram.com/reel/Dg0mb8pAPX9/ (seed comment posted by the page) |
| 2026-12-12 | [SHORT v2] posts/2026-12-12-cold-tea (setting: kitchen at 3am, kettle + tea going cold, 12.4s) | بتعمل شاي الساعة تلاتة الفجر… وتنساه لحد ما يبرد؟ | YT Short https://youtube.com/shorts/-KCz80dQpwc (public 12 Dec) · IG published 12 Dec 23:02 Cairo: https://www.instagram.com/reel/Dg2Q5bxti96/ (seed comment posted by the page) |
| 2026-12-13 | [STORY v2] posts/2026-12-13-street-sent (setting: street walk under streetlights, chat with كريم; head fake: he sends it this time, 24.4s) | لما صاحبك يسألك «إنت كويس؟»… بتقول الحقيقة؟ | YT Short https://youtube.com/shorts/M_PhR1krJgA (public 13 Dec) · IG published 13 Dec 23:00 Cairo: https://www.instagram.com/reel/Dg4tP_muvb4/ (seed comment posted by the page) |
| 2026-12-14 | [SHORT v2] posts/2026-12-14-cafe-ask-first (setting: café table at the end of the night, two friends both on phones; share CTA, 10.6s) | قاعد مستني صاحبك يسألك «مالك؟»… عشان تحكي؟ | YT Short https://youtube.com/shorts/q7lc095ImkQ (public 14 Dec) · IG published 14 Dec 23:03 Cairo: https://www.instagram.com/reel/Dg8X3lBCCrq/ (first container failed processing with status ERROR; audio re-encoded to 48 kHz stereo and a new container published fine; seed comment posted by the page) |
| 2026-12-15 | [STORY v2] posts/2026-12-15-office-one-minute (setting: office desk after hours, then the next morning; head fake: he lists every mistake expecting to be fired, the boss only asks «إنت كويس؟», 21.8s) | مديرك يبعتلك الساعة حداشر بالليل: «عندك دقيقة بكرة الصبح؟»… ونمت؟ | YT Short https://youtube.com/shorts/EChXl4SsQjU (public 15 Dec 12:50) · IG published 15 Dec 23:00 Cairo: https://www.instagram.com/reel/Dg92mz6oVz5/ (seed comment posted by the page) |
| 2026-12-16 | [SHORT v2] posts/2026-12-16-rooftop-remembers (setting: Cairo rooftop at night, laundry line and water tank; head fake: the «someone» is on the next roof, also on his phone; sending the reel is the message, 10.6s) | لو حد بعتلك الريل ده… يبقى فاكرك. | YT Short https://youtube.com/shorts/EiTtQRnWlD0 (public 16 Dec 12:48) · IG published 16 Dec 23:00 Cairo: https://www.instagram.com/reel/DhAbMBwqlZ-/ (video_url from raw.githubusercontent; seed comment posted by the page) |
| 2026-12-17 | [STORY v2] posts/2026-12-17-bridge-no-words (setting: Nile bridge at night, notifications he ignores; head fake: he decides nobody remembers him, then كريم sends him a reel with no words, 22.0s) | بقاله شهر قافل على نفسه… | YT Short https://youtube.com/shorts/Mt8cPSXRQtU (public 17 Dec 13:03) · IG published 17 Dec 23:00 Cairo: https://www.instagram.com/reel/DhDBTVvS_nl/ (seed comment posted by the page) |
| 2026-12-18 | [SHORT v2] posts/2026-12-18-car-take-your-time (setting: car parked under the house in the rain, engine off; close-up note «ليه لسه تحت؟» with «حصل حاجة / حد زعّلني» struck and «محتاج دقيقة لوحدي» checked; a friend says he is downstairs too, the reel flies to him with «خد وقتك», 12.4s) | قاعد في العربية تحت البيت… ومش قادر تطلع. | YT Short https://youtube.com/shorts/RAnA3I41nFE (public 18 Dec 12:50) · IG published 18 Dec 23:00 Cairo: https://www.instagram.com/reel/DhFk7uLO9Yk/ (seed comment posted by the page) |
| 2026-12-19 | [STORY v2] posts/2026-12-19-kitchen-mama-awake (setting: kitchen at 3am, only the fridge light on; hallway reset with sleeping doors, head fake: mama's door has light under it and she has been online for an hour, worried about him; chat «إنت صاحي؟» → he types «آه… تعالي نعمل شاي»; mama in the doorway and the kettle on, 23.7s) | الساعة تلاتة الفجر… وإنت واقف قدام التلاجة، ومش جعان. | YT Short https://youtube.com/shorts/Ynp4qxKqhWk (public 19 Dec 12:52) · IG published 19 Dec 20:30 Cairo (time test): https://www.instagram.com/reel/DhIKAKVOFXJ/ (seed comment posted by the page) |
| 2026-12-20 | [SHORT v2] posts/2026-12-20-metro-arrived (setting: metro car at night, your tired reflection in the window; close-up inbox: work, groups, bank, then search «وصلت؟» → «مفيش نتايج»; back in the car the other train pulls alongside with someone standing on the way home, the reel flies to him and «وصلت؟ طمّني» pops, 13.1s) | راجع في المترو… وشايف وشك في الشباك أتعب من الصبح. | YT Short https://youtube.com/shorts/TtmLNVzflyI (public 20 Dec 12:49) · IG published 20 Dec 20:30 Cairo: https://www.instagram.com/reel/DhKuap6S5re/ (seed comment posted by the page) |
| 2026-12-21 | [STORY v2] posts/2026-12-21-balcony-dad-proud (setting: Cairo balcony at night with the Tower far off, dad alone on his chair with tea; head fake chips «زعلان منك؟ / مش شايفك؟»; his phone: graduation wallpaper, your one message pinned, and «أنا فخور بيك» sitting unsent in his drafts; CTA: send it to your brother or sister, 23.7s) | أبوك عمره ما قالك: أنا فخور بيك. | YT Short https://youtube.com/shorts/6g5sIAL2UEU (public 21 Dec 12:58) · IG published 21 Dec 20:30 Cairo: https://www.instagram.com/reel/DhNTNvDxfuV/ (seed comment posted by the page) |
| 2026-12-22 | [SHORT v2] posts/2026-12-22-cafe-who-asks-him (setting: warm café at the end of the night, two friends across a table; his bubbles to you «عامل إيه؟ / طمني عليك / بالتوفيق بكرة»; his phone: every message to him is a request, stamp «ولا واحدة فيهم: إنت عامل إيه؟»; paper plane to him, he looks up and smiles «وإنت عامل إيه؟»; CTA: send it to the friend who always asks; warm palette on purpose, 13.5s, -13.6 LUFS, loop 0.63) | صاحبك اللي دايمًا بيسأل عليك… | YT Short https://youtube.com/shorts/2ECIHCBMItU (public 22 Dec 12:47) · IG published 22 Dec 20:30 Cairo: https://www.instagram.com/reel/DhP31B0x1Xm/ (seed comment posted by the page) |

### Old Instagram reels reposted as YouTube Shorts
The first uploads, made with YOUTUBE_UPLOAD_VIDEO on 28 Nov, all failed on YouTube's side ("Upload failed: Can't process file"). They were re-uploaded on 29 Nov with YOUTUBE_MULTIPART_UPLOAD_VIDEO and processed fine.
| Instagram reel | Short | Status |
|---|---|---|
| 2026-11-24, insomnia (late-night scrolling) | JP2344Zc8Uo (old failed upload 3J7ukZTW1Xg deleted) | public 2026-11-29 18:00 Cairo |
| 2026-11-26, "إنت مش زهقان" | 5HnOUQm7iyM (old failed upload iHHc51l2ep0 deleted) | public 2026-11-30 18:00 Cairo |
| 2026-11-27, "عامل إيه؟" | 7q8Gu6UPsO8 (old failed upload hdhEjh-zm-M deleted) | public 2026-12-02 (the 1 Dec release hit the API quota) |
