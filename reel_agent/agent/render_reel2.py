#!/usr/bin/env python3
"""Extra halfscoop_3 reel templates. Plugs into render_reel.py (keep both files in the same folder).
Usage is the same:  python3 render_reel2.py spec.json out.mp4 [--preview 2,6,12]

NEW TEMPLATES ("type")
  tier    tier list, exercises slam into S/A/B/C rows:
          "items":[{"name":"SQUAT","tier":"S"}, ...]  (2 to 6 items)
  week    a training week lights up day by day:
          "days":[{"day":"MON","what":"PUSH"}, ...]  (up to 7, use "REST" to dim a day)
  growth  bars rise week after week with counting numbers:
          "bars":[{"label":"WK 1","value":8}, ...] (2 to 6), "unit":"REPS"
  dodont  rows get a green tick or a red cross:
          "items":[{"text":"Warm up first","ok":true}, {"text":"Ego lift","ok":false}, ...] (2 to 5)
Common keys are the same as render_reel.py (title, subtitle, end_title, end_sub, accent, intro, seed, bpm, voiceover).
"""
import tempfile
import math
from PIL import Image
import render_reel as rr
from render_reel import W, H, BG, PANEL, EDGE, DIM, WHITE, RED, GRAY, ease, ease_back, mix, center_text, fit_text, \
    rrect, font, wrap

LIME = (170, 230, 60)
TIER_COL = {"S": (255, 84, 84), "A": (255, 150, 56), "B": (244, 214, 64), "C": (96, 200, 120), "D": (90, 170, 230)}


def _base(spec, st):
    return Image.new("RGB", (W, H), BG)


# ------------------------------------------------------------------ tier list
def _tier_plan(spec, es):
    items = spec["items"][:6]
    n = len(items)
    step = min(float(spec.get('step', 1.4)), (es - 1.2 - 0.8) / max(n, 1))
    return items, [0.8 + i * step for i in range(n)]


def tier_draw(img, d, t, spec, D, es, st):
    items, times = _tier_plan(spec, es)
    tiers = ["S", "A", "B", "C"]
    row_h, gap, y0 = 262, 22, 520
    fade_all = ease((t - es) / 0.4)
    for r, tr in enumerate(tiers):
        y = y0 + r * (row_h + gap)
        c = TIER_COL[tr]
        rrect(d, (40, y, 1040, y + row_h), 20, PANEL, EDGE, 2)
        d.rounded_rectangle((40, y, 220, y + row_h), radius=20, fill=mix(BG, c, 1 - 0.6 * fade_all))
        d.text((130, y + row_h // 2 + 4), tr, font=font(150), fill=(14, 14, 20), anchor="mm")
    slots = {t_: 0 for t_ in tiers}
    for it, at in zip(items, times):
        tr = it.get("tier", "B").upper()
        if tr not in tiers:
            tr = "B"
        j = slots[tr]
        slots[tr] += 1
        k = ease_back((t - at) / 0.45)
        if t < at:
            continue
        ry = y0 + tiers.index(tr) * (row_h + gap)
        cx0 = 244 + (j % 2) * 400
        cy0 = ry + (row_h - 100) / 2 + (j // 2) * 0
        drop = (1 - min(1.0, (t - at) / 0.45)) * -380
        cw = 380
        ch = 100
        c = TIER_COL[tr]
        a = 1 - 0.6 * fade_all
        rrect(d, (cx0, cy0 + drop, cx0 + cw, cy0 + ch + drop), 16, mix(BG, (28, 36, 60), a), mix(BG, c, a), 4)
        name = it["name"].upper()
        sz = fit_text(d, name, 54, cw - 30)
        d.text((cx0 + cw / 2, cy0 + ch / 2 + drop + 2), name, font=font(sz), fill=mix(BG, WHITE, a), anchor="mm")


def tier_events(spec, D, es, st):
    items, times = _tier_plan(spec, es)
    ev = [("whoosh", 0.05), ("swap", es)]
    for it, at in zip(items, times):
        tr = it.get("tier", "B").upper()
        ev.append(("rep", at + 0.3))
        if tr == "S":
            ev.append(("done", at + 0.45))
        if tr == "C":
            ev.append(("fail", at + 0.45))
    return ev


# ------------------------------------------------------------------ training week
def _week_times(spec, es):
    days = spec["days"][:7]
    step = min(float(spec.get("step", 1.1)), (es - 1.2 - 0.8) / max(len(days), 1))
    return days, [0.8 + i * step for i in range(len(days))]


def week_draw(img, d, t, spec, D, es, st):
    days, times = _week_times(spec, es)
    n = len(days)
    h, gap, y0 = 150, 20, 510
    fade_all = ease((t - es) / 0.4)
    for i, (dy, at) in enumerate(zip(days, times)):
        y = y0 + i * (h + gap)
        k = ease((t - at) / 0.4)
        rest = dy["what"].strip().upper() == "REST"
        base_col = GRAY if rest else rr.YEL
        rrect(d, (40, y, 1040, y + h), 20, mix(BG, PANEL, 0.6), EDGE, 2)
        if k <= 0:
            d.text((120, y + h / 2), dy["day"].upper(), font=font(56), fill=DIM, anchor="mm")
            continue
        wid = int(1000 * k)
        fillc = mix(PANEL, base_col, 0.18 if rest else 0.30)
        rrect(d, (40, y, 40 + wid, y + h), 20, mix(BG, fillc, 1 - 0.5 * fade_all), None)
        rrect(d, (40, y, 1040, y + h), 20, None, mix(BG, base_col, k * (1 - 0.5 * fade_all)), 4)
        d.ellipse((58, y + 25, 58 + 100, y + 25 + 100), fill=mix(BG, base_col, k))
        d.text((108, y + h / 2), dy["day"].upper()[:3], font=font(40), fill=(14, 14, 20), anchor="mm")
        txt = dy["what"].upper()
        sz = fit_text(d, txt, 76, 800)
        d.text((200 + (1 - k) * 60, y + h / 2 + 2), txt, font=font(sz),
               fill=mix(BG, GRAY if rest else WHITE, k), anchor="lm")


def week_events(spec, D, es, st):
    days, times = _week_times(spec, es)
    ev = [("whoosh", 0.05), ("swap", es)]
    for dy, at in zip(days, times):
        ev.append(("tick" if dy["what"].strip().upper() == "REST" else "pop", at))
    return ev


# ------------------------------------------------------------------ growth bars
def _growth_times(spec, es):
    bars = spec["bars"][:6]
    step = min(float(spec.get('step', 1.5)), (es - 1.4 - 0.8) / max(len(bars), 1))
    return bars, [0.8 + i * step for i in range(len(bars))], step


def growth_draw(img, d, t, spec, D, es, st):
    bars, times, step = _growth_times(spec, es)
    n = len(bars)
    vmax = max(float(b["value"]) for b in bars) or 1.0
    base_y, max_h = 1560, 760
    left, right = 70, 1010
    slot = (right - left) / n
    bw = min(150, slot * 0.7)
    fade_all = ease((t - es) / 0.4)
    d.line((left - 10, base_y, right + 10, base_y), fill=EDGE, width=4)
    unit = spec.get("unit", "")
    for i, (b, at) in enumerate(zip(bars, times)):
        cx = left + slot * (i + 0.5)
        p = ease((t - at) / min(1.0, step * 0.9))
        v = float(b["value"])
        hh = max_h * v / vmax * p
        last = i == n - 1
        col = rr.YEL if last else mix(BG, WHITE, 0.55)
        col = mix(BG, col, 1 - 0.5 * fade_all)
        d.rounded_rectangle((cx - bw / 2, base_y - hh, cx + bw / 2, base_y), radius=14, fill=col)
        d.text((cx, base_y + 46), str(b["label"]).upper(), font=font(40), fill=mix(BG, GRAY, 1 - 0.5 * fade_all),
               anchor="mm")
        if p > 0.02:
            val = int(round(v * p))
            d.text((cx, base_y - hh - 34), str(val), font=font(70), fill=mix(BG, WHITE if not last else rr.YEL, 1 - 0.4 * fade_all),
                   anchor="mm")
    if unit:
        center_text(d, W // 2, 480, unit.upper(), 52, GRAY, max_w=900)


def growth_events(spec, D, es, st):
    bars, times, step = _growth_times(spec, es)
    ev = [("whoosh", 0.05), ("swap", es)]
    for i, at in enumerate(times):
        ev.append(("rep2" if i < len(times) - 1 else "done", at + 0.1))
    return ev


# ------------------------------------------------------------------ do / don't
def _dd_times(spec, es):
    items = spec["items"][:5]
    step = min(float(spec.get("step", 1.7)), (es - 1.4 - 0.9) / max(len(items), 1))
    return items, [0.9 + i * step for i in range(len(items))]


def _tick(d, cx, cy, s, col, w=16):
    d.line((cx - s * 0.5, cy + s * 0.05, cx - s * 0.12, cy + s * 0.42), fill=col, width=w)
    d.line((cx - s * 0.12, cy + s * 0.42, cx + s * 0.55, cy - s * 0.4), fill=col, width=w)


def _cross(d, cx, cy, s, col, w=16):
    d.line((cx - s * 0.42, cy - s * 0.42, cx + s * 0.42, cy + s * 0.42), fill=col, width=w)
    d.line((cx - s * 0.42, cy + s * 0.42, cx + s * 0.42, cy - s * 0.42), fill=col, width=w)


def dodont_draw(img, d, t, spec, D, es, st):
    items, times = _dd_times(spec, es)
    n = len(items)
    card_h, gap = 220, 34
    y0 = 520
    fade_all = ease((t - es) / 0.4)
    for i, (it, at) in enumerate(zip(items, times)):
        k = ease((t - at) / 0.35)
        if k <= 0:
            continue
        ok = bool(it.get("ok", True))
        col = LIME if ok else RED
        y = y0 + i * (card_h + gap)
        dx = (1 - k) * -90
        a = k * (1 - 0.6 * fade_all)
        rrect(d, (40 + dx, y, 1040 + dx, y + card_h), 22, mix(BG, PANEL, a), mix(BG, EDGE, a), 2)
        sk = ease_back((t - at - 0.35) / 0.35)
        cx, cy = 150 + dx, y + card_h / 2
        r = 70 * max(0.0, sk)
        if sk > 0:
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=mix(BG, col, 1 - 0.6 * fade_all))
            (_tick if ok else _cross)(d, cx, cy, 90 * min(1.0, sk), (14, 14, 20))
            rrect(d, (40 + dx, y, 1040 + dx, y + card_h), 22, None, mix(BG, col, 1 - 0.6 * fade_all), 5)
        else:
            d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), outline=mix(BG, DIM, a), width=6)
        size = 62
        lines = wrap(d, it["text"].upper(), size, 760)
        while len(lines) > 2 and size > 36:
            size -= 4
            lines = wrap(d, it["text"].upper(), size, 760)
        lh = int(size * 1.18)
        ty = cy - lh * len(lines) / 2 + lh / 2
        for j, ln in enumerate(lines):
            d.text((260 + dx, ty + j * lh), ln, font=font(size), fill=mix(BG, WHITE, a), anchor="lm")


def dodont_events(spec, D, es, st):
    items, times = _dd_times(spec, es)
    ev = [("whoosh", 0.05), ("swap", es)]
    for it, at in zip(items, times):
        ev.append(("pop", at))
        ev.append(("done" if it.get("ok", True) else "fail", at + 0.4))
    return ev


rr.TEMPLATES.update({
    "tier": dict(base=_base, draw=tier_draw, events=tier_events, duration=14),
    "week": dict(base=_base, draw=week_draw, events=week_events, duration=14),
    "growth": dict(base=_base, draw=growth_draw, events=growth_events, duration=14),
    "dodont": dict(base=_base, draw=dodont_draw, events=dodont_events, duration=14),
})


# ------------------------------------------------------------------ built-in voice fallback (ffmpeg flite)
import os, shutil, subprocess, sys

_orig_tts = rr.tts


def _flite_ok():
    if not shutil.which("ffmpeg"):
        return False
    r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return b" flite " in r.stdout


def _spec_opts():
    try:
        import json, sys
        if os.environ.get("REEL_SPEC_OPTS"):
            return json.loads(os.environ["REEL_SPEC_OPTS"])
        return json.load(open(sys.argv[1], encoding="utf-8"))
    except Exception:
        return {}


def _edge(text, out_wav, tmp, voice):
    """edge-tts with natural settings. spec keys: voice_name (e.g. hi-IN-MadhurNeural), voice_rate ("+8%"),
    voice_pitch ("+0Hz"). Retries a few times (the free service sometimes drops a connection) and
    caches every line on disk so measuring a line and then rendering it asks the service once."""
    import hashlib, time
    if not shutil.which("edge-tts"):
        return None
    o = _spec_opts()
    rate, pitch = str(o.get("voice_rate", "+0%")), str(o.get("voice_pitch", "+0Hz"))
    cache = os.environ.get("REEL_TTS_CACHE") or os.path.join(tempfile.gettempdir(), "reel_tts_cache")
    os.makedirs(cache, exist_ok=True)
    h = hashlib.sha256("|".join([voice or "", rate, pitch, text]).encode("utf-8")).hexdigest()[:24]
    mp3 = os.path.join(cache, "edge_" + h + ".mp3")
    if os.path.exists(mp3) and rr.to_wav(mp3, out_wav):
        return "edge-tts (%s)" % (voice or "default")
    cmd = ["edge-tts", "--voice", voice or "en-US-GuyNeural", "--rate=" + rate, "--pitch=" + pitch,
           "--text", text, "--write-media", mp3 + ".part"]
    err = ""
    for attempt in range(4):
        try:
            r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
            err = r.stderr.decode(errors="replace")[-300:]
            ok = r.returncode == 0 and os.path.exists(mp3 + ".part") and os.path.getsize(mp3 + ".part") > 200
        except (subprocess.TimeoutExpired, OSError) as e:
            ok, err = False, type(e).__name__
        if ok:
            os.replace(mp3 + ".part", mp3)
            if rr.to_wav(mp3, out_wav):
                return "edge-tts (%s)" % (voice or "default")
            return None
        time.sleep(2 + 3 * attempt)
    sys.stderr.write("edge-tts failed after retries: %s\n" % err)
    return None


def _eleven_post(url, headers, body, timeout=90):
    """One HTTP call to ElevenLabs. Kept separate so tests can replace it. Returns audio bytes."""
    import urllib.request
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _eleven(text, out_wav, tmp, voice):
    """ElevenLabs text to speech. The key comes only from the ELEVENLABS_API_KEY environment variable.
    spec keys: voice_name (a voice id), voice_rate ("-10%" becomes speed 0.9), eleven_model.
    Every line is cached on disk, so measuring a line and then rendering it costs the credits once."""
    import hashlib, json as _json, urllib.error
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key or not voice:
        return None
    o = _spec_opts()
    model = o.get("eleven_model", "eleven_multilingual_v2")
    try:
        speed = max(0.7, min(1.2, 1 + float(str(o.get("voice_rate", "+0%")).replace("%", "")) / 100.0))
    except ValueError:
        speed = 1.0
    cache = os.environ.get("REEL_TTS_CACHE") or os.path.join(tempfile.gettempdir(), "reel_tts_cache")
    os.makedirs(cache, exist_ok=True)
    h = hashlib.sha256(("|".join([voice, model, "%.2f" % speed, text])).encode("utf-8")).hexdigest()[:24]
    mp3 = os.path.join(cache, h + ".mp3")
    if not os.path.exists(mp3):
        body = _json.dumps({"text": text, "model_id": model,
                            "voice_settings": {"stability": 0.55, "similarity_boost": 0.75, "speed": speed}}).encode("utf-8")
        headers = {"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"}
        url = "https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=mp3_44100_128" % voice
        try:
            data = _eleven_post(url, headers, body)
        except urllib.error.HTTPError as e:
            sys.stderr.write("elevenlabs failed: HTTP %s %s\n" % (e.code, e.read()[:200].decode(errors="replace")))
            return None
        except (urllib.error.URLError, OSError, TimeoutError) as e:
            sys.stderr.write("elevenlabs failed: %s\n" % type(e).__name__)
            return None
        if not data or len(data) < 200:
            sys.stderr.write("elevenlabs failed: empty audio\n")
            return None
        with open(mp3, "wb") as f:
            f.write(data)
    if rr.to_wav(mp3, out_wav):
        return "elevenlabs (%s)" % voice
    return None


def _flite_tempo():
    r = str(_spec_opts().get("voice_rate", "+0%")).replace("%", "")
    try:
        return "%.2f" % max(0.6, min(1.3, 1 + float(r) / 100.0))
    except ValueError:
        return "1.00"


def tts_with_flite(text, out_wav, tmp, engine="auto", voice=None):
    """Order: edge-tts (calm settings), then the normal local engines, then ffmpeg's built-in English flite voice.
    The flite fallback is never used for non-English text (it would read it wrongly)."""
    if engine == "files":  # the owner's own recordings, text -> wav map written by pipeline.py
        import json as _j
        m = _j.load(open(os.environ["REEL_VOICE_MAP"]))
        src = m.get(text)
        if src and os.path.exists(src):
            shutil.copyfile(src, out_wav)
            return "voice files (owner recordings)"
        return None
    if engine == "elevenlabs":
        e = _eleven(text, out_wav, tmp, voice)
        if e:
            return e
        fb = _spec_opts().get("voice_fallback_name")
        sys.stderr.write("elevenlabs unavailable, falling back to edge-tts (%s)\n" % fb)
        return _edge(text, out_wav, tmp, fb) if fb else None
    if engine in ("auto", "edge-tts"):
        e = _edge(text, out_wav, tmp, voice)
        if e or engine == "edge-tts":
            return e
    eng = _orig_tts(text, out_wav, tmp, engine, voice)
    if eng or engine not in ("auto", "flite") or not _flite_ok():
        return eng
    if any(ord(ch) > 127 for ch in text):
        return None
    tf = os.path.join(tmp, "flite.txt")
    open(tf, "w", encoding="utf-8").write(text)
    v = voice if voice in ("awb", "rms", "slt", "kal", "kal16") else "awb"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "flite=textfile=%s:voice=%s" % (tf, v),
                        "-af", "highpass=f=70,atempo=%s,loudnorm=I=-16:TP=-1.5:LRA=7" % _flite_tempo(), "-ar", str(rr.SR), "-ac", "1", out_wav],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return "flite (%s)" % v if r.returncode == 0 and os.path.exists(out_wav) else None


rr.tts = tts_with_flite


if __name__ == "__main__":
    rr.main()
