"""Give each reel its own music and sound-effect character.

usage: python styled.py lofi|trap|classic spec.json out.mp4 [--preview ...]
  lofi: warm chords, soft half-time kick, bright airy effects (calm, flowing)
  trap: 808 bass, hat rolls, claps, low gritty effects (hard, punchy)
"""
import os, sys, tempfile
import numpy as np
import render_reel as rr
import render_reel3  # registers every template and the voice wrapper
import render_reel4  # registers quiz, clock, calendar

SR = rr.SR


def _t(d):
    return np.arange(int(d * SR)) / SR


def _put(out, s, at, g=1.0):
    i = int(at * SR)
    if i >= len(out):
        return
    n = min(len(s), len(out) - i)
    out[i:i + n] += s[:n] * g


def _lp(x, k):
    return np.convolve(x, np.ones(k) / k, "same")


def make_lofi(D, bpm, seed):
    rng = np.random.RandomState(seed)
    out = np.zeros(int(D * SR))
    beat = 60.0 / bpm
    kt = _t(0.35)
    kick = np.sin(2 * np.pi * np.cumsum(50 + 70 * np.exp(-kt * 28)) / SR) * np.exp(-kt * 7)
    nt = _t(0.12)
    snare = _lp(rng.randn(len(nt)), 6) * np.exp(-nt * 30)
    ht = _t(0.05)
    hat = (rng.randn(len(ht)) - _lp(rng.randn(len(ht)), 5)) * np.exp(-ht * 70)
    # chord loop (minor 7ths), one bar = 4 beats, 4 bars
    root = 220.0 * 2 ** (rng.choice([0, 2, 3, 5]) / 12)
    prog = [(0, [0, 3, 7, 10]), (5, [0, 3, 7, 10]), (3, [0, 4, 7, 11]), (7, [0, 3, 7, 10])]
    bar = beat * 4
    nb = int(D / bar) + 2
    for b in range(nb):
        r, ivs = prog[b % 4]
        for iv in ivs:
            f = root * 2 ** ((r + iv) / 12) / 2
            ct = _t(bar * 0.98)
            tone = np.sin(2 * np.pi * f * ct) + 0.4 * np.sin(4 * np.pi * f * ct) + 0.15 * np.sin(6 * np.pi * f * ct)
            env = np.minimum(1, ct / 0.04) * np.exp(-ct * 1.1)
            wob = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * ct)
            _put(out, tone * env * wob, b * bar, 0.07)
        # soft bass note
        bt = _t(beat * 1.8)
        _put(out, np.sin(2 * np.pi * (root / 4) * 2 ** (r / 12) * bt) * np.exp(-bt * 2.2), b * bar, 0.4)
    # half-time drums: kick on 1 and the "and" of 2, snare on 3, lazy hats
    for b in range(nb):
        t0 = b * bar
        _put(out, kick, t0, 0.5)
        _put(out, kick, t0 + beat * 2.5, 0.35)
        _put(out, snare, t0 + beat * 2, 0.3)
        for h in range(8):
            _put(out, hat, t0 + h * beat / 2 + (0.02 if h % 2 else 0), 0.09 if h % 2 else 0.14)
    out += _lp(rng.randn(len(out)), 40) * 0.02  # vinyl hiss
    pt = _t(D)
    out *= np.minimum(1, pt / 0.4) * np.minimum(1, (D - pt) / 0.8)
    return out


def make_trap(D, bpm, seed):
    rng = np.random.RandomState(seed)
    out = np.zeros(int(D * SR))
    beat = 60.0 / bpm
    bt = _t(0.9)
    f0 = rng.choice([41.2, 43.65, 46.25, 49.0])
    s808 = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f0 * (1 + 1.2 * np.exp(-bt * 40))) / SR)) * np.exp(-bt * 2.6)
    ct = _t(0.18)
    clap = (rng.randn(len(ct)) - _lp(rng.randn(len(ct)), 25)) * (np.exp(-ct * 26) + 0.5 * np.exp(-((ct - 0.012) * 90) ** 2))
    ht = _t(0.04)
    hat = (rng.randn(len(ht)) - _lp(rng.randn(len(ht)), 4)) * np.exp(-ht * 110)
    # dark lead: sparse square-ish plucks
    lead_root = f0 * 8
    pat = [0, None, 3, None, 7, None, 5, None, 0, None, 10, None, 7, 5, 3, None]
    bar = beat * 4
    nb = int(D / bar) + 2
    for b in range(nb):
        t0 = b * bar
        for pos, hit in enumerate([0, 1.5, 2.75]):
            _put(out, s808, t0 + hit * beat, 0.55)
        _put(out, clap, t0 + beat, 0.28)
        _put(out, clap, t0 + beat * 3, 0.28)
        for h in range(16):
            roll = (b % 2 == 1 and h >= 12)
            _put(out, hat, t0 + h * beat / 4, 0.1 + 0.05 * (h % 4 == 0))
            if roll:
                _put(out, hat, t0 + h * beat / 4 + beat / 8, 0.08)
        for s, iv in enumerate(pat):
            if iv is None:
                continue
            f = lead_root * 2 ** (iv / 12)
            lt = _t(beat * 0.5)
            tone = np.sign(np.sin(2 * np.pi * f * lt)) * 0.5 + np.sin(2 * np.pi * f * lt)
            _put(out, tone * np.exp(-lt * 9), t0 + s * beat / 4, 0.045)
    pt = _t(D)
    out *= np.minimum(1, pt / 0.2) * np.minimum(1, (D - pt) / 0.6)
    return np.tanh(out * 1.4)


# ---- smooth motion layer: a slow camera push-in and a drifting soft light, so no frame ever sits perfectly still
_orig_handle = rr.draw_handle
_glow = {}


def _smooth_handle(d, spec):
    _orig_handle(d, spec)
    try:
        from PIL import Image, ImageChops, ImageFilter
        im = d._image
        t = _smooth_handle.t
        D = float(spec.get("duration", 14))
        z = 1.0 + 0.035 * min(1.0, t / max(D, 1.0))
        if "g" not in _glow:
            g = Image.new("L", (rr.W, rr.H), 0)
            from PIL import ImageDraw
            ImageDraw.Draw(g).ellipse((rr.W * 0.1, rr.H * 0.05, rr.W * 0.9, rr.H * 0.45), fill=70)
            _glow["g"] = g.filter(ImageFilter.GaussianBlur(160)).resize((rr.W // 2, rr.H // 2))
        import math as _m
        gx = int(60 * _m.sin(t * 0.55))
        gy = int(260 + 700 * (0.5 + 0.5 * _m.sin(t * 0.33)))
        layer = Image.new("L", (rr.W, rr.H), 0)
        layer.paste(_glow["g"].resize((rr.W, rr.H)), (gx, gy - rr.H // 4))
        acc = Image.new("RGB", (rr.W, rr.H), tuple(int(c * 0.35) for c in rr.YEL))
        glow = Image.composite(acc, Image.new("RGB", (rr.W, rr.H), (0, 0, 0)), layer.point(lambda v: int(v * 0.35)))
        im.paste(ImageChops.screen(im, glow))
        # sub-pixel push-in: an affine map with float scale, so the picture moves a little on every frame
        inv = 1.0 / z
        c = rr.W / 2.0 * (1 - inv)
        f = rr.H / 2.0 * (1 - inv)
        im.paste(im.transform((rr.W, rr.H), Image.AFFINE, (inv, 0, c, 0, inv, f), resample=Image.BILINEAR))
    except Exception:
        pass


_smooth_handle.t = 0.0
_orig_header = rr.draw_header


def _timed_header(d, t, spec, end_start):
    _smooth_handle.t = t
    return _orig_header(d, t, spec, end_start)


def install_smooth():
    rr.draw_header = _timed_header
    rr.draw_handle = _smooth_handle


_orig_sfx = rr.sfx


def _resample(x, ratio):
    n = int(len(x) / ratio)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)


def _styled_sfx(style):
    def f(kind, rng):
        x = _orig_sfx(kind, rng)
        if style == "lofi":      # higher, softer, rounder
            x = _resample(x, 1.35)
            x = np.convolve(x, np.ones(5) / 5, "same") * 0.9
        else:                    # lower, grittier, harder
            x = _resample(x, 0.72)
            x = np.tanh(x * 3.0) * 0.8
        return x
    return f


def main():
    style, spec_path, out_path = sys.argv[1:4]
    rest = sys.argv[4:]
    import json
    spec = json.load(open(spec_path))
    install_smooth()
    if style == "classic":
        sys.argv = ["render", spec_path, out_path] + rest
        render_reel3.rr.main()
        return
    D = float(spec["duration"])
    bpm = float(spec["bpm"])
    seed = int(spec.get("seed", 1))
    music = make_lofi(D, bpm, seed) if style == "lofi" else make_trap(D, bpm, seed)
    peak = np.abs(music).max() or 1
    wav = tempfile.mktemp(suffix=".wav")
    rr.write_wav(wav, music / peak * 0.9)
    rr.sfx = _styled_sfx(style)
    sys.argv = ["render", spec_path, out_path, "--audio", wav] + rest
    render_reel3.rr.main()


if __name__ == "__main__":
    main()
