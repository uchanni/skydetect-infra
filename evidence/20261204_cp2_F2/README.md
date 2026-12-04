# F2 · 두 존에서 같은 AI 결과 다운로드

시험 코드 커밋 `45aa804`. 서울 asia-northeast3-a·b에 각각 앱 e2-medium 1대와 AI e2-standard-4 1대. Cloud SQL 단일 존, GCS FUSE, 앱·AI 자동 복구 사용. CP1과 같은 고정 이미지 digest는 [배포 plan](../20261204_cp2_preflight/plan-summary.json)에 있다. 팀 캡스톤 드론1.MOV 전체 170프레임. SHA-256 `300887c96863fe2f1da418fbdf010f3db66ce47a63e7827bfc489a05d83d1780`. 원본 첫 프레임 ROI (1876, 1225, 34, 22), 업로드 후 (938, 612.5, 17, 11).

- [실제 MIG 멤버](../20261204_cp2_F1/members.json) 중 a와 b의 AI에 IAP SSH 터널을 각각 연결했다. 각 방향에서 지정한 VM에 업로드·분석했고, 동일한 결과 파일을 두 VM에서 받아 비교했다. 각 터널은 로컬 루프백에만 연결했다.
- `python tests/cp2_http.py cross-read evidence/20261204_cp2_F2/cross-read.jsonl --ports <a 터널> <b 터널>`. KST 2026-12-04T21:39:40.405+09:00 ~ 2026-12-04T21:40:27.855+09:00.
- 2/2 방향 통과. 각 방향의 바이트 수는 [2330009, 2330009], 프레임 수는 [170, 170]. 각 쌍의 SHA-256이 일치했다. [요청별 측정 원본](cross-read.jsonl).
- AI 내부 경로를 확인한 시험이다. 외부 사용자의 인증·분석 경로는 F3에서 확인한다.
