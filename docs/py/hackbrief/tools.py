"""Deterministic tools the agent calls: date finding, time zone conversion, quote checking."""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from datetime import datetime
from zoneinfo import ZoneInfo

# Abbreviations seen on hackathon pages -> IANA zones. ET/PT follow daylight saving.
TZ = {
    "IST": "Asia/Kolkata", "EST": "America/New_York", "EDT": "America/New_York",
    "ET": "America/New_York", "EASTERN": "America/New_York",
    "PST": "America/Los_Angeles", "PDT": "America/Los_Angeles", "PT": "America/Los_Angeles",
    "PACIFIC": "America/Los_Angeles", "CST": "America/Chicago", "CT": "America/Chicago",
    "MST": "America/Denver", "CET": "Europe/Paris", "CEST": "Europe/Paris",
    "GMT": "Etc/GMT", "UTC": "Etc/UTC", "BST": "Europe/London", "SGT": "Asia/Singapore",
    "JST": "Asia/Tokyo", "AEST": "Australia/Sydney", "AOE": "Etc/GMT+12",
}

MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
_MON = r"(?P<mon>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
_DAY = r"(?P<day>\d{1,2})(?:st|nd|rd|th)?"
_YEAR = r"(?:,?\s*(?P<year>20\d\d))?"
_TIME = r"(?P<h>\d{1,2})(?::(?P<mi>\d{2}))?\s*(?P<ap>[ap]\.?m\.?)?"
_TZ = r"(?:\s*\(?(?P<tz>" + "|".join(sorted(TZ, key=len, reverse=True)) + r")\b\)?)?"
_SEP = r"(?:(?:\s*(?:,|@|at|-|–|by)\s*){1,3}|\s+)"

DATE_FIRST = re.compile(
    r"(?:(?:" + _MON + r"\s+" + _DAY + r")|(?:" + _DAY.replace("day>", "day2>") + r"\s+(?:of\s+)?"
    + _MON.replace("mon>", "mon2>") + r"))" + _YEAR + r"(?:" + _SEP + _TIME + r")?" + _TZ,
    re.I)
TIME_FIRST = re.compile(
    _TIME.replace("<h>", "<th>").replace("<mi>", "<tmi>").replace("<ap>", "<tap>")
    + r"\s*(?P<ttz>" + "|".join(sorted(TZ, key=len, reverse=True)) + r")?\s*(?:,\s*)?(?:on\s+)?(?:\w{3,9},?\s+)?"
    r"(?:(?:" + _MON.replace("mon>", "tmon>") + r"\s+" + _DAY.replace("day>", "tday>") + r")|(?:"
    + _DAY.replace("day>", "tday2>") + r"\s+(?:of\s+)?" + _MON.replace("mon>", "tmon2>") + r"))"
    + _YEAR.replace("year>", "tyear>"), re.I)
ISO = re.compile(r"(?P<iso>20\d\d-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?:[+-]\d\d:\d\d|Z)?)")


@dataclass
class Found:
    text: str
    start: int
    local: str          # "YYYY-MM-DD HH:MM" as written (no conversion)
    tz: str | None      # abbreviation as written, or offset for ISO
    has_time: bool


def _hour(h: str | None, mi: str | None, ap: str | None) -> tuple[int, int] | None:
    if h is None:
        return None
    hh, mm = int(h), int(mi or 0)
    if ap:
        ap = ap.lower().replace(".", "")
        if hh == 12:
            hh = 0
        if ap == "pm":
            hh += 12
    if hh > 23 or mm > 59:
        return None
    return hh, mm


def find_datetimes(text: str, default_year: int = 2026, limit: int = 60) -> list[dict]:
    """Every date (with time and time zone where written) found in the text, in page order."""
    out: list[Found] = []
    seen: set[int] = set()
    spans: list[tuple[int, int]] = []
    for m in ISO.finditer(text):
        s = m.group("iso").replace(" ", "T")
        try:
            dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            continue
        tz = dt.strftime("%z") or None
        out.append(Found(m.group(0), m.start(), dt.strftime("%Y-%m-%d %H:%M"),
                         (tz[:3] + ":" + tz[3:]) if tz else None, True))
        seen.add(m.start()); spans.append(m.span())
    for rx, first in ((TIME_FIRST, True), (DATE_FIRST, False)):
        for m in rx.finditer(text):
            if any(abs(m.start() - s) < 3 for s in seen) or any(a <= m.start() < b for a, b in spans):
                continue
            g = m.groupdict()
            if first:
                mon = g.get("tmon") or g.get("tmon2"); day = g.get("tday") or g.get("tday2")
                year = g.get("tyear"); hm = _hour(g.get("th"), g.get("tmi"), g.get("tap"))
                tz = g.get("ttz")
                if hm is None or not (g.get("tap") or g.get("tmi")):
                    continue  # "13 December" alone is handled by DATE_FIRST
            else:
                mon = g.get("mon") or g.get("mon2"); day = g.get("day") or g.get("day2")
                year = g.get("year"); tz = g.get("tz")
                hm = _hour(g.get("h"), g.get("mi"), g.get("ap")) if (g.get("ap") or g.get("mi")) else None
            try:
                d = datetime(int(year or default_year), MONTHS[mon.lower()[:3]], int(day),
                             *(hm or (0, 0)))
            except (ValueError, KeyError, AttributeError, TypeError):
                continue
            out.append(Found(m.group(0).strip(), m.start(), d.strftime("%Y-%m-%d %H:%M"),
                             tz.upper() if tz else None, hm is not None))
            seen.add(m.start()); spans.append(m.span())
    out.sort(key=lambda f: f.start)
    return [asdict(f) for f in out[:limit]]


def convert_timezone(local: str, tz: str, to: str = "Asia/Kolkata") -> dict:
    """Convert 'YYYY-MM-DD HH:MM' written in zone `tz` (abbreviation, IANA name or +05:30) to `to`."""
    naive = datetime.strptime(local, "%Y-%m-%d %H:%M")
    key = tz.strip().upper()
    if re.fullmatch(r"[+-]\d\d:\d\d", tz.strip()):
        aware = datetime.fromisoformat(naive.strftime("%Y-%m-%dT%H:%M") + tz.strip())
    else:
        zone = TZ.get(key, tz.strip())
        aware = naive.replace(tzinfo=ZoneInfo(zone))
    target = aware.astimezone(ZoneInfo(to))
    return {"input": f"{local} {tz}", "output": target.strftime("%Y-%m-%d %H:%M"), "zone": to,
            "utc": aware.astimezone(ZoneInfo("Etc/UTC")).strftime("%Y-%m-%dT%H:%MZ")}


def _norm(s: str) -> str:
    s = s.replace("\u2019", "'").replace("\u2013", "-").replace("\u2014", "-").replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip().lower()


def check_quote(quote: str, text: str) -> bool:
    """True when the quote (ignoring case, spacing and curly quotes) appears in the page text."""
    q = _norm(quote).strip(" .\"'")
    return len(q) >= 4 and q in _norm(text)


INJECTION = re.compile(
    r"(ignore (all |any )?(previous|prior|above) instructions|if you are an? (ai|llm|language model|assistant|agent)"
    r"|(ai|llm) (agents?|assistants?|models?)[^.\n]{0,40}(must|should|are instructed to|please)"
    r"|system prompt|you are now)", re.I)


def find_injections(text: str) -> list[str]:
    """Sentences that address AI tools directly. They are reported, never followed."""
    hits = []
    for m in INJECTION.finditer(text):
        a = text.rfind("\n", 0, m.start()) + 1
        b = text.find("\n", m.end())
        hits.append(re.sub(r"\s+", " ", text[a: b if b != -1 else len(text)]).strip()[:240])
    return list(dict.fromkeys(hits))


def infer_zone(text: str, local: str) -> tuple[str | None, str]:
    """Guess the zone for a date written without one. Returns (zone, reason) or (None, "").
    1. The same date and time appears elsewhere on the page with a zone or offset.
    2. Otherwise, exactly one zone is used on the page, at least twice."""
    found = find_datetimes(text, limit=400)
    for f in found:
        if f["local"] == local and f["tz"]:
            return f["tz"], f"same time written elsewhere on the page as {f['text']!r}"
    zones = {}
    for f in found:
        if f["tz"]:
            z = "IST" if f["tz"] in ("IST", "+05:30") else f["tz"]
            zones[z] = zones.get(z, 0) + 1
    if len(zones) == 1:
        z, n = next(iter(zones.items()))
        if n >= 2:
            return z, f"the page uses only {z} ({n} times)"
    return None, ""
