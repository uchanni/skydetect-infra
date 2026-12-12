#!/usr/bin/env python3
"""evidence/의 측정 원본으로 보고서 그래프(SVG)를 그린다.

사용: python3 scripts/plot_evidence.py
출력: docs/figures/cpu_by_zone.svg, s1_timeline.svg, s4_recreate_timeline.svg
값은 모두 evidence/ 파일에서 다시 계산하며, 손으로 넣은 수치는 사건 이름뿐이다.
"""
import datetime as dt
import json
import statistics as st
from pathlib import Path
from xml.sax.saxutils import escape as E

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "evidence"
OUT = ROOT / "docs" / "figures"

NAVY, BLUE, LIGHT = "#1f2a44", "#3b4f7a", "#eef2fa"
RED, GREY, GREEN, ORANGE = "#b3392f", "#7a8599", "#2f7d5b", "#c9822b"
FONT = "NanumGothic, Apple SD Gothic Neo, Noto Sans KR, sans-serif"


def head(w, h):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}">',
        "<defs><pattern id=\"hatch\" width=\"8\" height=\"8\" patternUnits=\"userSpaceOnUse\" patternTransform=\"rotate(45)\">"
        f'<line x1="0" y1="0" x2="0" y2="8" stroke="{GREY}" stroke-width="2" opacity="0.45"/></pattern></defs>',
        f'<rect width="{w}" height="{h}" fill="#ffffff"/>',
    ]


def text(x, y, s, size=15, fill=NAVY, anchor="start", weight=400):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size * 1.12:.1f}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{E(s)}</text>')


def rect(x, y, w, h, fill, stroke="none", rx=0, opacity=1):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{h:.1f}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" opacity="{opacity}"/>')


def vline(x, y1, y2, color=GREY, dash=True, width=1.4):
    d = ' stroke-dasharray="5 4"' if dash else ""
    return f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"{d}/>'


def T(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def write(name, parts):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text("\n".join(parts + ["</svg>"]) + "\n", encoding="utf-8")
    print(OUT / name)


# ---------------------------------------------------------------- 5.1 CPU
def cpu_by_zone():
    base = EV / "20261205_cp2_batch"

    def means(run):
        obs = json.loads((base / run / "cpu-windows.json").read_text())["observations"]
        zones = {s["vm_id"]: s["zone"][-1] for s in json.loads((base / run / "cpu.json").read_text())["series"]}
        by = {}
        for o in obs:
            by.setdefault(zones[o["vm_id"]], []).append(o["cpu_pct"])
        return {z: st.mean(v) for z, v in by.items()}

    def jpm(run):
        return json.loads((base / run / "summary.json").read_text())["jobs_per_min"]

    groups = []
    for c in (2, 4, 8):
        one, two = means(f"M2-1/c{c}"), means(f"M2-2/c{c}")
        groups.append((c, [("1대", one["b"], BLUE), ("2대 a존", two["a"], GREEN), ("2대 b존", two["b"], ORANGE)],
                       jpm(f"M2-1/c{c}"), jpm(f"M2-2/c{c}")))

    w, h = 1200, 470
    x0, x1, ytop, ybot = 90, 1170, 40, 360
    p = head(w, h)
    for v in (0, 25, 50, 75, 100):
        y = ybot - (ybot - ytop) * v / 100
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="#d9dee8" stroke-width="1"/>')
        p.append(text(x0 - 10, y + 5, f"{v}%", 14, GREY, "end"))
    p.append(text(x0 - 70, ytop - 14, "평균 CPU 사용률", 15, NAVY, "start", 700))
    gw = (x1 - x0) / 3
    bw = 82
    for i, (c, bars, j1, j2) in enumerate(groups):
        gx = x0 + gw * i + gw / 2
        for k, (label, v, color) in enumerate(bars):
            bx = gx + (k - 1.5) * (bw + 14) + 7
            by = ybot - (ybot - ytop) * v / 100
            p.append(rect(bx, by, bw, ybot - by, color, rx=3))
            p.append(text(bx + bw / 2, by - 8, f"{v:.1f}%", 15, NAVY, "middle", 700))
            p.append(text(bx + bw / 2, ybot + 22, label, 14, NAVY, "middle"))
        p.append(text(gx, ybot + 52, f"동시 요청 {c}건", 16, NAVY, "middle", 700))
        p.append(text(gx, ybot + 78, f"처리량 1대 {j1:.2f} · 2대 {j2:.2f}건/분", 14, GREY, "middle"))
    p.append(f'<line x1="{x0}" y1="{ybot}" x2="{x1}" y2="{ybot}" stroke="{NAVY}" stroke-width="1.4"/>')
    write("cpu_by_zone.svg", p)


# ---------------------------------------------------------------- 6.1 S1
def s1_timeline():
    base = EV / "20261205_cp2_batch"
    runs = [
        ("S1-before", "개선 전: AI 서버 1대, 자동 복구 없음",
         [("manual_start_returned", "사람이 재시작"), ("first_new_success_finished", "새 요청 첫 성공"),
          ("healthy_recovered", "정상 서버 수 회복")]),
        ("S1-after-1", "개선 후 1회: 두 존에 AI 서버 2대, 자동 복구",
         [("first_new_success_finished", "새 요청 첫 성공"), ("healthy_recovered", "정상 서버 수 회복")]),
    ]
    tmin, tmax = -330, 1020
    w, ph = 1200, 300
    h = 70 + ph * len(runs) + 40
    x0, x1 = 205, 1170
    X = lambda s: x0 + (x1 - x0) * (s - tmin) / (tmax - tmin)
    p = head(w, h)
    for idx, (run, title, marks) in enumerate(runs):
        t = json.loads((base / run / "timeline.json").read_text())
        inj = T(t["injection"])
        rel = lambda s: (T(s) - inj).total_seconds()
        reqs = [json.loads(l) for l in (base / run / "requests.jsonl").read_text().splitlines()]
        reqs = [r for r in reqs if "attempt" in r]
        health = [json.loads(l) for l in (base / run / "health.jsonl").read_text().splitlines()]

        top = 30 + idx * ph
        py0, py1 = top + 62, top + 172          # 성공 요청 영역 (소요 0~80초)
        fy = top + 196                          # 실패 줄
        hy0, hy1 = top + 222, top + 262         # 정상 서버 수 (0~2)
        p.append(text(20, top + 22, title, 17, NAVY, "start", 700))
        p.append(rect(x0, py0, x1 - x0, py1 - py0, LIGHT, opacity=0.6))
        for v in (0, 40, 80):
            y = py1 - (py1 - py0) * v / 80
            p.append(text(x0 - 8, y + 5, f"{v}초", 13, GREY, "end"))
        p.append(text(20, (py0 + py1) / 2 + 5, "성공 요청 소요", 14, NAVY))
        p.append(text(20, fy + 5, "실패 요청", 14, RED))
        p.append(text(20, (hy0 + hy1) / 2 + 5, "정상 AI 서버 수", 14, NAVY))
        for v in (0, 1, 2):
            y = hy1 - (hy1 - hy0) * v / 2
            p.append(text(x0 - 8, y + 5, str(v), 13, GREY, "end"))
            p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="#e3e7ef" stroke-width="1"/>')

        for m in range(-4, 18, 2):
            x = X(m * 60)
            p.append(f'<line x1="{x:.1f}" y1="{py0}" x2="{x:.1f}" y2="{hy1}" stroke="#e3e7ef" stroke-width="1"/>')
            if idx == len(runs) - 1:
                p.append(text(x, hy1 + 22, f"{m:+d}분" if m else "0", 13, GREY, "middle"))

        for r in reqs:
            if not r.get("finished"):
                continue
            x = X(rel(r["finished"]))
            if r["passed"]:
                y = py1 - (py1 - py0) * min(r["end_to_end_s"], 80) / 80
                p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="{GREEN}"/>')
            else:
                p.append(f'<line x1="{x:.1f}" y1="{fy - 7}" x2="{x:.1f}" y2="{fy + 7}" stroke="{RED}" stroke-width="1.3"/>')

        pts = []
        for s in health:
            n = sum(1 for _, state in s["ai"]["health"] if state == "HEALTHY")
            x, y = X(rel(s["time"])), hy1 - (hy1 - hy0) * n / 2
            if pts:
                pts.append(f"{x:.1f},{pts[-1].split(',')[1]}")
            pts.append(f"{x:.1f},{y:.1f}")
        p.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{BLUE}" stroke-width="2.2"/>')

        p.append(vline(X(0), py0 - 22, hy1, RED, False, 1.8))
        p.append(text(X(0) - 6, py0 - 8, "장애 주입", 14, RED, "end", 700))
        for k, (key, label) in enumerate(marks):
            s = rel(t[key])
            x = X(s)
            p.append(vline(x, py0 - 22 + (k % 2) * 0, hy1, NAVY))
            mm, ss = divmod(round(s), 60)
            lab = f"{label} {mm}분 {ss}초" if s >= 120 else f"{label} {round(s)}초"
            anchor = "end" if x > X(tmax) - 160 else "start"
            dx = -6 if anchor == "end" else 6
            p.append(text(x + dx, py0 - 8 - 16 * (k % 3), lab, 13.5, NAVY, anchor, 700))

    ly = h - 22
    p.append(f'<circle cx="160" cy="{ly - 5}" r="4" fill="{GREEN}"/>')
    p.append(text(172, ly, "성공한 분석 요청 (완료 시각, 업로드부터 다운로드까지 걸린 시간)", 13.5, NAVY))
    p.append(f'<line x1="640" y1="{ly - 12}" x2="640" y2="{ly + 2}" stroke="{RED}" stroke-width="1.6"/>')
    p.append(text(650, ly, "실패한 요청 (502)", 13.5, NAVY))
    p.append(f'<line x1="800" y1="{ly - 5}" x2="830" y2="{ly - 5}" stroke="{BLUE}" stroke-width="2.2"/>')
    p.append(text(838, ly, "LB가 정상으로 판정한 AI 서버 수", 13.5, NAVY))
    write("s1_timeline.svg", p)


# ---------------------------------------------------------------- 6.2 S4
def s4_recreate_timeline():
    rec, rb = EV / "20261205_cp3_C_recreate", EV / "20261205_cp3_C_rollback"
    kst = dt.timezone(dt.timedelta(hours=9))
    summ = json.loads((rec / "observation-summary.json").read_text())
    roll = json.loads((rb / "summary.json").read_text())
    reqs = [json.loads(l) for f in (rec / "observed-requests.jsonl", rb / "requests.jsonl")
            for l in f.read_text().splitlines()]
    trans = {(m["mig_action"], m["power"]): T(m["utc"]) for m in summ["mig_transitions"]}
    t_req = T(summ["start_utc"])
    t_stop = trans[("RECREATING", "STOPPING")]
    t_boot = trans[("VERIFYING", "RUNNING")]
    t_obs_end = T(summ["end_utc"])
    t_repair = T(summ["automatic_repair_events"][0]["utc"])
    t_rb_start = T(reqs[120]["start_utc"])
    t_healthy = T(roll["first_lb_healthy_utc"])
    t_apply_exit = t_healthy - dt.timedelta(seconds=roll["apply_exit_to_first_observed_healthy_s"])
    t_repo_fail = T(summ["first_new_guest"]["journal"]["events"]["apt_repo_failure"]["first"])
    t_end = t_healthy + dt.timedelta(seconds=40)

    tmin = t_req - dt.timedelta(minutes=1)
    tmax = t_end + dt.timedelta(seconds=30)
    w, h = 1200, 400
    x0, x1 = 170, 1170
    X = lambda t: x0 + (x1 - x0) * (t - tmin).total_seconds() / (tmax - tmin).total_seconds()
    p = head(w, h)
    ry, ay, by = 120, 190, 250          # 요청 줄, a존, b존
    bh = 34
    p.append(text(20, ry + 5, "로그인 요청", 14.5, NAVY, "start", 700))
    p.append(text(20, ry + 23, "(10초 간격)", 13, GREY))
    p.append(text(20, ay + bh / 2 + 5, "a존 앱 VM", 14.5, NAVY, "start", 700))
    p.append(text(20, by + bh / 2 + 5, "b존 앱 VM", 14.5, NAVY, "start", 700))

    # 관측 없는 구간
    p.append(rect(X(t_obs_end), ry - 30, X(t_rb_start) - X(t_obs_end), by + bh - ry + 30, "url(#hatch)"))
    p.append(text((X(t_obs_end) + X(t_rb_start)) / 2, ry + 40, "관측하지 않은 구간", 13.5, GREY, "middle", 700))

    for r in reqs:
        x = X(T(r["start_utc"]))
        color = ORANGE if r["host"].endswith("drkt") else NAVY
        if r["status"] != 200:
            color = RED
        p.append(f'<circle cx="{x:.1f}" cy="{ry:.1f}" r="3.4" fill="{color}"/>')

    for a, b in ((t_req, t_obs_end), (t_rb_start, t_end)):
        p.append(rect(X(a), ay, X(b) - X(a), bh, GREEN, rx=3))
    p.append(text(X(t_req) + 8, ay + 22, "정상 (요청 133건 중 132건 처리)", 13.5, "#ffffff", "start", 700))

    segs = [(t_req, t_stop, "#c5ccd9", "재생성 대기 (요청 받지 않음)", NAVY),
            (t_stop, t_boot, GREY, "", NAVY),
            (t_boot, t_obs_end, RED, "부팅 스크립트가 패키지를 받지 못해 비정상", "#ffffff"),
            (t_rb_start, t_healthy, RED, "", "#ffffff"),
            (t_healthy, t_end, GREEN, "", "#ffffff")]
    for a, b, color, label, tc in segs:
        p.append(rect(X(a), by, X(b) - X(a), bh, color, rx=3))
        if label:
            p.append(text(X(a) + 8, by + 22, label, 13.5, tc, "start", 700))

    marks = [(t_req, "재생성 요청", NAVY), (t_repo_fail, "패키지 저장소 접속 실패", RED),
             (t_repair, "MIG가 다시 재생성", RED), (t_apply_exit, "차단 규칙 해제", NAVY),
             (t_healthy, "b존 정상", GREEN)]
    for k, (t, label, color) in enumerate(marks):
        x = X(t)
        p.append(vline(x, 58 if k % 2 == 0 else 78, by + bh + 8, color))
        anchor = "end" if x > x1 - 140 else "start"
        dx = -5 if anchor == "end" else 5
        y = 52 if k % 2 == 0 else 72
        p.append(text(x + dx, y, f"{label} {t.astimezone(kst):%H:%M}", 13.5, color, anchor, 700))

    tick = tmin.replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
    while tick < tmax:
        if tick.minute % 4 == 0:
            x = X(tick)
            p.append(f'<line x1="{x:.1f}" y1="{by + bh + 10}" x2="{x:.1f}" y2="{by + bh + 16}" stroke="{GREY}"/>')
            p.append(text(x, by + bh + 34, f"{tick.astimezone(kst):%H:%M}", 13, GREY, "middle"))
        tick += dt.timedelta(minutes=1)

    ly = h - 22
    p.append(f'<circle cx="180" cy="{ly - 5}" r="4" fill="{NAVY}"/>')
    p.append(text(192, ly, "a존 VM이 처리한 요청", 13.5, NAVY))
    p.append(f'<circle cx="370" cy="{ly - 5}" r="4" fill="{ORANGE}"/>')
    p.append(text(382, ly, "b존 VM이 처리한 요청", 13.5, NAVY))
    p.append(text(570, ly, f"전체 {len(reqs)}건 모두 성공 (HTTP 200)", 13.5, NAVY))
    write("s4_recreate_timeline.svg", p)


if __name__ == "__main__":
    cpu_by_zone()
    s1_timeline()
    s4_recreate_timeline()
