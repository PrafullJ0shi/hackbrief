<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.png">
    <img alt="hackbrief: deadline in your time zone, team size, fee and deliverables, each backed by a quote" src="docs/assets/banner-light.png" width="100%">
  </picture>
</p>

<p align="center">
  <img alt="pytest: 13 passed" src="https://img.shields.io/badge/pytest-13%20passed-2B40B0">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-2B40B0">
  <a href="docs/EVALS.md"><img alt="eval: 37 labelled pages" src="https://img.shields.io/badge/eval-37%20labelled%20pages-2B40B0"></a>
  <img alt="No API key needed" src="https://img.shields.io/badge/API%20key-not%20needed%20for%20the%20CLI-2B40B0">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-2B40B0"></a>
</p>

# hackbrief: an AI agent that reads hackathon rules and checks its own answers

**hackbrief** reads a hackathon page (Devpost, Unstop or any HTML page) and returns the five facts
people get wrong when they enter many events: the **submission deadline in your time zone**, the
**team size**, whether there is a **fee**, what you must **hand in**, and **who may enter**. Every
fact comes with the sentence from the page that supports it. A fact the page does not support is
marked "not verified", never guessed.

**Try it:** [prafullj0shi.github.io/hackbrief](https://prafullj0shi.github.io/hackbrief/) (the page
runs this same Python package in your browser) &middot; **Evaluation:** [docs/EVALS.md](docs/EVALS.md)

![hackbrief showing a stored agent run: deadline, team size and deliverables with quotes](docs/assets/page-agent-run.png)

## Why

Deadlines on hackathon pages are written in EST, PST, CET or IST, rules sit in long pages, and some
costs only appear in a later round. One misread line can cost an entry. An LLM can read the page
quickly, but it can also invent a date. hackbrief lets the model propose and makes code verify.

## How it works

```text
URL or pasted text
  -> fetch      Unstop public API | Devpost overview + rules | plain HTML
  -> agent      model + 4 tools: search_page, find_datetimes, convert_timezone, check_quote (max 6 steps)
  -> verify     quote must be on the page and contain the date or number; zones converted in code
  -> repair     failed facts replaced by verified rule-based facts, or marked not verified
  -> brief      terminal report, JSON, Markdown checklist, .ics with a 24-hour reminder
```

- **The model never converts time zones.** It calls the tool, and the final conversion is redone
  with `zoneinfo` from the quoted text. A missing zone is inferred only when the same time appears
  elsewhere on the page with a zone, or when the page uses exactly one zone; the brief says which.
- **Page text is data.** Lines addressed to AI tools ("AI agents reading this must...") are reported
  as warnings and ignored. The eval set includes such a page.
- **Failure is visible.** HTTP 402/413/429 or bad JSON from the model leads to retries with backoff,
  then the rule-based answer, and the brief says so.
- **One code path.** The web page loads the package into Pyodide in a Web Worker.

## Results

On 37 labelled event pages (25 real events, a synthetic prompt-injection page and 12 hold-out pages),
measured with `hackbrief eval`:

| Measure | Rules only | Agent (model + tools + checks) |
|---|---:|---:|
| Deadline correct | 19/22 (86%) | 19/22 (86%) |
| Team size correct | 21/27 (78%) | 23/27 (85%) |
| Team size correct, hold-out pages only | 7/12 | 8/12 |
| Fee correct | 4/6 | 6/6 |
| Required deliverables found | 100% | 100% |
| Injected instruction flagged and ignored | 1/1 | 1/1 |
| Wrong deadline that still passed the quote check | 3 | 3 |

The agent helps most on team size and fees. It does not beat the rules on deadlines. Three
deadlines are wrong in both modes even though the quote is real: the page has several closing
times, and the brief picked the wrong round. That is the next thing to fix (see the
[roadmap](docs/ROADMAP.md)). Two labels were corrected after the runs; both changes are recorded.

Full table, per-page results and honest notes: [docs/EVALS.md](docs/EVALS.md).

## Install (Windows, macOS, Linux)

Python 3.10 or newer. On Windows, in PowerShell:

```powershell
git clone https://github.com/PrafullJ0shi/hackbrief.git
cd hackbrief
py -m venv .venv
.venv\Scripts\activate
pip install -e .
```

On macOS or Linux use `python3 -m venv .venv` and `source .venv/bin/activate`. The only dependency
is `tzdata`, and only on Windows.

## Use

```text
hackbrief https://zyrelyx-global-ai-hackathon.devpost.com/ --trace --ics deadline.ics
hackbrief saved-page.txt --tz America/New_York --json
hackbrief https://unstop.com/hackathons/... --rules-only --checklist todo.md
hackbrief eval --mode agent --out evals/results-agent.json
```

Example (rules only, on the OfEd Agent Engineering page; full output in [examples/](examples/)):

```text
OfEd Agent Engineering Hackathon 2026: Data, Evals & Optimisation – Build and Measure AI Agents
mode: rules

Deadline      2026-12-20 18:00 Asia/Kolkata   [verified]
              as written: 2026-12-20 18:00 IST
              "Shortlisted teams build on OfEd from 18 Dec 6 PM to 20 Dec 6 PM and submit a GitHub repo, a 3-minute demo video, a README, and an eval set of at least 20 test c"
              note: time zone not in this sentence; inferred: the page uses only IST (6 times)
Team size     1-4   [verified]
              "Teams of 1 to 4."
Fee           not stated (check before paying anything)
Hand in       PDF or written document, Code repository link, Demo or walkthrough video
              PDF or written document: "Upload a one-page PDF: the problem statement you picked, your user, your agent design (tools, memory, guardrails) and ho"
              Code repository link: "Shortlisted teams build on OfEd from 18 Dec 6 PM to 20 Dec 6 PM and submit a GitHub repo, a 3-minute demo video, a READM"
              Demo or walkthrough video: "Shortlisted teams build on OfEd from 18 Dec 6 PM to 20 Dec 6 PM and submit a GitHub repo, a 3-minute demo video, a READM"
```

By default the agent uses the free, keyless Pollinations endpoint. To use another
OpenAI-compatible endpoint, set `HACKBRIEF_LLM_URL`, `HACKBRIEF_LLM_MODEL` and `HACKBRIEF_LLM_KEY`.

## Tests

```powershell
pip install -e ".[dev]"
pytest -q
```

13 tests cover the date finder, standard and daylight-saving conversions, quote checks, the
injection detector, the agent loop with a scripted model (tool call, fabricated quote, model
failure, bad JSON), zone inference and the calendar file.

## Limits

- Devfolio and MLH pages load their content with JavaScript, so paste the text instead of the URL.
- In the browser the keyless model refuses requests, so the page runs rules by default and accepts
  your own OpenAI-compatible key for the agent; the stored agent runs on the page come from the CLI.
- Always confirm a date on the official page before you rely on it.

## Project files

[DESIGN.md](DESIGN.md) &middot; [docs/EVALS.md](docs/EVALS.md) &middot; [docs/ROADMAP.md](docs/ROADMAP.md) &middot;
[CHANGELOG.md](CHANGELOG.md) &middot; [evals/](evals/)

## Credits

Built by Prafull Joshi with AI-assisted coding. Model endpoint: Pollinations. Browser runtime:
Pyodide. Fonts: Source Serif 4 and IBM Plex Sans (SIL Open Font License). MIT licence.
