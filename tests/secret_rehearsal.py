"""Exercise secret detection and history cleanup in a fresh, offline scratch repo."""
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shlex
import subprocess
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo


def now():
    return datetime.now(ZoneInfo("Asia/Seoul")).isoformat(timespec="milliseconds")


def main():
    # Ignore caller repository selectors, scanner overrides and global Git config.
    env = {
        "PATH": os.environ["PATH"], "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "Rehearsal",
        "GIT_COMMITTER_NAME": "Rehearsal", "GIT_AUTHOR_EMAIL": "test@invalid",
        "GIT_COMMITTER_EMAIL": "test@invalid", "LC_ALL": "C",
    }
    started = now()
    scans = []
    with TemporaryDirectory(prefix="skyd-secret-") as scratch:
        root = Path(scratch)
        repo = root / "repo"
        repo.mkdir()

        def run(*args, check=True):
            return subprocess.run(args, cwd=repo, env=env, capture_output=True,
                                  text=True, check=check)

        def git(*args):
            return run("git", *args).stdout.strip()

        def scan(stage, mode, expected):
            report = root / "report.json"
            report.unlink(missing_ok=True)
            args = ["gitleaks", mode, ".", "--redact=100", "--exit-code=10",
                    "--report-format=json", "--report-path", str(report), "--no-banner"]
            if mode == "git":
                args.append("--log-opts=--all --full-history")
            result = run(*args, check=False)
            if result.returncode not in (0, 10):
                raise RuntimeError(f"{stage}: scanner error {result.returncode}")
            findings = json.loads(report.read_text())
            fields = ("RuleID", "File", "StartLine", "EndLine", "Commit")
            safe = [{**{k: item[k] for k in fields}, "Secret": "[MASKED]"} for item in findings]
            scans.append({"stage": stage, "scope": mode, "time_kst": now(),
                          "head": git("rev-parse", "HEAD"), "commits_on_refs": int(git("rev-list", "--all", "--count")),
                          "command": shlex.join(args).replace(str(report), "<temporary-report>"),
                          "exit": result.returncode, "count": len(safe), "findings": safe})
            if len(safe) != expected or result.returncode != (10 if expected else 0):
                raise AssertionError(f"{stage}: expected {expected} findings, got {len(safe)}")
            if any(f["File"] != "settings.ini" or f["RuleID"] != "generic-api-key" for f in safe):
                raise AssertionError(f"{stage}: unexpected finding")

        git("init", "--quiet", "--initial-branch=main", "--template=")
        settings = repo / "settings.ini"
        clean = "[service]\nmode = local\n"
        settings.write_text(clean)
        git("add", "settings.ini")
        git("commit", "-qm", "Clean baseline")
        baseline = git("rev-parse", "HEAD")
        if git("remote"):
            raise AssertionError("scratch repository has a remote")
        scan("baseline", "git", 0)

        # Arbitrary local bytes. No service issued, registered or received them.
        dummy = secrets.token_hex(24)
        settings.write_text(clean + f'api_key = "{dummy}"\n')
        (repo / "notes.txt").write_text("Retain this independent change.\n")
        git("add", "settings.ini", "notes.txt")
        git("commit", "-qm", "Add local test fixture and notes")
        exposed = git("rev-parse", "HEAD")
        blob = git("rev-parse", "HEAD:settings.ini")
        scan("dummy_committed", "dir", 1)
        scan("dummy_committed", "git", 1)

        settings.write_text(clean)
        git("add", "settings.ini")
        git("commit", "-qm", "Remove fixture from the working tree")
        scan("value_removed", "dir", 0)
        scan("value_removed", "git", 1)
        if scans[-1]["findings"][0]["Commit"] != exposed:
            raise AssertionError("history finding did not identify the exposure commit")
        clean_tree = git("rev-parse", "HEAD^{tree}")

        # Squash only this temporary repository's two unpublished test commits.
        git("reset", "--soft", baseline)
        git("commit", "-qm", "Retain clean settings and notes")
        same_tree = git("rev-parse", "HEAD^{tree}") == clean_tree
        if not same_tree or git("remote") or git("status", "--porcelain"):
            raise AssertionError("clean tree, no remotes and clean index required")
        scan("history_rewritten", "dir", 0)
        scan("history_rewritten", "git", 0)
        git("reflog", "expire", "--expire=now", "--all")
        git("gc", "--prune=now")
        absent = {}
        for name, oid in (("exposure_commit", exposed), ("fixture_blob", blob)):
            result = subprocess.run(["git", "cat-file", "--batch-check"], cwd=repo,
                                    env=env, input=oid+"\n", capture_output=True, text=True, check=True)
            absent[name] = result.stdout.strip() == oid + " missing"
        if not all(absent.values()):
            raise AssertionError("scratch object pruning incomplete")
        versions = {"git": git("--version"), "gitleaks": run("gitleaks", "version").stdout.strip()}
        record = {"started_kst": started, "finished_kst": now(), "versions": versions,
                  "harness_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                  "remotes": [], "clean_tree_preserved": same_tree,
                  "objects_absent_after_gc": absent, "scans": scans}
        output = json.dumps(record, indent=2)
        if dummy in output:
            raise AssertionError("unredacted fixture in output")
    print(output)


if __name__ == "__main__":
    main()
