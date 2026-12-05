"""Copy the Python package into docs/py/ so the web page runs the same code in Pyodide."""
import pathlib
import shutil

root = pathlib.Path(__file__).resolve().parent.parent
src, dst = root / "src" / "hackbrief", root / "docs" / "py" / "hackbrief"
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir(parents=True)
names = []
for f in sorted(src.glob("*.py")):
    if f.name in ("__main__.py", "cli.py", "evals.py"):
        continue
    shutil.copy(f, dst / f.name)
    names.append(f.name)
(dst.parent / "files.txt").write_text("\n".join(names) + "\n")
print("copied", names)
