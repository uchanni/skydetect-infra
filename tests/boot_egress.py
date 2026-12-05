"""Exercise package-failure branches of the deployed startup templates, offline."""
import base64
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
STARTUP = ROOT / "terraform/startup"
SHELL_IMAGE = "skydetect-local/ai-multirocket:11eb0e7"


def now():
    return datetime.now(ZoneInfo("Asia/Seoul")).isoformat(timespec="seconds")


def render(scratch, name, values):
    path = json.dumps(str(STARTUP / (name + ".tftpl")))
    variables = json.dumps(values)
    expr = f"base64encode(templatefile({path},{variables}))"
    out = subprocess.check_output(["terraform", "console"], cwd=scratch, input=expr + "\n", text=True)
    return base64.b64decode(json.loads(out)).decode()


def exercise(image, runtime, cached, expected, code):
    # An empty PATH ensures only these shell functions can service external calls.
    # The container also has no network, writeable root, mounts or credentials.
    setup = """
# Preserve a trace channel across the template's silent docker image inspection.
exec 3>&1
export PATH=/no-programs
apt-get() { printf 'apt-get %s\\n' "$*"; return 100; }
curl() { [[ "$2" == 'https://packages.cloud.google.com/apt/doc/apt-key.gpg' ]] || return 90; printf 'curl package-key\\n'; return 22; }
systemctl() { printf 'systemctl %s\\n' "$*"; }
"""
    if cached:
        setup += """
docker() {
    printf 'docker %s %s\\n' "$1" "$2" >&3
    [[ "$1 $2" == "image inspect" ]]
}
"""
    result = subprocess.run(
        ["docker", "run", "--rm", "-i", "--pull=never", "--platform=linux/amd64", "--network=none", "--read-only",
         "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=65534:65534",
         "--entrypoint=/bin/bash", image, "-s"],
        input=setup + runtime, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30)
    calls = result.stdout.splitlines()
    return {"exit": result.returncode, "calls": calls, "expected_exit": code,
            "passed": result.returncode == code and calls == expected}


def main():
    image = subprocess.check_output(["docker", "image", "inspect", "--format", "{{.Id}}", SHELL_IMAGE],
                                    text=True).strip()
    result = {"started_kst": now(), "local_shell_image": image, "cases": []}
    with TemporaryDirectory() as scratch:
        common = render(scratch, "common.sh", {"registry": "registry.invalid", "image": "fixture.invalid/test"})
        gateway = render(scratch, "gateway.conf", {"ai_ip": "192.0.2.1"})
        roles = {
            "app": render(scratch, "app.sh", {"project": "offline", "database_ip": "192.0.2.2",
                          "database_user": "fixture", "db_secret": "db-ref", "operator_secret": "operator-ref",
                          "gateway": gateway}),
            "ai": render(scratch, "ai.sh", {"shared": True, "bucket": "offline-fixture"}),
        }
    apt = "apt-get -o Acquire::Retries=3 update"
    cached_prefix = ["systemctl start docker", "docker image inspect"]
    for role, script in roles.items():
        runtime = common + "\n" + script
        for cached in (False, True):
            expected = [apt]
            code = 100
            if cached:
                expected = cached_prefix + ([apt] if role == "app" else ["curl package-key"])
                code = 100 if role == "app" else 22
            case = exercise(image, runtime, cached, expected, code)
            result["cases"].append({"role": role, "docker_and_image_present": cached,
                                    "runtime_sha256": sha256(runtime.encode()).hexdigest(), **case})
    result["finished_kst"] = now()
    print(json.dumps(result, indent=2))
    return 0 if all(c["passed"] for c in result["cases"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
