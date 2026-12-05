"""Record real git commit outcomes using the tracked hook in an offline scratch repo."""
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import string
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
HOOK = Path("scripts/hooks/pre-commit")


def now():
    return datetime.now(ZoneInfo("Asia/Seoul")).isoformat(timespec="milliseconds")


def main():
    env = {
        "PATH": os.environ["PATH"], "LC_ALL": "C", "NO_COLOR": "1",
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_AUTHOR_NAME": "Rehearsal", "GIT_AUTHOR_EMAIL": "test@invalid",
        "GIT_COMMITTER_NAME": "Rehearsal", "GIT_COMMITTER_EMAIL": "test@invalid",
    }
    report = {"started_kst": now(), "hook_sha256": sha256((ROOT / HOOK).read_bytes()).hexdigest(),
              "gitleaks": subprocess.check_output(["gitleaks", "version"], text=True).strip(),
              "git": subprocess.check_output(["git", "--version"], text=True).strip(), "attempts": []}
    with TemporaryDirectory(prefix="skyd-hook-") as tmp:
        repo = Path(tmp) / "repo"
        repo.mkdir()
        trace = Path(tmp) / "commit-trace.jsonl"

        def git(*args, check=True, traced=False):
            return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True,
                                  env={**env, "GIT_TRACE2_EVENT": str(trace)} if traced else env, check=check)

        def snapshot():
            return {"commits": int(git("rev-list", "--all", "--count").stdout),
                    "head": git("rev-parse", "--verify", "--quiet", "HEAD", check=False).stdout.strip() or None}

        git("init", "--quiet", "--initial-branch=main", "--template=")
        (repo / HOOK.parent).mkdir(parents=True)
        shutil.copy2(ROOT / HOOK, repo / HOOK)
        git("config", "--local", "core.hooksPath", str(HOOK.parent))
        report["remotes"] = git("remote").stdout.splitlines()
        assert not report["remotes"]
        # Keep the original 48 hex characters and vary their order on every run.
        # A balanced alphabet makes entropy of this synthetic positive control stable.
        symbols = list((string.digits + "abcdef") * 3)
        secrets.SystemRandom().shuffle(symbols)
        dummy = "".join(symbols)
        fixture = repo / "settings.ini"
        clean = "[service]\nmode = local\n"
        content = f'[service]\napi_key = "{dummy}"\n'
        for case in ("clean", "staged_dummy", "restaged_clean"):
            if case == "clean":
                (repo / "notes.txt").write_text("offline control\n")
                git("add", str(HOOK), "notes.txt")
            elif case == "staged_dummy":
                fixture.write_text(content)
                git("add", "settings.ini")
                fixture.write_text(clean)
                staged = git("show", ":settings.ini").stdout
                if staged != content or fixture.read_text() != clean:
                    raise AssertionError("Unexpected staged or working copy")
                # Scan the same indexed bytes independently, preserving the filename.
                control = Path(tmp) / "control"
                control.mkdir()
                (control / fixture.name).write_text(staged)
                result_path = Path(tmp) / "redacted.json"
                scan = subprocess.run(["gitleaks", "dir", ".", "--no-banner", "--redact=100",
                                       "--exit-code=10", "--report-path", str(result_path)],
                                      cwd=control, env=env, capture_output=True)
                findings = json.loads(result_path.read_text()) if result_path.exists() else []
                rules = [f["RuleID"] for f in findings if f["File"] == fixture.name]
                report["control"] = {"indexed_sha256": sha256(staged.encode()).hexdigest(),
                                     "worktree_sha256": sha256(fixture.read_bytes()).hexdigest(),
                                     "working_copy_clean": True, "scan_exit": scan.returncode,
                                     "expected_rule_confirmed": rules == ["generic-api-key"],
                                     "finding_count": len(findings)}
                if scan.returncode != 10 or rules != ["generic-api-key"] or len(findings) != 1:
                    break
            else:
                git("add", "settings.ini")
                if git("show", ":settings.ini").stdout != clean:
                    raise AssertionError("Clean version was not staged")
            before = snapshot()
            trace.unlink(missing_ok=True)
            proc = git("commit", "-qm", case, check=False, traced=True)
            after = snapshot()
            log = proc.stdout + proc.stderr
            if dummy in log:
                raise AssertionError("Commit output contained an unmasked fixture; not saving it")
            events = [json.loads(line) for line in trace.read_text().splitlines()]
            hook_ids = {(e["sid"], e["child_id"]) for e in events
                        if e["event"] == "child_start" and e.get("hook_name") == "pre-commit"}
            exits = [e["code"] for e in events if e["event"] == "child_exit"
                     and (e["sid"], e["child_id"]) in hook_ids]
            rule = re.search(r"RuleID:\s*(generic-api-key)\b", log)
            finding = {"rule": rule[1], "file": "settings.ini", "secret": "[MASKED]"} if rule and re.search(r"File:\s*settings\.ini\b", log) else None
            ok = (proc.returncode == 0 and exits == [0] and after["commits"] == before["commits"] + 1
                  if case != "staged_dummy" else
                  proc.returncode != 0 and exits == [10] and before == after and finding is not None)
            report["attempts"].append({"case": case, "time_kst": now(), "git_exit": proc.returncode,
                                       "hook_exits": exits, "before": before, "after": after,
                                       "finding": finding, "passed": ok})
            if not ok:
                break
    report["finished_kst"] = now()
    print(json.dumps(report, indent=2))
    return 0 if len(report["attempts"]) == 3 and all(a["passed"] for a in report["attempts"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
