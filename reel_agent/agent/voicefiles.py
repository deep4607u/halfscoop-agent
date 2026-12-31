"""Use voice recordings made by the owner (for example in ElevenLabs) instead of a speech engine.

Put the audio for one reel in one folder:
  - one file per line, named so they sort in order (1.mp3, 2.mp3, ...), or
  - one single file for the whole reel, with a clear pause between lines (the lines are cut at the pauses).
The lines are, in order, the lines printed by `python agent/voicefiles.py --lines IDEA_ID`.
"""
import glob, json, os, re, subprocess, sys, tempfile, wave

HERE = os.path.dirname(os.path.abspath(__file__))
EXTS = (".mp3", ".wav", ".m4a", ".ogg", ".aac", ".flac", ".mp4")


def spoken_lines(idea):
    """Every line of the reel in the order it is spoken, outro last."""
    v = idea["voice"]
    out = []
    if v.get("pairs"):
        for a, b in v["pairs"]:
            out += [a, b]
    for key in ("items", "points"):
        out += list(v.get(key, []))
    out += [x[1] for x in v.get("timed", [])]
    if v.get("outro"):
        out.append(v["outro"])
    return out


def _natural(p):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", os.path.basename(p))]


def _wav_dur(p):
    with wave.open(p) as w:
        return w.getnframes() / float(w.getframerate())


def _to_wav(src, dst, trim=True):
    af = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse," \
         "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1,areverse" if trim else "anull"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-af", af, "-ar", "44100", "-ac", "1", dst],
                       capture_output=True)
    if r.returncode or not os.path.exists(dst) or os.path.getsize(dst) < 1000:
        raise RuntimeError("could not read audio file %s" % src)


def _split(src, n, tmp):
    """Cut one long recording into n lines at its n-1 longest pauses."""
    full = os.path.join(tmp, "full.wav")
    _to_wav(src, full, trim=False)
    total = _wav_dur(full)
    r = subprocess.run(["ffmpeg", "-i", full, "-af", "silencedetect=n=-38dB:d=0.3", "-f", "null", "-"],
                       capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    gaps = [(s, e) for s, e in zip(starts, ends) if s > 0.2 and e < total - 0.1]
    if len(gaps) < n - 1:
        raise ValueError("found %d pauses in the recording, but %d lines need %d pauses. Leave a clear pause "
                         "(about one second) between lines, or give one file per line." % (len(gaps), n, n - 1))
    gaps = sorted(sorted(gaps, key=lambda g: g[1] - g[0], reverse=True)[:n - 1])
    cuts = [0.0] + [(s + e) / 2 for s, e in gaps] + [total]
    paths = []
    for i in range(n):
        p = os.path.join(tmp, "seg%d.wav" % (i + 1))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", full, "-ss", "%.3f" % cuts[i], "-to", "%.3f" % cuts[i + 1], p],
                       capture_output=True)
        paths.append(p)
    return paths


def load(folder, idea, workdir=None):
    """Returns {line text: path of a trimmed wav}. Raises ValueError with a plain message if files do not fit."""
    lines = spoken_lines(idea)
    files = sorted([f for f in glob.glob(os.path.join(folder, "*")) if f.lower().endswith(EXTS)], key=_natural)
    if not files:
        raise ValueError("no audio files in %s" % folder)
    tmp = workdir or tempfile.mkdtemp(prefix="vfiles")
    if len(files) == len(lines):
        srcs = files
    elif len(files) == 1:
        srcs = _split(files[0], len(lines), tmp)
    else:
        raise ValueError("%d audio files for %d lines. Give exactly %d files (one per line, in order) or one single file."
                         % (len(files), len(lines), len(lines)))
    mapping = {}
    for i, (text, src) in enumerate(zip(lines, srcs)):
        dst = os.path.join(tmp, "line%02d.wav" % (i + 1))
        _to_wav(src, dst)
        if _wav_dur(dst) < 0.3:
            raise ValueError("line %d (%s) is silent or too short" % (i + 1, text[:30]))
        mapping[text] = dst
    return mapping


if __name__ == "__main__":
    ideas = json.load(open(os.path.join(HERE, "ideas.json")))["ideas"]
    if len(sys.argv) == 3 and sys.argv[1] == "--lines":
        idea = next(i for i in ideas if i["id"] == sys.argv[2])
        for n, t in enumerate(spoken_lines(idea), 1):
            print("%d. %s" % (n, t))
