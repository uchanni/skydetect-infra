# M1 · 클립 A의 AI 1대 순차 기준값 측정

- 시험 커밋 `801e603`, HTTP 타이머 `6eed422`. 서울 앱 e2-medium 2대(a·b), AI e2-standard-4 1대 `skyd-ai-0q8m` (`asia-northeast3-a`, HEALTHY). AI 자동 복구 꺼짐, 앱 자동 복구 켜짐. GCS FUSE, 단일 존 Cloud SQL, 외부 HTTPS LB와 내부 AI LB.
- 이미지 digest는 앱 `sha256:22319a2efb1ab5e19152cbeca6eb8bbc9d3c7d94318d2054b61a3822f55368c8`, AI `sha256:33b308a2f56a3cd771976492a9f04771a7d4075b5fb73240937d60101025bb0f`다.
- 팀 캡스톤 촬영 드론1.MOV, SHA-256 `300887c96863fe2f1da418fbdf010f3db66ce47a63e7827bfc489a05d83d1780`. ffprobe hevc, 3840×2160, 평균 fps 30/1, 5.666667초, 170프레임. 원본 첫 프레임 ROI `[1876, 1225, 34, 22]`, 실제 전송 ROI `[938.0, 612.5, 17.0, 11.0]`.
- 사용자 노트북·가정용 회선에서 로그인 후 `python tests/cp2_http.py load evidence/20261204_cp2_M1/requests.jsonl --clip A --concurrency 1 --runs 20` 실행. 첫 업로드 시작 2026-12-04T23:44:44.987+09:00, 마지막 결과 검증 종료 2026-12-04T23:51:58.783+09:00 (KST).
- 20회 중 20회 완료, 실패 0건, 제외 0건. 전 요청 업로드·분석·다운로드 HTTP 200. 각 결과 파일은 ffprobe에서 170프레임으로 확인했다.

| 구간 | 중앙값(초) | p95(초) | 최소–최대(초) |
|---|---:|---:|---:|
| 업로드 | 6.596 | 6.761 | 6.429–7.242 |
| 분석 | 14.386 | 14.563 | 14.170–14.637 |
| 다운로드 | 0.618 | 0.734 | 0.576–0.829 |
| 전체 | 21.608 | 21.966 | 21.274–22.304 |

분당 완료 2.766건 = 완료 20건 × 60 / 433.796초. 분모는 첫 요청 시작부터 마지막 파일 무결성 검증 완료까지의 벽시계 시간이다. 개별 E2E는 업로드 시작부터 마지막 바이트 수신까지이고 ffprobe를 제외한다. 업로드에는 서버의 변환이 포함된다. p95는 정렬한 성공 표본에서 ceil(0.95×N)번째 값이다.

같은 AI 인스턴스 ID로 Cloud Monitoring의 `compute.googleapis.com/instance/cpu/utilization`을 요청 구간에 조회했다. 7개 관측점의 평균 61.90%, 최대 63.80%. CPU 값은 VM 수준의 분 단위 관측치다.

[요청별 원본](requests.jsonl) · [집계 수치](summary.json) · [CPU 시계열](cpu.json) · [AI 멤버와 헬스](../20261204_cp2_ai_one/one-healthy-after.json)
