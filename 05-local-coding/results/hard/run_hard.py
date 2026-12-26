#!/usr/bin/env python3
"""`run_hard.py MODEL OUT [--port N]`: steps 11-16, starting from the reference app after step 10. OUT must not exist."""
import argparse, json, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run
import kit
from build_hard import overlay

RULE = "Every refused command prints `error: ...` to stderr, exits with code 2 and leaves the data file unchanged.\n"


def grade(repo, n):
    with tempfile.TemporaryDirectory(prefix="condo-grade-") as tmp:
        box = Path(tmp).resolve()
        shutil.copytree(repo / "condo", box / "condo", ignore=shutil.ignore_patterns("__pycache__"))
        (box / "tests").mkdir()
        (box / "conftest.py").write_text("")
        for i in range(1, n + 1):
            steps = HERE.parent / "steps" if i <= 10 else HERE / "steps"
            shutil.copy(steps / f"{i:02}/test.py", box / f"tests/test_step{i:02}.py")
        return kit.run_test(f"{run.PYTHON} -m pytest -q -p no:cacheprovider tests", box)


def study(model, out, port=None):
    out.mkdir(parents=True)
    cfg = {"model": model, "max_usd": 1.0, "turns": 40, "hide": [str(HERE.parent)]}
    if port:
        cfg["local"] = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory(prefix="condo-") as tmp:
        repo = Path(tmp).resolve()
        overlay(repo, 10)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        for n in range(11, 17):
            text = ((HERE.parent / "BRIEF.md").read_text() + RULE + f"\nStep {n} of 16. Build on the code already here.\n\n"
                    + (HERE / f"steps/{n}/task.md").read_text() + "\nHidden tests will check this. Check your work, then stop.")
            start = time.time()
            cost, dollars, error, *said = kit.claude(text, repo, cfg, {})
            passed, output = grade(repo, n) if (repo / "condo").is_dir() else (False, "no condo folder")
            row = {"step": n, "model": model, "passed": passed and not error, "tests_passed": passed, "stopped": error[-200:],
                   "rescued": False, "minutes": round((time.time() - start) / 60, 2), "dollars": dollars}
            (out / f"{n}.txt").write_text((said[0] if said else "") + "\n---\n" + output)
            shutil.copytree(repo / "condo", out / f"{n}-code", ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
            if not row["passed"]:
                row["rescued"] = True
                shutil.rmtree(repo / "condo")
                overlay(repo, n)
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
