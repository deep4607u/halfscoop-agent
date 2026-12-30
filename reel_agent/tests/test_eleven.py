import os, sys, json, wave, struct, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent"))
import render_reel as rr
import render_reel2 as r2


def _fake_mp3_via_wav(path):
    # a tiny valid wav, written where the mp3 would be; ffmpeg decodes by content, not by extension
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
        w.writeframes(struct.pack("<h", 1000) * 22050)


def test_eleven_speaks_and_caches(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    monkeypatch.setenv("REEL_TTS_CACHE", str(tmp_path / "cache"))
    monkeypatch.setenv("REEL_SPEC_OPTS", json.dumps({"voice_rate": "-10%"}))
    calls = []

    def fake(url, headers, body, timeout=90):
        calls.append((url, headers, json.loads(body)))
        p = tmp_path / "x.wav"
        _fake_mp3_via_wav(str(p))
        return p.read_bytes()
    monkeypatch.setattr(r2, "_eleven_post", fake)
    out = str(tmp_path / "o.wav")
    eng = r2.tts_with_flite("namaste", out, str(tmp_path), "elevenlabs", "VOICE123")
    assert eng.startswith("elevenlabs") and os.path.exists(out)
    url, headers, body = calls[0]
    assert "/text-to-speech/VOICE123" in url and headers["xi-api-key"] == "test-key"
    assert body["model_id"] == "eleven_multilingual_v2" and abs(body["voice_settings"]["speed"] - 0.9) < 1e-9
    r2.tts_with_flite("namaste", out, str(tmp_path), "elevenlabs", "VOICE123")
    assert len(calls) == 1  # second call came from the cache, no new credits


def test_eleven_failure_falls_back_to_edge(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-key")
    monkeypatch.setenv("REEL_TTS_CACHE", str(tmp_path / "cache"))
    monkeypatch.setenv("REEL_SPEC_OPTS", json.dumps({"voice_fallback_name": "hi-IN-MadhurNeural"}))

    def boom(url, headers, body, timeout=90):
        raise urllib.error.URLError("down")
    monkeypatch.setattr(r2, "_eleven_post", boom)
    seen = {}
    monkeypatch.setattr(r2, "_edge", lambda t, o, tmp, v: seen.setdefault("v", v) and "edge-tts (%s)" % v)
    eng = r2.tts_with_flite("namaste", str(tmp_path / "o.wav"), str(tmp_path), "elevenlabs", "VOICE123")
    assert eng == "edge-tts (hi-IN-MadhurNeural)" and seen["v"] == "hi-IN-MadhurNeural"


def test_no_key_means_no_call(tmp_path, monkeypatch):
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    monkeypatch.setattr(r2, "_eleven_post", lambda *a, **k: (_ for _ in ()).throw(AssertionError("called")))
    assert r2._eleven("x", str(tmp_path / "o.wav"), str(tmp_path), "V") is None


def test_edge_retries_then_succeeds_and_caches(tmp_path, monkeypatch):
    import subprocess
    monkeypatch.setenv("REEL_TTS_CACHE", str(tmp_path / "c"))
    monkeypatch.setenv("REEL_SPEC_OPTS", json.dumps({"voice_rate": "+8%", "voice_pitch": "+0Hz"}))
    monkeypatch.setattr(r2.shutil, "which", lambda n: "/bin/edge-tts")
    monkeypatch.setattr("time.sleep", lambda s: None)
    calls = {"n": 0}

    class R:
        def __init__(self, code): self.returncode, self.stderr, self.stdout = code, b"1006", b""

    real_run = subprocess.run

    def fake_run(cmd, **k):
        if cmd[0] != "edge-tts":
            return real_run(cmd, **k)
        calls["n"] += 1
        if calls["n"] < 3:
            return R(1)
        part = cmd[cmd.index("--write-media") + 1]
        _fake_mp3_via_wav(part)
        return R(0)
    monkeypatch.setattr(r2.subprocess, "run", fake_run)
    out = str(tmp_path / "o.wav")
    assert r2._edge("namaste", out, str(tmp_path), "hi-IN-MadhurNeural").startswith("edge-tts")
    assert calls["n"] == 3
    r2._edge("namaste", out, str(tmp_path), "hi-IN-MadhurNeural")
    assert calls["n"] == 3  # cached
