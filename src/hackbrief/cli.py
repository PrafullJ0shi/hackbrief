"""hackbrief command line: hackbrief URL_OR_FILE [options] | hackbrief eval"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, agent, report
from .page import fetch, from_file


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "eval":
        p = argparse.ArgumentParser(prog="hackbrief eval")
        p.add_argument("--cases", default="evals/cases.json")
        p.add_argument("--mode", choices=["rules", "agent"], default="rules")
        p.add_argument("--out")
        p.add_argument("--save-briefs", metavar="DIR", help="write each brief as JSON")
        p.add_argument("--from-briefs", metavar="DIR", help="re-score saved briefs instead of running")
        a = p.parse_args(argv[1:])
        from .evals import run
        s = run(a.cases, a.mode, a.out, save_dir=a.save_briefs, from_briefs=a.from_briefs)
        print(json.dumps({k: v for k, v in s.items() if k != "rows"}, indent=1))
        return 0
    p = argparse.ArgumentParser(prog="hackbrief", description="Read a hackathon page and return verified facts.")
    p.add_argument("page", help="URL (Devpost, Unstop, Devfolio, any HTML) or a saved .txt/.html file")
    p.add_argument("--tz", default="Asia/Kolkata", help="your time zone (IANA name), default Asia/Kolkata")
    p.add_argument("--rules-only", action="store_true", help="do not call the model")
    p.add_argument("--json", action="store_true", help="print the brief as JSON")
    p.add_argument("--checklist", metavar="FILE", help="write a Markdown checklist")
    p.add_argument("--ics", metavar="FILE", help="write the deadline as a calendar event")
    p.add_argument("--trace", action="store_true", help="print the agent's tool calls")
    p.add_argument("--version", action="version", version=f"hackbrief {__version__}")
    a = p.parse_args(argv)
    try:
        page = from_file(a.page) if Path(a.page).exists() else fetch(a.page)
    except OSError as e:
        print(f"could not read {a.page}: {e}", file=sys.stderr)
        return 2
    b = agent.brief(page.text, page.title, page.url, a.tz, use_model=not a.rules_only)
    if a.json:
        print(json.dumps(b.to_dict(), indent=1, ensure_ascii=False))
    else:
        print(report.text_report(b))
    if a.trace:
        for s in b.steps:
            print(f"  tool {s['tool']}({json.dumps(s['args'])[:100]})", file=sys.stderr)
    if a.checklist:
        Path(a.checklist).write_text(report.checklist(b), encoding="utf-8")
    if a.ics:
        cal = report.ics(b)
        if cal:
            Path(a.ics).write_text(cal, encoding="utf-8", newline="")
        else:
            print("no deadline with a time zone, so no .ics written", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
