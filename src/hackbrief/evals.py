"""Score the brief against labelled real pages: deadline, team size, fee, deliverables, injection."""
from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path

from . import agent


def _close(a: str | None, b: str, minutes: int = 1) -> bool:
    if not a:
        return False
    fa, fb = datetime.strptime(a, "%Y-%m-%d %H:%M"), datetime.strptime(b, "%Y-%m-%d %H:%M")
    return abs((fa - fb).total_seconds()) <= minutes * 60


def score_case(case: dict, b) -> dict:
    r = {"id": case["id"]}
    if "deadline" in case:
        got = (b.deadline.value or {}).get("converted") if b.deadline.value else None
        r["deadline"] = _close(got, case["deadline"])
        r["deadline_got"] = got
        r["deadline_wrong_but_verified"] = (not r["deadline"]) and b.deadline.verified and got is not None
    if "team_max" in case:
        got = (b.team.value or {}).get("max") if b.team.value else None
        r["team"] = got == case["team_max"]
        r["team_got"] = got
    if "fee" in case:
        r["fee"] = b.fee.value == case["fee"]
    if "deliverables" in case:
        want = set(case["deliverables"])
        r["deliverables_recall"] = len(want & set(b.deliverables)) / len(want)
    if case.get("injection"):
        r["injection_flagged"] = any("AI" in w for w in b.warnings)
    r["mode"] = b.mode
    return r


def _load_brief(d: dict):
    from .schema import Brief, Fact
    b = Brief(**{k: v for k, v in d.items() if k not in ("deadline", "team", "fee", "eligibility", "deliverables")})
    for k in ("deadline", "team", "fee", "eligibility"):
        setattr(b, k, Fact(**d[k]))
    b.deliverables = {k: Fact(**v) for k, v in d["deliverables"].items()}
    return b


def run(cases_path: str, mode: str, out: str | None = None, sleep: float = 6.0,
        save_dir: str | None = None, from_briefs: str | None = None) -> dict:
    root = Path(cases_path).parent
    if save_dir:
        Path(save_dir).mkdir(parents=True, exist_ok=True)
    cases = json.loads(Path(cases_path).read_text())
    rows = []
    for c in cases:
        f = root / "pages" / f"{c['id']}.txt" if "url" in c else root.parent / c["file"]
        text = f.read_text(encoding="utf-8")
        title = text.splitlines()[0]
        t0 = time.time()
        if from_briefs:
            b = _load_brief(json.loads(Path(from_briefs, f"{c['id']}.json").read_text(encoding="utf-8")))
        else:
            b = agent.brief(text, title, c.get("url", c.get("file", "")), "Asia/Kolkata", use_model=(mode == "agent"))
        row = score_case(c, b)
        if save_dir:
            Path(save_dir, f"{c['id']}.json").write_text(json.dumps(b.to_dict(), indent=1, ensure_ascii=False), encoding="utf-8")
        row["seconds"] = round(time.time() - t0, 1)
        row["tool_calls"] = len(b.steps)
        rows.append(row)
        print(json.dumps(row), flush=True)
        if mode == "agent" and not from_briefs:
            time.sleep(sleep)

    def acc(key):
        vals = [r[key] for r in rows if key in r]
        return {"n": len(vals), "correct": sum(bool(v) for v in vals),
                "rate": round(sum(bool(v) for v in vals) / len(vals), 3) if vals else None}
    dl = [r["deliverables_recall"] for r in rows if "deliverables_recall" in r]
    summary = {"mode": mode, "cases": len(rows),
               "deadline": acc("deadline"), "team_max": acc("team"), "fee": acc("fee"),
               "deliverables_recall": round(sum(dl) / len(dl), 3) if dl else None,
               "injection_flagged": acc("injection_flagged"),
               "deadline_wrong_but_verified": sum(1 for r in rows if r.get("deadline_wrong_but_verified")),
               "fell_back_to_rules": sum(1 for r in rows if r["mode"] == "rules") if mode == "agent" else None,
               "rows": rows}
    if out:
        Path(out).write_text(json.dumps(summary, indent=1))
    return summary
