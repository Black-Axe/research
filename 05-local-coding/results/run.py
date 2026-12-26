#!/usr/bin/env python3
"""`run.py MODEL OUT [--port N]`: the 10 steps in order with one model (local if --port is given). OUT must not exist."""
import argparse, json, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit

PYTHON = sys.executable  # needs pytest


def grade(repo, n):
    """Hidden tests of steps 1..n against a copy of the model's code, inside the kit's test sandbox."""
    with tempfile.TemporaryDirectory(prefix="condo-grade-") as tmp:
        box = Path(tmp).resolve()
        shutil.copytree(repo / "condo", box / "condo", ignore=shutil.ignore_patterns("__pycache__"))
        (box / "tests").mkdir()
        (box / "conftest.py").write_text("")  # puts the folder on the import path
        for i in range(1, n + 1):
            shutil.copy(HERE / f"steps/{i:02}/test.py", box / f"tests/test_step{i:02}.py")
        return kit.run_test(f"{PYTHON} -m pytest -q -p no:cacheprovider tests", box)


def study(model, out, port=None, worker=kit.claude):
    out.mkdir()
    cfg = {"model": model, "max_usd": 1.0, "turns": 40, "hide": [str(HERE)]}
    if port:
        cfg["local"] = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory(prefix="condo-") as tmp:
        repo = Path(tmp).resolve()
        (repo / "condo").mkdir()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        for n in range(1, len(list((HERE / "steps").iterdir())) + 1):
            text = ((HERE / "BRIEF.md").read_text() + f"\nStep {n} of 10. Build on the code already here.\n\n"
                    + (HERE / f"steps/{n:02}/task.md").read_text() + "\nHidden tests will check this. Check your work, then stop.")
            start = time.time()
            cost, dollars, error, *said = worker(text, repo, cfg, {})
            passed, output = grade(repo, n) if (repo / "condo").is_dir() else (False, "no condo folder")
            row = {"step": n, "model": model, "passed": passed and not error, "tests_passed": passed, "stopped": error[-200:],
                   "rescued": False, "minutes": round((time.time() - start) / 60, 2), "dollars": dollars}
            (out / f"{n:02}.txt").write_text((said[0] if said else "") + "\n---\n" + output)
            shutil.copytree(repo / "condo", out / f"{n:02}-code", ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
            if not row["passed"]:
                row["rescued"] = True
                for i in range(1, n + 1):
                    shutil.copytree(HERE / f"reference/{i:02}", repo, dirs_exist_ok=True)
            with open(out / "results.jsonl", "a") as f:
                f.write(json.dumps(row) + "\n")
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("model")
    ap.add_argument("out")
    ap.add_argument("--port", type=int)
    a = ap.parse_args()
    study(a.model, HERE / "runs" / a.out, a.port)
