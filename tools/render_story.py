#!/usr/bin/env python3
"""Flat 2D story renderer for 'Progressive Overload > Muscle Confusion'
Uses helpers from render_reel.py (imported as rr).
Usage:
    python3 render_story.py output.mp4 [--preview 30,270,510]
"""
import sys, os, math, random, subprocess, wave, tempfile, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "halfscoop-reels", "tools"))
import render_reel as rr
from PIL import Image, ImageDraw, ImageFont
import numpy as np

# Use render_reel's dimensions and fonts
W, H = rr.W, rr.H
FPS = rr.FPS
DURATION = 18
N_FRAMES = FPS * DURATION

# Colors - using render_reel's palette
BG = rr.PANEL  # (16, 22, 38) - flat dark navy
WHITE = rr.ACCENTS["white"]
YELLOW = rr.ACCENTS["yellow"]
BLUE = rr.ACCENTS["blue"]
RED = rr.ACCENTS["red"]
GREEN = rr.ACCENTS["lime"]
CYAN = rr.ACCENTS["cyan"]
ORANGE = rr.ACCENTS["orange"]

# Load fonts from render_reel
rr.load_fonts()
FONT_BIG = rr.FONT_BIG
FONT_MED = rr.FONT_MED
FONT_SMALL = rr.FONT_SMALL

def ease_out_cubic(x):
    x = max(0, min(1, x))
    return 1 - (1 - x) ** 3

# ---- Helpers based on render_reel patterns ----

def center_text(d, text, y, font, color, max_w=960, line_spacing=1.2):
    """Draw text centered horizontally, wrapping to fit max_w.
    Returns (actual_width, actual_height) of the drawn text block."""
    # Wrap text to fit max_w
    words = text.split(" ")
    lines = []
    current = ""
    for w in words:
        test = current + (" " if current else "") + w
        bbox = font.getbbox(test)
        w_px = bbox[2] - bbox[0]
        if w_px <= max_w:
            current = test
        else:
            if current:
                lines.append(current)
            current = w
    if current:
        lines.append(current)

    # Draw each line
    line_h = font.getbbox("Ay")[3] - font.getbbox("Ay")[1]
    total_h = int(line_h * line_spacing * len(lines))
    start_y = y - total_h // 2
    max_line_w = 0
    for i, line in enumerate(lines):
        bbox = font.getbbox(line)
        line_w = bbox[2] - bbox[0]
        max_line_w = max(max_line_w, line_w)
        x = W // 2 - line_w // 2
        ly = start_y + int(i * line_h * line_spacing)
        d.text((x, ly), line, font=font, fill=color)
    return max_line_w, total_h

def draw_handle(d, text, y, font, color, max_w=960):
    """Draw caption text in lower third, centered, wrapped."""
    return center_text(d, text, y, font, color, max_w=max_w)

def check_text_margins(img, margin=24, threshold=200):
    """Check if any bright pixel (text) touches left/right margins.
    Returns (left_violation, right_violation, details)."""
    arr = np.array(img.convert("RGB"))
    # Bright pixels = likely text (R+G+B > threshold*3)
    bright = (arr[:, :, 0] + arr[:, :, 1] + arr[:, :, 2]) > threshold * 3
    left_zone = bright[:, :margin]
    right_zone = bright[:, -margin:]
    left_hits = int(left_zone.sum())
    right_hits = int(right_zone.sum())
    return left_hits > 0, right_hits > 0, {"left": left_hits, "right": right_hits}

def draw_barbell(d, cx, cy, bar_width, plate_count, bar_color=WHITE, plate_color=YELLOW):
    """Draw barbell: one bar + separate non-overlapping plates."""
    half_w = bar_width // 2
    # Bar
    d.line([(cx - half_w, cy), (cx + half_w, cy)], fill=bar_color, width=12)
    # Plates - separate, not overlapping
    plate_r = 36
    gap = 12
    for i in range(plate_count):
        # Left side
        x_left = cx - half_w + gap + plate_r + i * (plate_r * 2 + gap)
        d.ellipse([x_left - plate_r, cy - plate_r, x_left + plate_r, cy + plate_r],
                  fill=plate_color, outline=WHITE, width=4)
        # Right side
        x_right = cx + half_w - gap - plate_r - i * (plate_r * 2 + gap)
        d.ellipse([x_right - plate_r, cy - plate_r, x_right + plate_r, cy + plate_r],
                  fill=plate_color, outline=WHITE, width=4)

def draw_stick_figure(d, cx, cy, height=500, arm_angle=0, leg_angle=0, body_lean=0,
                      color=WHITE, thickness=20):
    """Draw stick figure at least 500px tall, centered at (cx, cy)."""
    # Proportions for 500px total height
    head_r = int(height * 0.09)   # ~45
    body_len = int(height * 0.26) # ~130
    arm_len = int(height * 0.18)  # ~90
    leg_len = int(height * 0.22)  # ~110
    shoulder_w = int(height * 0.07) # ~35
    hip_w = int(height * 0.07)      # ~35

    # Head center is at cy - height/2 + head_r
    head_cy = cy - height // 2 + head_r
    # Head
    d.ellipse([cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r],
              outline=color, width=thickness)

    # Body
    body_top = head_cy + head_r
    body_bot = body_top + body_len
    lean_x = int(body_lean * shoulder_w)
    d.line([(cx + lean_x, body_top), (cx + lean_x, body_bot)], fill=color, width=thickness)

    # Arms from shoulders
    shoulder_y = body_top + int(body_len * 0.15)
    left_ax = cx + lean_x - int(arm_len * math.cos(arm_angle))
    left_ay = shoulder_y + int(arm_len * math.sin(arm_angle))
    right_ax = cx + lean_x + int(arm_len * math.cos(arm_angle))
    right_ay = shoulder_y + int(arm_len * math.sin(arm_angle))
    d.line([(cx + lean_x, shoulder_y), (left_ax, left_ay)], fill=color, width=thickness)
    d.line([(cx + lean_x, shoulder_y), (right_ax, right_ay)], fill=color, width=thickness)

    # Legs from hips
    hip_y = body_bot
    left_lx = cx + lean_x - hip_w - int(leg_len * math.sin(leg_angle))
    left_ly = hip_y + int(leg_len * math.cos(leg_angle))
    right_lx = cx + lean_x + hip_w + int(leg_len * math.sin(leg_angle))
    right_ly = hip_y + int(leg_len * math.cos(leg_angle))
    d.line([(cx + lean_x - hip_w, hip_y), (left_lx, left_ly)], fill=color, width=thickness)
    d.line([(cx + lean_x + hip_w, hip_y), (right_lx, right_ly)], fill=color, width=thickness)

    return left_ax, left_ay  # return hand position for barbell

# ---- Scenes ----

def scene1_hook(d, t, progress):
    """0-3s: Hook - You don't need 50 exercises"""
    d.rectangle([0, 0, W, H], fill=BG)

    # Headline at y=150
    center_text(d, "You don't need 50 exercises", 150, FONT_BIG, YELLOW)

    # Figure lifting - centered, 500px tall
    fig_progress = ease_out_cubic(progress)
    arm_ang = -0.6 * fig_progress
    hand_x, hand_y = draw_stick_figure(d, W//2, 750, height=520,
                                        arm_angle=arm_ang, color=WHITE)

    # Dumbbell in hand
    draw_barbell(d, hand_x, hand_y, 120, 1, bar_color=WHITE, plate_color=YELLOW)

    # Caption in lower third
    cap_progress = max(0, ease_out_cubic((progress - 0.3) * 1.5))
    if cap_progress > 0:
        alpha = int(255 * cap_progress)
        # Draw with fading by drawing multiple times with lower opacity not supported directly
        # Just draw when visible
        draw_handle(d, "ONE EXERCISE. EVERY WEEK. HEAVIER.", 1550, FONT_MED, WHITE)

def scene2_trap(d, t, progress):
    """3-6s: The Trap - Muscle confusion spins"""
    d.rectangle([0, 0, W, H], fill=BG)

    center_text(d, "The Trap: Muscle Confusion", 150, FONT_BIG, RED)

    # Spinning exercise wheel
    cx, cy = W//2, 700
    wheel_r = 260
    exercises = ["SQUAT", "LUNGE", "STEP UP", "SPLIT SQUAT", "GOBLET", "BULGARIAN"]
    n = len(exercises)

    for i, ex in enumerate(exercises):
        angle = 2 * math.pi * i / n + t * 2
        ex_x = cx + int(wheel_r * math.cos(angle))
        ex_y = cy + int(wheel_r * math.sin(angle))
        box_w, box_h = 180, 90
        d.rectangle([ex_x - box_w//2, ex_y - box_h//2, ex_x + box_w//2, ex_y + box_h//2],
                    fill=(30, 35, 50), outline=BLUE, width=4)
        center_text(d, ex, ex_y, FONT_SMALL, BLUE, max_w=160)

    # Center dizzy figure
    draw_stick_figure(d, cx, cy, height=380,
                      arm_angle=0.5 * math.sin(t * 4),
                      leg_angle=0.3 * math.sin(t * 4),
                      body_lean=0.3 * math.sin(t * 3),
                      color=WHITE, thickness=16)
    # Stars
    for i in range(4):
        star_angle = t * 3 + i * 1.5
        sx = cx + int(130 * math.cos(star_angle))
        sy = cy - 100 + int(40 * math.sin(star_angle))
        d.text((sx - 15, sy - 25), "★", font=FONT_BIG, fill=YELLOW)

    draw_handle(d, "Muscle confusion = no progress", 1550, FONT_MED, WHITE)

def scene3_fix(d, t, progress):
    """6-10s: The Fix - Add a little weight or a rep when you can"""
    d.rectangle([0, 0, W, H], fill=BG)

    center_text(d, "The Fix: Progressive Overload", 150, FONT_BIG, GREEN)

    # Week markers with growing bars
    weeks = 4
    week_width = (W - 160) // weeks
    for w in range(weeks):
        wx = 80 + w * week_width + week_width // 2
        wy = 1050

        label_prog = max(0, min(1, (progress - w * 0.2) * 5))
        if label_prog > 0:
            center_text(d, f"Week {w+1}", wy - 130, FONT_SMALL, YELLOW, max_w=200)

            plate_count = w + 1
            bar_y = wy + 30
            # Platform
            d.rectangle([wx - 100, bar_y + 45, wx + 100, bar_y + 60], fill=(30, 35, 50))
            draw_barbell(d, wx, bar_y, 180, plate_count, bar_color=WHITE, plate_color=YELLOW)

    # Main figure lifting current week's bar
    current_week = min(3, int(progress * 4))
    fig_x = 80 + current_week * week_width + week_width // 2
    fig_y = 550
    hand_x, hand_y = draw_stick_figure(d, fig_x, fig_y, height=500,
                                        arm_angle=-0.7, color=WHITE)
    draw_barbell(d, hand_x, hand_y, 180, current_week + 1, bar_color=WHITE, plate_color=YELLOW)

    draw_handle(d, "Add a little weight or a rep when you can", 1550, FONT_MED, WHITE)

def scene4_proof(d, t, progress):
    """10-14s: Proof - Steady progress adds up"""
    d.rectangle([0, 0, W, H], fill=BG)

    center_text(d, "Proof: Steady Progress Adds Up", 150, FONT_BIG, YELLOW)

    left_cx = W//4
    right_cx = 3 * W//4

    # Left panel - confusion flatlines
    d.rectangle([40, 280, left_cx + 180, 1150], fill=(25, 25, 40), outline=RED, width=3)
    draw_stick_figure(d, left_cx, 500, height=420, color=RED, thickness=16)
    # Flatline
    for x in range(left_cx - 140, left_cx + 140):
        y = 800 + int(12 * math.sin((x - left_cx) * 0.05))
        if x == left_cx - 140:
            px, py = x, y
        d.line([(px, py), (x, y)], fill=RED, width=5)
        px, py = x, y
    center_text(d, "CONFUSION", 900, FONT_BIG, RED, max_w=220)
    center_text(d, "flatlines", 1000, FONT_MED, (150,150,170), max_w=220)

    # Right panel - progressive climbs
    prog = ease_out_cubic(progress)
    stair_steps = 6
    for s in range(stair_steps):
        step_prog = min(1, max(0, (prog - s / stair_steps) * stair_steps))
        sx = right_cx - 160 + int(320 * step_prog)
        sy = 800 - int(260 * step_prog)
        d.rectangle([sx - 90, sy, sx + 90, sy + 35], fill=(25, 50, 30), outline=GREEN, width=3)

    fig_x = right_cx - 160 + int(320 * prog)
    fig_y = 550 - int(260 * prog)
    draw_stick_figure(d, fig_x, fig_y, height=420, arm_angle=-0.3, color=GREEN, thickness=16)

    center_text(d, "PROGRESSIVE", 900, FONT_BIG, GREEN, max_w=220)
    center_text(d, "climbs", 1000, FONT_MED, (150,170,150), max_w=220)

    draw_handle(d, "Steady progress adds up", 1550, FONT_MED, WHITE)

def scene5_payoff(d, t, progress):
    """14-18s: Payoff - Progressive overload beats random variety"""
    d.rectangle([0, 0, W, H], fill=BG)

    fig_progress = ease_out_cubic(progress)
    fig_y = 600 - int(60 * (1 - fig_progress))
    hand_x, hand_y = draw_stick_figure(d, W//2, fig_y, height=560,
                                        arm_angle=-0.8, color=WHITE)

    draw_barbell(d, hand_x, hand_y, 260, 5, bar_color=WHITE, plate_color=YELLOW)

    # Glow rings
    if progress > 0.3:
        for r in range(70, 25, -8):
            d.ellipse([hand_x - r, hand_y - r, hand_x + r, hand_y + r],
                      outline=YELLOW, width=2)

    if progress > 0.3:
        cap_prog = min(1, (progress - 0.3) * 2)
        center_text(d, "Progressive overload beats random variety", 150, FONT_BIG, YELLOW)

    if progress > 0.6:
        cap_prog = min(1, (progress - 0.6) * 3)
        draw_handle(d, "Progressive overload beats random variety", 1550, FONT_MED, WHITE)

def render_frame(t, seed=0):
    """Pure function: returns PIL Image for time t (seconds)"""
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    if t < 3:
        scene1_hook(d, t, t / 3)
    elif t < 6:
        scene2_trap(d, t, (t - 3) / 3)
    elif t < 10:
        scene3_fix(d, t, (t - 6) / 4)
    elif t < 14:
        scene4_proof(d, t, (t - 10) / 4)
    else:
        scene5_payoff(d, t, (t - 14) / 4)

    return img

def generate_audio(duration, seed=42):
    """Procedural beat + SFX using render_reel's generate_beat_samples as base"""
    return rr.generate_beat_samples(100, duration, seed)

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    output_path = sys.argv[1]
    preview_frames = []

    for i, arg in enumerate(sys.argv[2:]):
        if arg == "--preview" and i + 1 < len(sys.argv[2:]):
            preview_frames = [int(n) for n in sys.argv[2:][i + 1].split(",")]
        elif arg.startswith("--preview="):
            preview_frames = [int(n) for n in arg.split("=")[1].split(",")]

    print(f"Rendering {N_FRAMES} frames ({DURATION}s @ {FPS}fps)...")

    audio_samples = generate_audio(DURATION)

    with tempfile.TemporaryDirectory() as tmpdir:
        frames_dir = os.path.join(tmpdir, "frames")
        os.makedirs(frames_dir, exist_ok=True)

        preview_results = []

        for i in range(N_FRAMES):
            t = i / FPS
            img = render_frame(t, seed=42 + i)

            frame_path = os.path.join(frames_dir, f"frame_{i:05d}.png")
            img.save(frame_path)

            if preview_frames and i in preview_frames:
                preview_path = os.path.join(tmpdir, f"preview_{i:05d}.png")
                img.save(preview_path)
                cwd_preview = f"preview_frame_{i:05d}.png"
                img.save(cwd_preview)

                # Check margins
                left_fail, right_fail, details = check_text_margins(img)
                preview_results.append({
                    "frame": i,
                    "time": t,
                    "file": cwd_preview,
                    "left_fail": left_fail,
                    "right_fail": right_fail,
                    "details": details,
                    "mean_brightness": int(np.array(img.convert("RGB")).mean())
                })

            if (i + 1) % 60 == 0:
                print(f"Rendered {i + 1}/{N_FRAMES}")

        print("Encoding to MP4...")

        audio_path = os.path.join(tmpdir, "beat.wav")
        audio_bytes = (audio_samples * 32767).astype(np.int16).tobytes()
        with wave.open(audio_path, "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(44100)
            wf.writeframes(audio_bytes)

        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(FPS),
            "-i", os.path.join(frames_dir, "frame_%05d.png"),
            "-i", audio_path,
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-preset", "medium",
            "-crf", "18",
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest",
            output_path
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            print(f"Done: {output_path}")

            # Report preview results
            for pr in preview_results:
                status = "FAIL" if (pr["left_fail"] or pr["right_fail"]) else "OK"
                print(f"  Frame {pr['frame']} (t={pr['time']:.1f}s): brightness={pr['mean_brightness']} margin_check={status} left_hits={pr['details']['left']} right_hits={pr['details']['right']}")

            # Verify output
            cmd_check = ["ffprobe", "-v", "error", "-select_streams", "v:0",
                         "-show_entries", "stream=width,height,duration",
                         "-of", "json", output_path]
            check = subprocess.run(cmd_check, capture_output=True, text=True)
            if check.returncode == 0:
                info = json.loads(check.stdout)
                print(f"Video: {info['streams'][0]['width']}x{info['streams'][0]['height']}, {float(info['streams'][0]['duration']):.2f}s")

            cmd_audio = ["ffprobe", "-v", "error", "-select_streams", "a:0",
                         "-show_entries", "stream=codec_name,sample_rate",
                         "-of", "json", output_path]
            check_a = subprocess.run(cmd_audio, capture_output=True, text=True)
            if check_a.returncode == 0:
                info_a = json.loads(check_a.stdout)
                print(f"Audio: {info_a['streams'][0]['codec_name']}, {info_a['streams'][0]['sample_rate']}Hz")
        else:
            print(f"Encoding failed: {result.stderr}")
            sys.exit(1)

if __name__ == "__main__":
    main()