> Copy of deep4607u/halfscoop-reel for use from Claude Code. That repo runs the daily GitHub Actions job. Do not enable a second schedule here, or reels would post twice.

# halfscoop_3 reel agent

Makes and posts one calm-narration Hindi reel a day. Every run picks a fresh idea, a template that was not used last
time, a new accent colour, intro and beat, times the voice to the screen, renders a 1080x1920 video, checks it, and
(only if you switched posting on) publishes it to Instagram. Runs free on GitHub Actions. No computer needs to be on.

## What it does each day
1. Picks the next unused idea from `agent/ideas.json`. 13 templates: myth, tips, versus, timer, form, tier, week,
   growth, dodont, poll, ladder, barbell, checklist. The same template never runs twice in a row.
2. Speaks the Hindi lines with `hi-IN-MadhurNeural` (slow and low, set in `agent/config.json`) and spaces them so
   each line finishes before the next item appears.
3. Renders, then checks: 1080x1920, has audio, voice really spoken, no line past the end, caption passes the rules.
4. If any check fails, it does NOT post, records the failure in `state/posted.json` and the run turns red (GitHub emails you).
5. If everything passes and posting is on: commits the video to `posts/`, publishes it as a Reel, records the media id.

## One-time setup (about 20 minutes)
1. Repository Settings > Actions > General > Workflow permissions: choose "Read and write permissions".
2. Test without posting: Actions tab > "Daily reel" > Run workflow (leave "Publish" unticked). Download the video
   from the run's Artifacts, and listen to the Hindi voice. Nothing is posted.
3. To allow posting, add ONE secret (Settings > Secrets and variables > Actions > Secrets): `WINDSOR_API_KEY`.
   Get it from your Windsor.ai account (API access / Team Management). The agent posts through your existing
   Windsor connection to `halfscoop_3`, the same way the chat did, so you need no Meta developer app.
   Never paste the key in chat or in a file. The key works for your whole Windsor account (every platform you
   connected there), so keep it only in GitHub secrets and regenerate it in Windsor if it ever leaks.
   (Prefer a direct Meta connection instead? Set `"publisher": "graph"` in `agent/config.json` and add secrets
   `IG_USER_ID` and `IG_ACCESS_TOKEN`; see https://developers.facebook.com/docs/instagram-platform/content-publishing .)
4. First live run: Run workflow with "Publish" ticked, and watch it. Then turn on the daily schedule for posting:
   Settings > Secrets and variables > Actions > Variables > New variable `POST_LIVE` = `true`.
   To stop posting any time, delete the variable or set it to `false`.

## Adding ideas
Edit `agent/make_ideas.py` (or add to `agent/ideas.json`) and run `python agent/make_ideas.py`. Each idea has the
on-screen text, the Hindi narration lines, a caption and 2 search phrases. `python -m pytest tests -q` checks them.
When all ideas are used the agent stops and tells you (it never repeats silently). Optional: set the secret
`ANTHROPIC_API_KEY` and `"llm": {"enabled": true}` in `config.json` and it will ask Claude for a new idea in the
same format, which goes through the same checks. The poll idea is off until you give it real poll results.

## Rules it enforces in code (agent/lint.py)
No banned claims (guaranteed, detox, fat burner...), no percentages except real polls, no links in captions,
at most 5 hashtags, one call to action, items of 8 words or fewer, title length limits.

## Honest limits
- Posting through Windsor talks to Windsor's MCP server over HTTP and is tested against a mock only. Your first
  live run is the real test. The direct Meta route is also mock-tested only.
- The Hindi voice (edge-tts) needs internet in GitHub Actions, which it has. Quality is a Microsoft neural voice;
  listen before enabling posting.
- On-screen text is English (the reel font has no Devanagari). The voice is Hindi.
- Content is generic fitness education written by an AI. Check the ideas you care about. It is not medical advice.
- GitHub pauses scheduled workflows after 60 days with no repository activity; the agent's own daily commit prevents that.
- Instagram limits API posts per 24 hours; the agent checks the limit first.

## ElevenLabs voice (optional, recommended)
`agent/config.json` uses `"engine": "elevenlabs"`. Add the secret `ELEVENLABS_API_KEY` in GitHub (Settings, Secrets and variables, Actions). The key is read only from that secret and never written to any file or log.
- Voice: `name` is an ElevenLabs voice id (now `CwhRBWXzGAHq8TQ4Fs17`). Change it to any voice you have access to. Model `eleven_multilingual_v2`.
- If ElevenLabs fails or the key is missing, the agent falls back to the free Hindi voice (`fallback_name`) and writes which engine spoke into the post record.
- Each line is cached during a run, so a line costs credits once. Check your ElevenLabs plan credits: a reel uses a few hundred characters.
- Tested with mock HTTP only. It has never called the real ElevenLabs server.
- More templates: `render_reel4.py` (quiz, clock, calendar) and `styled.py` (lo-fi and trap music) are included but not yet wired into the daily picker.
