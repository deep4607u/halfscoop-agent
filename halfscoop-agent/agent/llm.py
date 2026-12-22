"""LLM abstraction supporting Anthropic (Claude) and Google Gemini."""
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import env, ROOT

DEFAULT_CLAUDE_MODEL = "claude-sonnet-5-5"
DEFAULT_GEMINI_MODEL = "gemini-2.0-flash"


def _get_provider() -> str:
    return env("LLM_PROVIDER", "gemini").lower()


def _get_model(provider: str) -> str:
    if provider == "anthropic":
        return env("CLAUDE_MODEL", DEFAULT_CLAUDE_MODEL)
    return env("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)


def _gemini_client():
    from google import genai
    api_key = env("GEMINI_API_KEY", required=True)
    return genai.Client(api_key=api_key)


def _anthropic_client():
    import anthropic
    return anthropic.Anthropic(api_key=env("ANTHROPIC_API_KEY", required=True))


def extract_json(text: str) -> Any:
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    s = m.group(1) if m else text
    idx = [i for i in (s.find("["), s.find("{")) if i != -1]
    if not idx:
        raise ValueError("No JSON found in model output")
    obj, _ = json.JSONDecoder().raw_decode(s[min(idx):])
    return obj


def _json_from_gemini(response) -> Any:
    text = response.text or ""
    return extract_json(text)


def _json_from_anthropic(msg) -> Any:
    texts = [b.text for b in msg.content if getattr(b, "type", "") == "text" and b.text]
    last_err = None
    for cand in ([texts[-1]] if texts else []) + ["\n".join(texts)]:
        try:
            return extract_json(cand)
        except Exception as e:
            last_err = e
    raise ValueError(f"Model returned no parseable JSON: {last_err}")


def _retry_with_backoff(fn, max_retries: int = 3, base_delay: float = 2.0) -> Any:
    """Retry function with exponential backoff for rate limit errors."""
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            err_str = str(e).lower()
            if "429" in err_str or "rate limit" in err_str or "quota" in err_str:
                if attempt < max_retries - 1:
                    delay = base_delay * (2 ** attempt)
                    print(f"Rate limited, waiting {delay}s before retry {attempt + 1}/{max_retries}")
                    time.sleep(delay)
                    continue
            raise


def ask_json(system: str, prompt: str, max_tokens: int = 3000, manual_llm: bool = False) -> Any:
    """Call LLM with system prompt and user prompt, return parsed JSON."""
    provider = _get_provider()

    if manual_llm:
        prompt_file = ROOT / "llm_prompts" / f"prompt_{int(time.time() * 1000)}.txt"
        prompt_file.parent.mkdir(exist_ok=True)
        prompt_file.write_text(f"SYSTEM:\n{system}\n\nUSER:\n{prompt}")
        print(f"\n=== LLM PROMPT SAVED TO: {prompt_file} ===")
        print("Please respond with the expected JSON output in the format:")
        print("```json")
        print("{...your JSON here...}")
        print("```")
        response = input("\nYour JSON response: ")
        return extract_json(response)

    def _call_anthropic():
        client = _anthropic_client()
        msg = client.messages.create(
            model=_get_model("anthropic"),
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}]
        )
        return _json_from_anthropic(msg)

    def _call_gemini():
        client = _gemini_client()
        model = _get_model("gemini")
        full_prompt = f"System: {system}\n\nUser: {prompt}"
        response = client.models.generate_content(model=model, contents=full_prompt)
        return _json_from_gemini(response)

    if provider == "anthropic":
        return _retry_with_backoff(_call_anthropic)
    else:
        return _retry_with_backoff(_call_gemini)


def research_json(system: str, prompt: str, max_searches: int = 10, max_tokens: int = 8000) -> Any:
    """Claude with web search tool - fallback to regular ask_json for Gemini."""
    provider = _get_provider()

    if provider == "anthropic":
        import anthropic
        client = anthropic.Anthropic(api_key=env("ANTHROPIC_API_KEY", required=True))
        messages = [{"role": "user", "content": prompt}]
        tools = [{"type": "web_search_20250305", "name": "web_search", "max_uses": max_searches}]
        for _ in range(6):
            msg = client.messages.create(
                model=_get_model("anthropic"),
                max_tokens=max_tokens,
                system=system,
                messages=messages,
                tools=tools
            )
            if msg.stop_reason == "pause_turn":
                messages.append({"role": "assistant", "content": msg.content})
                continue
            return _json_from_anthropic(msg)
        raise RuntimeError("Research call did not finish")
    else:
        # For Gemini, use regular ask_json with a note that web search isn't available
        enhanced_prompt = prompt + "\n\nNote: Web search tool not available. Use your training knowledge to find the best current information."
        return ask_json(system, enhanced_prompt, max_tokens)