"""Check the previous fixture generator against the installed scanner on staged additions."""
import collections
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
from zoneinfo import ZoneInfo

def now():
    return datetime.datetime.now(ZoneInfo("Asia/Seoul")).isoformat(timespec="milliseconds")

start = now()
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    repo = root / "repo"
    repo.mkdir()
    env = {"PATH": os.environ["PATH"], "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
    def run(*args, trace=False, check=True):
        return subprocess.run(args, cwd=repo, env={**env, **({"GIT_TRACE2_EVENT": str(root/"trace")} if trace else {})}, text=True, capture_output=True, check=check)
    run("git", "init", "-q", "--template=")
    run("git", "-c", "user.name=test", "-c", "user.email=test@invalid", "commit", "--allow-empty", "-qm", "baseline")
    values = [secrets.token_hex(24) for _ in range(1024)]
    lines = ["[service]", *[f'api_key = "{v}"' for v in values]]
    fixture = repo/"settings.ini"
    fixture.write_text("\n".join(lines)+"\n")
    run("git", "add", "settings.ini")
    fixture.write_text("[service]\nmode = local\n")
    assert run("git", "show", ":settings.ini").stdout.splitlines() == lines
    dest = root/"masked.json"
    scan = run("gitleaks", "git", "--staged", "--redact=100", "--no-banner", "--exit-code=10", "--report-path", str(dest), ".", trace=True, check=False)
    assert scan.returncode == 10
    findings = json.loads(dest.read_text())
    assert all(x["File"]=="settings.ini" and x["RuleID"]=="generic-api-key" for x in findings)
    found = {x["StartLine"] for x in findings}
    counts = collections.Counter()
    for number, value in enumerate(values, 2):
        entropy = -sum((n/len(value))*math.log2(n/len(value)) for n in collections.Counter(value).values())
        counts[("above" if entropy > 3.5 else "at_or_below", "detected" if number in found else "missed")] += 1
    events = [json.loads(s) for s in (root/"trace").read_text().splitlines()]
    print(json.dumps({"started_kst":start,"finished_kst":now(),"gitleaks":run("gitleaks","version").stdout.strip(),"git":run("git","--version").stdout.strip(),"sample_count":len(values),"generator":"secrets.token_hex(24)","source":"staged settings.ini; working copy clean","staged_input_sha256":hashlib.sha256(("\n".join(lines)+"\n").encode()).hexdigest(),"rule":"generic-api-key","entropy_threshold":3.5,"git_commands":[e["argv"] for e in events if e["event"]=="start"],"counts":{k:{v:counts[k,v] for v in ("detected","missed")} for k in ("above","at_or_below")}},indent=2))
