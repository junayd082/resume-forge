"""Experiment 3 output: rebuild the two blind-interview test candidates' resumes (fictional people)."""
import runpy, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
for f in ["vikram.py", "priya.py"]:
    runpy.run_path(str(ROOT / "fixtures" / "crm" / f), run_name="__main__")
