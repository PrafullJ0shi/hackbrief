"""Fetch a hackathon page as plain text. Adapters for Unstop and Devpost, plain HTML otherwise."""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass

UA = {"User-Agent": "Mozilla/5.0", "Accept": "text/html,application/json"}


@dataclass
class Page:
    url: str
    source: str   # "unstop-api", "devpost", "html", "file", "text"
    title: str
    text: str


def html_to_text(h: str) -> str:
    h = re.sub(r"<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", h, flags=re.S | re.I)
    h = re.sub(r"<br\s*/?>|</p>|</li>|</h\d>|</div>|</tr>|</section>", "\n", h, flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h))
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def _get(url: str, timeout: float = 30.0) -> str:
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        # Some sites (Devpost) refuse Python's HTTP client but serve curl, which ships with
        # Windows 10+, macOS and Linux. Fall back to it when present.
        if e.code == 403 and shutil.which("curl"):
            out = subprocess.run(["curl", "-sL", "--max-time", str(int(timeout)), "-A", "Mozilla/5.0", url],
                                 capture_output=True, timeout=timeout + 5)
            if out.returncode == 0 and out.stdout:
                return out.stdout.decode("utf-8", "replace")
        raise


def _unstop(url: str, oid: str) -> Page:
    c = json.loads(_get(f"https://unstop.com/api/public/competition/{oid}"))["data"]["competition"]
    parts = [c.get("title", "")]
    found = []

    def rec(x, d=0):
        if d > 6:
            return
        if isinstance(x, dict):
            if x.get("title") and x.get("start_date") and "display_text" in x:
                found.append(x)
            for v in x.values():
                rec(v, d + 1)
        elif isinstance(x, list):
            for v in x:
                rec(v, d + 1)
    rec(c.get("rounds"))
    seen = set()
    for r in found:
        if r.get("id") in seen:
            continue
        seen.add(r.get("id"))
        parts.append(f"Round: {r['title']}. Starts {r['start_date']}. Ends {r['end_date']}. "
                     + html_to_text(str(r.get("display_text") or "")))
    parts.append(html_to_text(c.get("details") or ""))
    return Page(url, "unstop-api", c.get("title", ""), "\n".join(parts))


def fetch(url: str) -> Page:
    m = re.search(r"unstop\.com/.*-(\d{6,8})(?:[/?#]|$)", url)
    if m:
        return _unstop(url, m.group(1))
    raw = _get(url)
    title = html.unescape((re.search(r"<title>(.*?)</title>", raw, re.S | re.I) or [None, ""])[1]).strip()
    text = html_to_text(raw)
    source = "html"
    if "devpost.com" in url:
        source = "devpost"
        try:
            text += "\n=== Official rules ===\n" + html_to_text(_get(url.rstrip("/") + "/rules"))
        except OSError:
            pass
    return Page(url, source, title, text)


def from_file(path: str) -> Page:
    with open(path, encoding="utf-8") as f:
        t = f.read()
    if "<html" in t[:2000].lower():
        t = html_to_text(t)
    return Page(path, "file", t.strip().splitlines()[0][:120] if t.strip() else "", t)
