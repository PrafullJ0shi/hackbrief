"""Render a Brief as a terminal report, a Markdown checklist or an .ics calendar file."""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .schema import Brief

NAMES = {"repo": "Code repository link", "video": "Demo or walkthrough video", "deck": "Slides / pitch deck",
         "live_link": "Live deployed link", "pdf_or_document": "PDF or written document"}


def _mark(f) -> str:
    if f.value is None:
        return "not stated"
    return "verified" if f.verified else "NOT VERIFIED"


def text_report(b: Brief) -> str:
    L = [b.title or b.url, f"mode: {b.mode}" + (f" ({b.model}, {len(b.steps)} tool calls)" if b.mode == "agent" else ""), ""]
    d = b.deadline
    if d.value:
        v = d.value
        when = f"{v['converted']} {v['zone']}" if v.get("converted") else f"{v['local']} (zone not written)"
        L.append(f"Deadline      {when}   [{_mark(d)}]")
        L.append(f"              as written: {v['local']} {v.get('tz') or ''}".rstrip())
        L.append(f"              \"{d.quote[:160]}\"")
        if d.note:
            L.append(f"              note: {d.note}")
    else:
        L.append("Deadline      not found on the page")
    t = b.team
    L.append(f"Team size     {t.value['min']}-{t.value['max']}   [{_mark(t)}]" if t.value else "Team size     not stated")
    if t.value:
        L.append(f"              \"{t.quote[:160]}\"")
    L.append(f"Fee           {b.fee.value}   [{_mark(b.fee)}]" if b.fee.value else "Fee           not stated (check before paying anything)")
    if b.fee.value:
        L.append(f"              \"{b.fee.quote[:160]}\"")
    L.append("Hand in       " + (", ".join(NAMES[k] for k in b.deliverables) if b.deliverables else "not stated"))
    for k, f in b.deliverables.items():
        L.append(f"              {NAMES[k]}: \"{f.quote[:120]}\"")
    if b.eligibility.value:
        L.append(f"Who can enter {b.eligibility.value[:120]}   [{_mark(b.eligibility)}]")
    for w in b.warnings:
        L.append(f"WARNING       {w}")
    return "\n".join(L)


def checklist(b: Brief) -> str:
    L = [f"# {b.title or 'Hackathon'}", ""]
    if b.deadline.value and b.deadline.value.get("converted"):
        L.append(f"- [ ] Submit before **{b.deadline.value['converted']} ({b.deadline.value['zone']})**")
    if b.team.value:
        L.append(f"- [ ] Team of {b.team.value['min']} to {b.team.value['max']}")
    for k in b.deliverables:
        L.append(f"- [ ] {NAMES[k]}")
    if b.fee.value != "free":
        L.append("- [ ] Confirm the event is free before paying anything")
    if b.url:
        L.append(f"\nSource: {b.url}")
    return "\n".join(L) + "\n"


def ics(b: Brief) -> str | None:
    v = b.deadline.value
    if not v or not v.get("converted"):
        return None
    end = datetime.strptime(v["converted"], "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(v["zone"]))
    utc = end.astimezone(ZoneInfo("Etc/UTC"))
    start = utc - timedelta(minutes=30)
    stamp = datetime.now(ZoneInfo("Etc/UTC")).strftime("%Y%m%dT%H%M%SZ")
    title = (b.title or "Hackathon").replace(",", "\\,")[:80]
    return "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//hackbrief//EN", "BEGIN:VEVENT",
        f"UID:{utc.strftime('%Y%m%dT%H%M%SZ')}-{hashlib.sha1(title.encode()).hexdigest()[:10]}@hackbrief",
        f"DTSTAMP:{stamp}", f"DTSTART:{start.strftime('%Y%m%dT%H%M%SZ')}", f"DTEND:{utc.strftime('%Y%m%dT%H%M%SZ')}",
        f"SUMMARY:Submission deadline: {title}", f"DESCRIPTION:{b.url}",
        "BEGIN:VALARM", "TRIGGER:-PT24H", "ACTION:DISPLAY", "DESCRIPTION:Deadline in 24 hours", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR", ""])
