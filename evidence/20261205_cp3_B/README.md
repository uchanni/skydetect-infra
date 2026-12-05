# CP3 B · 사설 DNS와 VM별 경로 검증

기준 커밋 `067c680`. 2026-12-05 16:49:54–16:50:16 KST, 승인된 plan으로 10개 생성, 변경·삭제 0개. `terraform -chdir=terraform apply -input=false -no-color -lock-timeout=60s ../.build/cp3/cp3-b-prepare.tfplan`. [적용 기록](apply.json)

서울 a·b존에 각 앱 e2-medium 1대, AI e2-standard-4 1대. 영상 입력 없음. 각 VM 내부에서 IAP SSH를 통해 Python과 curl로 검증했다. 메타데이터 토큰·시크릿·쿠키 본문은 증빙에서 제외했다. B에는 송신 거부가 없으며 이 결과는 C 이전 기준선이다.

| 항목 | 통과/분모 | 판정 방법 |
|---|---:|---|
| 역할별 4개 호스트의 IPv4 DNS와 TLS | 각각 16/16 | registry·Logging·Monitoring과 역할별 Secret Manager 또는 Storage. 응답의 서로 다른 4개 주소 전부 사설 Google VIP 대역, OS 신뢰 저장소로 TLS 인증 |
| 역할 계정과 Artifact Registry | 4/4 VM | 메타데이터 토큰 발급, registry 인증, HTTPS로 내려받은 고정 manifest 바이트의 SHA-256 일치 |
| 앱 전용 경로 | 2/2 VM | DB 시크릿 조회, 운영자 시크릿으로 게이트웨이 로그인 후 JDBC 기반 클립 목록 조회, 사설 SQL:3306 핸드셰이크, 내부 AI LB /health 200 |
| AI 전용 경로 | 2/2 VM | 로컬 AI /health 200, 실제 gcsfuse 마운트에 무작위 32바이트 작성, Storage API와 마운트 양쪽에서 내용 일치, 시험 객체 삭제 |
| 외부 LB 익명 요청 | 앱 10/10, AI 10/10 | 같은 고정 HTTPS 목적지, VM당 독립 연결 5회, 시도별 서로 다른 출발 포트, 인증서 검증과 /api/auth/me HTTP 401 |
| 적용 후 LB·MIG | 앱 2/2, AI 2/2 | 양쪽 LB HEALTHY와 MIG stable·RUNNING·NONE·두 존 대조. [상태](lb-health.json) |

[첫 시도](attempt-01.json)에서 검증기의 HTTP 모듈 이름 충돌로 앱 로그인 확인 2건이 실패했다. AI 2대는 OS Login 갱신 동시 수행 오류로 원격 명령을 시작하지 못했다. 모듈 참조를 수정하고 노드별 순차 실행으로 [재검증](attempt-02.json)했다. 분모에는 처음 성공한 앱 기준 요청과 두 번째 실행의 AI 기준 요청만 들어간다. Logging·Monitoring 검증 범위는 DNS·TLS 연결이다. 클립 목록 조회는 로그인한 앱이 DB를 읽는 경로이며 영상 분석 E2E는 별도로 수행한다.

C는 동일 입력에 `-var=cp3_prepare_egress=true`와 `-var=cp3_deny_roles=["app"]`를 넣어 실환경 plan만 생성했다. [C 실제 주소·동작·해시](C-summary.json)
