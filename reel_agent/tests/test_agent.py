import json, os, sys, types
import pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "agent"))
import instagram, lint, llm, pipeline, windsor  # noqa

IDEAS = json.load(open(os.path.join(ROOT, "agent", "ideas.json"), encoding="utf-8"))["ideas"]
CFG = json.load(open(os.path.join(ROOT, "agent", "config.json")))
GCFG = dict(CFG, publisher="graph")  # direct Meta route
FAKE = lambda text: 1.9  # every spoken line lasts 1.9 s


def test_every_idea_passes_content_and_caption_checks():
    for i in IDEAS:
        lint.validate_idea(i)
        e, w = lint.lint_caption(i["caption"], i["keywords"])
        assert not e and not w, (i["id"], e, w)


def test_all_templates_covered_by_the_bank():
    assert {i["template"] for i in IDEAS} == set(lint.TEMPLATES)


def test_picker_never_repeats_template_and_skips_real_data_ideas():
    import copy
    ideas = copy.deepcopy(IDEAS)
    ideas.append(dict(copy.deepcopy(IDEAS[0]), id="needs_numbers", needs_real_data=True))
    state, seq = {"posts": []}, []
    while True:
        i = pipeline.pick_idea(ideas, state, CFG)
        if not i:
            break
        seq.append(i)
        state["posts"].append({"id": i["id"], "template": i["template"], "status": "rendered"})
    assert len(seq) == len([x for x in ideas if not x.get("needs_real_data")])
    assert all(a["template"] != b["template"] for a, b in zip(seq, seq[1:]))
    assert "needs_numbers" not in [s["id"] for s in seq]


def test_failed_posts_do_not_use_up_an_idea():
    state = {"posts": [{"id": IDEAS[0]["id"], "template": IDEAS[0]["template"], "status": "failed"}]}
    assert IDEAS[0]["id"] in [i["id"] for i in IDEAS if pipeline.pick_idea([IDEAS[0]], state, CFG)]


def test_style_changes_every_time():
    state = {"posts": []}
    prev = None
    for k in range(12):
        s = pipeline.pick_style(CFG, state, IDEAS[k % len(IDEAS)])
        if prev:
            assert s["accent"] != prev["accent"] and s["intro"] != prev["intro"]
        assert 78 <= s["bpm"] <= 92
        state["posts"].append({"template": "x", "accent": s["accent"], "intro": s["intro"], "id": str(k)})
        prev = s


@pytest.mark.parametrize("idea", [i for i in IDEAS], ids=lambda i: i["id"])
def test_voice_plan_fits_the_screen(idea):
    spec = json.loads(json.dumps(idea["spec"]))
    spec["type"] = idea["template"]
    pipeline.plan_voice(idea, spec, FAKE)
    vo, D = spec["voiceover"], spec["duration"]
    assert vo and D <= 40
    for a, b in zip(vo, vo[1:]):
        assert b["at"] >= a["at"] + 1.9 - 0.01, "lines overlap"
    assert vo[-1]["at"] + 1.9 <= D - 0.3 + 0.01, "last line runs past the end"
    if idea["template"] in pipeline._tf():
        key, fn, K = pipeline._tf()[idea["template"]]
        es = D - 2.6 - max(0.0, 1.9 - 2.1)
        times = fn(spec, D - 2.6)[1]
        n = len(times)
        for k in range(n):  # each item line starts when its item appears
            assert abs(vo[k]["at"] - times[k]) < 0.06


def test_lint_catches_bad_content():
    bad = json.loads(json.dumps(IDEAS[0]))
    bad["caption"] = "Guaranteed results! https://x.com #a #b #c #d #e #f"
    with pytest.raises(ValueError):
        lint.validate_idea(bad)
    e, w = lint.lint_caption("Great tip \u2014 try it. Save this. Comment GO. #a")
    assert e and w
    bad2 = json.loads(json.dumps(IDEAS[1]))
    bad2["spec"]["items"][0] = "one two three four five six seven eight nine"
    with pytest.raises(ValueError):
        lint.validate_idea(bad2)
    bad3 = json.loads(json.dumps(IDEAS[6]))
    bad3["spec"]["title"] = "THIS TITLE IS FAR TOO LONG TO FIT"
    with pytest.raises(ValueError):
        lint.validate_idea(bad3)


def mock_http(log, statuses=("IN_PROGRESS", "FINISHED"), fail_publish=False):
    it = iter(statuses)

    def http(method, url, token, data=None, timeout=60):
        log.append((method, url, data))
        assert token == "TOKEN"
        if url.endswith("/media") and method == "POST":
            assert data["media_type"] == "REELS" and data["video_url"].startswith("https://")
            return {"id": "C1"}
        if "/C1?" in url:
            return {"status_code": next(it)}
        if url.endswith("/media_publish"):
            assert data == {"creation_id": "C1"}
            if fail_publish:
                raise instagram.InstagramError("boom")
            return {"id": "M1"}
        if "content_publishing_limit" in url:
            return {"data": [{"quota_usage": 3, "config": {"quota_total": 50}}]}
        raise AssertionError(url)
    return http


def test_instagram_flow_order_and_result():
    log = []
    mid = instagram.publish_reel("https://v/x.mp4", "cap", "U1", "TOKEN", http=mock_http(log), sleep=lambda s: None)
    assert mid == "M1"
    kinds = [("POST" if m == "POST" else "GET", u.rsplit("/", 1)[-1].split("?")[0]) for m, u, d in log]
    assert kinds == [("POST", "media"), ("GET", "C1"), ("GET", "C1"), ("POST", "media_publish")]


def test_instagram_errors():
    with pytest.raises(instagram.InstagramError):
        instagram.publish_reel("https://v/x.mp4", "c", "U1", "TOKEN", http=mock_http([], ("ERROR",)), sleep=lambda s: None)
    with pytest.raises(instagram.InstagramError):
        instagram.publish_reel("https://v/x.mp4", "c", "U1", "TOKEN", wait_seconds=20,
                               http=mock_http([], ("IN_PROGRESS",) * 9), sleep=lambda s: None)
    ok, d = instagram.publishing_quota_ok("U1", "TOKEN", http=mock_http([]))
    assert ok and "3 of 50" in d


def args(**kw):
    a = types.SimpleNamespace(idea=None, dry_run=False, git=False, no_voice=True)
    a.__dict__.update(kw)
    return a


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "ROOT", str(tmp_path))
    (tmp_path / "posts").mkdir()
    return tmp_path


def test_dry_run_renders_but_never_posts(sandbox, monkeypatch):
    monkeypatch.delenv("POST_LIVE", raising=False)
    log = []
    rc = pipeline.run(args(), cfg=CFG, ideas=IDEAS, state={"posts": []}, http=mock_http(log))
    assert rc == 0 and not log
    st = json.load(open(sandbox / "state" / "posted.json"))
    assert st["posts"][0]["status"] == "dryrun" and os.path.exists(sandbox / st["posts"][0]["file"])


def test_live_run_posts_once_and_records_media_id(sandbox, monkeypatch):
    monkeypatch.setenv("POST_LIVE", "true")
    monkeypatch.setenv("IG_USER_ID", "U1")
    monkeypatch.setenv("IG_ACCESS_TOKEN", "TOKEN")
    monkeypatch.setattr(pipeline, "wait_for_url", lambda u, tries=24: True)
    log = []
    rc = pipeline.run(args(idea="barbell_60"), cfg=GCFG, ideas=IDEAS, state={"posts": []}, http=mock_http(log),
                      sleep=lambda s: None)
    assert rc == 0
    st = json.load(open(sandbox / "state" / "posted.json"))["posts"][0]
    assert st["status"] == "posted" and st["media_id"] == "M1"
    assert sum(1 for m, u, d in log if u.endswith("/media_publish")) == 1


def test_publish_failure_is_recorded_not_hidden(sandbox, monkeypatch):
    monkeypatch.setenv("POST_LIVE", "true"); monkeypatch.setenv("IG_USER_ID", "U1"); monkeypatch.setenv("IG_ACCESS_TOKEN", "TOKEN")
    monkeypatch.setattr(pipeline, "wait_for_url", lambda u, tries=24: True)
    rc = pipeline.run(args(idea="barbell_60"), cfg=GCFG, ideas=IDEAS, state={"posts": []},
                      http=mock_http([], fail_publish=True), sleep=lambda s: None)
    assert rc == 2
    st = json.load(open(sandbox / "state" / "posted.json"))["posts"][0]
    assert st["status"] == "failed" and "boom" in st["problems"][0]


def test_bad_video_is_not_posted(sandbox, monkeypatch):
    monkeypatch.setenv("POST_LIVE", "true"); monkeypatch.setenv("IG_USER_ID", "U1"); monkeypatch.setenv("IG_ACCESS_TOKEN", "TOKEN")
    monkeypatch.setattr(pipeline, "render", lambda spec, out, wd: ["voiceover line 2 runs past the end of the video"] if open(out, "wb").write(b"x") else [])
    monkeypatch.setattr(pipeline, "probe", lambda p: [{"codec_type": "video", "width": 1080, "height": 1920, "duration": "14"}, {"codec_type": "audio", "duration": "14"}])
    log = []
    rc = pipeline.run(args(idea="barbell_60"), cfg=CFG, ideas=IDEAS, state={"posts": []}, http=mock_http(log))
    assert rc == 2 and not log


def test_missing_voice_blocks_posting_when_required(sandbox, monkeypatch):
    monkeypatch.setenv("POST_LIVE", "true"); monkeypatch.setenv("IG_USER_ID", "U1"); monkeypatch.setenv("IG_ACCESS_TOKEN", "TOKEN")
    cfg = json.loads(json.dumps(CFG)); cfg["voice"]["require"] = True
    a = args(idea="barbell_60", no_voice=False)
    monkeypatch.setattr(pipeline, "make_synth", lambda c, stub=False: FAKE)
    rc = pipeline.run(a, cfg=cfg, ideas=IDEAS, state={"posts": []}, http=mock_http([]))
    assert rc == 2  # no speech engine in this sandbox, so the video is refused rather than posted silent


def test_empty_bank_stops_cleanly(sandbox):
    done = [{"id": i["id"], "template": i["template"], "status": "posted"} for i in IDEAS]
    assert pipeline.run(args(), cfg=CFG, ideas=IDEAS, state={"posts": done}) == 3


def test_llm_idea_is_validated(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    cfg = {"llm": {"model": "m"}}
    good = json.loads(json.dumps(IDEAS[8])); good["id"] = "dodont_new_one"
    ok = llm.generate(cfg, "dodont", [], IDEAS[8], http=lambda body: {"content": [{"text": "```json\n" + json.dumps(good, ensure_ascii=False) + "\n```"}]})
    assert ok["id"] == "dodont_new_one"
    bad = dict(good, caption="Guaranteed abs! #a")
    with pytest.raises(ValueError):
        llm.generate(cfg, "dodont", [], IDEAS[8], http=lambda body: {"content": [{"text": json.dumps(bad, ensure_ascii=False)}]})


def test_dry_runs_do_not_use_up_ideas():
    state = {"posts": [{"id": i["id"], "template": i["template"], "status": "dryrun"} for i in IDEAS]}
    assert pipeline.pick_idea(IDEAS, state, CFG) is not None


# ---------------------------------------------------------------- Windsor route
def windsor_server(reply_text="Published video post (Reel) to Instagram account 1784. Media id: 1815", sse=False,
                   status=200, is_error=False, calls=None):
    calls = calls if calls is not None else []

    def http(url, headers, body):
        calls.append((headers, body))
        if status != 200:
            return status, {}, "nope"
        m = body["method"]
        if m == "initialize":
            return 200, {"mcp-session-id": "S1"}, json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": {}})
        if m == "notifications/initialized":
            return 202, {}, ""
        assert headers["Mcp-Session-Id"] == "S1" and headers["Authorization"] == "Bearer KEY"
        assert m == "tools/call" and body["params"]["name"] == "execute_action"
        a = body["params"]["arguments"]
        assert a["connector"] == "instagram" and a["action"] == "create_video_post" and a["account"] == "1784"
        assert a["params"]["video_url"].startswith("https://") and a["params"]["caption"]
        res = {"jsonrpc": "2.0", "id": body["id"], "result": {"isError": is_error,
                                                              "content": [{"type": "text", "text": reply_text}]}}
        return 200, {}, ("event: message\ndata: " + json.dumps(res) + "\n\n") if sse else json.dumps(res)
    return http, calls


@pytest.mark.parametrize("sse", [False, True])
def test_windsor_publish_flow(sse):
    http, calls = windsor_server(sse=sse)
    assert windsor.publish_reel("https://v/x.mp4", "cap", "1784", "KEY", http=http) == "1815"
    assert [b["method"] for h, b in calls] == ["initialize", "notifications/initialized", "tools/call"]


def test_windsor_errors():
    for kw in ({"status": 401}, {"is_error": True, "reply_text": "permission denied"}, {"reply_text": "queued"}):
        http, _ = windsor_server(**kw)
        with pytest.raises(windsor.WindsorError):
            windsor.publish_reel("https://v/x.mp4", "cap", "1784", "KEY", http=http)


def test_live_run_through_windsor(sandbox, monkeypatch):
    monkeypatch.setenv("POST_LIVE", "true"); monkeypatch.setenv("WINDSOR_API_KEY", "KEY"); monkeypatch.setenv("IG_USER_ID", "1784")
    monkeypatch.setattr(pipeline, "wait_for_url", lambda u, tries=24: True)
    http, calls = windsor_server()
    rc = pipeline.run(args(idea="barbell_60"), cfg=CFG, ideas=IDEAS, state={"posts": []}, windsor_http=http)
    assert rc == 0
    st = json.load(open(sandbox / "state" / "posted.json"))["posts"][0]
    assert st["status"] == "posted" and st["media_id"] == "1815"
    assert "raw.githubusercontent.com/deep4607u/halfscoop-reel/main/posts/" in calls[-1][1]["params"]["arguments"]["params"]["video_url"]


def test_windsor_failure_is_recorded(sandbox, monkeypatch):
    monkeypatch.setenv("POST_LIVE", "true"); monkeypatch.setenv("WINDSOR_API_KEY", "KEY"); monkeypatch.setenv("IG_USER_ID", "1784")
    monkeypatch.setattr(pipeline, "wait_for_url", lambda u, tries=24: True)
    http, _ = windsor_server(status=401)
    assert pipeline.run(args(idea="barbell_60"), cfg=CFG, ideas=IDEAS, state={"posts": []}, windsor_http=http) == 2
    assert json.load(open(sandbox / "state" / "posted.json"))["posts"][0]["status"] == "failed"
