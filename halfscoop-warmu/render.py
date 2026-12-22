#!/usr/bin/env python3
"""Render fitness warmup animation"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 44100
BG = (8, 11, 20)
WHITE = (245, 245, 245)
YELL = (255, 184, 28)
RED = (226, 58, 58)
PANEL = (16, 22, 38)
YELL = (255, 184, 28)

try:
    FONT = ImageFont.truetype("arialbd.ttf", 96)
    FONT_S = ImageFont.truetype("arialbd.ttf", 48)
    FONT_S2 = ImageFont.truetype("arialbd.ttf", 32)
except:
    FONT = ImageFont.load_default()
    FONT_S = ImageFont.load_default()
    FONT_S2 = ImageFont.load_default()

def ease(x):
    x = max(0, min(1, x))
    return 1 - (1 - x) ** 3

def render_frame(t):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    fadeIn = min(1, t / 1.0)
    time = min(t, 13)

    # Headline
    if time < 10.0:
        headline = "SKIP THE WARM-UP?"
    else:
        headline = "WARM UP FIRST. LIFT MORE."

    d.text((540, 200), headline, font=FONT, fill=YELL, anchor="ma", opacity=int(255 * fadeIn))
    d.text((540, 280), "WATCH WHAT HAPPENS.", font=FONT_S, fill=YELL, anchor="ma", opacity=int(255 * fadeIn))
    d.text((540, 360), "REPS TRACKER", font=FONT_S2, fill=WHITE, anchor="ma", opacity=int(255 * fadeIn))

    topY = 450
    boxSize = 80
    gap = 20

    d.text((120, topY - 30), "NO WARM-UP", font=FONT_S2, fill=(136, 136, 136))
    d.text((660, topY - 30), "WARM-UP", font=FONT_S2, fill=(136, 136, 136))

    # NO WARM-UP boxes (top row)
    for j in range(5):
        boxX = 120 + j * (boxSize + gap)
        boxColor = WHITE
        if time > 0.3:
            boxNum = int((time - 0.3) / 1.4)
            if j < boxNum:
                if j == 3 and time > 4.4:
                    boxColor = RED
                else:
                    boxColor = YELL

        d.rectangle([boxX, topY, boxX + boxSize, topY + boxSize], fill=boxColor, outline=None)

        if j == 3 and 4.4 < time < 4.8:
            failShade = math.sin((time - 4.4) * 15) * 0.5 + 0.5
            d.text((boxX + boxSize/2, topY + boxSize/2 + 10), "X", font=ImageFont.truetype("arialbd.ttf", 48), fill=(int(255 * failShade),)*3, anchor="mm")

    # WARM-UP boxes (bottom row) - appears after 10s
    if time >= 10.0:
        warmupDone = min(5, int((time - 10.3) / 1.4) + 1)
        for j in range(5):
            boxX = 660 + j * (boxSize + gap)
            if j < warmupDone:
                d.rectangle([boxX, topY, boxX + boxSize, topY + boxSize], fill=YELL)
            else:
                d.rectangle([boxX, topY, boxX + boxSize, topY + boxSize], fill=(WHITE[0], WHITE[1], WHITE[2], 77))

    # Lifter positions
    isFailed = time > 4.4
    barY = 1000 + 50 + math.sin(time * 2) * 20
    lift = 0.3 if isFailed else 1

    # NO WARM-UP LIFTER (left side)
    d.ellipse([320 - 15, barY - 35 - 15, 320 + 15, barY - 35 + 15], fill=(int(YELL[0]*lift), int(YELL[1]*lift), int(YELL[2]*lift)))
    # Body
    d.line([320, barY - 20, 320, barY + 60], fill=YELL, width=4)
    # Arms
    d.line([270, barY, 400, barY + 10], fill=YELL, width=4)
    d.line([370, barY, 240, barY + 10], fill=RED if isFailed else YELL, width=4)
    # Legs
    d.line([295, barY + 80, 295, barY + 120], fill=YELL, width=4)
    d.line([345, barY + 80, 345, barY + 120], fill=YELL, width=4)
    # Bench
    d.rectangle([240, barY + 140, 240 + 80, barY + 144], fill=PANEL)

    # Bar
    d.rectangle([260, barY + 6, 460, barY + 18], fill=PANEL)
    d.rectangle([260, barY + 6, 300, barY + 18], fill=RED if isFailed else YELL)
    d.rectangle([300, barY + 6, 340, barY + 18], fill=RED if isFailed else YELL)
    d.rectangle([340, barY + 6, 380, barY + 18], fill=RED if isFailed else YELL)
    d.rectangle([380, barY + 6, 420, barY + 18], fill=RED if isFailed else WHITE)
    d.rectangle([420, barY + 6, 460, barY + 18], fill=WHITE)

    # Night skyline
    for k in range(15):
        bx = (k * 70 + time * 50) % 1200 - 50
        by = 800 + (k % 3) * 300
        bw = 60 + (k % 4) * 30
        bh = 120 + (k % 5) * 40
        d.rectangle([bx, by, bx + bw, by + bh], fill=(85, 85, 119))

    d.rectangle([0, 1150, 1080, 1230], fill=BG)

    return img

def main():
    import os
    import subprocess

    FRAME_COUNT = FPS * 13
    OUTPUT_DIR = 'frames'
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f'Rendering {FRAME_COUNT} frames...')
    for i in range(FRAME_COUNT):
        t = i / FPS
        img = render_frame(t)
        img.save(f'{OUTPUT_DIR}/frame_{i:03d}.png')
        if (i + 1) % 30 == 0:
            print(f'Rendered {i + 1}/{FRAME_COUNT}')

    print('Encoding to MP4...')
    subprocess.run([
        'ffmpeg', '-y', '-framerate', str(FPS),
        '-i', f'{OUTPUT_DIR}/frame_%03d.png',
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'veryfast',
        'out.mp4'
    ], check=True)

    print('Done!')

if __name__ == '__main__':
    main()