"""Download each eval page once and save its text to evals/pages/<id>.txt (run once; pages change)."""
import json
import pathlib
import sys

from hackbrief.page import fetch

here = pathlib.Path(__file__).parent
for case in json.loads((here / "cases.json").read_text()):
    if "url" not in case:
        continue
    out = here / "pages" / f"{case['id']}.txt"
    if out.exists() and "--force" not in sys.argv:
        continue
    page = fetch(case["url"])
    out.write_text(f"{page.title}\n{page.text}", encoding="utf-8")
    print(case["id"], len(page.text))
