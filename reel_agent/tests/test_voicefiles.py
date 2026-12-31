import os, sys, json, subprocess, argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent"))
import pytest, voicefiles, pipeline

IDEAS = {i["id"]: i for i in json.load(open(os.path.join(os.path.dirname(__file__), "..", "agent", "ideas.json")))["ideas"]}


def _tone(path, secs, freq=300):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=%d:d=%s" % (freq, secs), path], check=True)


def test_one_file_per_line(tmp_path):
    idea = IDEAS["quiz_muscle"]
    n = len(voicefiles.spoken_lines(idea))
    for i in range(n):
        _tone(str(tmp_path / ("%d.mp3" % (i + 1))), 1.5 + i * 0.1)
    m = voicefiles.load(str(tmp_path), idea)
    assert list(m) == voicefiles.spoken_lines(idea) and all(os.path.exists(p) for p in m.values())


def test_single_file_is_cut_at_pauses(tmp_path):
    idea = IDEAS["quiz_muscle"]
    n = len(voicefiles.spoken_lines(idea))
    parts = []
    for i in range(n):
        _tone(str(tmp_path / ("p%d.wav" % i)), 1.2)
        parts.append(str(tmp_path / ("p%d.wav" % i)))
    sil = str(tmp_path / "sil.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "1.0", sil], check=True)
    lst = tmp_path / "l.txt"
    lst.write_text("".join("file '%s'\nfile '%s'\n" % (p, sil) for p in parts[:-1]) + "file '%s'\n" % parts[-1])
    one = tmp_path / "rec" / "all.wav"; one.parent.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(one)], check=True)
    m = voicefiles.load(str(one.parent), idea)
    assert len(m) == n


def test_wrong_number_of_files_gives_plain_error(tmp_path):
    for i in range(2):
        _tone(str(tmp_path / ("%d.mp3" % i)), 1)
    with pytest.raises(ValueError, match="audio files for"):
        voicefiles.load(str(tmp_path), IDEAS["quiz_muscle"])
