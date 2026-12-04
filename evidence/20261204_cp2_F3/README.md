# F3 · 운영자 브라우저에서 클립 A 분석

시험 코드 커밋 `45aa804`. 서울 asia-northeast3-a·b에 각각 앱 e2-medium 1대와 AI e2-standard-4 1대. Cloud SQL 단일 존, GCS FUSE, 앱·AI 자동 복구 사용. CP1과 같은 고정 이미지 digest는 [배포 plan](../20261204_cp2_preflight/plan-summary.json)에 있다. 팀 캡스톤 드론1.MOV 전체 170프레임. SHA-256 `300887c96863fe2f1da418fbdf010f3db66ce47a63e7827bfc489a05d83d1780`. 원본 첫 프레임 ROI (1876, 1225, 34, 22), 업로드 후 (938, 612.5, 17, 11).

- `python tests/cp1_browser.py "$HOME/Desktop/테스트 영상/드론1.MOV" .build/cp2/f3-01 --cp2-clip A --runs 1`. KST 2026-12-04T21:40:30+09:00 ~ 2026-12-04T21:41:01+09:00.
- 브라우저 완주 1/1. 업로드 시작부터 결과 다운로드까지 23.585초, 분석 14.307초, 2,330,009바이트, 170프레임. 익명 API 3/3건 401, 로그인 200. [브라우저 결과](browser.json).
- `python tests/cp2_http.py load evidence/20261204_cp2_F3/http.jsonl --clip A --runs 1`. KST 2026-12-04T21:41:01.243+09:00 ~ 2026-12-04T21:41:26.711+09:00. 단건 1/1 완주, 21.841초. [HTTP 원본](http.jsonl) · [브라우저 대조](comparison.json).
- 영상과 화면 캡처는 비공개 로컬 작업 폴더에 보관한다. 각 경로 1건은 기능 확인 표본이다. 성능 기준값은 AI 1대의 M1에서 측정한다.
