"""Minimal OpenAI-compatible chat client. Default endpoint: Pollinations (no key, anonymous tier)."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

DEFAULT_URL = "https://text.pollinations.ai/openai"
DEFAULT_MODEL = "openai"


class LLMError(RuntimeError):
    pass


def chat(messages: list[dict], tools: list[dict] | None = None, *, url: str | None = None,
         model: str | None = None, timeout: float = 90.0, retries: int = 3) -> dict:
    """POST a chat completion and return the first choice's message. Retries on 402/429/5xx and
    timeouts with exponential backoff (3, 6, 12 s). Set HACKBRIEF_LLM_URL, HACKBRIEF_LLM_MODEL and
    HACKBRIEF_LLM_KEY to use another OpenAI-compatible endpoint."""
    url = url or os.environ.get("HACKBRIEF_LLM_URL", DEFAULT_URL)
    body = {"model": model or os.environ.get("HACKBRIEF_LLM_MODEL", DEFAULT_MODEL),
            "messages": messages, "temperature": 0}
    if tools:
        body["tools"] = tools
    headers = {"Content-Type": "application/json", "User-Agent": "hackbrief/0.1"}
    if os.environ.get("HACKBRIEF_LLM_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["HACKBRIEF_LLM_KEY"]
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read().decode("utf-8"))
            msg = data["choices"][0]["message"]
            msg["_model"] = data.get("model", body["model"])
            return msg
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code not in (402, 429, 500, 502, 503, 504):
                break
        except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as e:
            last = repr(e)
        time.sleep(3 * 2 ** attempt)
    raise LLMError(f"model call failed: {last}")
