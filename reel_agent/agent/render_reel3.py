#!/usr/bin/env python3
"""More halfscoop_3 reel templates (needs render_reel.py and render_reel2.py in the same folder).
Usage: python3 render_reel3.py spec.json out.mp4 [--preview 2,6,12]
  poll       two options face off, vote bars fill:  "left":{"name","pct"}, "right":{"name","pct"}  (pct example or real)
  ladder     levels climb from the bottom:          "items":[{"name":"BEGINNER","text":"..."}, ...]  (3 to 5)
  barbell    plates load onto a bar, total counts:  "bar":20, "plates":[20,10,5,2.5] (kg per side, heaviest first)
  checklist  boxes tick one by one:                 "items":["Water bottle", ...]  (3 to 6)
"""
import math
from PIL import Image
import render_reel as rr
import render_reel2  # registers its templates and the voice fallback
from render_reel import W, H, BG, PANEL, EDGE, DIM, WHITE, RED, GRAY, ease, ease_back, mix, center_text, fit_text, \
    rrect, font, wrap

LIME = (170, 230, 60)


def _base(spec, st):
    return Image.new("RGB", (W, H), BG)


# ------------------------------------------------------------------ poll
def poll_draw(img, d, t, spec, D, es, st):
    L, R = spec["left"], spec["right"]
    fade_all = ease((t - es) / 0.4)
    a = 1 - 0.55 * fade_all
    top, bot = 540, 1560
    reveal = 4.5  # votes start to fill
    for side, o in ((0, L), (1, R)):
        k = ease_back((t - (0.7 + 0.25 * side)) / 0.5)
        if k <= 0:
            continue
        x0 = 40 + side * 520
        x1 = x0 + 480
        dx = (-1 if side == 0 else 1) * (1 - min(1, k)) * 300
        col = rr.YEL if side == 0 else (60, 200, 255)
        rrect(d, (x0 + dx, top, x1 + dx, bot), 26, mix(BG, PANEL, a), mix(BG, col, a), 5)
        nm = o["name"].upper()
        sz = fit_text(d, nm, 88, 430)
        d.text(((x0 + x1) / 2 + dx, top + 90), nm, font=font(sz), fill=mix(BG, WHITE, a), anchor="mm")
        p = ease((t - reveal) / 2.2)
        if o.get("pct") is None:  # no real numbers: comment vote, no invented percentages
            pulse = 0.5 + 0.5 * math.sin(t * 5 + side * 3.1)
            d.text(((x0 + x1) / 2 + dx, top + 230), "?", font=font(190), fill=mix(BG, col, a), anchor="mm")
            d.text(((x0 + x1) / 2 + dx, (top + bot) / 2 + 90), "COMMENT", font=font(70), fill=mix(BG, col, a * (0.55 + 0.45 * pulse)), anchor="mm")
            d.text(((x0 + x1) / 2 + dx, (top + bot) / 2 + 170), nm if len(nm) < 9 else "YOURS", font=font(70), fill=mix(BG, col, a * (0.55 + 0.45 * pulse)), anchor="mm")
            continue
        pct = float(o["pct"])
        bar_bot, bar_max = bot - 40, bot - top - 340
        bh = bar_max * pct / 100.0 * p
        d.rounded_rectangle((x0 + 60 + dx, bar_bot - bh, x1 - 60 + dx, bar_bot), radius=18, fill=mix(BG, col, a))
        d.text(((x0 + x1) / 2 + dx, top + 230), "%d%%" % round(pct * p), font=font(130), fill=mix(BG, col, a), anchor="mm")
    vk = ease_back((t - 1.3) / 0.4)
    if vk > 0:
        r = 62 * vk
        d.ellipse((540 - r, 1050 - r, 540 + r, 1050 + r), fill=BG, outline=GRAY, width=4)
        d.text((540, 1052), "VS", font=font(64), fill=WHITE, anchor="mm")


def poll_events(spec, D, es, st):
    return [("whoosh", 0.05), ("rep", 0.9), ("rep2", 1.15), ("pop", 1.4), ("done", 6.0), ("swap", es)] + \
           [("tick", 4.5 + 0.35 * i) for i in range(6)]


# ------------------------------------------------------------------ ladder
def _lad_times(spec, es):
    items = spec["items"][:5]
    step = min(float(spec.get('step', 1.9)), (es - 1.4 - 0.9) / max(len(items), 1))
    return items, [0.9 + i * step for i in range(len(items))]


def ladder_draw(img, d, t, spec, D, es, st):
    items, times = _lad_times(spec, es)
    n = len(items)
    row_h, gap, bottom = 190, 26, 1620
    fade_all = ease((t - es) / 0.4)
    for i, (it, at) in enumerate(zip(items, times)):
        k = ease((t - at) / 0.45)
        if k <= 0:
            continue
        y1 = bottom - i * (row_h + gap)
        y0 = y1 - row_h
        wid = 480 + (1000 - 480) * i / max(n - 1, 1)
        top_row = i == n - 1
        col = rr.YEL if top_row else mix(BG, WHITE, 0.5)
        a = k * (1 - 0.5 * fade_all)
        x0 = 540 - wid / 2
        rrect(d, (x0, y0 + (1 - k) * 60, x0 + wid, y1 + (1 - k) * 60), 20, mix(BG, PANEL, a), mix(BG, col, a), 5)
        d.text((x0 + 40, y0 + 52 + (1 - k) * 60), str(i + 1), font=font(76), fill=mix(BG, col, a), anchor="lm")
        nm = it["name"].upper()
        d.text((x0 + 120, y0 + 52 + (1 - k) * 60), nm, font=font(fit_text(d, nm, 64, wid - 160)),
               fill=mix(BG, WHITE, a), anchor="lm")
        tx = it.get("text", "").upper()
        d.text((x0 + 120, y0 + 134 + (1 - k) * 60), tx, font=font(fit_text(d, tx, 44, wid - 160)),
               fill=mix(BG, GRAY if not top_row else rr.YEL, a), anchor="lm")


def ladder_events(spec, D, es, st):
    items, times = _lad_times(spec, es)
    ev = [("whoosh", 0.05), ("swap", es)]
    for i, at in enumerate(times):
        ev.append(("rep2", at))
        ev.append(("pop", at + 0.15))
    ev.append(("done", times[-1] + 0.4))
    return ev


# ------------------------------------------------------------------ barbell plates
PLATE = {25: ((220, 50, 50), 400), 20: ((50, 100, 220), 400), 15: ((240, 200, 40), 340), 10: ((60, 180, 90), 280),
         5: ((235, 235, 235), 220), 2.5: ((70, 70, 80), 170), 1.25: ((190, 190, 200), 140)}


def _bb(spec, es):
    plates = spec["plates"][:7]
    step = min(float(spec.get('step', 1.5)), (es - 1.5 - 0.9) / max(len(plates), 1))
    return plates, [1.0 + i * step for i in range(len(plates))], float(spec.get("bar", 20))


def barbell_draw(img, d, t, spec, D, es, st):
    plates, times, bar = _bb(spec, es)
    fade_all = ease((t - es) / 0.4)
    cy = 1250
    d.rounded_rectangle((20, cy - 14, 1060, cy + 14), radius=8, fill=mix(BG, (160, 164, 176), 1 - 0.4 * fade_all))
    d.rectangle((470, cy - 30, 610, cy + 30), fill=mix(BG, (110, 114, 126), 1 - 0.4 * fade_all))
    # stack positions from the collar outwards
    x_left = 470
    x_right = 610
    wdt = 56
    for i, (pw, at) in enumerate(zip(plates, times)):
        col, h = PLATE.get(pw, ((150, 150, 160), 200))
        k = ease((t - at) / 0.4)
        if k <= 0:
            x_left -= wdt + 6
            x_right += wdt + 6
            continue
        fy = (1 - k) * -320
        a = 1 - 0.4 * fade_all
        for xl, xr in ((x_left - wdt, x_left), (x_right, x_right + wdt)):
            d.rounded_rectangle((xl, cy - h / 2 + fy, xr, cy + h / 2 + fy), radius=10, fill=mix(BG, col, a),
                                outline=mix(BG, (14, 14, 20), a), width=3)
        lab = ("%g" % pw)
        d.text(((x_left - wdt / 2), cy + fy + (h / 2) + 44), lab, font=font(40), fill=mix(BG, WHITE, a), anchor="mm")
        d.text(((x_right + wdt / 2), cy + fy + (h / 2) + 44), lab, font=font(40), fill=mix(BG, WHITE, a), anchor="mm")
        x_left -= wdt + 6
        x_right += wdt + 6
    tot = bar + 2 * sum(pw for pw, at in zip(plates, times) if t >= at + 0.2)
    center_text(d, W // 2, 560, "%g KG" % tot, 230, rr.YEL if t > times[-1] + 0.2 else WHITE, max_w=900)
    center_text(d, W // 2, 830, "BAR %g KG + PLATES" % bar, 52, GRAY, max_w=900)
    center_text(d, W // 2, 1660, "PLATES SHOWN PER SIDE", 44, GRAY, max_w=900)


def barbell_events(spec, D, es, st):
    plates, times, bar = _bb(spec, es)
    return [("whoosh", 0.05), ("swap", es)] + [("rep", at + 0.3) for at in times] + [("done", times[-1] + 0.5)]


# ------------------------------------------------------------------ checklist
def _ck(spec, es):
    items = spec["items"][:6]
    step = min(float(spec.get('step', 1.5)), (es - 1.5 - 0.8) / max(len(items), 1))
    return items, [0.8 + i * step for i in range(len(items))]


def checklist_draw(img, d, t, spec, D, es, st):
    items, times = _ck(spec, es)
    n = len(items)
    row_h, gap, y0 = 150, 22, 520
    fade_all = ease((t - es) / 0.4)
    done = 0
    for i, (tx, at) in enumerate(zip(items, times)):
        y = y0 + i * (row_h + gap)
        kk = ease((t - at) / 0.35)
        ck = ease((t - at - 0.3) / 0.35)
        a = 1 - 0.5 * fade_all
        rrect(d, (40, y, 1040, y + row_h), 20, mix(BG, PANEL, a), mix(BG, EDGE, a), 2)
        bx0, by0 = 80, y + 32
        d.rounded_rectangle((bx0, by0, bx0 + 86, by0 + 86), radius=14, outline=mix(BG, rr.YEL if ck > 0 else DIM, a),
                            width=6, fill=mix(BG, rr.YEL, a * ck) if ck > 0 else None)
        if ck > 0:
            p1 = min(1.0, ck * 2)
            p2 = max(0.0, ck * 2 - 1)
            ax, ay, mx, my, ex, ey = bx0 + 18, by0 + 46, bx0 + 38, by0 + 64, bx0 + 70, by0 + 22
            d.line((ax, ay, ax + (mx - ax) * p1, ay + (my - ay) * p1), fill=(14, 14, 20), width=12)
            if p2 > 0:
                d.line((mx, my, mx + (ex - mx) * p2, my + (ey - my) * p2), fill=(14, 14, 20), width=12)
            done += 1 if ck >= 1 else 0
        s = tx.upper()
        d.text((210, y + row_h / 2 + 2), s, font=font(fit_text(d, s, 66, 780)),
               fill=mix(BG, WHITE if ck < 1 else GRAY, a), anchor="lm")
    by = y0 + n * (row_h + gap) + 20
    rrect(d, (40, by, 1040, by + 36), 18, mix(BG, PANEL, 1 - 0.5 * fade_all), None)
    frac = done / max(n, 1)
    if frac > 0:
        rrect(d, (40, by, 40 + 1000 * frac, by + 36), 18, mix(BG, rr.YEL, 1 - 0.5 * fade_all), None)
    center_text(d, W // 2, by + 60, "%d / %d READY" % (done, n), 56, WHITE if done < n else rr.YEL, max_w=900)


def checklist_events(spec, D, es, st):
    items, times = _ck(spec, es)
    ev = [("whoosh", 0.05), ("swap", es)] + [("pop", at + 0.35) for at in times]
    return ev + [("done", times[-1] + 0.7)]


rr.TEMPLATES.update({
    "poll": dict(base=_base, draw=poll_draw, events=poll_events, duration=14),
    "ladder": dict(base=_base, draw=ladder_draw, events=ladder_events, duration=14),
    "barbell": dict(base=_base, draw=barbell_draw, events=barbell_events, duration=14),
    "checklist": dict(base=_base, draw=checklist_draw, events=checklist_events, duration=14),
})

if __name__ == "__main__":
    rr.main()
