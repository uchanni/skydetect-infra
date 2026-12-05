# CP3 C 복귀 실측 인계

이번 C 복귀 검증 완료. 실행 기준 커밋 `ef6c8a5` (main), 2026-12-05 18:12:36.683–18:14:44.134 KST. 서울 e2-medium 앱 2대, a·b존 각 1대. 입력 클립 없음. 승인된 저장 plan으로 앱 송신 차단 규칙 1개를 삭제했고, GCP 조회 결과 해당 이름의 규칙은 0개였다.

외부 LB가 b존 skyd-app-drkt를 처음 HEALTHY로 보고한 시각은 18:14:31.981 KST였다. Terraform apply 완료 후 91.1초, 시작 후 115.3초였다. 직전 b존 LB 상태는 18:14:23.876 UNHEALTHY였고, 18:14:44.131에 HEALTHY를 다시 확인했다. 최종 표본의 b존 MIG 작업 NONE, MIG 헬스 HEALTHY, 그룹 stable=true.

apply 완료부터 최초 HEALTHY 관측까지 인증 성공 9/9건 (a존 9건, b존 0건). apply 실행 시간까지 포함하면 인증 성공 12/12건 (a존 12건, b존 0건). a존 skyd-app-2ct8는 최초 정상 관측까지 LB 표본 12/12회에서 HEALTHY였다. 결과는 기존 세션으로 10초마다 보낸 인증 조회 표본에 한정된다. 승인 전 수동 재생성과 MIG의 자동 복구 시작은 이전 C 장부에 기록했다. 이번에 측정한 시간의 시작점은 차단 해제 apply다.

[전체 시각·측정 명령](../evidence/20261205_cp3_C_rollback/README.md) · [표본별 요청](../evidence/20261205_cp3_C_rollback/requests.jsonl) · [계산 결과](../evidence/20261205_cp3_C_rollback/summary.json)
