"""CP2 session, cross-zone reads and fixed-concurrency end-to-end measurements."""

import argparse
import hashlib
import json
import subprocess
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from http.client import HTTPException
from http.cookiejar import CookieJar
from itertools import count
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import (
    HTTPCookieProcessor,
    HTTPRedirectHandler,
    Request,
    build_opener,
)
from zoneinfo import ZoneInfo

from cp2_clips import ROOT, load_clip, upload_geometry


def now():
    return datetime.now(ZoneInfo("Asia/Seoul")).isoformat(timespec="milliseconds")


def output(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def public_settings():
    project = output("gcloud", "config", "get-value", "project")
    registry = output(
        "terraform", "-chdir=terraform/bootstrap", "output", "-raw", "image_repository"
    )
    if registry.split("/")[1] != project:
        raise RuntimeError("Project and bootstrap differ")
    site = output("terraform", "-chdir=terraform", "output", "-raw", "site_url")
    ip = output(
        "gcloud",
        "compute",
        "addresses",
        "describe",
        "skyd-web",
        "--global",
        "--project",
        project,
        "--format=value(address)",
    )
    if site != "https://" + ip.replace(".", "-") + ".sslip.io":
        raise RuntimeError("Unexpected external HTTPS origin")
    secret = json.loads(
        output("terraform", "-chdir=terraform", "output", "-json", "secret_ids")
    )["operator-password"]
    password = output(
        "gcloud",
        "secrets",
        "versions",
        "access",
        "latest",
        "--secret",
        secret,
        "--project",
        project,
    )
    return site, password


def login(site, password):
    cookies = CookieJar()
    client = build_opener(NoRedirect(), HTTPCookieProcessor(cookies))
    me = site + "/api/auth/me"
    try:
        with client.open(me, timeout=30):
            raise RuntimeError("Unexpected anonymous principal")
    except HTTPError as exc:
        if exc.code != 401:
            raise
        exc.close()
    csrf = next(cookie.value for cookie in cookies if cookie.name == "XSRF-TOKEN")
    req = Request(
        site + "/api/auth/login",
        data=urlencode({"username": "operator", "password": password}).encode(),
        headers={"X-XSRF-TOKEN": csrf},
    )
    with client.open(req, timeout=30) as res:
        if json.load(res)["username"] != "operator":
            raise RuntimeError("Unexpected principal")
    return client


def session_test(client, site, record):
    rows = []
    for i in range(60):
        row = {"attempt": i + 1, "time": now(), "app": "", "passed": False}
        try:
            with client.open(site + "/api/auth/me", timeout=30) as res:
                host = res.headers.get("X-SkyDetect-App", "")
                principal = json.load(res)
                row.update(
                    app=host,
                    status=res.status,
                    passed=bool(host)
                    and principal == {"username": "operator", "role": "ROLE_OPERATOR"},
                )
        except HTTPError as exc:
            row["status"] = exc.code
            exc.close()
        rows.append(row)
        record(row)
        if not row["passed"] or (
            len(rows) >= 10 and len({r["app"] for r in rows}) >= 2
        ):
            break
    return rows


def clip_input(key):
    path, fixture = load_clip(key)
    boundary = uuid.uuid4().hex
    prefix = f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="clip-{key}.mov"\r\nContent-Type: video/quicktime\r\n\r\n'
    data = prefix.encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return fixture, data, "multipart/form-data; boundary=" + boundary


def download(client, base, url, row):
    if not url.startswith("/api/files?path=") or "#" in url:
        raise ValueError("Unexpected overlay URL")
    with tempfile.NamedTemporaryFile(suffix=".mp4") as tmp:
        with client.open(base + url, timeout=620) as response:
            digest = hashlib.sha256()
            while block := response.read(256 * 1024):
                digest.update(block)
                tmp.write(block)
            finished = time.monotonic()
            row["download_status"] = response.status
        tmp.flush()
        frames = int(
            output(
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_frames",
                "-of",
                "csv=p=0",
                tmp.name,
            )
        )
        return {
            "bytes": tmp.tell(),
            "sha256": digest.hexdigest(),
            "frames": frames,
        }, finished


def job(index, client, base, clip, peer=None):
    fixture, data, content_type = clip
    row = {
        "attempt": index,
        "started": now(),
        "passed": False,
        "stage": "upload",
        "upload_s": None,
        "analysis_s": None,
        "download_s": None,
    }
    start = time.monotonic()
    try:
        with client.open(
            Request(
                base + "/api/videos/upload",
                data=data,
                headers={"Content-Type": content_type},
            ),
            timeout=620,
        ) as response:
            uploaded = json.load(response)
            row["upload_status"] = response.status
        row["upload_s"] = round(time.monotonic() - start, 3)
        row["stage"] = "analyze"
        settings = {
            "source_video_id": uploaded["source_video_id"],
            "video_path": uploaded["video_path"],
            "init_frame_index": fixture["start_frame"],
            "target_bbox": upload_geometry(fixture, uploaded),
            "stabilize": True,
            "resize_width": 1280,
            "write_overlay": True,
            "tuning": {
                "tracker_variant": "d0",
                "klt_accept_conf": 0.4,
                "recovery_conf": 0.58,
                "update_conf": 0.76,
                "search_radius_multiplier": 2.5,
                "online_update_enabled": False,
            },
        }
        started = time.monotonic()
        with client.open(
            Request(
                base + "/api/tracks/manual",
                data=json.dumps(settings).encode(),
                headers={"Content-Type": "application/json"},
            ),
            timeout=620,
        ) as response:
            result = json.load(response)
            row["analysis_status"] = response.status
        row.update(
            analysis_s=round(time.monotonic() - started, 3),
            roi=settings["target_bbox"],
            model=result["model"],
        )
        row["stage"] = "download"
        overlay = result["download_urls"]["overlay"]
        download_started = time.monotonic()
        info, finished = download(client, base, overlay, row)
        row["download_s"] = round(finished - download_started, 3)
        row.update(overlay=info, end_to_end_s=round(finished - start, 3))
        if info["frames"] != int(fixture["stream"]["nb_frames"]):
            raise ValueError("Incomplete overlay")
        if peer:
            row["stage"] = "cross-read"
            remote, _ = download(client, peer, overlay, row)
            row["peer_overlay"] = remote
            if remote != info:
                raise ValueError("Cross-read mismatch")
        row.update(stage="done", passed=True)
    except (
        OSError,
        HTTPException,
        ValueError,
        KeyError,
        subprocess.SubprocessError,
    ) as exc:
        row["error"] = type(exc).__name__
        if isinstance(exc, HTTPError):
            row["http_status"] = exc.code
            exc.close()
    row["finished"] = now()
    return row


def timed_load(clients, base, clip, seconds, stop_file, record):
    """Keep one request per client active until the deadline; drain in-flight jobs."""
    deadline = time.monotonic() + seconds
    lock = Lock()
    indices = count(1)
    record({"event": "load_ready", "time": now(), "seconds": seconds})

    def run_client(client):
        passed = True
        while True:
            with lock:
                if time.monotonic() >= deadline or (stop_file and stop_file.exists()):
                    return passed
                index = next(indices)
            row = job(index, client, base, clip)
            with lock:
                record(row)
            if not row["passed"]:
                passed = False
                # A stopped backend can reject immediately. Bound failed submissions
                # per client without slowing the other client's successful requests.
                time.sleep(max(0.0, min(5.0, deadline - time.monotonic())))

    with ThreadPoolExecutor(max_workers=len(clients)) as pool:
        results = list(pool.map(run_client, clients))
    return all(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("session", "cross-read", "load"))
    parser.add_argument("output", type=Path, help="new JSONL file")
    parser.add_argument("--ports", nargs=2, type=int, metavar=("ZONE_A", "ZONE_B"))
    parser.add_argument("--clip", choices=("A", "B"), default="A")
    parser.add_argument("--concurrency", type=int, default=1)
    limit = parser.add_mutually_exclusive_group()
    limit.add_argument("--runs", type=int)
    limit.add_argument(
        "--seconds", type=int, help="Timed load; finish in-flight requests"
    )
    parser.add_argument(
        "--stop-file", type=Path, help="End timed submissions when this file appears"
    )
    args = parser.parse_args()
    if args.seconds is not None and (args.mode != "load" or args.seconds < 1):
        parser.error("--seconds requires load mode and a positive duration")
    if args.stop_file and (args.seconds is None or args.stop_file.exists()):
        parser.error("--stop-file requires timed load and a fresh path")
    if args.seconds is None and args.runs is None:
        args.runs = 1
    if args.concurrency < 1 or (args.runs is not None and args.runs < args.concurrency):
        parser.error("Require runs >= concurrency >= 1")
    if args.mode == "cross-read" and (
        not args.ports
        or len(set(args.ports)) != 2
        or not all(1 <= p <= 65535 for p in args.ports)
    ):
        parser.error("Provide distinct loopback tunnel ports in zone a, b order")
    with args.output.open("x") as evidence:

        def record(row):
            evidence.write(json.dumps(row, ensure_ascii=False) + "\n")
            evidence.flush()

        record(
            {
                "event": "start",
                "time": now(),
                "mode": args.mode,
                "clip": args.clip,
                "concurrency": args.concurrency,
                "runs": args.runs if args.mode == "load" else None,
            }
        )
        if args.mode == "session":
            site, password = public_settings()
            rows = session_test(login(site, password), site, record)
            passed = (
                len(rows) >= 10
                and len({r["app"] for r in rows}) == 2
                and all(r["passed"] for r in rows)
            )
        elif args.mode == "cross-read":
            clip = clip_input(args.clip)
            bases = [f"http://127.0.0.1:{p}" for p in args.ports]
            client = build_opener(NoRedirect())
            passed = True
            for i in range(2):
                row = job(i + 1, client, bases[i], clip, bases[1 - i])
                row["direction"] = ["a-to-b", "b-to-a"][i]
                record(row)
                if not row["passed"]:
                    passed = False
                    break
        else:
            clip = clip_input(args.clip)
            site, password = public_settings()
            # Each concurrent operator has its own authenticated cookie jar.
            clients = [login(site, password) for _ in range(args.concurrency)]
            if args.seconds is not None:
                passed = timed_load(
                    clients,
                    site + "/ai-minirocket",
                    clip,
                    args.seconds,
                    args.stop_file,
                    record,
                )
            else:
                passed = True
                with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
                    pending = {}
                    for i, client in enumerate(clients, 1):
                        pending[
                            pool.submit(job, i, client, site + "/ai-minirocket", clip)
                        ] = client
                    sent = len(clients)
                    while pending:
                        future = next(as_completed(pending))
                        client = pending.pop(future)
                        row = future.result()
                        record(row)
                        passed &= row["passed"]
                        if sent < args.runs:
                            sent += 1
                            pending[
                                pool.submit(
                                    job, sent, client, site + "/ai-minirocket", clip
                                )
                            ] = client
        record({"event": "end", "time": now(), "passed": passed})
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
