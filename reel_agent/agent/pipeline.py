#!/usr/bin/env python3
"""The reel agent: pick a fresh idea and a template that was not used last, time a calm narration to the screen,
render the video, check it, and (only when POST_LIVE=true) publish it to Instagram.

  python agent/pipeline.py                 # render only (dry run), saves posts/<date>_<id>.mp4 and updates state
  POST_LIVE=true python agent/pipeline.py  # render and publish
  python agent/pipeline.py --idea dodont_squat --no-git
Environment: WINDSOR_API_KEY (publishing via Windsor, default) or IG_USER_ID + IG_ACCESS_TOKEN (direct Meta), ANTHROPIC_API_KEY (only if llm.enabled).
"""
import argparse, datetime, hashlib, json, os, random, shutil, subprocess, sys, tempfile, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lint, instagram, windsor  # noqa: E402

TIME_FUNCS = None  # filled lazily: importing the renderer is slow and needs Pillow


def _tf():
    global TIME_FUNCS
    if TIME_FUNCS is None:
        import render_reel as rr  # noqa
        import render_reel2 as r2
        import render_reel3 as r3
        # template -> (list key, function(spec, es) -> tuple whose [1] is the item times, constant K in es-K)
        TIME_FUNCS = {"week": ("days", r2._week_times, 2.0), "dodont": ("items", r2._dd_times, 2.3),
                      "tier": ("items", r2._tier_plan, 2.0), "growth": ("bars", r2._growth_times, 2.2),
                      "ladder": ("items", r3._lad_times, 2.3), "barbell": ("plates", r3._bb, 2.4),
                      "checklist": ("items", r3._ck, 2.3)}
    return TIME_FUNCS


def load_json(path, default=None):
    try:
        return json.load(open(path, encoding="utf-8"))
    except FileNotFoundError:
        return default


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


# ------------------------------------------------------------------ choosing
def pick_idea(ideas, state, cfg, want=None, rng=None):
    """Next unused idea whose template differs from the last post; prefers the template used longest ago."""
    posts = state.get("posts", [])
    used = {p["id"] for p in posts if p.get("status") in ("posted", "rendered", "published")}
    if want:
        for i in ideas:
            if i["id"] == want:
                return i
        raise SystemExit("no idea with id " + want)
    last_t = posts[-1]["template"] if posts else None
    pool = [i for i in ideas if i["id"] not in used and not i.get("needs_real_data")]
    if not pool and cfg.get("reuse_when_bank_empty"):
        pool = [i for i in ideas if not i.get("needs_real_data")]
    if not pool:
        return None
    last_seen = {}
    for n, p in enumerate(posts):
        last_seen[p["template"]] = n
    left = {}
    for i in pool:
        left[i["template"]] = left.get(i["template"], 0) + 1
    # a different template than last time; then the one with the most ideas waiting (so the tail never clashes); then longest ago
    pool.sort(key=lambda i: (i["template"] == last_t, -left[i["template"]], last_seen.get(i["template"], -1)))
    return pool[0]


def pick_style(cfg, state, idea):
    posts = state.get("posts", [])
    last_acc = posts[-1].get("accent") if posts else None
    last_intro = posts[-1].get("intro") if posts else None
    h = int(hashlib.sha256((idea["id"] + str(len(posts))).encode()).hexdigest(), 16)
    accs = [a for a in cfg["accents"] if a != last_acc]
    intros = [a for a in cfg["intros"] if a != last_intro]
    lo, hi = cfg["bpm_range"]
    return {"accent": accs[h % len(accs)], "intro": intros[(h >> 8) % len(intros)], "seed": 1000 + (h % 90000),
            "bpm": lo + (h >> 16) % (hi - lo + 1),
            "music": [m for m in ("lofi", "trap", "classic") if m != (posts[-1].get("music") if posts else None)][(h >> 4) % 2]}


# ------------------------------------------------------------------ voice and timing
def make_synth(cfg, stub=False):
    """Returns synth(text) -> duration in seconds (None if no voice). stub=True estimates, used when voice is off."""
    if cfg["voice"].get("engine") == "files":
        import render_reel as rr, render_reel2  # noqa
        return lambda text: rr.wav_dur(json.load(open(os.environ["REEL_VOICE_MAP"]))[text])
    if stub or cfg["voice"].get("engine") == "none":
        return lambda text: 0.085 * len(text) + 0.5
    import render_reel as rr
    import render_reel2  # noqa  (patches rr.tts with calm edge-tts settings)
    tmp = tempfile.mkdtemp(prefix="voice")
    os.environ["REEL_SPEC_OPTS"] = json.dumps({"voice_rate": cfg["voice"]["rate"], "voice_pitch": cfg["voice"]["pitch"],
                                               "voice_fallback_name": cfg["voice"].get("fallback_name"),
                                               "eleven_model": cfg["voice"].get("eleven_model", "eleven_multilingual_v2")})

    def synth(text):
        out = os.path.join(tmp, "l%d.wav" % (abs(hash(text)) % 10 ** 9))
        eng = rr.tts(text, out, tmp, cfg["voice"]["engine"], cfg["voice"]["name"])
        if not eng:
            raise RuntimeError("voice engine %r failed for: %s" % (cfg["voice"]["engine"], text))
        return rr.wav_dur(out)
    return synth


def plan_voice(idea, spec, synth):
    """Fill spec['voiceover'], spec['duration'] and spec['step'] so every spoken line fits what is on screen."""
    t, v = idea["template"], idea["voice"]
    outro = v.get("outro")
    od = synth(outro) if outro else 0.0
    lines = []
    if t in _tf():
        key, fn, K = _tf()[t]
        texts = v["items"]
        durs = [synth(x) for x in texts]
        n = len(texts)
        step = round(max(1.2, max(durs) + 0.35), 2)
        spec["step"] = step
        es = K + n * step + 0.1
        for _ in range(3):
            times = fn(spec, es)[1]
            es = max(es, times[-1] + durs[-1] - 0.1)
        times = fn(spec, es)[1]
        for a, b, text in zip(times, durs, texts):
            lines.append((a, text, b))
        D = es + 2.6 + max(0.0, od - 2.1)
        es = D - 2.6
    elif t == "myth":
        pairs = v["pairs"]
        md = [(synth(a), synth(b)) for a, b in pairs]
        slot = max(3.0, max(max((a + 0.55) / 0.45, (b + 0.8) / 0.55) for a, b in md))
        n, t0 = len(pairs), 0.9
        es = t0 + n * slot + 0.25
        for k, ((a, b), (ta, tb)) in enumerate(zip(md, pairs)):
            s = t0 + k * slot
            lines.append((s + 0.45, ta, a))
            lines.append((s + 0.45 * slot + 0.5, tb, b))
        D = es + 2.6 + max(0.0, od - 2.1)
        es = D - 2.6
    elif t == "timer":
        pts = v["points"]
        durs = [synth(x) for x in pts]
        slot = max(2.2, max(durs) + 0.35)
        t1 = 1.6 + len(pts) * slot
        es = t1 + 1.6
        for i, (text, dur) in enumerate(zip(pts, durs)):
            lines.append((1.6 + i * slot, text, dur))
        D = es + 2.6 + max(0.0, od - 2.1)
        es = D - 2.6
    elif t in ("quiz", "clock", "calendar"):  # the voice is the clock: visuals are timed to when each line is spoken
        texts = [x[1] for x in v["timed"]]
        d = [synth(x) for x in texts]
        s0 = 0.8
        if t == "quiz":
            s2 = s0 + d[0] + 0.3
            cd0 = s2 + d[1] + 0.2
            t_rev = cd0 + 3.0
            s3 = t_rev + 0.15
            spec.update(t_opt0=round(s2, 2), t_cd0=round(cd0, 2), t_rev=round(t_rev, 2))
            lines = [(s0, texts[0], d[0]), (s2, texts[1], d[1]), (s3, texts[2], d[2])]
            es = s3 + d[2] + 0.5
        elif t == "clock":
            blocks = spec["blocks"][:len(texts) - 1]
            a = s0 + d[0] + 0.4
            anchors, lines = [[0, 1.0]], [(s0, texts[0], d[0])]
            for k, b in enumerate(blocks):
                anchors.append([float(b["from"]), round(a, 2)])
                lines.append((a, texts[k + 1], d[k + 1]))
                a += d[k + 1] + 0.3
            anchors.append([24, round(a + 0.6, 2)])
            spec["anchors"] = anchors
            es = a + 0.6 + 1.2
        else:
            first = s0 + d[0] + 0.3
            early = list(range(1, len(texts) - 2))  # lines spoken while the first squares fill
            lines = [(s0, texts[0], d[0])]
            cur = first
            for k in early:
                lines.append((cur, texts[k], d[k]))
                cur += d[k] + 0.3
            s15 = max(first + 4.0, cur)
            s30 = s15 + d[-2] + 3.5
            spec["cal_anchors"] = [[0, round(first, 2)], [14, round(s15, 2)], [spec.get("days", 30) - 1, round(s30, 2)]]
            lines += [(s15, texts[-2], d[-2]), (s30, texts[-1], d[-1])]
            es = s30 + d[-1] + 0.8
        D = es + 2.6 + max(0.0, od - 2.1)
        es = D - 2.6
    else:  # tips, versus, form, poll: authored time hints, lines pushed later if they would overlap
        cursor, es = 0.0, 11.4
        for hint, text in v["timed"]:
            dur = synth(text)
            start = max(float(hint), cursor)
            lines.append((start, text, dur))
            cursor = start + dur + 0.2
        es = max(es, cursor - 0.1)
        D = es + 2.6 + max(0.0, od - 2.1)
        es = D - 2.6
    if outro:
        lines.append((es + 0.2, outro, od))
    # no two lines may overlap
    lines.sort()
    fixed, cur = [], 0.0
    for a, text, d in lines:
        a = max(a, cur)
        fixed.append((a, text, d))
        cur = a + d + 0.15
    if fixed and fixed[-1][0] + fixed[-1][2] > D - 0.3:
        D = fixed[-1][0] + fixed[-1][2] + 0.4
    spec["duration"] = round(D, 1)
    spec["voiceover"] = [{"at": round(a, 2), "text": text} for a, text, d in fixed]
    return spec


def build_spec(idea, style, cfg, synth):
    spec = json.loads(json.dumps(idea["spec"]))
    spec.update({"type": idea["template"], "accent": style["accent"], "intro": style["intro"], "seed": style["seed"],
                 "bpm": style["bpm"], "music_style": style.get("music", "classic"), "voice_engine": cfg["voice"]["engine"], "voice_name": cfg["voice"]["name"],
                 "voice_rate": cfg["voice"]["rate"], "voice_pitch": cfg["voice"]["pitch"],
                 "voice_fallback_name": cfg["voice"].get("fallback_name"),
                 "eleven_model": cfg["voice"].get("eleven_model", "eleven_multilingual_v2")})
    return plan_voice(idea, spec, synth)


# ------------------------------------------------------------------ render and check
def render(spec, out_mp4, workdir):
    sp = os.path.join(workdir, "spec.json")
    save_json(sp, spec)
    env = dict(os.environ)
    font = os.path.join(HERE, "fonts", "Anton-Regular.ttf")
    if os.path.exists(font):
        env["REEL_FONT"] = font
    r = subprocess.run([sys.executable, os.path.join(HERE, "styled.py"), spec.get("music_style", "classic"), sp, out_mp4],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    notes = [l[5:].strip() for l in r.stdout.splitlines() if l.startswith("note:")]
    if r.returncode != 0 or not os.path.exists(out_mp4):
        raise RuntimeError("render failed: " + (r.stderr or r.stdout)[-400:])
    return notes


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,duration",
                        "-of", "json", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return json.loads(r.stdout)["streams"]


def check_video(path, spec, require_voice, notes):
    problems = []
    s = probe(path)
    v = [x for x in s if x["codec_type"] == "video"]
    a = [x for x in s if x["codec_type"] == "audio"]
    if not v or (v[0]["width"], v[0]["height"]) != (1080, 1920):
        problems.append("video is not 1080x1920")
    if not a:
        problems.append("no audio track")
    if v and abs(float(v[0]["duration"]) - spec["duration"]) > 0.4:
        problems.append("duration differs from plan")
    for n in notes:
        if "runs past the end" in n or "failed" in n:
            problems.append("renderer: " + n)
        if "not spoken" in n and require_voice:
            problems.append("renderer: voice was not spoken")
    return problems


# ------------------------------------------------------------------ git
def git(*args, check=True):
    return subprocess.run(["git", "-C", ROOT] + list(args), check=check, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True)


def git_push(paths, message):
    git("config", "user.name", "reel-agent")
    git("config", "user.email", "reel-agent@users.noreply.github.com")
    git("add", *paths)
    if git("diff", "--cached", "--quiet", check=False).returncode == 0:
        return False
    git("commit", "-m", message)
    for attempt in range(3):
        if git("push", check=False).returncode == 0:
            return True
        git("pull", "--rebase", check=False)
        time.sleep(3)
    raise RuntimeError("git push failed")


def wait_for_url(url, tries=24):
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, method="HEAD")
            if urllib.request.urlopen(req, timeout=20).status == 200:
                return True
        except Exception:
            pass
        time.sleep(5)
    return False


# ------------------------------------------------------------------ main
def run(args, cfg=None, ideas=None, state=None, synth=None, http=instagram._http, sleep=time.sleep,
        windsor_http=None):
    cfg = cfg or load_json(os.path.join(HERE, "config.json"))
    ideas = ideas if ideas is not None else load_json(os.path.join(HERE, "ideas.json"))["ideas"]
    state_path = os.path.join(ROOT, "state", "posted.json")
    state = state if state is not None else load_json(state_path, {"posts": []})
    live = os.environ.get("POST_LIVE", "").lower() == "true" and not args.dry_run
    idea = pick_idea(ideas, state, cfg, args.idea)
    if idea is None:
        if cfg["llm"]["enabled"] and os.environ.get("ANTHROPIC_API_KEY"):
            import llm
            tmpl = pick_idea([dict(i, id="x" + i["id"]) for i in ideas], {"posts": state["posts"][-1:]}, cfg)
            recent = [p["id"] for p in state["posts"]]
            idea = llm.generate(cfg, (tmpl or ideas[0])["template"], recent, ideas[0])
            ideas.append(idea)
        else:
            print("IDEA BANK EMPTY: every idea has been used. Add ideas to agent/ideas.json (or enable llm).")
            return 3
    lint.validate_idea(idea)
    style = pick_style(cfg, state, idea)
    if getattr(args, "voice_files", None):  # the owner's own recordings (for example from ElevenLabs)
        import voicefiles
        cfg = json.loads(json.dumps(cfg))
        mapping = voicefiles.load(args.voice_files, idea)
        mp = os.path.join(tempfile.mkdtemp(prefix="vmap"), "map.json")
        json.dump(mapping, open(mp, "w"), ensure_ascii=False)
        os.environ["REEL_VOICE_MAP"] = mp
        cfg["voice"].update(engine="files", name=None, require=True)
    stub = args.no_voice or cfg["voice"]["engine"] == "none"
    synth = synth or make_synth(cfg, stub)
    spec = build_spec(idea, style, cfg, synth)
    if stub:
        spec["voice_engine"] = "none"
    date = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    fname = "%s_%s.mp4" % (date, idea["id"])
    out = os.path.join(ROOT, "posts", fname)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with tempfile.TemporaryDirectory() as wd:
        notes = render(spec, out, wd)
    problems = check_video(out, spec, cfg["voice"]["require"] and not stub, notes)
    errs, warns = lint.lint_caption(idea["caption"], idea.get("keywords", []))
    problems += ["caption: " + e for e in errs]
    entry = {"id": idea["id"], "template": idea["template"], "accent": style["accent"], "intro": style["intro"], "music": style.get("music"),
             "file": "posts/" + fname, "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
             "duration": spec["duration"], "notes": notes, "warnings": warns}
    if problems:
        entry.update(status="failed", problems=problems)
        state["posts"].append(entry)
        save_json(state_path, state)
        print("NOT POSTED. Problems:\n  " + "\n  ".join(problems))
        if args.git:
            git_push(["state", "posts"], "reel agent: failed %s" % idea["id"])
        return 2
    entry["status"] = "rendered" if live else "dryrun"  # a dry run never uses up an idea
    print("Rendered %s (%s, %s, %.1fs)" % (fname, idea["template"], style["accent"], spec["duration"]))
    for w in warns:
        print("  warning:", w)
    if live:
        use_windsor = cfg.get("publisher", "windsor") == "windsor"
        if use_windsor:
            key = os.environ.get("WINDSOR_API_KEY")
            uid = os.environ.get("IG_USER_ID") or cfg.get("windsor_account")
            if not key or not uid:
                raise SystemExit("POST_LIVE is true but WINDSOR_API_KEY (secret) or the account id is missing")
        else:
            uid, tok = os.environ.get("IG_USER_ID"), os.environ.get("IG_ACCESS_TOKEN")
            if not uid or not tok:
                raise SystemExit("POST_LIVE is true but IG_USER_ID or IG_ACCESS_TOKEN is missing")
        if args.git:
            git_push(["posts", "state"], "reel agent: add %s" % fname)
        url = "https://raw.githubusercontent.com/%s/%s/posts/%s" % (cfg["repo"], cfg["branch"], fname)
        if not wait_for_url(url):
            raise SystemExit("video URL is not reachable yet: " + url)
        try:
            if use_windsor:
                mid = windsor.publish_reel(url, idea["caption"], uid, key, http=windsor_http or windsor._post)
            else:
                ok, detail = instagram.publishing_quota_ok(uid, tok, cfg["graph_host"], cfg["graph_version"], http)
                print("publishing quota:", detail)
                if not ok:
                    raise SystemExit("Instagram publishing limit reached for today")
                mid = instagram.publish_reel(url, idea["caption"], uid, tok, cfg["graph_host"],
                                             cfg["graph_version"], cfg["publish_wait_seconds"], http=http, sleep=sleep)
        except (instagram.InstagramError, windsor.WindsorError) as e:
            entry.update(status="failed", problems=["publishing: %s" % e])
            state["posts"].append(entry)
            save_json(state_path, state)
            if args.git:
                git_push(["state"], "reel agent: publish failed %s" % idea["id"])
            print("PUBLISH FAILED:", e)
            return 2
        entry.update(status="posted", media_id=mid)
        print("Published. Media id", mid)
    else:
        print("Dry run: not posted. Set POST_LIVE=true to publish.")
    state["posts"].append(entry)
    save_json(state_path, state)
    if args.git:
        git_push(["posts", "state"], "reel agent: %s %s" % (entry["status"], idea["id"]))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--idea")
    ap.add_argument("--dry-run", action="store_true", help="never post, even if POST_LIVE=true")
    ap.add_argument("--no-git", dest="git", action="store_false")
    ap.add_argument("--git", dest="git", action="store_true")
    ap.add_argument("--no-voice", action="store_true", help="skip speech (preview or test only)")
    ap.add_argument("--voice-files", help="folder with the owner's recorded voice (one file per line, or one file)")
    ap.set_defaults(git=False)
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
