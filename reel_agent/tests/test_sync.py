import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent"))
import pipeline

IDEAS = {i["id"]: i for i in json.load(open(os.path.join(os.path.dirname(__file__), "..", "agent", "ideas.json")))["ideas"]}
synth = lambda text: 0.07 * len(text)


def _plan(i):
    idea = IDEAS[i]
    spec = json.loads(json.dumps(idea["spec"]))
    return pipeline.plan_voice(idea, spec, synth)


def test_quiz_answer_is_spoken_when_it_lights_up():
    s = _plan("quiz_rpe")
    vo = s["voiceover"]
    assert abs(s["t_rev"] - vo[2]["at"]) < 0.3          # answer line starts at the reveal
    assert abs(s["t_opt0"] - vo[1]["at"]) < 0.01          # options appear as they are read
    assert s["t_rev"] - s["t_cd0"] >= 2.9                 # a real 3 second countdown


def test_clock_hand_reaches_each_block_when_its_line_starts():
    s = _plan("clock_gymday")
    anchors = dict((int(h), t) for h, t in s["anchors"])
    starts = [v["at"] for v in s["voiceover"]]
    for hour, at in zip((6, 8, 13, 18, 22), starts[1:6]):
        assert abs(anchors[hour] - at) < 0.2
    ts = [t for _, t in s["anchors"]]
    assert ts == sorted(ts)


def test_calendar_squares_match_the_spoken_days():
    s = _plan("calendar_30")
    a = dict(s["cal_anchors"])
    assert abs(a[14] - s["voiceover"][-3]["at"]) < 0.2 and abs(a[29] - s["voiceover"][-2]["at"]) < 0.2
