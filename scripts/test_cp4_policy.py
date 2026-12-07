"""Run CP4 controls against the sanitized normal plan passed as argv[1]."""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

POLICY = Path(__file__).resolve().parents[1] / "terraform/policy"
APP = 'google_compute_instance_template.service["app"]'
AI = 'google_compute_instance_template.service["ai"]'
SSH = "module.network.google_compute_firewall.iap_ssh"


def evaluate(name, data, expected):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "input.json"
        path.write_text(json.dumps(data))
        proc = subprocess.run(
            ["conftest", "test", "--policy", str(POLICY), "--output", "json", str(path)],
            capture_output=True, text=True,
        )
    if proc.returncode not in (0, 1):
        raise RuntimeError(proc.stderr)
    reports = json.loads(proc.stdout)
    messages = sorted(f["msg"] for report in reports for f in report.get("failures", []))
    correct = messages == sorted(expected) and proc.returncode == int(bool(expected))
    if not reports or not correct:
        raise RuntimeError(f"{name}: exit={proc.returncode} messages={messages} expected={expected}")
    return {"case": name, "exit": proc.returncode, "messages": messages}


def controls(normal):
    results = [evaluate("normal", normal, [])]

    def case(name, address, group, patch, expected):
        data = copy.deepcopy(normal)
        row = next(r for r in data[group] if r["address"] == address)
        row.update(patch)
        results.append(evaluate(name, data, [expected]))

    public = [{"family": 4, "prefix": 0}]
    case("public-ssh", SSH, "firewalls", {"source_ranges": public}, f"CP4-SSH {SSH}")
    case("external-ip", APP, "templates", {"external_configs": [1]}, f"CP4-IP {APP}")
    case("machine", AI, "templates", {"machine": "e2-micro"}, f"CP4-MACHINE {AI}")
    case("implicit-ingress", SSH, "firewalls", {"source_ranges": public, "direction": None}, f"CP4-SSH {SSH}")
    labels = {"env": True, "service": True}
    case("missing-owner", APP, "templates", {"labels_present": labels}, f"CP4-LABEL {APP} owner")
    for name, protocol, ports in [("tcp-all", "tcp", []), ("range", "6", ["20-24"]), ("protocol-all", "all", [])]:
        case(name, SSH, "firewalls", {"source_ranges": public, "allow": [{"protocol": protocol, "ports": ports}]}, f"CP4-SSH {SSH}")
    case("implicit-source", SSH, "firewalls", {"source_ranges": [], "has_source_selector": False}, f"CP4-SSH {SSH}")
    for name, patch in [
        ("disabled-public-ssh", {"disabled": True}),
        ("egress-ssh", {"direction": "EGRESS"}),
        ("udp-22", {"allow": [{"protocol": "udp", "ports": ["22"]}]}),
    ]:
        data = copy.deepcopy(normal)
        row = next(r for r in data["firewalls"] if r["address"] == SSH)
        row.update(source_ranges=public)
        row.update(patch)
        results.append(evaluate(name, data, []))
    case("unknown-input", APP, "templates", {"unknown": True}, f"CP4-INPUT unknown fields {APP}")
    results.append(evaluate("empty-templates", {**normal, "templates": []}, ["CP4-INPUT missing app/AI template"]))
    results.append(evaluate("empty-firewalls", {**normal, "firewalls": []},
                            ["CP4-INPUT missing firewall inventory", "CP4-INPUT missing IAP SSH firewall"]))
    return results


if __name__ == "__main__":
    normal = json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(controls(normal), indent=2))
