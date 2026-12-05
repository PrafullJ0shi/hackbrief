# Changelog

Dates are in IST.

## [0.1.0] - 2026-12-05

### Added
- Agent loop with four tools (search_page, find_datetimes, convert_timezone, check_quote) on any
  OpenAI-compatible endpoint; keyless Pollinations by default.
- Verification of every fact: the quote must be on the page and contain the stated date or number;
  time zone conversion recomputed in code; failed facts repaired from rules or marked not verified.
- Rule-based extractor used as fallback and as the eval baseline.
- Prompt-injection detector: text addressed to AI tools is reported and ignored.
- Page fetchers for Unstop (public API), Devpost (overview and rules) and plain HTML.
- CLI with terminal report, JSON, Markdown checklist and .ics export.
- Eval harness: 37 labelled pages including 12 hold-out pages and a synthetic injection page.
- Web page running the same Python package in the browser with Pyodide, with stored agent runs.
- Conversation kept under the free endpoint's size limit by trimming old tool results.
