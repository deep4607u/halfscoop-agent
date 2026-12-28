"""Optional: ask Claude for a NEW idea when the bank runs out. Off by default (config llm.enabled).
The reply goes through the same deterministic validator as every hand-written idea. UNTESTED against the live API."""
import json
import os
import urllib.request

import lint

PROMPT = """You write one new Instagram Reel idea for a fitness and gym channel (halfscoop_3) as JSON only.
Template: {template}. Do not repeat these topics: {recent}.
Rules: no medical claims, no promises of results, no numbers you cannot stand behind, no percentages, no before/after.
Keep it basic and widely accepted. Narration is calm Hindi in Devanagari, one short line per on-screen item.
Fields: id (lowercase_with_underscores), template, spec, voice, caption (English, 1 call to action, 3 to 4 hashtags,
ends with #halfscoop), keywords (2 search phrases that appear in the caption).
spec limits: title <=24 chars, subtitle <=28, end_title <=16, end_sub <=28, items <=8 words each.
Example for template dodont: {example}
Reply with the JSON object only."""


def generate(cfg, template, recent, example, http=None):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    body = json.dumps({"model": cfg["llm"]["model"], "max_tokens": 1800, "messages": [
        {"role": "user", "content": PROMPT.format(template=template, recent=", ".join(recent[-15:]) or "none",
                                                    example=json.dumps(example, ensure_ascii=False))}]}).encode()
    if http is None:
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, method="POST", headers={
            "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read().decode())
    else:
        data = http(body)
    text = "".join(b.get("text", "") for b in data.get("content", []))
    text = text[text.index("{"): text.rindex("}") + 1]
    idea = json.loads(text)
    idea["template"] = template
    lint.validate_idea(idea)
    return idea
