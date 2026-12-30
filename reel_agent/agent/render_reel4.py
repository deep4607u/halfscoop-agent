#!/usr/bin/env python3
"""Three more halfscoop_3 templates, each a different look (needs render_reel.py, 2 and 3 alongside).
Usage: python3 render_reel4.py spec.json out.mp4 [--preview 2,6,12]
  quiz      question, three answers, countdown, then the right one lights up:
            "question":"...", "options":["A","B","C"], "answer":1, "why":"short reason"
  clock     a 24 hour dial, the hand sweeps round and each block of the day lights up:
            "blocks":[{"from":6,"to":7,"label":"WAKE + WATER"}, ...]  (hours 0 to 24, up to 5)
  calendar  a grid of days fills in one by one with a running counter:
            "days":30, "cols":6, "unit":"DAY"
"""
import math
import render_reel as rr
import render_reel3  # registers earlier templates and the voice wrapper
from render_reel import W, H, BG, PANEL, EDGE, DIM, WHITE, GRAY, ease, ease_back, mix, center_text, fit_text, \
    rrect, font, wrap

GREEN = (90, 220, 120)
RED = (240, 80, 80)
PAL = [rr.YEL, (60, 200, 255), (255, 120, 60), (170, 230, 60), (255, 90, 160)]




def _pw(points, x):
    """piecewise-linear lookup: points is a sorted list of [x, y]."""
    if x <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / max(x1 - x0, 1e-9)
    return points[-1][1]


def _pw_inv(points, y):
    return _pw([[b, a] for a, b in points], y)

# ------------------------------------------------------------------ quiz
def _qz(spec, es):
    opts = spec["options"][:3]
    ans = int(spec.get("answer", 0))
    if "t_opt0" in spec:  # voice-driven: options appear as they are read, answer lands on its line
        t_opt = [spec["t_opt0"] + 0.4 * i for i in range(len(opts))]
        return opts, ans, t_opt, spec["t_cd0"], spec["t_rev"]
    t_opt = [1.9 + 0.35 * i for i in range(len(opts))]
    t_cd0 = t_opt[-1] + 0.6
    t_rev = min(es - 3.0, t_cd0 + 3.6)
    return opts, ans, t_opt, t_cd0, t_rev


def quiz_draw(img, d, t, spec, D, es, st):
    opts, ans, t_opt, t_cd0, t_rev = _qz(spec, es)
    fade_all = ease((t - es) / 0.4)
    a = 1 - 0.55 * fade_all
    k = ease_back((t - 0.7) / 0.5)
    if k > 0:
        y0 = 520 + (1 - min(1, k)) * 80
        rrect(d, (40, y0, 1040, y0 + 330), 28, mix(BG, PANEL, a), mix(BG, rr.YEL, a), 5)
        q = spec["question"].upper()
        lines = wrap(d, q, 70, 880)[:3]
        yy = y0 + 165 - 40 * (len(lines) - 1)
        for ln in lines:
            d.text((540, yy), ln, font=font(70), fill=mix(BG, WHITE, a), anchor="mm")
            yy += 80
    for i, (o, at) in enumerate(zip(opts, t_opt)):
        kk = ease_back((t - at) / 0.45)
        if kk <= 0:
            continue
        y = 930 + i * 190
        dx = (1 - min(1, kk)) * 400
        rev = ease((t - t_rev) / 0.35)
        right = i == ans
        col = GREEN if (rev > 0 and right) else (RED if False else DIM)
        edge = mix(EDGE, GREEN, rev) if right else mix(EDGE, (40, 40, 50), rev * 0.8)
        fill = mix(PANEL, (24, 70, 40), rev) if right else mix(PANEL, BG, rev * 0.6)
        rrect(d, (40 + dx, y, 1040 + dx, y + 160), 22, mix(BG, fill, a), mix(BG, edge, a), 5 if right and rev > 0 else 3)
        cx, cy = 130 + dx, y + 80
        d.ellipse((cx - 44, cy - 44, cx + 44, cy + 44), fill=mix(BG, GREEN if (right and rev > 0.5) else rr.YEL, a))
        d.text((cx, cy + 2), "ABC"[i], font=font(60), fill=(14, 14, 20), anchor="mm")
        s = o.upper()
        d.text((210 + dx, cy + 2), s, font=font(fit_text(d, s, 64, 760)),
               fill=mix(BG, WHITE if (rev < 0.5 or right) else GRAY, a), anchor="lm")
        if right and rev > 0:
            d.text((1000 + dx, cy), "OK", font=font(60), fill=mix(BG, GREEN, a * rev), anchor="rm")
    if t_cd0 <= t < t_rev + 0.2:
        f = min(1.0, (t - t_cd0) / (t_rev - t_cd0))
        rrect(d, (40, 1530, 1040, 1566), 18, mix(BG, PANEL, a), None)
        rrect(d, (40, 1530, 40 + 1000 * (1 - f), 1566), 18, mix(BG, rr.YEL, a), None)
        left = max(0, math.ceil((t_rev - t) ))
        center_text(d, W // 2, 1630, "THINK... %d" % left, 56, GRAY, max_w=900)
    elif t >= t_rev:
        why = ease((t - t_rev - 0.3) / 0.4)
        if why > 0 and spec.get("why"):
            center_text(d, W // 2, 1560, spec["why"].upper(), 62, mix(BG, WHITE, a * why), max_w=960)


def quiz_events(spec, D, es, st):
    opts, ans, t_opt, t_cd0, t_rev = _qz(spec, es)
    ev = [("whoosh", 0.05), ("pop", 0.9), ("swap", es), ("done", t_rev + 0.1)]
    ev += [("pop", at) for at in t_opt]
    ev += [("tick", t_cd0 + 0.9 * i) for i in range(int((t_rev - t_cd0) / 0.9))]
    return ev


# ------------------------------------------------------------------ clock
def _ck4(spec, es):
    t0, t1 = 1.0, es - 1.2
    return t0, t1


def _clock_pts(spec, es):
    t0, t1 = _ck4(spec, es)
    return spec.get("anchors") or [[0, t0], [24, t1]]


def _ang(h):
    return math.radians(h / 24.0 * 360 - 90)


def clock_draw(img, d, t, spec, D, es, st):
    blocks = spec["blocks"][:5]
    t0, t1 = _ck4(spec, es)
    fade_all = ease((t - es) / 0.4)
    a = 1 - 0.55 * fade_all
    cx, cy, R = 540, 1010, 360
    k = ease_back((t - 0.6) / 0.6)
    if k <= 0:
        return
    r = R * min(1.0, k)
    d.ellipse((cx - r - 36, cy - r - 36, cx + r + 36, cy + r + 36), fill=mix(BG, PANEL, a), outline=mix(BG, EDGE, a), width=4)
    hour = max(0.0, min(24.0, _pw_inv(_clock_pts(spec, es), t)))
    for hh in range(24):
        ang = _ang(hh)
        big = hh % 6 == 0
        r0, r1 = (R - 46, R + 12) if big else (R - 14, R + 12)
        d.line((cx + r0 * math.cos(ang), cy + r0 * math.sin(ang), cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)),
               fill=mix(BG, GRAY if big else DIM, a), width=8 if big else 4)
        if big:
            lab = "%02d" % hh
            d.text((cx + (R + 64) * math.cos(ang), cy + (R + 64) * math.sin(ang)), lab, font=font(44),
                   fill=mix(BG, GRAY, a), anchor="mm")
    cur = None
    for i, b in enumerate(blocks):
        f, to = float(b["from"]), float(b["to"])
        if hour <= f:
            continue
        end = min(hour, to)
        col = PAL[i % len(PAL)]
        bbox = (cx - R + 22, cy - R + 22, cx + R - 22, cy + R - 22)
        d.arc(bbox, math.degrees(_ang(f)), math.degrees(_ang(end)), fill=mix(BG, col, a), width=46)
        if f <= hour <= to:
            cur = (b, col)
    ang = _ang(hour)
    d.line((cx, cy, cx + (R - 30) * math.cos(ang), cy + (R - 30) * math.sin(ang)), fill=mix(BG, WHITE, a), width=10)
    d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=mix(BG, WHITE, a))
    hh_, mm_ = int(hour), int((hour % 1) * 60)
    center_text(d, W // 2, 1530, "%02d:%02d" % (hh_, mm_), 110, WHITE, max_w=500)
    if cur:
        center_text(d, W // 2, 1690, cur[0]["label"].upper(), 66, cur[1], max_w=980)


def clock_events(spec, D, es, st):
    t0, t1 = _ck4(spec, es)
    ev = [("whoosh", 0.05), ("pop", 0.9), ("swap", es), ("done", t1)]
    pts = _clock_pts(spec, es)
    for b in spec["blocks"][:5]:
        ev.append(("pop", _pw(pts, float(b["from"])) + 0.05))
    ev += [("tick", _pw(pts, h)) for h in range(0, 24, 2)]
    return ev


# ------------------------------------------------------------------ calendar
def _cal(spec, es):
    n = int(spec.get("days", 30))
    t0, t1 = 0.9, es - 1.0
    # fills slowly at first, then faster
    if spec.get("cal_anchors"):
        pts = spec["cal_anchors"]
        return n, [_pw(pts, i) for i in range(n)]
    times = [t0 + (t1 - t0) * (i / max(n - 1, 1)) ** 0.8 for i in range(n)]
    return n, times


def calendar_draw(img, d, t, spec, D, es, st):
    n, times = _cal(spec, es)
    cols = int(spec.get("cols", 6))
    rows = math.ceil(n / cols)
    unit = spec.get("unit", "DAY").upper()
    fade_all = ease((t - es) / 0.4)
    a = 1 - 0.55 * fade_all
    gap = 14
    cell = (1000 - gap * (cols - 1)) / cols
    y0 = 540
    done = 0
    for i in range(n):
        r_, c_ = divmod(i, cols)
        x = 40 + c_ * (cell + gap)
        y = y0 + r_ * (cell + gap)
        kk = ease_back((t - times[i]) / 0.3)
        lit = kk > 0
        col = PAL[(i // 7) % len(PAL)] if i != n - 1 else rr.YEL
        rrect(d, (x, y, x + cell, y + cell), 16, mix(BG, PANEL, a), mix(BG, EDGE, a), 2)
        if lit:
            s = 0.55 + 0.45 * min(1.0, kk)
            m = cell * (1 - s) / 2
            rrect(d, (x + m, y + m, x + cell - m, y + cell - m), 14, mix(BG, col, a), None)
            d.text((x + cell / 2, y + cell / 2 + 2), str(i + 1), font=font(int(cell * 0.42 * s + 8)),
                   fill=(14, 14, 20), anchor="mm")
            if kk >= 1:
                done = i + 1
    yb = y0 + rows * (cell + gap) + 70
    center_text(d, W // 2, yb - 30, "%s %d" % (unit, done) if done else unit + " 0", 130, WHITE, max_w=900)
    if spec.get("goal"):
        center_text(d, W // 2, yb + 175, spec["goal"].upper(), 60, rr.YEL, max_w=960)


def calendar_events(spec, D, es, st):
    n, times = _cal(spec, es)
    ev = [("whoosh", 0.05), ("swap", es), ("done", times[-1] + 0.4)]
    ev += [("tick", tt) for i, tt in enumerate(times) if i % 2 == 0]
    ev += [("pop", times[i]) for i in range(6, n, 7)]
    return ev


rr.TEMPLATES.update({
    "quiz": dict(base=render_reel3._base, draw=quiz_draw, events=quiz_events, duration=14),
    "clock": dict(base=render_reel3._base, draw=clock_draw, events=clock_events, duration=14),
    "calendar": dict(base=render_reel3._base, draw=calendar_draw, events=calendar_events, duration=14),
})

if __name__ == "__main__":
    rr.main()
