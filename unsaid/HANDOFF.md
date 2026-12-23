# Handoff: running @the.unsaid.eg

Start here if you're a new session taking over. Read `unsaid/README.md` next; it's the playbook and the log.

## What this is
I run the Instagram page **@the.unsaid.eg** ("The Unsaid") and its YouTube channel **The Unsaid** (@theunsaideg, channel id `UCLF44Avgk1MKiC7NZAitMlQ`) for the owner. It's Egyptian-Arabic mental-health and overthinking content.
Each reel is an animated stick-figure piece rendered in Python (PIL + ffmpeg) at 1080x1920, with an ElevenLabs voiceover. Until 6 Dec the owner approved every reel ("انشر"). Since 6 Dec the owner handed the channel over: publish on your own judgment and report after.
Reply to the owner in Egyptian Arabic.

## Accounts and tools
- **Composio:** Instagram (connected) and YouTube (connected).
- **ElevenLabs voiceover:** model `eleven_v4`, voice `K8FOFikqnvN14gWsgd9R` ("Genzahgh Egypt voice"), `generations_count` 1. Costs about 2-4 cents per reel.
- **Magnific:** free plan, so no voiceover there.
- **Files:** branch `claude/magical-einstein-q0r55m` of `banky959-creator/Claude` (a public repo). Each reel lives in `unsaid/posts/<date>-<slug>/` as `make.py`, `voiceover.mp3`, `reel.mp4` and `caption.txt`. The font is in `unsaid/tools/fonts/Cairo.ttf`.
- **Publishing (Instagram):** create the container with `video_url` = `https://raw.githubusercontent.com/banky959-creator/Claude/<commit-sha>/unsaid/posts/<folder>/reel.mp4`, then `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH` at 20:30 Cairo time (moved from 23:00 on 19 Dec after the 23:00 reels stalled).
- **Publishing (YouTube):**
  1. In the Composio workbench, download the reel and stage it with `upload_local_file`.
  2. Upload it with `YOUTUBE_MULTIPART_UPLOAD_VIDEO`, set to private. Never use `YOUTUBE_UPLOAD_VIDEO`: its uploads failed with "Can't process file".
  3. Poll `proxy_execute GET youtube/v3/videos?part=status,processingDetails` until the status is processed, then set it public at 23:00.
  4. The YouTube API quota is shared and often runs out by evening. When it does, ask the owner to flip the video to Public in YouTube Studio, or retry at 10:20 Cairo time.
  5. Keep each workbench cell short, because the call times out at 60 seconds.

## Scheduled tasks
- `trig_01DAAjXcr9RNc9KPmMBCwVfi`: the daily run at 12:43 Cairo, firing into session `session_019bSwiZqt6FYhqT4ahKDNEr`. It pulls insights, replies to comments, makes the day's reel, publishes it, and reports to the owner. Allowed via `.claude/settings.json` (create_trigger allow rule).
- `trig_018vQmH4H9PXsA3uZLgLtn7x`: the old daily run (original session `session_019bSwiYRBX1hHVkDBYLMeUM`), disabled 3 Dec. Leave it off.
- `trig_015hjzunUNx8j7n2X5nriazD`: one-off, 3 Dec 23:00 Cairo, publishes the metro-earphones reel on IG and YT.
- The one-off fridge publish task already ran: it went up on 2 Dec at 23:00 on both Instagram and YouTube.

To move the daily run to a new session: create a new daily scheduled task there with the same prompt (read it with `get_trigger`), then disable the old one with `update_trigger enabled=false`.

## Current state (2 Dec 2026)
- **Published so far** (full table in the README log): the deleted-messages reel (28 Nov), strong friend (29 Nov), car in the rain (30 Nov), balcony windows (1 Dec). All four old reels are on YouTube as Shorts.
- **Best performer:** "كام مرة كتبت رسالة… ومسحتها؟", with about 1.2K views on YouTube. On Instagram, reels reach 115-190 accounts, average watch time is 4.6-7s, and nobody has commented yet. There are about 378 followers.
- **Format (from 7 Dec):** alternate [SHORT] 8-10s and [STORY] 12-15s by day (see "Experiment" in the README). The short-only test ran 2-6 Dec.
- **Owner preferences:**
  - No more bedroom scenes. Rotate settings and don't repeat the previous reel's setting.
  - Every reel needs constant motion and loud audio (about -14 LUFS).
  - Use the phone/chat-bubble UI; it performs best.
  - YouTube: upload the Short as public at approval time (no 23:00 flip).
  - If approval comes after 23:00 Cairo, publish immediately instead of waiting for the next night.
  - Do not tell the owner to add a trending sound after posting: Instagram does not allow it on a published Reel (checked 9 Dec). The owner chose to keep API publishing with our own music.
- **Comments:** reply warmly. Never reply to comments about self-harm or suicide; flag them to the owner right away.

## Format v2 (from 12 Dec 2026) — learned from a reference reel the owner sent

Reference: creatorberry.ai "Dopamine Addiction Loop" reel (68s, 1080x1920, -14.6 LUFS). What it does that we don't:

1. **Voice never stops.** VO runs wall to wall. Ours had 3-5s silent stretches. Write the VO to cover the whole reel (end card included), roughly 2.5 words per second.
2. **Word-by-word captions.** Only 2-4 words on screen; each word appears as it is spoken and the key word gets a yellow (#F5B942) box with dark text. Get word timings from the VO (ElevenLabs transcribe) and drive the caption from them, instead of full lines.
3. **Story loop inside the reel:** stakes (who, what he loses, a clock) → a question the viewer wants answered → head fake (the viewer assumes A) → reveal B → rehook straight into the next beat. Every STORY reel needs at least one head fake. Example: we let them think he's sad because everyone else is happy; the reveal is that his own story is fake too.
4. **A visual reset every 6-10s.** Each beat changes the background or setting (navy → sunset water → marble → casino green). We'll keep one place per reel, but switch the time of day, light or camera angle on each beat.
5. **UI that builds up.** Cards and checklists fill in step by step, and there's a beat counter (1·2·3·4) in the corner. For us: chat, notification or story UI that keeps adding elements, plus a small progress row in STORY reels.
6. **Seamless loop.** The last frame goes back to the first frame (cards scatter again). No static end card. The CTA goes in the voice and caption over the final beat, and the last frame matches frame 0.
7. **CTA with a reward.** "Comment LOOP and I'll send you…". For us: «اكتب "أنا" وهرد عليك برسالة» or similar, and we actually reply to everyone.

8. **Hook at full strength on frame 0 (fixed 23 Dec).** The first caption group is drawn at full opacity from frame 0, not as a 42% ghost. In the shared `draw_group`, use `(1.0 if gi == 0 else .42) * fade` for not-yet-spoken words. Later groups can stay faint.

Length: STORY reels go to 20-30s with 2 loops; SHORT stays 9-12s but also gets continuous VO, word captions and a loop ending.

## Instagram account in Composio (from 11 Dec 2026)
Two Instagram accounts are now connected. @the.unsaid.eg is alias **"instagram_mobile-unlike"**: pass `account="instagram_mobile-unlike"` on every Instagram call (in the workbench: `run_composio_tool(..., account="instagram_mobile-unlike")`). Never use "cooperwear"; it belongs to someone else.

## Learned 14 Dec
- CTA: "send this to <specific person>" (e.g. «ابعت الريل ده لصاحبك اللي دايمًا بيسأل») got 20 shares vs 0-1 for every other CTA. Use a send-to-someone CTA by default and keep «اكتب أنا» as an occasional variant.
- Hook on frame 0: words_caption must show group 0 (faint) from t=0, not wait for the VO; see `if gi else -1.0` in posts/2026-12-14-cafe-ask-first/make.py.

## Instagram processing safety (from 14 Dec)
- The 14 Dec container came back `status_code: ERROR` at publish time. The likely cause is 96 kHz mono audio, which the loudnorm mix produces. Instagram recommends AAC at no more than 48 kHz. The reel re-encoded at 48 kHz stereo processed fine.
- Always add `-ar 48000 -ac 2` to the final mix command, after `-c:a aac -b:a 192k`.
- The nightly publish job (20:30 Cairo since 19 Dec) must first read the container's `status_code` with INSTAGRAM_GET_IG_MEDIA (fields id,status_code). If it is ERROR or EXPIRED, re-encode the audio as above, commit and push, create a new container from the new SHA, wait for FINISHED (poll in short workbench cells, since each cell times out at about 60s), then publish.
