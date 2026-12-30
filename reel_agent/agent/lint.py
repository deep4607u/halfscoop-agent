"""Safety checks for ideas and captions. Everything here is deterministic: no model decides whether a post may go out."""
import json
import re

BANNED = ["guaranteed", "guarantee", "cure", "detox", "miracle", "lose weight fast", "burn fat fast", "steroid",
          "sarm", "before and after", "kg in", "days to abs", "fat burner", "spot reduce"]
TEMPLATES = {
    "versus": {}, "tips": {"items": (2, 5)}, "myth": {"items": (1, 3)}, "timer": {"points": (1, 3)},
    "form": {}, "tier": {"items": (2, 6)}, "week": {"days": (3, 7)}, "growth": {"bars": (2, 6)},
    "dodont": {"items": (2, 5)}, "poll": {}, "ladder": {"items": (3, 5)}, "barbell": {"plates": (1, 7)},
    "checklist": {"items": (3, 6)}, "quiz": {"options": (3, 3)}, "clock": {"blocks": (2, 5)}, "calendar": {},
}
LIMITS = {"title": 24, "subtitle": 28, "end_title": 16, "end_sub": 28}


def lint_caption(text, keywords=()):
    """Returns (errors, warnings)."""
    errs, warns = [], []
    if len(text) > 2200:
        errs.append("caption is over 2200 characters")
    first = text.strip().split("\n")[0]
    if len(first) > 125:
        warns.append("first line is %d characters; the feed cuts it at 125" % len(first))
    tags = re.findall(r"#\w+", text)
    if len(tags) > 5:
        errs.append("%d hashtags; Instagram allows 5" % len(tags))
    if re.search(r"https?://|www\.", text):
        errs.append("links are dead text in captions")
    if "\u2014" in text or "\u2013" in text:
        errs.append("em or en dash in caption")
    low = text.lower()
    for b in BANNED:
        if b in low:
            errs.append("banned phrase: " + b)
    asks = len(re.findall(r"\b(save this|comment [A-Za-z]+|comment your|send this|share this|tell me)\b", low))
    if asks != 1:
        warns.append("%d calls to action (want exactly 1)" % asks)
    for k in keywords:
        if k.lower() not in low:
            warns.append("search phrase missing: " + k)
    return errs, warns


def _words(s):
    return len(str(s).split())


def validate_idea(idea):
    """Raise ValueError with a plain message if an idea may not be rendered."""
    t = idea.get("template")
    if t not in TEMPLATES:
        raise ValueError("unknown template %r" % t)
    spec = idea.get("spec") or {}
    for k, mx in LIMITS.items():
        if len(spec.get(k, "")) > mx:
            raise ValueError("%s is longer than %d characters: %r" % (k, mx, spec.get(k)))
    for key, (lo, hi) in TEMPLATES[t].items():
        n = len(spec.get(key, []))
        if not lo <= n <= hi:
            raise ValueError("%s needs %d to %d entries, has %d" % (key, lo, hi, n))
    blob = str(spec).lower() + " " + str(idea.get("voice", "")).lower()
    for b in BANNED:
        if b in blob:
            raise ValueError("banned phrase in content: " + b)
    if t != "poll" and "%" in str(spec):
        raise ValueError("percent figures are only allowed on real poll data")
    for it in spec.get("items", []) if t in ("tips", "dodont", "checklist") else []:
        txt = it if isinstance(it, str) else it.get("text", "")
        if _words(txt) > 8:
            raise ValueError("item is longer than 8 words: %r" % txt)
    v = idea.get("voice") or {}
    if "?" not in json.dumps(v, ensure_ascii=False):  # owner rule: every reel asks the viewer a spoken question
        raise ValueError("voice has no question (owner rule: every reel needs a spoken question)")
    if t in ("week", "dodont", "ladder", "checklist", "tier"):
        key = {"week": "days", "tier": "items"}.get(t, "items")
        if len(v.get("items", [])) != len(spec.get(key, [])):
            raise ValueError("voice.items must have one line per %s" % key)
    if t == "growth" and len(v.get("items", [])) != len(spec.get("bars", [])):
        raise ValueError("voice.items must have one line per bar")
    if t == "barbell" and len(v.get("items", [])) != len(spec.get("plates", [])):
        raise ValueError("voice.items must have one line per plate")
    if t == "myth" and len(v.get("pairs", [])) != len(spec.get("items", [])):
        raise ValueError("voice.pairs must have one [myth, fact] per pair")
    if t == "timer" and len(v.get("points", [])) != len(spec.get("points", [])):
        raise ValueError("voice.points must have one line per point")
    if t in ("tips", "versus", "form", "poll") and not v.get("timed"):
        raise ValueError("voice.timed is required for " + t)
    errs, _ = lint_caption(idea.get("caption", ""), idea.get("keywords", []))
    if errs:
        raise ValueError("caption: " + "; ".join(errs))
    if not idea.get("id") or not re.match(r"^[a-z0-9_]{3,40}$", idea["id"]):
        raise ValueError("id must be 3 to 40 lowercase letters, digits or _")
    return True
