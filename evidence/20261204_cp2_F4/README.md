# F4 · 클립 B 전체 프레임의 3회 연속 완료 확인

- 시험 커밋 `801e603`, HTTP 타이머 `6eed422`. 서울 앱 e2-medium 2대(a·b), AI e2-standard-4 1대 `skyd-ai-0q8m` (`asia-northeast3-a`, HEALTHY). AI 자동 복구 꺼짐, 앱 자동 복구 켜짐. GCS FUSE, 단일 존 Cloud SQL, 외부 HTTPS LB와 내부 AI LB.
- 이미지 digest는 앱 `sha256:22319a2efb1ab5e19152cbeca6eb8bbc9d3c7d94318d2054b61a3822f55368c8`, AI `sha256:33b308a2f56a3cd771976492a9f04771a7d4075b5fb73240937d60101025bb0f`다.
- 팀 캡스톤 촬영 새1.MOV, SHA-256 `8dc83a5c58c32d5aa0c92ea0d5560f80bb4cd74c1701303bfa14f366fc0cd27b`. ffprobe hevc, 3840×2160, 평균 fps 105300/1757, 5.855000초, 351프레임. 원본 첫 프레임 ROI `[917, 1054, 30, 24]`, 실제 전송 ROI `[458.5, 527.0, 15.0, 12.0]`.
- 사용자 노트북·가정용 회선에서 로그인 후 `python tests/cp2_http.py load evidence/20261204_cp2_F4/requests.jsonl --clip B --concurrency 1 --runs 3` 실행. 첫 업로드 시작 2026-12-04T23:42:31.413+09:00, 마지막 결과 검증 종료 2026-12-04T23:44:41.081+09:00 (KST).
- 3회 중 3회 완료, 실패 0건, 제외 0건. 전 요청 업로드·분석·다운로드 HTTP 200. 각 결과 파일은 ffprobe에서 351프레임으로 확인했다.

| 시도 | 반환 프레임 | 전체(초) | 분석(초) | 결과 바이트 |
|---|---:|---:|---:|---:|
| 1 | 351 | 43.554 | 27.908 | 10,331,009 |
| 2 | 351 | 42.984 | 27.738 | 10,331,009 |
| 3 | 351 | 42.960 | 27.768 | 10,331,009 |

분당 완료 1.388건 = 완료 3건 × 60 / 129.668초. 분모는 첫 요청 시작부터 마지막 파일 무결성 검증 완료까지의 벽시계 시간이다. 개별 E2E는 업로드 시작부터 마지막 바이트 수신까지이고 ffprobe를 제외한다. 업로드에는 서버의 변환이 포함된다. p95는 정렬한 성공 표본에서 ceil(0.95×N)번째 값이다.

같은 AI 인스턴스 ID로 Cloud Monitoring의 `compute.googleapis.com/instance/cpu/utilization`을 요청 구간에 조회했다. 2개 관측점의 평균 50.14%, 최대 60.99%. CPU 값은 VM 수준의 분 단위 관측치다.

[요청별 원본](requests.jsonl) · [집계 수치](summary.json) · [CPU 시계열](cpu.json) · [AI 멤버와 헬스](../20261204_cp2_ai_one/one-healthy-after.json)
