"""Loopback-only health comparison for tests/gateway.py."""
from collections import Counter
from datetime import datetime
from http.client import HTTPException
import json
from math import ceil
from time import perf_counter_ns
from zoneinfo import ZoneInfo

from session_jdbc import request

LISTENERS = {"without_auth": 81, "with_auth": 82}
PATHS = ("/ai/health", "/ai-minirocket/health")
WARMUP = 4
SAMPLES = 30


def comparison_config(config):
    # Share upstreams and the production server block. Limit both additional
    # listeners identically; /_session is internal to nginx.
    _, marker, tail = config.partition("\nserver {")
    if not marker or config.count(marker) != 1:
        raise ValueError("Expected one gateway server block")
    server = marker + tail
    listen = "listen 80 default_server;"
    auth = "        auth_request /_session;\n"
    if server.count(listen) != 1 or server.count(auth) != len(PATHS):
        raise ValueError("Gateway listen or AI authentication directives changed")
    for mode, port in LISTENERS.items():
        trial = server.replace(listen, f"listen {port};\n"
            "        if ($uri !~ ^/(ai/health|ai-minirocket/health|_session)$) { return 404; }")
        config += trial.replace(auth, "") if mode == "without_auth" else trial
    return config


def measure(ports, session):
    rows = []
    # Adjacent pairs share path and identity. Alternate which mode goes first
    # so each mode leads exactly half of the 30 measured pairs.
    pairs = [(path, identity) for path in PATHS for identity in ("anonymous", "operator")]
    for phase, count in (("warmup", WARMUP), ("measured", SAMPLES)):
        for i in range(count):
            for path, identity in pairs[i % len(pairs):] + pairs[:i % len(pairs)]:
                modes = list(LISTENERS)
                if (i + pairs.index((path, identity))) % 2:
                    modes.reverse()
                for mode in modes:
                    expected = 401 if mode == "with_auth" and identity == "anonymous" else 200
                    row = {"phase": phase, "round": i + 1, "path": path, "identity": identity,
                           "mode": mode, "expected": expected, "status": None, "ok": False,
                           "started_kst": datetime.now(ZoneInfo("Asia/Seoul")).isoformat(timespec="microseconds")}
                    cookies = session if identity == "operator" else None
                    start = perf_counter_ns()
                    try:
                        status, body, _ = request(ports[mode], "GET", path, cookies)
                        row["elapsed_ns"] = perf_counter_ns() - start
                        row["status"] = status
                        row["ok"] = status == expected and (status != 200 or json.loads(body) == {"status": "ok"})
                    except (OSError, HTTPException, ValueError) as exc:
                        row.setdefault("elapsed_ns", perf_counter_ns() - start)
                        row["error_type"] = type(exc).__name__
                    rows.append(row)

    groups = []
    for path, identity in pairs:
        for mode in LISTENERS:
            selected = [r for r in rows if (r["phase"], r["path"], r["identity"], r["mode"])
                        == ("measured", path, identity, mode)]
            times = sorted(r["elapsed_ns"] for r in selected if r["ok"])
            def percentile(p):
                return times[ceil(len(times) * p) - 1] / 1_000_000 if times else None
            groups.append({"path": path, "identity": identity, "mode": mode,
                           "attempts": len(selected), "matched": len(times),
                           "statuses": dict(Counter(str(r["status"]) for r in selected)),
                           "p50_ms": percentile(.50), "p95_ms": percentile(.95)})
    return {"warmup_per_cell": WARMUP, "attempts_per_cell": SAMPLES,
            "percentile_method": "nearest rank over matched measured requests",
            "passed": all(r["ok"] for r in rows), "groups": groups, "requests": rows}
