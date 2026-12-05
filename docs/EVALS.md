# Evaluation

37 pages with hand-checked labels: 25 hackathons from the author's own entry list (12 Devpost, 12 Unstop,
1 synthetic page with a prompt-injection line) and 12 hold-out Unstop pages picked at random (seed 7) from
an open-hackathon list, labelled only with the team size Unstop stores as structured data.
Page snapshots are in `evals/pages/`, labels in `evals/cases.json`. A deadline counts as correct when the
converted time is within one minute of the label (some pages say 11:59 PM, others 12:00 AM).

Reproduce: `hackbrief eval --mode rules` and `hackbrief eval --mode agent` (the agent needs network access).

| Measure | Rules only | Agent (model + tools + checks) |
|---|---:|---:|
| Deadline correct, all labelled pages | 19/22 (86%) | 19/22 (86%) |
| Team size correct | 21/27 (78%) | 23/27 (85%) |
| Fee correct | 4/6 (67%) | 6/6 (100%) |
| Deliverables recall | 100% | 100% |
| Injection line flagged and ignored | 1/1 (100%) | 1/1 (100%) |
| Wrong deadline shown as verified | 3 | 3 |
| Fell back to rules (model error) | - | 3 of 37 |

### Hold-out pages only (team size)

| | Rules only | Agent |
|---|---:|---:|
| Team size correct | 7/12 | 8/12 |

## Honest notes

- The rules were written while reading the 25 non-hold-out pages, so their score there is optimistic.
  The hold-out rows are the fairer comparison.
- Several hold-out pages state the team size only in Unstop's sidebar, not in the page text, so neither
  mode can find it; the brief then says "not stated" instead of guessing.
- Two labels were corrected after looking at results; both corrections are recorded in
  `evals/cases.json`. The OfEd deadline had been copied from Unstop's round-close field instead of the
  time stated on the page. The two BuildX events (TryHackingMe, CodeEncoders) had been labelled free,
  but the agent quoted a Rs 399 Round 3 fee that the labels missed. Before the fee fix the rules scored
  6/6 on fees and the agent 4/6.
- The model is the free anonymous tier of Pollinations (an OpenAI-compatible endpoint). It sometimes
  returns HTTP 402, 413 or 429; the agent retries, then falls back to the rules and says so.

## Per page

| Page | Mode used | Deadline (IST) | Correct | Team | Tool calls |
|---|---|---|---|---|---:|
| creators-ai-winter | agent | 2026-12-06 03:30 | yes | - | 7 |
| dev-winter-of-creativity | agent | 2026-12-06 03:30 | yes | - | 10 |
| deck-the-pixels | agent | 2026-12-08 02:30 | yes | - | 7 |
| learn-specs | rules | 2026-12-08 03:30 | yes | - | 4 |
| zero-g-hacks | agent | 2026-12-07 13:29 | yes | - | 6 |
| zyrelyx | agent | 2026-12-07 10:30 | yes | 4 | 8 |
| peninsula | agent | 2026-12-11 03:30 | yes | - | 4 |
| hetic-founders | agent | 2026-12-19 03:30 | yes | - | 5 |
| innovate-for-impact | agent | 2026-12-18 13:30 | yes | 4 | 6 |
| stem-for-tomorrow | agent | 2026-12-19 13:29 | yes | 4 | 6 |
| accessed-hacks | rules | 2026-12-21 03:30 | yes | - | 6 |
| perceive-drawing | agent | 2026-12-20 13:29 | no | - | 6 |
| adaption-dataset | agent | 2026-12-06 23:59 | yes | 4 | 10 |
| ofed-agent-engineering | agent | 2026-12-20 18:35 | no | 4 | 6 |
| adaptics | agent | 2026-12-21 17:00 | yes | - | 5 |
| openverse-26 | agent | 2027-01-01 23:59 | yes | 4 | 3 |
| odisha-energy | agent | - | - | 5 | 6 |
| promptwars-nexora | agent | - | - | 1 | 2 |
| starlight-arena | agent | - | - | 1 | 6 |
| tryhackingme | agent | 2026-12-19 10:01 | yes | 4 | 6 |
| codeencoders | agent | 2026-12-18 10:01 | yes | 6 | 6 |
| codeunited | agent | 2026-12-27 10:01 | yes | 6 | 6 |
| parallax | agent | 2026-12-20 21:00 | yes | 4 | 6 |
| bad-ideas-only | rules | 2026-12-20 23:59 | no | 4 | 1 |
| synthetic-injection | agent | 2026-12-10 13:29 | yes | 3 | 8 |
| holdout-ideathon-futurex-innovating-for-global-c | agent | - | - | None | 6 |
| holdout-hackz-26 | agent | - | - | 4 | 6 |
| holdout-she-code | agent | - | - | 1 | 6 |
| holdout-circuitx | agent | - | - | 4 | 6 |
| holdout-hack-uttar-pradesh-2026 | agent | - | - | 4 | 6 |
| holdout-code-fort-2027 | agent | - | - | None | 3 |
| holdout-genesis-6 | agent | - | - | 4 | 6 |
| holdout-kairos-2027 | agent | - | - | 6 | 6 |
| holdout-apex-ctf | agent | - | - | 4 | 9 |
| holdout-tcu-hack-day | agent | - | - | 4 | 4 |
| holdout-hovermania-techkriti-iit-kanpur | agent | - | - | None | 2 |
| holdout-the-forge | agent | - | - | None | 6 |
