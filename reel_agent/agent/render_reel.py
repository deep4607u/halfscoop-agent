#!/usr/bin/env python3
"""Render a halfscoop_3 reel (1080x1920, 30 fps, H.264 + AAC) from a JSON spec, with sound.

Usage:
  python3 render_reel.py spec.json out.mp4
  python3 render_reel.py spec.json out.mp4 --preview 1,6,11     # PNG frames only: look at these first
  python3 render_reel.py spec.json out.mp4 --audio music.mp3    # your own music instead of the generated beat
  python3 render_reel.py spec.json out.mp4 --silent             # no audio track content

Needs: Python 3 with Pillow and numpy, and ffmpeg on PATH.
Font: Anton, Impact or any bold condensed font. Override with --font or env REEL_FONT.

TEMPLATES ("type"), each animated differently
  versus  two bench-press lifters + rep scoreboard, one fails, one finishes
          left/right: {"label","color":"white|accent","reps":["done","done","fail","skip"],"pace":0.8}
  tips    numbered cards pop in one by one:  "items":["short tip", ...]  (2 to 5)
  myth    myth card shakes, then flips to the fact:  "items":[{"myth":"...","fact":"..."}, ...]  (1 to 3)
  timer   ring counts down, then points pop in:  "label":"REST BETWEEN HEAVY SETS","from":180,
          "unit":"REST","points":["...", "..."] (up to 3)
  form    split-screen squat, wrong vs right:  "wrong":["cue","cue"],"right":["cue","cue"],"reps":3
Common keys
  title, subtitle, end_title, end_sub, duration (12 to 15), handle (default @halfscoop_3)
  accent: yellow | orange | cyan | lime | pink          intro: slide | zoom | drop | typewriter
  seed: number (changes skyline and the beat),  bpm: number
  voiceover: [{"at":0.4,"text":"Line to speak."}, ...]  spoken by a local voice engine (see below)
  voice_engine: auto|edge-tts|say|espeak-ng|espeak|sapi|piper   voice_name: engine voice name
  voice_file: path to a recorded voice (wav/mp3/m4a), voice_file_at: start seconds (default 0.3)

SOUND  A beat (seeded, different per video), sound effects timed to what happens on screen, and the voice.
  The beat ducks under the voice. If no voice engine works, the lines are saved to <out>.voiceover.txt.
"""
import argparse, json, math, os, random, shutil, subprocess, sys, tempfile, wave, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 44100
BG = (8, 11, 20); PANEL = (16, 22, 38); EDGE = (34, 44, 70); DIM = (40, 48, 70)
WHITE = (245, 245, 245); RED = (226, 58, 58); GRAY = (122, 126, 138)
ACCENTS = {"yellow": (255, 184, 28), "orange": (255, 122, 40), "cyan": (60, 200, 255),
           "lime": (170, 230, 60), "pink": (255, 90, 160)}
YEL = ACCENTS["yellow"]          # the accent colour (name kept for readability)
COLORS = {"white": WHITE, "red": RED, "gray": GRAY}

_font_path = None
_font_cache = {}


def set_accent(name):
    global YEL
    YEL = ACCENTS.get(name, ACCENTS["yellow"])


def col_of(name):
    return YEL if name in ("yellow", "accent") else COLORS.get(name, WHITE)


def find_font(override=None):
    cands = [override, os.environ.get("REEL_FONT"),
             "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf",
             os.path.expanduser("~/Library/Fonts/Anton-Regular.ttf"),
             "/Library/Fonts/Impact.ttf", "/System/Library/Fonts/Supplemental/Impact.ttf",
             "C:/Windows/Fonts/impact.ttf", "Anton-Regular.ttf", "Impact.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
             "/usr/share/fonts/TTF/DejaVuSansCondensed-Bold.ttf", "DejaVuSansCondensed-Bold.ttf"]
    for c in cands:
        if not c:
            continue
        try:
            ImageFont.truetype(c, 20)
            return c
        except OSError:
            continue
    return None


def font(size):
    size = int(size)
    if size not in _font_cache:
        _font_cache[size] = ImageFont.truetype(_font_path, size) if _font_path else ImageFont.load_default(size)
    return _font_cache[size]


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = max(0.0, min(1.0, x))
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def fit_text(d, s, size, max_w):
    while size > 24 and d.textlength(s, font=font(size)) > max_w:
        size -= 2
    return size


def center_text(d, cx, y, s, size, fill, max_w=960, anchor="ma"):
    size = fit_text(d, s, size, max_w)
    d.text((cx, y), s, font=font(size), fill=fill, anchor=anchor)


def wrap(d, s, size, max_w, max_lines=3):
    lines, cur = [], ""
    for w in s.split():
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=font(size)) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:max_lines]


def rrect(d, box, r, fill=None, outline=None, width=2):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def skyline(d, rect, seed):
    rnd = random.Random(seed)
    wx0, wy0, wx1, wy1 = rect
    d.rectangle((wx0, wy0, wx1, wy1), fill=(26, 44, 92))
    d.rectangle((wx0, wy0 + 120, wx1, wy1), fill=(20, 34, 74))
    x = wx0
    while x < wx1:
        bw, bh = rnd.randint(40, 90), rnd.randint(80, 200)
        bx1 = min(x + bw, wx1)
        d.rectangle((x, wy1 - bh, bx1, wy1), fill=(14, 24, 54))
        for _ in range(rnd.randint(3, 9)):
            px, py = rnd.randint(x + 4, max(x + 5, bx1 - 6)), rnd.randint(wy1 - bh + 6, wy1 - 6)
            d.rectangle((px, py, px + 4, py + 5), fill=(236, 200, 90))
        x = bx1 + rnd.randint(2, 10)
    step = (wx1 - wx0) // 4
    for gx in (wx0 + step, wx0 + 2 * step, wx0 + 3 * step):
        d.rectangle((gx - 4, wy0, gx + 4, wy1), fill=BG)
    d.rectangle((wx0, wy1 - 20, wx1, wy1), fill=(12, 16, 30))


# ================================================================== header
def _line(d, t, delay, s, size, color, y, fade, style, k_shift=0.0):
    tl = t - delay
    if tl < 0 or not s:
        return
    k = ease(tl / 0.5)
    col = mix(BG, color, fade * min(1.0, k * 1.6))
    if style == "typewriter":
        size = fit_text(d, s, size, 960)
        full = d.textlength(s, font=font(size))
        n = int(len(s) * min(1.0, tl / 0.8))
        d.text((W / 2 - full / 2, y), s[:n], font=font(size), fill=mix(BG, color, fade), anchor="la")
    elif style == "zoom":
        sz = fit_text(d, s, int(size * (1.7 - 0.7 * ease_back(tl / 0.55))), 1000)
        d.text((W / 2, y + (size - sz) * 0.35), s, font=font(sz), fill=col, anchor="ma")
    elif style == "drop":
        yy = y - (1 - ease_back(tl / 0.6)) * 260
        center_text(d, W / 2, yy, s, size, col)
    else:
        center_text(d, W / 2, y + (1 - k) * 40, s, size, col)


def draw_header(d, t, spec, end_start):
    style = spec.get("intro", "slide")
    sw = ease((t - end_start) / 0.4)
    if sw < 1:
        _line(d, t, 0.0, spec.get("title", ""), 130, WHITE, 150, 1 - sw, style)
        _line(d, t, 0.25, spec.get("subtitle", ""), 80, YEL, 330, 1 - sw, "slide" if style == "typewriter" else style)
    if sw > 0:
        dy = (1 - sw) * 40
        center_text(d, W // 2, 150 + dy, spec.get("end_title", ""), 130, mix(BG, WHITE, sw))
        center_text(d, W // 2, 295 + dy, spec.get("end_sub", ""), 130, mix(BG, YEL, sw), max_w=980)


def draw_handle(d, spec):
    center_text(d, W // 2, 1850, spec.get("handle", "@halfscoop_3"), 36, GRAY)


# ================================================================== versus
PANEL_TOPS = [830, 1330]
PANEL_H = 460


def versus_base(spec, st):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    rrect(d, (40, 500, 1040, 800), 22, PANEL, EDGE, 2)
    for i, top in enumerate(PANEL_TOPS):
        rrect(d, (40, top, 1040, top + PANEL_H), 22, PANEL, EDGE, 2)
        skyline(d, (70, top + 90, 1010, top + PANEL_H - 30), st["seed"] + i)
        by = top + PANEL_H - 150
        d.rectangle((330, by, 650, by + 22), fill=(30, 34, 46))
        for px in (370, 610):
            d.rectangle((px, by + 22, px + 14, by + 100), fill=(30, 34, 46))
    lx = 80
    for name, col in (("REP DONE", WHITE), ("FAILED", RED), ("FINISHED", YEL)):
        d.rectangle((lx, 762, lx + 16, 776), fill=col)
        d.text((lx + 28, 769), name, font=font(24), fill=GRAY, anchor="lm")
        lx += 28 + int(d.textlength(name, font=font(24))) + 40
    return img


def lane_state(t, reps, t0, R):
    n = len(reps)
    boxes = ["idle"] * n
    lift, dead, badge, finished = 0.0, False, None, True
    for i, r in enumerate(reps):
        s = t0 + i * R
        e = s + R
        if r == "skip" or t < s:
            finished = False
            break
        ph = (t - s) / R
        if r == "done":
            if t < e:
                boxes[i] = "active"
                lift = math.sin(math.pi * ph)
                finished = False
                break
            boxes[i] = "done"
        else:
            if ph < 0.85:
                boxes[i] = "active"
                lift = 0.5 * ease(ph / 0.6) if ph < 0.6 else 0.5 * (1 - ease((ph - 0.6) / 0.25))
                finished = False
                break
            boxes[i] = "fail"
            dead, badge, finished = True, "FAILED", False
            break
    if finished and t >= t0 + n * R:
        badge = "DONE"
    return boxes, lift, dead, badge


def draw_bench_figure(d, top, lift, color):
    ty = top + PANEL_H - 150 - 24
    d.line((350, ty, 610, ty), fill=color, width=26)
    d.ellipse((316, ty - 44, 396, ty + 36), fill=color)
    d.line((610, ty, 710, ty - 70), fill=color, width=22)
    d.line((710, ty - 70, 745, ty + 52), fill=color, width=22)
    hand_y = ty - 42 - lift * 120
    d.line((520, ty, 520, hand_y), fill=color, width=20)
    d.ellipse((520 - 46, hand_y - 46, 520 + 46, hand_y + 46), fill=(22, 24, 34), outline=color, width=7)
    d.ellipse((520 - 10, hand_y - 10, 520 + 10, hand_y + 10), fill=YEL)


def versus_draw(img, d, t, spec, D, es, st):
    lanes = [spec["left"], spec["right"]]
    n = max(len(l["reps"]) for l in lanes)
    t0 = 0.9
    base_R = (es - 0.5 - t0) / n
    for li, lane in enumerate(lanes):
        col = col_of(lane.get("color", "white" if li == 0 else "accent"))
        boxes, lift, dead, badge = lane_state(t, lane["reps"], t0, base_R * lane.get("pace", 1.0))
        row_y = 560 + li * 92
        d.text((80, row_y + 22), lane["label"], font=font(30), fill=col, anchor="lm")
        for i in range(len(lane["reps"])):
            x = 330 + i * 108
            s = boxes[i]
            c = DIM if s == "idle" else mix(DIM, col, 0.45) if s == "active" else RED if s == "fail" else \
                (GRAY if dead and t >= es else col)
            rrect(d, (x, row_y, x + 96, row_y + 44), 6, c)
        if badge:
            rrect(d, (880, row_y + 4, 1010, row_y + 40), 18, RED if badge == "FAILED" else YEL)
            d.text((945, row_y + 22), badge, font=font(26), fill=(12, 12, 18) if badge == "DONE" else WHITE, anchor="mm")
        fig = GRAY if dead else col
        center_text(d, W // 2, PANEL_TOPS[li] + 22, lane["label"], 46, fig, max_w=700)
        draw_bench_figure(d, PANEL_TOPS[li], lift, fig)


def versus_events(spec, D, es, st):
    lanes = [spec["left"], spec["right"]]
    n = max(len(l["reps"]) for l in lanes)
    t0 = 0.9
    base_R = (es - 0.5 - t0) / n
    ev = [("whoosh", 0.05)]
    for li, lane in enumerate(lanes):
        R = base_R * lane.get("pace", 1.0)
        for i, r in enumerate(lane["reps"]):
            s = t0 + i * R
            if r == "done":
                ev.append(("rep" if li == 0 else "rep2", s + R))
            elif r == "fail":
                ev.append(("fail", s + 0.85 * R))
                break
            else:
                break
        else:
            ev.append(("done", t0 + len(lane["reps"]) * R))
    ev.append(("swap", es))
    return ev


# ================================================================== tips
def tips_base(spec, st):
    return Image.new("RGB", (W, H), BG)


def tips_draw(img, d, t, spec, D, es, st):
    items = spec["items"][:5]
    n = len(items)
    step = min(1.7, (es - 1.6 - 0.9) / max(n, 1))
    fade_all = ease((t - es) / 0.4)
    card_h, gap = 260, 44
    block = n * card_h + (n - 1) * gap
    y_start = min(640, 520 + (1280 - block) // 2)
    for i, text in enumerate(items):
        k = ease((t - (0.9 + i * step)) / 0.4)
        if k <= 0:
            continue
        y = y_start + i * (card_h + gap)
        dx = (1 - k) * 90
        a = k * (1 - 0.65 * fade_all)
        rrect(d, (40 + dx, y, 1040 + dx, y + card_h), 22, mix(BG, PANEL, a), mix(BG, EDGE, a), 2)
        cx, cy = 140 + dx, y + card_h // 2
        d.ellipse((cx - 56, cy - 56, cx + 56, cy + 56), fill=mix(BG, YEL, a))
        d.text((cx, cy + 2), str(i + 1), font=font(76), fill=(12, 12, 18), anchor="mm")
        size = 64
        lines = wrap(d, text.upper(), size, 760)
        while len(lines) > 2 and size > 36:
            size -= 4
            lines = wrap(d, text.upper(), size, 760)
        lh = int(size * 1.18)
        y0 = cy - lh * len(lines) / 2 + lh / 2
        for j, ln in enumerate(lines):
            d.text((230 + dx, y0 + j * lh), ln, font=font(size), fill=mix(BG, WHITE, a), anchor="lm")


def tips_events(spec, D, es, st):
    n = len(spec["items"][:5])
    step = min(1.7, (es - 1.6 - 0.9) / max(n, 1))
    return [("pop", 0.9 + i * step) for i in range(n)] + [("whoosh", 0.05), ("swap", es)]


# ================================================================== myth
def myth_base(spec, st):
    faces = []
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for it in spec["items"][:3]:
        pair = []
        for kind, col, word, txt in (("myth", RED, "MYTH", it["myth"]), ("fact", YEL, "FACT", it["fact"])):
            im = Image.new("RGBA", (960, 860), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((0, 0, 959, 859), radius=30, fill=mix(PANEL, col, 0.10) + (255,), outline=col + (255,), width=6)
            d.text((480, 40), word, font=font(170), fill=col, anchor="ma")
            size = 84
            lines = wrap(probe, txt.upper(), size, 820, 6)
            while (len(lines) > 4 or len(lines) * size * 1.15 > 400) and size > 40:
                size -= 4
                lines = wrap(probe, txt.upper(), size, 820, 6)
            lh = int(size * 1.15)
            y0 = 440 - lh * len(lines) / 2 + lh / 2
            for j, ln in enumerate(lines):
                d.text((480, y0 + j * lh), ln, font=font(size), fill=WHITE, anchor="mm")
            if kind == "myth":
                d.line((440, 770, 520, 830), fill=col, width=16)
                d.line((520, 770, 440, 830), fill=col, width=16)
            else:
                d.line((430, 800, 470, 835), fill=col, width=16)
                d.line((470, 835, 535, 765), fill=col, width=16)
            pair.append(im)
        faces.append(pair)
    st["faces"] = faces
    return Image.new("RGB", (W, H), BG)


def _myth_slots(spec, es):
    n = len(spec["items"][:3])
    t0 = 0.9
    return n, t0, (es - 0.25 - t0) / n


def myth_draw(img, d, t, spec, D, es, st):
    n, t0, slot = _myth_slots(spec, es)
    k = min(n - 1, int((t - t0) // slot)) if t >= t0 else -1
    if k >= 0:
        u = t - (t0 + k * slot)
        flip_s = 0.45 * slot
        enter = ease(u / 0.4)
        exit_k = ease((u - (slot - 0.3)) / 0.3) if k < n - 1 else 0
        x_off = (1 - enter) * 900 - exit_k * 1000
        ang = 0.0 if u < flip_s else min(1.0, (u - flip_s) / 0.5) * math.pi
        shake = math.sin(u * 55) * 7 if (flip_s - 0.4 < u < flip_s) else 0
        face = st["faces"][k][0 if ang < math.pi / 2 else 1]
        w = max(2, int(960 * abs(math.cos(ang))))
        fim = face.resize((w, 860), Image.BILINEAR)
        img.paste(fim, (int(540 - w / 2 + x_off + shake), 560), fim)
    for i in range(n):
        cx = 540 + (i - (n - 1) / 2) * 56
        on = i == k
        d.ellipse((cx - 12, 1500, cx + 12, 1524), fill=YEL if on else DIM)


def myth_events(spec, D, es, st):
    n, t0, slot = _myth_slots(spec, es)
    ev = [("swap", es)]
    for k in range(n):
        s = t0 + k * slot
        ev += [("whoosh", s), ("flip", s + 0.45 * slot), ("done", s + 0.45 * slot + 0.5)]
    return ev


# ================================================================== timer
def _timer_window(es):
    return 0.8, es - 1.6


def timer_base(spec, st):
    return Image.new("RGB", (W, H), BG)


def timer_draw(img, d, t, spec, D, es, st):
    t0, t1 = _timer_window(es)
    frm = float(spec.get("from", 180))
    p = 0.0 if t < t0 else min(1.0, (t - t0) / (t1 - t0))
    rem = frm * (1 - p)
    cx, cy, r = 540, 960, 300
    center_text(d, W // 2, 520, spec.get("label", "REST"), 64, WHITE, max_w=980)
    col = YEL if p < 0.85 else mix(YEL, RED, (p - 0.85) / 0.15)
    box = (cx - r, cy - r, cx + r, cy + r)
    d.ellipse(box, outline=DIM, width=34)
    if rem > 0.05:
        d.arc(box, -90, -90 + 360 * rem / frm, fill=col, width=34)
    if 0 < p < 1:
        ph = (t * 1.0) % 1.0
        pr = r + 36 + ph * 40
        d.ellipse((cx - pr, cy - pr, cx + pr, cy + pr), outline=mix(BG, col, (1 - ph) * 0.45), width=3)
    secs = int(math.ceil(rem))
    center_text(d, cx, cy - 185, "%d:%02d" % (secs // 60, secs % 60), 230, WHITE, max_w=520)
    ready = ease((t - t1) / 0.3)
    center_text(d, cx, cy + 135, "READY." if ready > 0.5 else spec.get("unit", "REST"), 72,
                YEL if ready > 0.5 else GRAY, max_w=500)
    pts = spec.get("points", [])[:3]
    for i, text in enumerate(pts):
        k = ease((t - (1.6 + i * (t1 - 1.6) / max(len(pts), 1))) / 0.4)
        if k <= 0:
            continue
        y = 1360 + i * 120
        dx = (1 - k) * 80
        a = k
        rrect(d, (60 + dx, y, 1020 + dx, y + 96), 18, mix(BG, PANEL, a), mix(BG, EDGE, a), 2)
        d.rectangle((60 + dx, y + 14, 70 + dx, y + 82), fill=mix(BG, YEL, a))
        size = fit_text(d, text.upper(), 46, 880)
        d.text((100 + dx, y + 48), text.upper(), font=font(size), fill=mix(BG, WHITE, a), anchor="lm")


def timer_events(spec, D, es, st):
    t0, t1 = _timer_window(es)
    pts = spec.get("points", [])[:3]
    ev = [("whoosh", 0.05), ("swap", es), ("beep", t1)]
    ev += [("tick", t0 + i) for i in range(int(t1 - t0))]
    ev += [("pop", 1.6 + i * (t1 - 1.6) / max(len(pts), 1)) for i in range(len(pts))]
    return ev


# ================================================================== form (squat)
FP = [(40, 540, 530, 1500), (550, 540, 1040, 1500)]


def form_base(spec, st):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for i, (x0, y0, x1, y1) in enumerate(FP):
        rrect(d, (x0, y0, x1, y1), 22, PANEL, EDGE, 2)
        skyline(d, (x0 + 24, y0 + 90, x1 - 24, y1 - 24), st["seed"] + 10 + i)
        d.rectangle((x0 + 24, 1400, x1 - 24, 1410), fill=(30, 34, 46))
    return img


def squat_pose(ax, gy, depth, wrong):
    L1, L2, LT = 190, 210, 230
    A = (ax, gy - (26 * depth if wrong else 0))
    top_h, bot_h = 0.97 * (L1 + L2), (0.66 if wrong else 0.60) * (L1 + L2)
    H_ = (ax - (55 if wrong else 95) * depth, A[1] - lerp(top_h, bot_h, depth))
    dx, dy = H_[0] - A[0], H_[1] - A[1]
    dist = min(max(math.hypot(dx, dy), abs(L1 - L2) + 1), L1 + L2 - 1)
    a = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(L1 * L1 - a * a, 0))
    ux, uy = dx / dist, dy / dist
    nx, ny = -uy, ux
    if nx < 0:
        nx, ny = -nx, -ny
    K = (A[0] + ux * a + nx * h, A[1] + uy * a + ny * h)
    phi = math.radians(lerp(6, 66 if wrong else 38, depth))
    S = (H_[0] + LT * math.sin(phi), H_[1] - LT * math.cos(phi))
    M = ((H_[0] + S[0]) / 2 - (30 * depth if wrong else 0), (H_[1] + S[1]) / 2 - (10 * depth if wrong else 0))
    head = (S[0] + 46 * math.sin(phi), S[1] - 46 * math.cos(phi))
    return A, K, H_, M, S, head


def _reps(spec):
    return int(spec.get("reps", 3))


def _form_times(spec, es):
    n = _reps(spec)
    t0 = 0.9
    return n, t0, (es - 0.4 - t0) / n


def form_draw(img, d, t, spec, D, es, st):
    n, t0, P = _form_times(spec, es)
    depth = 0.0
    if t >= t0:
        ph = (t - t0) / P
        depth = (1 - math.cos(2 * math.pi * min(ph, n))) / 2
    bottom1 = t0 + 0.5 * P
    for side in (0, 1):
        wrong = side == 0
        x0, y0, x1, y1 = FP[side]
        col = WHITE if wrong else YEL
        center_text(d, (x0 + x1) // 2, y0 + 20, "WRONG" if wrong else "RIGHT", 52, RED if wrong else YEL)
        ax = (x0 + x1) // 2 - 10
        A, K, Hh, M, S, head = squat_pose(ax, 1400, depth, wrong)
        w = 20
        d.line((A[0], A[1], A[0] + 78, A[1] + (1400 - A[1])), fill=col, width=w)
        d.line((A[0], A[1], K[0], K[1]), fill=col, width=w)
        d.line((K[0], K[1], Hh[0], Hh[1]), fill=col, width=w)
        d.line((Hh[0], Hh[1], M[0], M[1]), fill=col, width=w + 4)
        d.line((M[0], M[1], S[0], S[1]), fill=col, width=w + 4)
        d.ellipse((head[0] - 34, head[1] - 34, head[0] + 34, head[1] + 34), fill=col)
        d.ellipse((S[0] - 42, S[1] - 42, S[0] + 42, S[1] + 42), fill=(22, 24, 34), outline=col, width=7)
        d.ellipse((S[0] - 9, S[1] - 9, S[0] + 9, S[1] + 9), fill=YEL)
        k = ease((t - (bottom1 + 0.1)) / 0.25)
        if k > 0:
            mx, my = x1 - 70, y0 + 60
            c = mix(PANEL, RED if wrong else YEL, k)
            if wrong:
                d.line((mx - 26, my - 26, mx + 26, my + 26), fill=c, width=14)
                d.line((mx + 26, my - 26, mx - 26, my + 26), fill=c, width=14)
            else:
                d.line((mx - 28, my + 2, mx - 8, my + 24), fill=c, width=14)
                d.line((mx - 8, my + 24, mx + 30, my - 24), fill=c, width=14)
        cues = spec.get("wrong" if wrong else "right", [])[:3]
        for i, text in enumerate(cues):
            kk = ease((t - (bottom1 + 0.4 + i * 0.7)) / 0.35)
            if kk <= 0:
                continue
            size = fit_text(d, text.upper(), 44, x1 - x0 - 20)
            d.text(((x0 + x1) // 2, 1540 + i * 64 + (1 - kk) * 20), text.upper(), font=font(size),
                   fill=mix(BG, RED if wrong else YEL, kk), anchor="ma")


def form_events(spec, D, es, st):
    n, t0, P = _form_times(spec, es)
    ev = [("whoosh", 0.05), ("swap", es)]
    for i in range(n):
        ev += [("rep", t0 + (i + 0.5) * P), ("rep2", t0 + (i + 0.5) * P + 0.02)]
    ev += [("fail", t0 + 0.5 * P + 0.1), ("done", t0 + 0.5 * P + 0.1)]
    return ev


TEMPLATES = {
    "versus": dict(base=versus_base, draw=versus_draw, events=versus_events, duration=13),
    "tips": dict(base=tips_base, draw=tips_draw, events=tips_events, duration=14),
    "myth": dict(base=myth_base, draw=myth_draw, events=myth_events, duration=14),
    "timer": dict(base=timer_base, draw=timer_draw, events=timer_events, duration=14),
    "form": dict(base=form_base, draw=form_draw, events=form_events, duration=14),
}


# ================================================================== sound
def _t(dur):
    return np.arange(int(dur * SR)) / SR


def _sweep(f0, f1, dur):
    t = _t(dur)
    f = f0 + (f1 - f0) * t / dur
    return np.sin(2 * np.pi * np.cumsum(f) / SR), t


def _noise(rng, n):
    return rng.standard_normal(n)


def sfx(kind, rng):
    if kind in ("rep", "rep2"):
        t = _t(0.38)
        base = 50 if kind == "rep" else 68
        f = base + 110 * np.exp(-t * 28)
        y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11) + 0.25 * _noise(rng, len(t)) * np.exp(-t * 90)
        return y * 0.9
    if kind == "fail":
        ph, t = _sweep(220, 70, 0.55)
        saw = 2 * (np.cumsum(220 - 150 * t / 0.55) / SR % 1) - 1
        return (0.5 * saw + 0.3 * ph + 0.15 * _noise(rng, len(t))) * np.exp(-t * 3.2) * 0.8
    if kind == "done":
        t = _t(0.8)
        y = np.sin(2 * np.pi * 880 * t) * np.exp(-t * 6)
        t2 = np.clip(t - 0.12, 0, None)
        y += np.where(t > 0.12, np.sin(2 * np.pi * 1320 * t2) * np.exp(-t2 * 6), 0)
        return y * 0.45
    if kind == "pop":
        ph, t = _sweep(500, 1000, 0.09)
        return ph * np.exp(-t * 35) * 0.6
    if kind == "whoosh":
        t = _t(0.4)
        n = np.convolve(_noise(rng, len(t)), np.ones(7) / 7, "same")
        return n * np.sin(np.pi * t / 0.4) ** 2 * 1.4
    if kind == "flip":
        w = sfx("whoosh", rng)[:int(0.3 * SR)]
        p = sfx("pop", rng)
        y = np.zeros(int(0.45 * SR))
        y[:len(w)] += w
        y[int(0.25 * SR):int(0.25 * SR) + len(p)] += p
        return y
    if kind == "tick":
        t = _t(0.05)
        return np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 160) * 0.5
    if kind == "beep":
        t = _t(0.4)
        return np.sin(2 * np.pi * 1000 * t) * np.minimum(1, (0.4 - t) / 0.05) * 0.4
    if kind == "swap":
        ph, t = _sweep(300, 1400, 0.3)
        return ph * np.exp(-t * 7) * 0.5
    return np.zeros(10)


SFX_GAIN = {"rep": 0.9, "rep2": 0.7, "fail": 0.8, "done": 0.7, "pop": 0.7, "whoosh": 0.5,
            "flip": 0.6, "tick": 0.6, "beep": 0.6, "swap": 0.6}


def _place(out, y, at, gain):
    i0 = int(at * SR)
    if i0 < 0 or i0 >= len(out):
        return
    i1 = min(len(out), i0 + len(y))
    out[i0:i1] += gain * y[:i1 - i0]


def make_music(D, bpm, seed):
    rng = np.random.RandomState(seed)
    n = int(D * SR)
    out = np.zeros(n)
    beat = 60.0 / bpm
    kt = _t(0.3)
    kick = np.sin(2 * np.pi * np.cumsum(45 + 120 * np.exp(-kt * 35)) / SR) * np.exp(-kt * 9)
    ht = _t(0.06)
    hn = _noise(rng, len(ht))
    hat = (hn - np.convolve(hn, np.ones(4) / 4, "same")) * np.exp(-ht * 60)
    ct = _t(0.15)
    cn = _noise(rng, len(ct))
    clap = (cn - np.convolve(cn, np.ones(30) / 30, "same")) * np.exp(-ct * 22)
    root = rng.choice([41.2, 43.65, 49.0, 55.0]) * 2
    ivs = [0, 0, 3, 5, 7, 10, None]
    pattern = [ivs[rng.randint(len(ivs))] for _ in range(8)]
    pattern[0] = 0
    nb = int(D / beat) + 2
    for b in range(nb):
        t = b * beat
        _place(out, kick, t, 0.55)
        _place(out, hat, t + beat / 2, 0.16)
        if b % 2 == 1:
            _place(out, clap, t, 0.22)
    eighth = beat / 2
    for s in range(int(D / eighth) + 1):
        iv = pattern[s % 8]
        if iv is None:
            continue
        f = root * 2 ** (iv / 12)
        bt = _t(eighth * 0.95)
        note = (np.sin(2 * np.pi * f * bt) + 0.35 * np.sin(4 * np.pi * f * bt)) * np.minimum(1, bt / 0.01) * np.exp(-bt * 4)
        _place(out, note, s * eighth, 0.22)
    pt = _t(D)
    for mult in (1.0, 2 ** (3 / 12), 2 ** (7 / 12)):
        out += 0.035 * np.sin(2 * np.pi * root * 2 * mult * pt) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.2 * pt))
    fade = np.minimum(1, pt / 0.3) * np.minimum(1, (D - pt) / 0.7)
    return out * fade


def read_wav_mono(path):
    with wave.open(path, "rb") as w:
        raw = w.readframes(w.getnframes())
        ch, sw = w.getnchannels(), w.getsampwidth()
    a = np.frombuffer(raw, dtype=np.int16 if sw == 2 else np.int8).astype(np.float64) / (32768.0 if sw == 2 else 128.0)
    return a.reshape(-1, ch).mean(axis=1)


def write_wav(path, a):
    a = np.clip(a, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


def run(cmd, **kw):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)


def to_wav(src, dst, D=None, loop=False):
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if loop:
        cmd += ["-stream_loop", "-1"]
    cmd += ["-i", src]
    if D:
        cmd += ["-t", str(D)]
    cmd += ["-ar", str(SR), "-ac", "1", dst]
    return run(cmd).returncode == 0 and os.path.exists(dst)


def tts(text, out_wav, tmp, engine="auto", voice=None):
    """Try local speech engines. Returns the engine name used, or None."""
    raw = os.path.join(tmp, "tts_raw")
    order = [engine] if engine != "auto" else ["edge-tts", "say", "espeak-ng", "espeak", "sapi", "piper"]
    for eng in order:
        try:
            if eng == "edge-tts" and shutil.which("edge-tts"):
                p = raw + ".mp3"
                r = run(["edge-tts", "--voice", voice or "en-US-GuyNeural", "--rate=+8%", "--text", text, "--write-media", p], timeout=60)
                if r.returncode == 0 and to_wav(p, out_wav):
                    return eng
            elif eng == "say" and shutil.which("say"):
                p = raw + ".aiff"
                cmd = ["say"] + (["-v", voice] if voice else []) + ["-r", "185", "-o", p, text]
                if run(cmd, timeout=60).returncode == 0 and to_wav(p, out_wav):
                    return eng
            elif eng in ("espeak-ng", "espeak") and shutil.which(eng):
                p = raw + ".wav"
                cmd = [eng] + (["-v", voice] if voice else ["-v", "en-us+m3"]) + ["-s", "165", "-p", "35", "-w", p, text]
                if run(cmd, timeout=60).returncode == 0 and to_wav(p, out_wav):
                    return eng
            elif eng == "sapi" and shutil.which("powershell"):
                p = raw + ".wav"
                ps = ("Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                      "$s.Rate=1; $s.SetOutputToWaveFile($env:REEL_OUT); $s.Speak($env:REEL_TEXT); $s.Dispose()")
                env = dict(os.environ, REEL_TEXT=text, REEL_OUT=p)
                if run(["powershell", "-NoProfile", "-Command", ps], env=env, timeout=60).returncode == 0 and to_wav(p, out_wav):
                    return eng
            elif eng == "piper" and shutil.which("piper") and os.environ.get("PIPER_MODEL"):
                p = raw + ".wav"
                r = run(["piper", "--model", os.environ["PIPER_MODEL"], "--output_file", p], input=text.encode(), timeout=120)
                if r.returncode == 0 and to_wav(p, out_wav):
                    return eng
        except (subprocess.TimeoutExpired, OSError):
            continue
    return None


def wav_dur(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / w.getframerate()


def build_audio(spec, events, D, tmp, out_path, user_music=None, bpm=None, seed=0):
    rng = np.random.RandomState(seed + 1)
    music_wav = None
    if user_music:
        mp = os.path.join(tmp, "user_music.wav")
        if to_wav(user_music, mp, D=D, loop=True):
            music = np.zeros(int(D * SR))
            m = read_wav_mono(mp)[:len(music)]
            music[:len(m)] = m * 0.6
            music_wav = music
    if music_wav is None:
        music_wav = make_music(D, bpm or int(rng.choice([96, 100, 104, 110, 118, 124, 128])), seed)
    mix_ = music_wav.copy()
    cache = {}
    for kind, at in events:
        if kind not in cache:
            cache[kind] = sfx(kind, rng)
        _place(mix_, cache[kind], at, SFX_GAIN.get(kind, 0.6))
    mix_ = np.tanh(mix_ * 1.3) * 0.9
    base_wav = os.path.join(tmp, "music_sfx.wav")
    write_wav(base_wav, mix_)

    clips, notes = [], []
    lines = sorted(spec.get("voiceover", []), key=lambda x: x.get("at", 0))
    if spec.get("voice_file"):
        vp = os.path.join(tmp, "voice_file.wav")
        if to_wav(spec["voice_file"], vp):
            clips.append((float(spec.get("voice_file_at", 0.3)), vp))
        else:
            notes.append("could not read voice_file")
    elif lines:
        cursor = 0.0
        used = None
        for i, ln in enumerate(lines):
            wp = os.path.join(tmp, "v%d.wav" % i)
            eng = tts(ln["text"], wp, tmp, spec.get("voice_engine", "auto"), spec.get("voice_name"))
            if not eng:
                notes.append("no speech engine worked, voiceover not spoken")
                clips = []
                break
            used = eng
            start = max(float(ln.get("at", 0.4)), cursor)
            dur = wav_dur(wp)
            if start + dur > D - 0.1:
                notes.append("voiceover line %d runs past the end of the video, shorten it" % (i + 1))
            clips.append((start, wp))
            cursor = start + dur + 0.15
        if used:
            notes.append("voice engine: " + used)
    if not clips:
        shutil.copy(base_wav, os.path.join(tmp, "final.wav"))
        shutil.copy(os.path.join(tmp, "final.wav"), out_path)
        return notes
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", base_wav]
    for _, p in clips:
        cmd += ["-i", p]
    fc, labels = [], []
    for k, (start, _) in enumerate(clips, 1):
        ms = int(start * 1000)
        fc.append("[%d:a]aresample=%d,adelay=%d:all=1,volume=1.7[v%d]" % (k, SR, ms, k))
        labels.append("[v%d]" % k)
    fc.append(("".join(labels) + "amix=inputs=%d:normalize=0[voice]" % len(clips)) if len(clips) > 1 else (labels[0] + "anull[voice]"))
    fc.append("[voice]apad=whole_dur=%s[vfull]" % D)
    fc.append("[vfull]asplit[vs][vm]")
    fc.append("[0:a][vs]sidechaincompress=threshold=0.05:ratio=3:attack=15:release=400:makeup=1[duck]")
    fc.append("[duck][vm]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[out]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[out]", "-t", str(D), "-ar", str(SR), "-ac", "1", out_path]
    r = run(cmd)
    if r.returncode != 0:
        notes.append("voice mix failed: " + r.stderr.decode()[-200:])
        shutil.copy(base_wav, out_path)
    return notes


# ================================================================== main
def main():
    global _font_path
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("out")
    ap.add_argument("--audio", help="your own music file instead of the generated beat")
    ap.add_argument("--silent", action="store_true")
    ap.add_argument("--font")
    ap.add_argument("--preview", help="comma-separated seconds; writes PNGs and exits")
    a = ap.parse_args()
    _font_path = find_font(a.font)
    if not _font_path:
        print("warning: no bold condensed font found, using Pillow default (set --font)", file=sys.stderr)
    spec = json.load(open(a.spec))
    kind = spec.get("type", "versus")
    if kind not in TEMPLATES:
        sys.exit("Unknown type %r. Use one of: %s" % (kind, ", ".join(TEMPLATES)))
    set_accent(spec.get("accent", "yellow"))
    tpl = TEMPLATES[kind]
    D = float(spec.get("duration", tpl["duration"]))
    es = D - 2.6
    seed = int(spec.get("seed", zlib.crc32(spec.get("title", kind).encode()) % 100000))
    st = {"seed": seed}
    base = tpl["base"](spec, st)

    def frame(t):
        img = base.copy()
        d = ImageDraw.Draw(img)
        draw_header(d, t, spec, es)
        tpl["draw"](img, d, t, spec, D, es, st)
        draw_handle(d, spec)
        return img

    if a.preview:
        stem = os.path.splitext(a.out)[0]
        for ts in a.preview.split(","):
            p = "%s_t%s.png" % (stem, ts.strip())
            frame(float(ts)).save(p)
            print(p)
        return

    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found on PATH")
    notes = []
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "audio.wav")
        if a.silent:
            write_wav(wav, np.zeros(int(D * SR)))
        else:
            notes = build_audio(spec, tpl["events"](spec, D, es, st), D, tmp, wav, a.audio, spec.get("bpm"), seed)
        if spec.get("voiceover") and any("not spoken" in n for n in notes):
            vt = os.path.splitext(a.out)[0] + ".voiceover.txt"
            with open(vt, "w") as f:
                f.write("\n".join("%.1fs  %s" % (x.get("at", 0), x["text"]) for x in spec["voiceover"]) + "\n")
            notes.append("lines saved to " + vt)
        part = os.path.splitext(a.out)[0] + ".partial.mp4"
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
               "-r", str(FPS), "-i", "-", "-i", wav, "-t", str(D), "-c:v", "libx264", "-crf", "18",
               "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ac", "2",
               "-movflags", "+faststart", part]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            for i in range(int(round(D * FPS))):
                p.stdin.write(frame(i / FPS).tobytes())
            p.stdin.close()
        except BrokenPipeError:
            pass
        rc = p.wait()
        if rc != 0:
            if os.path.exists(part):
                os.remove(part)
            sys.exit("ffmpeg failed (%d)" % rc)
        os.replace(part, a.out)
    print(a.out)
    for n in notes:
        print("note:", n)


if __name__ == "__main__":
    main()
