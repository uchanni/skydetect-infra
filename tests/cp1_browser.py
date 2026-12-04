"""CP1: run five sequential HTTPS browser jobs against the applied personal stack."""

import argparse
import hashlib
import json
import subprocess
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from cp2_clips import load_clip, upload_geometry
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
KST = ZoneInfo("Asia/Seoul")
AI = "/ai-minirocket/api/"


def output(*command):
    return subprocess.check_output(command, text=True, cwd=ROOT).strip()


def now():
    return datetime.now(KST).isoformat(timespec="seconds")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run_job(page, clip, folder, index, record, fixture=None):
    page.locator(".parts .part").click()
    # Set full-clip analysis rather than the UI's default 10-second excerpt.
    page.locator('[aria-controls="upload-setup"]').click()
    page.locator('input[placeholder="전체"]').fill("")
    started = time.monotonic()
    with page.expect_response(
        lambda r: urlsplit(r.url).path == AI + "videos/upload"
    ) as upload:
        page.locator("input[type=file]").set_input_files(clip)
    record["upload_status"] = upload.value.status
    assert upload.value.ok, "upload"
    uploaded = upload.value.json()
    meta = uploaded["metadata"]
    width, height = meta["width"], meta["height"]
    bbox = upload_geometry(fixture, uploaded) if fixture else [160, 320, 48, 48]
    expected_frames = int(fixture["stream"]["nb_frames"]) if fixture else 260
    page.wait_for_function(
        "w => document.querySelector('.upload__video')?.videoWidth === w", arg=width
    )
    page.locator(".upload__select button").first.click()
    canvas = page.locator(".upload__stage canvas").first
    canvas.scroll_into_view_if_needed()
    rect = canvas.bounding_box()
    scale = min(rect["width"] / width, rect["height"] / height)
    x = rect["x"] + (rect["width"] - width * scale) / 2
    y = rect["y"] + (rect["height"] - height * scale) / 2
    left, top, box_width, box_height = bbox
    page.mouse.move(x + left * scale, y + top * scale)
    page.mouse.down()
    page.mouse.move(
        x + (left + box_width) * scale, y + (top + box_height) * scale, steps=5
    )
    page.mouse.up()
    # setBoxField rounds untouched centers. Write the fractional center last.
    centers = [("중심 X", left + box_width / 2), ("중심 Y", top + box_height / 2)]
    centers.sort(key=lambda field: field[1] % 1)
    for label, val in [
        ("bbox W", box_width + 1),
        ("bbox W", box_width),
        ("bbox H", box_height),
        *centers,
    ]:
        field = page.get_by_label(label, exact=True)
        field.fill(str(val))
        field.press("Tab")
    tracking_start = time.monotonic()
    with page.expect_response(
        lambda r: urlsplit(r.url).path == AI + "tracks/manual", timeout=620000
    ) as tracking:
        page.locator(".upload__run").click()
    response = tracking.value
    record["analysis_status"] = response.status
    record["analysis_s"] = round(time.monotonic() - tracking_start, 3)
    settings = response.request.post_data_json
    record["request"] = {
        key: value
        for key, value in settings.items()
        if key not in ("video_path", "source_video_id")
    }
    assert settings["init_frame_index"] == 0 and settings["target_bbox"] == bbox
    assert settings.get("max_seconds") is None
    assert response.ok, "analysis"
    link = page.locator(".upload__downloads a").filter(has_text="Overlay")
    with page.expect_download(timeout=60000) as item:
        link.click()
    target = folder / f"overlay-{index}.mp4"
    item.value.save_as(target)
    record["end_to_end_s"] = round(time.monotonic() - started, 3)
    stream = json.loads(
        output(
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,nb_frames,codec_name",
            "-of",
            "json",
            str(target),
        )
    )["streams"][0]
    assert int(stream["nb_frames"]) == expected_frames, "incomplete overlay"
    record.update(
        download_bytes=target.stat().st_size, download_sha256=sha(target), video=stream
    )
    if index == 1:
        page.screenshot(path=str(folder / "browser-result.png"))
    record["passed"] = True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("clip", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--cp2-clip", choices=["A", "B"])
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("runs must be positive")
    clip = args.clip.resolve()
    folder = args.evidence.resolve()
    fixture = None
    if args.cp2_clip:
        approved, fixture = load_clip(args.cp2_clip)
        if not clip.samefile(approved) or not folder.is_relative_to(
            ROOT / ".build/cp2"
        ):
            parser.error(
                "Use the approved MOV and a private .build/cp2 output directory"
            )
    folder.mkdir(parents=True, exist_ok=False)
    project = output("gcloud", "config", "get-value", "project")
    registry = output(
        "terraform", "-chdir=terraform/bootstrap", "output", "-raw", "image_repository"
    )
    assert registry.split("/")[1] == project, "unexpected test project"
    secret = json.loads(
        output("terraform", "-chdir=terraform", "output", "-json", "secret_ids")
    )["operator-password"]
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
    site = output("terraform", "-chdir=terraform", "output", "-raw", "site_url")
    assert site == "https://" + ip.replace(".", "-") + ".sslip.io", "unexpected site"
    evidence = {
        "started_kst": now(),
        "fixture_sha256": sha(clip),
        "requested_runs": args.runs,
        "runs": [],
    }

    def save():
        (folder / "result.json").write_text(
            json.dumps(evidence, indent=2, ensure_ascii=False) + "\n"
        )

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            evidence["browser"] = browser.version
            context = browser.new_context(
                viewport={"width": 1440, "height": 1000},
                locale="ko-KR",
                accept_downloads=True,
            )
            page = context.new_page()
            page.set_default_timeout(30000)
            page.goto(site, wait_until="domcontentloaded")
            page.get_by_role("button", name="한국어", exact=True).click()
            page.wait_for_function('document.documentElement.lang === "ko"')
            response = context.request.get(site + "/api/auth/me", max_redirects=0)
            assert response.status == 401
            for prefix in ["/ai", "/ai-minirocket"]:
                assert (
                    context.request.get(
                        site + prefix + "/health", max_redirects=0
                    ).status
                    == 401
                )
            evidence["anonymous_status"] = [401, 401, 401]
            assert page.url.rstrip("/") == site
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
            page.locator("input[autocomplete=username]").fill("operator")
            page.locator("input[type=password]").fill(password)
            del password
            with page.expect_response(
                lambda r: urlsplit(r.url).path == "/api/auth/login"
            ) as login:
                page.locator("button[type=submit]").click()
            evidence["login_status"] = login.value.status
            assert login.value.ok
            cookie = next(c for c in context.cookies(site) if c["name"] == "JSESSIONID")
            assert cookie["secure"] and cookie["httpOnly"]
            evidence["secure_httponly_session"] = True
            for index in range(1, args.runs + 1):
                if index > 1:
                    page.goto(
                        site + "/?run=" + str(index), wait_until="domcontentloaded"
                    )
                row = {"index": index, "started_kst": now(), "passed": False}
                evidence["runs"].append(row)
                try:
                    run_job(page, clip, folder, index, row, fixture)
                finally:
                    row["finished_kst"] = now()
                    save()
                print(f"Run {index}: {row['end_to_end_s']} s", flush=True)
            browser.close()
    finally:
        evidence["finished_kst"] = now()
        save()


if __name__ == "__main__":
    main()
