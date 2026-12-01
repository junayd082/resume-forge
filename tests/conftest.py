import sys, importlib.util
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

def load_fixture(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "fixtures" / "crm" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
