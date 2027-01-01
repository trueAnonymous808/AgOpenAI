"""All unit tests, several parts at once:   python tests/parts.py [<how many at once>] [<which>/<of how many>]

One class is one part; the long ones of the orders are a part each. With 2/3 it runs the second of three shares, for three machines. It ends with 1 when one failed."""
import ast
import os
import pathlib
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

TOP = pathlib.Path(__file__).resolve().parent.parent
LONG = {("test_deeds", "Heard")}


def parts():
    long, rest = [], []
    for path in sorted((TOP / "tests").glob("test*.py")):
        for c in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(c, ast.ClassDef) and (tests := [d.name for d in c.body if isinstance(d, ast.FunctionDef) and d.name.startswith("test")]):
                name = f"tests.{path.stem}.{c.name}"
                if (path.stem, c.name) in LONG:
                    long += [f"{name}.{t}" for t in tests]
                else:
                    rest.append(name)
    return long + rest              # the long ones first, so that none of them is left alone at the end


def one(part):
    began = time.time()
    r = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", part], cwd=TOP, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stderr.strip().splitlines()
    print(f"{part} {out[-1] if out else '?'} {time.time() - began:.0f} s", flush=True)
    if r.returncode:
        print("\n".join(out), flush=True)
    return r.returncode == 0


if __name__ == "__main__":
    at_once, share = 0, (1, 1)
    for a in sys.argv[1:]:
        if "/" in a:
            share = tuple(map(int, a.split("/")))
        else:
            at_once = int(a)
    todo = parts()[share[0] - 1::share[1]]
    with ThreadPoolExecutor(at_once or max(1, (os.cpu_count() or 2) - 1)) as pool:
        good = list(pool.map(one, todo))
    print(f"{sum(good)} of {len(good)} parts are good")
    sys.exit(not good or not all(good))
