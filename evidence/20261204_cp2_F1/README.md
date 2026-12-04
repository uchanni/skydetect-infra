# F1 · 외부 HTTPS에서 JDBC 세션 유지

시험 코드 커밋 `45aa804`. 서울 asia-northeast3-a·b에 각각 앱 e2-medium 1대와 AI e2-standard-4 1대. Cloud SQL 단일 존, GCS FUSE, 앱·AI 자동 복구 사용. CP1과 같은 고정 이미지 digest는 [배포 plan](../20261204_cp2_preflight/plan-summary.json)에 있다.

- 목적은 같은 로그인으로 서로 다른 앱 VM에 연결됐을 때 운영자 인증이 유지되는지 확인하는 것이다. 영상 입력은 없다.
- `terraform -chdir=terraform apply cp2-functional.tfplan` 후 `bash scripts/deploy_frontend.sh --publish`. 생성 63건. 프론트 공개 정적 파일 10개. [배포 시각](deployment.json), [준비 상태 관측](readiness.jsonl).
- `python tests/cp2_http.py session evidence/20261204_cp2_F1/session.jsonl`. KST 2026-12-04T21:39:23.784+09:00 ~ 2026-12-04T21:39:27.853+09:00.
- 로그인 1회. 인증 조회 10/10 성공. 두 앱의 이름이 [실제 MIG 멤버](members.json)와 일치한다. 멤버별 횟수는 {'skyd-app-pctm': 4, 'skyd-app-1vc2': 6}. [전체 요청](session.jsonl).
- 이 시험은 두 VM의 인증 유지 여부를 확인한다. 10건 안팎의 표본으로 LB의 장기 분배 비율을 추정하지 않는다.
