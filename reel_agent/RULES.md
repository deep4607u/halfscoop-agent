# Owner's standing rules for every reel

The owner (halfscoop_3) adds rules here by talking to Claude. Read this file before making any reel. Add each new rule at the bottom with the date. Rules marked CHECKED are enforced by code; the others are steps the agent follows.

1. Every reel has a spoken voice. Use ElevenLabs (config `voice.engine`), with the free Hindi voice as fallback. CHECKED: a reel with no voice is never posted.
2. Every reel asks the viewer a question, spoken in the voice. CHECKED: `lint.py` rejects an idea whose voice has no question mark. (Added 2026-12-30)
3. The script comes from the Instagram skills: three hook options, scored with `hookscore.py`, the best one used; the caption goes through `ig-human` and `ig-caption` (the caption linter must say READY).
4. Each new reel uses a different template, music style and sound effects from the one before it. CHECKED by the picker.
5. Never invent numbers. A poll shows no percentages unless they are real.
6. Nothing is posted unless the owner asked for it. Posting goes through Windsor, and the first time a route is used the owner runs it by hand.
7. Covers: use a clear frame where all the content is visible; Instagram cannot change a cover after posting, so set it when posting.
8. Voice style (2026-12-30): natural and conversational, never slow or dramatic. Hinglish: easy spoken Hindi mixed with plain English gym words (warm-up, sets, form, step). No heavy or formal Hindi words. Config rate is +8% and pitch +0Hz.
9. Smooth and in sync (2026-12-30): no frame stays perfectly still (slow push-in and soft moving light on every reel), and for quiz, clock and calendar the visuals are timed to the spoken lines (the answer lights up when it is spoken, the clock hand and the calendar squares reach each point when it is said). CHECKED by tests/test_sync.py.
10. Engagement and voice workflow (2026-12-31): every reel asks for comment, save and share (end card and spoken outro) and asks a question at the start or the end. The script (Hinglish, with emotion cues) comes from the Instagram skills. The owner makes the voice in ElevenLabs and gives the audio files; the agent then fits the video to the recordings (`python agent/pipeline.py --idea ID --voice-files FOLDER`), checks it, and posts only when asked. Without recordings the agent makes only a draft with sound effects.
