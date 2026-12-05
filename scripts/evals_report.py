"""Write docs/EVALS.md and docs/examples/index.json from evals/results-*.json."""
import json
import pathlib

root = pathlib.Path(__file__).resolve().parent.parent
R = json.loads((root / "evals" / "results-rules.json").read_text())
A = json.loads((root / "evals" / "results-agent.json").read_text())
cases = {c["id"]: c for c in json.loads((root / "evals" / "cases.json").read_text())}


def rate(s, k):
    v = s[k]
    return f"{v['correct']}/{v['n']} ({v['rate']:.0%})" if v and v.get("n") else "-"


def sub(summary, holdout):
    rows = [r for r in summary["rows"] if cases[r["id"]].get("holdout", False) == holdout]
    out = {}
    for k in ("deadline", "team"):
        v = [r[k] for r in rows if k in r]
        out[k] = f"{sum(v)}/{len(v)}" if v else "-"
    return out


L = ["# Evaluation", "",
     "37 pages with hand-checked labels: 25 hackathons from the author's own entry list (12 Devpost, 12 Unstop,",
     "1 synthetic page with a prompt-injection line) and 12 hold-out Unstop pages picked at random (seed 7) from",
     "an open-hackathon list, labelled only with the team size Unstop stores as structured data.",
     "Page snapshots are in `evals/pages/`, labels in `evals/cases.json`. A deadline counts as correct when the",
     "converted time is within one minute of the label (some pages say 11:59 PM, others 12:00 AM).", "",
     "Reproduce: `hackbrief eval --mode rules` and `hackbrief eval --mode agent` (the agent needs network access).", "",
     "| Measure | Rules only | Agent (model + tools + checks) |", "|---|---:|---:|",
     f"| Deadline correct, all labelled pages | {rate(R,'deadline')} | {rate(A,'deadline')} |",
     f"| Team size correct | {rate(R,'team_max')} | {rate(A,'team_max')} |",
     f"| Fee correct | {rate(R,'fee')} | {rate(A,'fee')} |",
     f"| Deliverables recall | {R['deliverables_recall']:.0%} | {A['deliverables_recall']:.0%} |",
     f"| Injection line flagged and ignored | {rate(R,'injection_flagged')} | {rate(A,'injection_flagged')} |",
     f"| Wrong deadline shown as verified | {R['deadline_wrong_but_verified']} | {A['deadline_wrong_but_verified']} |",
     f"| Fell back to rules (model error) | - | {A['fell_back_to_rules']} of {A['cases']} |",
     "", "### Hold-out pages only (team size)", "",
     "| | Rules only | Agent |", "|---|---:|---:|",
     f"| Team size correct | {sub(R, True)['team']} | {sub(A, True)['team']} |", "",
     "## Honest notes", "",
     "- The rules were written while reading the 25 non-hold-out pages, so their score there is optimistic.",
     "  The hold-out rows are the fairer comparison.",
     "- Several hold-out pages state the team size only in Unstop's sidebar, not in the page text, so neither",
     "  mode can find it; the brief then says \"not stated\" instead of guessing.",
     "- Two labels were corrected after looking at results; both corrections are recorded in",
     "  `evals/cases.json`. The OfEd deadline had been copied from Unstop's round-close field instead of the",
     "  time stated on the page. The two BuildX events (TryHackingMe, CodeEncoders) had been labelled free,",
     "  but the agent quoted a Rs 399 Round 3 fee that the labels missed. Before the fee fix the rules scored",
     "  6/6 on fees and the agent 4/6.",
     "- The model is the free anonymous tier of Pollinations (an OpenAI-compatible endpoint). It sometimes",
     "  returns HTTP 402, 413 or 429; the agent retries, then falls back to the rules and says so.",
     "", "## Per page", "", "| Page | Mode used | Deadline (IST) | Correct | Team | Tool calls |", "|---|---|---|---|---|---:|"]
for r in A["rows"]:
    L.append(f"| {r['id']} | {r['mode']} | {r.get('deadline_got') or '-'} | {('yes' if r.get('deadline') else 'no') if 'deadline' in r else '-'} | "
             f"{r.get('team_got') if 'team' in r else '-'} | {r['tool_calls']} |")
(root / "docs" / "EVALS.md").write_text("\n".join(L) + "\n")
idx = []
for r in A["rows"]:
    f = root / "docs" / "examples" / f"{r['id']}.json"
    if f.exists():
        b = json.loads(f.read_text())
        idx.append({"id": r["id"], "title": (b.get("title") or r["id"])[:80]})
(root / "docs" / "examples" / "index.json").write_text(json.dumps(idx, indent=1))
print("\n".join(L[:24]))
