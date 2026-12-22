# HalfScoop Reels — Design System (STYLE.md)

Derived from frame-by-frame analysis of reference videos:
- `short_rest_vs_enough_rest.mp4` (13s, timer/template)
- `halfscoop-warmu/out.mp4` (13s, warmup vs no-warmup/versus)
- `test_output.mp4` (18s, versus template)

All 1080×1920 @ 30 fps.

---

## Palette

| Role | Hex | RGB | Usage |
|------|-----|-----|-------|
| **bg_deep** | `#001020` | 0,16,32 | Page background (90%+) |
| **bg_card** | `#0f1526` | 15,21,38 | Card/panel backgrounds |
| **bg_card_dark** | `#070a13` | 7,10,19 | Darker card areas |
| **accent_cyan** | `#00ccc0` | 0,204,192 | Primary accent (timer, highlights) |
| **accent_cyan_bright** | `#06c9c0` | 6,201,192 | Hover/active cyan |
| **accent_gold** | `#feb61b` | 254,182,27 | Gold accent (versus, titles) |
| **accent_gold_dim** | `#d69f26` | 214,159,38 | Dimmed gold |
| **text_white** | `#f4f4f4` | 244,244,244 | Primary text |
| **text_muted** | `#d9dbe1` | 217,219,225 | Secondary text |
| **text_dark** | `#171721` | 23,23,33 | On-gold text |
| **card_border** | `#3f4055` | 63,64,85 | Card borders |
| **grey_mid** | `#535375` | 83,83,117 | Disabled/muted elements |
| **red_fail** | `#e03030` | 224,48,48 | FAILED tag |
| **green_done** | `#46acac` | 70,172,172 | DONE/success |

**Accent rotation** (per video, never repeat consecutively):
`cyan → gold → lime → pink → orange → cyan...`

---

## Typography

| Element | Font | Size (px) | Weight | Color | Position |
|---------|------|-----------|--------|-------|----------|
| **Main Title** | Anton/InstrumentSans-Bold | 96 | Bold | `accent_gold` | y=150-190, centered (cx=540) |
| **Subtitle** | Anton/InstrumentSans-Bold | 58 | Bold | `text_muted` | y=250-290, centered |
| **Card Label** | Anton/InstrumentSans-Bold | 42 | Bold | `text_white` / `accent_gold` | y=card_y0+34, centered |
| **HUD Rep Text** | Anton/InstrumentSans-Bold | 24 | Regular | `text_muted` | y=672, left-aligned |
| **CTA / End Text** | Anton/InstrumentSans-Bold | 98 | Bold | `text_white` / `accent_gold` | y=250 / 358, centered |
| **Tag (DONE/FAILED)** | Anton/InstrumentSans-Bold | 26-28 | Bold | On-tag-bg | Top-right of card |

**Font stack**: Anton-Regular.ttf → InstrumentSans-Bold.ttf → Arial Bold

---

## Layout & Safe Zones

```
1080×1920 canvas (portrait)
├── Safe zone: inset 40px all sides (1000×1840)
├── Title zone: y=0-200 (full width)
├── Subtitle zone: y=200-300 (full width)
├── Card A (top): y=720-1130, x=40-1040 (rounded rect r=36)
│   ├── Floor line: y=1100
│   ├── HUD: y=460-700 (shared)
│   └── Content: centered in card
├── Card B (bottom): y=1150-1560, x=40-1040 (rounded rect r=36)
│   ├── Floor line: y=1530
│   └── Content: centered in card
├── Bottom CTA zone: y=1600-1920
└── Watermark: @halfscoop_3, bottom-right, 20px from edges, 28px, `text_muted` @ 60% opacity
```

**Card dimensions**: 1000×410 each, gap 20px between cards.
**HUD panel**: 980×240 at x=50, y=460, rounded r=26, bg=`bg_card_dark`, border=`card_border`.

---

## Animation Timings & Easing

**Global easing**: `ease(t) = t²(3-2t)` (smoothstep)

| Element | Timing | Details |
|---------|--------|---------|
| **Title fade-in** | 0-2.0s | `ease(t/2)` |
| **Subtitle fade-in** | 1.0-4.0s | `ease((t-1)/3)` |
| **Card content slide** | 0-3.0s | Cards slide in from left (x offset 0→100) |
| **Rep animation (versus)** | Per keyframes | Bad: fails at 9.4s, Good: finishes at 8.2s |
| **Timer ring** | Continuous | 360° over duration, ticks at each point |
| **Myth card flip** | 0.8s | Shake 0.5s → flip 0.3s |
| **Tag pop (DONE/FAILED)** | 0.4s | Scale 1.0→1.25→1.0 with `ease` + cosine wobble |
| **End text slide-up** | T_END_TEXT → +0.5s | y offset 18→0 |
| **CTA fade-in** | duration-2.0s → end | `ease((t-(dur-2))/2)` |

**Keyframe structure (versus template)**:
```
Bad lifter (A):  0.0-1.2 hold → 8 reps (1.6s each: 0.6 down, 0.1 hold, 1.0 up) → fail at 9.4s → shake
Good lifter (B): 0.0-1.2 hold → 8 reps (1.6s each) → finish at 8.2s → gold glow
```

---

## Audio Spec

| Parameter | Value |
|-----------|-------|
| **Sample rate** | 44.1 kHz |
| **Channels** | Mono (1) |
| **Codec** | AAC-LC @ 64 kbps |
| **Target loudness** | -18 dB RMS (mean), -14 LUFS integrated |
| **True peak** | ≤ -1 dBTP |
| **Duration** | 13-15 seconds |
| **Voiceover** | 2-3 lines, first at 0.4-0.8s, last starts ≥ duration-2.6s |
| **SFX** | Whoosh (transitions), thud (reps), ding (done), buzz (fail), card flip |

---

## Template Specifications

### 1. `warmup_ab` (Versus: Warmup vs No Warmup)
- **Structure**: Two cards, side-by-side comparison
- **Left card**: "NO WARMUP" / "BAD FORM" — lifter struggles, fails
- **Right card**: "WARMUP DONE" / "GOOD FORM" — lifter completes smoothly
- **HUD**: Rep counter (8 reps), DONE/FAILED tags
- **Duration**: 13-15s
- **Accent**: gold (right), white→grey (left)

### 2. `timer` (Countdown Ring)
- **Structure**: Single large ring (centered), 3 cue points
- **Ring**: `accent_cyan`, 360° over duration
- **Points**: Text cues at 33%, 66%, 100%
- **Duration**: 13s
- **Accent**: cyan/lime

### 3. `myth_fact` (Myth → Fact Flip)
- **Structure**: 1-3 cards, each: MYTH (shake) → FLIP → FACT
- **Animation**: Shake 0.5s @ 38Hz → flip 0.3s
- **Duration**: 13s (3 pairs = ~4s each)
- **Accent**: cyan/pink

### 4. `listicle` (Numbered Tips)
- **Structure**: 3 cards stacked vertically, numbered 1-3
- **Animation**: Staggered slide-in (0.2s delay each)
- **Duration**: 13s
- **Accent**: pink/orange

---

## JSON Script Schema (for make-reel)

```json
{
  "template": "warmup_ab|timer|myth_fact|listicle",
  "topic": "Short descriptive topic",
  "hook": "First-frame hook text (≤24 chars)",
  "accent": "cyan|gold|lime|pink|orange",
  "intro": "slide|zoom|drop|typewriter",
  "seed": 12345,
  "bpm": 100,
  "duration": 13,
  "items": [
    // warmup_ab: { "bad_label": "...", "good_label": "...", "bad_cue": "...", "good_cue": "..." }
    // timer:     { "text": "..." } × 3
    // myth_fact: { "myth": "...", "fact": "..." } × 1-3
    // listicle:  { "text": "..." } × 3
  ],
  "voiceover": [
    { "at": 0.5, "text": "..." },
    { "at": 4.5, "text": "..." },
    { "at": 9.0, "text": "..." }
  ],
  "watermark": "@halfscoop_3"
}
```

---

## Reel-QA Checklist (automated)

| Check | Tool | Pass Criteria |
|-------|------|---------------|
| Resolution | `ffprobe` | 1080×1920 exactly |
| Frame rate | `ffprobe` | 30 fps exactly |
| Duration | `ffprobe` | 13.0-15.0s |
| Audio RMS | `ffmpeg volumedetect` | -20 to -16 dB |
| Audio peak | `ffmpeg volumedetect` | ≤ -1 dB |
| Watermark present | Template check | `@halfscoop_3` in bottom-right |
| No clipped text | Contact sheet visual | All text within safe zones |
| Contact sheet match | Frame diff vs reference | <5% pixel diff on key frames |
| Determinism | Re-render + PSNR | >45 dB |

**Fail → re-render automatically** with adjusted params.