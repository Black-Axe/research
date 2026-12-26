"""The agent loop (Claude Code, headless) and the sandboxed test run."""
import json, os, shlex, subprocess, tempfile
from pathlib import Path

TOOLS = "Bash,Read,Edit,Write"
PRIVATE = [".ssh", ".aws", ".config", ".netrc", "Library/Keychains"]  # folders the model may not read


def clean_env():
    return {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "USER", "TMPDIR", "LANG", "ANTHROPIC_API_KEY")}


def profile(repo, tmp):
    """The test runs code a model just wrote: no network, no apps, writes only in the repo and a private temp folder."""
    q = lambda p: json.dumps(str(p))
    return "".join([
        "(version 1)(allow default)(deny network*)(deny lsopen)(deny appleevent-send)(deny file-write*)",
        f"(allow file-write* (subpath {q(repo)}) (subpath {q(tmp)}) (literal \"/dev/null\"))",
        f"(deny file-write* (subpath {q(repo / '.git')}))",
        "".join(f"(deny file-read* (subpath {q(Path.home() / p)}))" for p in PRIVATE)])


def run_test(command, repo, sandbox=True):
    with tempfile.TemporaryDirectory(prefix="kit-") as tmp:
        tmp = Path(tmp).resolve()
        env = {"PATH": "/opt/homebrew/bin:/usr/bin:/bin", "HOME": str(tmp), "TMPDIR": str(tmp), "PYTHONDONTWRITEBYTECODE": "1", "LANG": "en_US.UTF-8"}
        argv = shlex.split(command)
        if sandbox:
            argv = ["/usr/bin/sandbox-exec", "-p", profile(repo, tmp), *argv]
        try:
            p = subprocess.run(argv, cwd=repo, env=env, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
        except (subprocess.TimeoutExpired, OSError) as err:
            return False, str(err)
    return p.returncode == 0, (p.stdout + p.stderr)[-2500:]


def claude(text, repo, cfg, job):
    """One headless Claude turn. Returns (cost in words, dollars, error)."""
    git = repo / ".git"
    settings = {"sandbox": {"enabled": True, "failIfUnavailable": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
                            "filesystem": {"allowWrite": [str(repo)], "denyWrite": [str(git)]}, "network": {"allowedDomains": []}},
                "permissions": {"deny": [f"Read({Path.home() / p}/**)" for p in PRIVATE] + [f"Edit(/{git}/**)"]}}
    for hidden in cfg.get("hide", []):
        settings["permissions"]["deny"].append(f"Read(/{hidden}/**)")
        settings["sandbox"]["filesystem"].setdefault("denyRead", []).append(hidden)
    env = clean_env()
    argv = ["claude", "-p", text, "--model", cfg["model"], "--effort", cfg.get("effort") or os.environ.get("KIT_EFFORT", "medium"), "--output-format", "json", "--tools", TOOLS,
            "--allowedTools", "Bash", "Read", f"Edit(/{repo}/**)", "--permission-mode", "acceptEdits", "--settings", json.dumps(settings),
            "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"]
    local = cfg.get("local")
    if local:  # the CLI's price for a local model is made up, so no spend cap here; turns are the limit
        env.update(ANTHROPIC_BASE_URL=local, ANTHROPIC_AUTH_TOKEN="ollama", ANTHROPIC_DEFAULT_HAIKU_MODEL=cfg["model"],
                   CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
        cfg = {"turns": 40, **cfg}
    else:
        argv += ["--max-budget-usd", str(cfg["max_usd"])]
    if cfg.get("turns"):
        argv += ["--max-turns", str(cfg["turns"])]
    try:
        p = subprocess.run(argv, cwd=repo, env=env, capture_output=True, text=True, timeout=1200, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return ("free", 0, "timed out") if local else ("cost unknown", None, "timed out")
    try:
        out = json.loads(p.stdout)
        dollars = 0 if local else out["total_cost_usd"]
    except (ValueError, KeyError):
        return ("free", 0, (p.stderr or p.stdout)[-500:]) if local else ("cost unknown", None, (p.stderr or p.stdout)[-500:])
    said = str(out.get("result", ""))
    stopped = out.get("subtype", "success")  # running out of turns or money is not always flagged as an error
    error = stopped if stopped != "success" else said[-500:] if out.get("is_error") else ""
    return "free" if local else f"${dollars:.3f}", dollars, error, said
