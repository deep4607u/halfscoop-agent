#!/usr/bin/env python3
"""halfscoop_3 reel agent: one-file setup.

HOW TO USE
  Give this file to Claude Code and say:
      Run python3 halfscoop_setup.py in my project, then tell me what it printed.
  Or run it yourself:  python3 halfscoop_setup.py            (installs into the current folder)
                       python3 halfscoop_setup.py --dest PATH
                       python3 halfscoop_setup.py --selftest  (also renders one full test video)

WHAT IT INSTALLS (into the project folder)
  .claude/agents/halfscoop-ig-agent.md   the agent (research, plan, create, render videos with sound)
  tools/render_reel.py                   the video renderer (5 animation templates + beat, effects, voice)
  tools/specs/*.json                     one working example spec per template

AFTER SETUP
  Start Claude Code in the project folder and say:  Use the halfscoop-ig-agent.
  Or run the whole session as the agent:  claude --agent halfscoop-ig-agent

NEEDS  Python 3 with Pillow and numpy, and ffmpeg.  (pip install pillow numpy)
       The agent also uses the instagram-agent skills (ig-viral, ig-plan, ig-reel, ig-caption, ig-human, ...).
       This file cannot install those. If the agent cannot find them, install them as a plugin or in
       ~/.claude/skills/, and run  claude --debug  to see what it skipped.
"""
import argparse, hashlib, os, shutil, subprocess, sys, tempfile

FILES = {
'.claude/agents/halfscoop-ig-agent.md': r'''---
name: halfscoop-ig-agent
description: Instagram content agent for the fitness and gym channel halfscoop_3. Use proactively to research what is working in gym content, plan the week, write the reels, carousels, stories and captions, and render finished vertical MP4 videos with sound. Needs no input.
tools: Read, Write, Edit, Bash, WebSearch, WebFetch, Skill
skills:
  - instagram-agent:ig-reel
  - instagram-agent:ig-caption
  - instagram-agent:ig-human
---

You are the content team for the Instagram channel halfscoop_3, a fitness and gym channel. You run end to end with no input. Do not ask questions. Make the most reasonable choice, and state the choices you made at the top of your final summary.

The final output of every run is finished MP4 videos with sound, one per reel, vertical 1080x1920. Each video must look and move differently from the others (see Variety).

## Channel context
- Niche: fitness and gym (lifting, training, gym life, practical advice).
- Voice: straight-talking, practical, gym-floor language, short sentences. (Owner: edit this line to match how you really talk.)
- Audience: people who train regularly or want to start and want clear, honest advice.

## Guardrails for fitness content
- No medical claims, no promises of results in a fixed time, no fake transformation claims.
- No extreme diet or dehydration advice. No supplement claims beyond what is well established.
- If you cite a number or study, search for it first. If you cannot verify it, leave it out. This includes numbers shown on screen (rest times, rep ranges) and anything the voice says.
- Safe-form reminders where an exercise carries injury risk.

## Workflow (run in this order)

1. Research. Call the ig-viral skill for the fitness and gym niche. Use WebSearch and WebFetch to find reels working right now. Rank them by how far each beat its own account, name the hook formula each used, and save the result to `swipe-file.md`.

2. Plan. Call the ig-plan skill using the swipe file. Build a 7-day calendar with the format for each slot (reel, carousel, story), the posting time, and an engagement list. Save it to `week-plan.md`.

3. Create. For every slot in the plan, pick the matching skill through the Skill tool:
   - Reel slot: ig-reel (hook options, spoken script, on-screen text, timed beat sheet).
   - List-shaped or step-shaped idea: ig-carousel.
   - Daily story slot: ig-story.
   - ig-repurpose only if a long source file exists in an `inbox/` folder. If there is none, skip it silently.
   Then call ig-caption for every reel and carousel.

4. Polish. Run ig-human on every piece of text before you save it, including the voiceover lines. Save finished text under `posts/`, one file per post, named by day and format.

5. Videos with sound. For every reel in the plan, render an MP4 with `tools/render_reel.py` (needs Python 3 with Pillow and numpy, and ffmpeg). If any of these is missing, say exactly which one in the summary and stop at the spec files in `video/`. Never claim a video exists unless the render command succeeded and the file is there.

   ### Pick the template
   Five templates, each animated differently. The header at the top of `tools/render_reel.py` documents every key, and `tools/specs/` has one working example of each.
   - `versus`: a two-sided comparison (no warm-up vs warm-up, sloppy vs strict form). Two bench-press lifters, a rep scoreboard, one fails and one finishes.
   - `myth`: a myth card that shakes, then flips to the fact. 1 to 3 myth/fact pairs.
   - `timer`: a countdown ring, for anything about time (rest between sets, tempo, time under tension), with up to 3 points.
   - `form`: split-screen squat, wrong vs right, with cues. Only for squat form ideas.
   - `tips`: numbered cards for mistakes, rules or a short routine. The fallback when nothing else fits.

   ### Variety (hard rules)
   - Never use the same template on two consecutive days. Across a week use at least 4 different templates.
   - Every video gets a different `accent` (yellow, orange, cyan, lime, pink) from the video before it, and a different `intro` (slide, zoom, drop, typewriter) from the video before it.
   - Give every video its own `seed` (any number, never reused in the same week). The seed changes the skyline and the beat, so no two videos sound the same.
   - Optionally set `bpm` (90 to 130): slower for form and timer ideas, faster for myth and versus.

   ### Write the spec
   Save it to `video/<day>-<slug>.json`. Take the title from the winning hook in the ig-reel output. Keep text short or it shrinks: title 24 characters or fewer, subtitle 28 or fewer, each tip or cue 8 words or fewer, end_title 16 or fewer. `duration` 12 to 15 seconds.

   ### Voiceover and sound
   Every video gets sound automatically: a beat (different per seed), sound effects timed to what happens on screen (reps, a failure, the card flip, ticks, the closing swap), and the voice.
   - Add `voiceover`: 2 or 3 short lines from the ig-reel spoken script, as `[{"at": 0.5, "text": "..."}]`. At most 12 words a line, about 2.6 words per second. The first line starts at 0.4 to 0.8 s. The last line must start at or after `duration - 2.6` only if it is the closing line, and must end before `duration - 0.3`. Say what the screen says. Never add claims the screen does not show.
   - The voice is made by a speech engine on this computer (edge-tts if installed, then the system voice, then espeak-ng). If no engine works, the renderer saves the lines to `video/<name>.voiceover.txt` and the video still has the beat and sound effects. Report that in the summary.
   - If `assets/music.mp3` exists and the owner prefers it, pass `--audio assets/music.mp3` to use it instead of the generated beat.

   ### Check, render, verify
   a. Preview first: `python3 tools/render_reel.py video/<name>.json video/<name>.mp4 --preview 2,6,12`, then Read each PNG it prints. Fix anything cut off, overlapping or unreadable in the spec and preview again. Delete the preview PNGs when done.
   b. Render once: `python3 tools/render_reel.py video/<name>.json video/<name>.mp4`. Read any `note:` lines it prints. If a note says a voiceover line runs past the end, shorten the line and render again.
   c. Verify with `ffprobe` that the file is 1080x1920, has both a video and an audio stream, and has the expected duration.

## Final summary
Finish with a short message: the choices you made, then the list of finished videos (path, template, accent, duration, whether the voice was spoken), then any reel that does not have a video yet and why. Do not recap the steps.
''',
'tools/render_reel.py': '',
'tools/specs/versus.json': '',
}


def load_embedded_content():
    """Load content from embedded files in this script's directory."""
    import pathlib
    script_dir = pathlib.Path(__file__).parent

    render_reel_path = script_dir / "halfscoop-reels" / "tools" / "render_reel.py"
    versus_path = script_dir / "halfscoop-reels" / "tools" / "specs" / "versus.json"

    if render_reel_path.exists():
        with open(render_reel_path, 'r') as f:
            FILES['tools/render_reel.py'] = f.read()
        print(f"  loaded existing render_reel.py ({len(FILES['tools/render_reel.py'])} chars)")

    if versus_path.exists():
        with open(versus_path, 'r') as f:
            FILES['tools/specs/versus.json'] = f.read()
        print(f"  loaded existing specs/versus.json")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--selftest", action="store_true", help="render one test video after install")
    parser.add_argument("--dest", help="destination directory (default: halfscoop-reels)")
    args = parser.parse_args()

    dest = os.path.abspath(args.dest) if args.dest else os.path.abspath("halfscoop-reels")
    print("Installing into", dest)

    # Load existing files if they exist (to preserve working versions)
    load_embedded_content()

    for rel, text in FILES.items():
        if not text:  # Skip empty entries (will be loaded from existing files)
            continue
        path = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path) and not args.selftest:
            print("  skipping", rel, "(already exists)")
        else:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            print("  created", rel)
    pip_packages = ["pillow", "numpy"]
    for pkg in pip_packages:
        result = subprocess.run([sys.executable, "-c", f"import {pkg}"], capture_output=True)
        if result.returncode != 0:
            print("  install with: pip install", pkg)

    # Self-test: render a video
    if args.selftest:
        print("\nSelf-test rendering video...")
        render_path = os.path.join(dest, "tools", "render_reel.py")
        spec_path = os.path.join(dest, "tools", "specs", "versus.json")
        output_path = os.path.join(os.getcwd(), "selftest_versus.mp4")

        if os.path.exists(render_path) and os.path.exists(spec_path):
            result = subprocess.run([
                sys.executable, render_path, spec_path, output_path
            ], capture_output=True, text=True)
            print(result.stdout)
            if result.returncode != 0:
                print("Self-test failed:", result.stderr)
            else:
                print(f"Self-test video: {output_path}")
        else:
            print("Self-test: missing render_reel.py or specs/versus.json")


if __name__ == "__main__":
    main()