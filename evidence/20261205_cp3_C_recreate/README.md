# CP3 C 앱 재생성 · 실행 전 상태

기준 커밋 `ee5e4a1`. 2026-12-05 17:41:41 KST, 서울 앱 e2-medium 2대. 리전 앱 MIG의 describe·list-instances와 외부 LB backend-services get-health를 대조했다. 목표 대수 2, stable 및 자동 복구 활성, 두 멤버 모두 HEALTHY·RUNNING·작업 NONE이었다. b존 skyd-app-drkt ID와 a존 skyd-app-2ct8 ID가 이전 후보 기록과 일치했다. [상태 조회](precheck.json)

외부 LB에서 정상 운영자 세션으로 GET /api/auth/me를 3회 실행했다. HTTP 200, 주체·역할 확인 3/3, 응답 호스트는 a존 1건·b존 2건이었다. 입력 영상 없음. 개별 요청의 UTC 시작·종료 시각을 기록했다. [재생성 전 요청](before-external.json)

C 시작 17:02:31 KST에 단계 상한 35분을 더한 시각은 17:37:31이다. 확인 시 이 시각이 지나 있어 C 단계 시간 연장 결정을 요청했다. 여기까지 수동 재생성 0회, 자동 복구 시험 관측 미개시다.

복귀 plan은 기존 기준 입력으로 cp3_prepare_egress=true와 빈 cp3_deny_roles를 사용해 17:41:37 KST에 생성했다. 로컬 저장 파일은 `.build/cp3/cp3-c-app-rollback.tfplan`이다. 앱 EGRESS 거부 규칙 한 개만 삭제하며 DNS와 명시적 허용 규칙은 유지한다. [복귀 plan 주소·동작·해시](rollback-plan-summary.json)
