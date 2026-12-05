"""Rule-based extractor. Used as the fallback when the model is unavailable, and as the eval baseline."""
from __future__ import annotations

import re

from .schema import Brief, Fact, DELIVERABLES
from .tools import convert_timezone, find_datetimes, find_injections, infer_zone

DEADLINE_WORDS = [("submission deadline", 5), ("deadline", 4), ("submit", 3), ("submission", 3),
                  ("due", 2), ("closes", 1), ("ends", 1)]
NOT_DEADLINE = ("registration", "register", "results", "winners", "announce", "judging", "webinar",
                "workshop", "kickoff", "starts")
DELIV = {
    "repo": r"github|repository|repo\b|source code",
    "video": r"video|screen recording|walkthrough",
    "deck": r"\bppt\b|pitch deck|slide|presentation",
    "live_link": r"deployed|live (link|demo|url|deployment)|working demo link|hosted",
    "pdf_or_document": r"\bpdf\b|one-page|document",
}
REQUIRE = r"submit|must|required|include|provide|upload|share|deliverable|what to submit|submission"


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if len(p.strip()) > 3]


def pick_deadline(text: str):
    best = None
    for s in sentences(text):
        low = s.lower()
        score = max((w for k, w in DEADLINE_WORDS if k in low), default=0)
        if score == 0:
            continue
        if any(k in low for k in NOT_DEADLINE) and "submission" not in low:
            score -= 3
        for d in find_datetimes(s):
            sc = score + (1 if d["has_time"] else 0) + (1 if d["tz"] else 0)
            key = (sc, d["local"])
            if best is None or key > best[0]:
                best = (key, d, s)
    return best


def team_size(text: str):
    pats = [
        r"team size[^0-9\n]{0,20}(\d)\s*(?:-|–|to)\s*(\d)",
        r"teams? of (?:up to )?(\d)\s*(?:-|–|to)\s*(\d)",
        r"(\d)\s*(?:-|–|to)\s*(\d)\s*members",
        r"teams? of up to (\w+) members",
    ]
    words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
    for s in sentences(text):
        low = s.lower()
        for p in pats:
            m = re.search(p, low)
            if m:
                g = m.groups()
                if len(g) == 1:
                    return {"min": 1, "max": words.get(g[0], int(g[0]) if g[0].isdigit() else 0)}, s
                return {"min": int(g[0]), "max": int(g[1])}, s
        if re.search(r"individual participation|solo challenge|no teams|individually only|team size: 1 member", low):
            return {"min": 1, "max": 1}, s
    return None, ""


def fee(text: str):
    for s in sentences(text):
        low = s.lower()
        if re.search(r"(registration|entry|participation) fee[^.]{0,15}(free|nil|none|0\b)|free (entry|to (participate|enter|join))|registration costs\? nada|participation is (completely )?free|free of cost", low):
            return "free", s
        if re.search(r"(registration|entry|participation) fee (of|is) (rs|inr|₹|\$)\s?\d", low):
            return "paid", s
    return None, ""


def deliverables(text: str) -> dict:
    out = {}
    for s in sentences(text):
        low = s.lower()
        if not re.search(REQUIRE, low):
            continue
        for k, rx in DELIV.items():
            if k not in out and re.search(rx, low):
                out[k] = Fact(True, s[:300], True)
    return out


def eligibility(text: str):
    for s in sentences(text):
        low = s.lower()
        if len(s) > 30 and re.search(r"open to|eligib|who can (participate|join)|students only|ages? \d+\+", low):
            return s[:200], s
    return None, ""


def extract(text: str, title: str = "", url: str = "", to_zone: str = "Asia/Kolkata") -> Brief:
    b = Brief(title=title, url=url, mode="rules")
    dl = pick_deadline(text)
    if dl:
        _, d, s = dl
        val = {"local": d["local"], "tz": d["tz"], "converted": None, "zone": to_zone}
        note = ""
        if not d["tz"]:
            z, why = infer_zone(text, d["local"])
            if z:
                val["tz"], note = z, f"time zone not in this sentence; inferred: {why}"
            else:
                note = "no time zone written on the page"
        if val["tz"]:
            val["converted"] = convert_timezone(d["local"], val["tz"], to_zone)["output"]
        b.deadline = Fact(val, s[:300], True, note)
    t, s = team_size(text)
    if t:
        b.team = Fact(t, s[:300], True)
    f, s = fee(text)
    if f:
        b.fee = Fact(f, s[:300], True)
    b.deliverables = deliverables(text)
    e, s = eligibility(text)
    if e:
        b.eligibility = Fact(e, s[:300], True)
    b.warnings = [f"Page text addressed to AI tools (ignored): {w}" for w in find_injections(text)]
    return b
