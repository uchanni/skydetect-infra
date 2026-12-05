# CP3 C 앱 VM 재생성 관측 인계

## 실행과 조건

기준 커밋 `7dfe3df` (main). 2026-12-05 17:44:41–18:04:41 KST, 1200.0초. 앱 e2-medium 2대, 서울 a·b존 각 1대. C 앱 송신 차단 규칙을 유지한 상태에서 잔존 a존이 HEALTHY인지 재확인하고 b존 skyd-app-drkt 1대에만 수동 재생성 1회. 입력 클립 없음.

## 결과

| 관측 | 결과 | 근거 |
|---|---|---|
| 부팅 | 새 부팅 시작 17:51:46 (요청 후 424.3초). 게스트 저널의 서비스 시작 시도 17:52:17, 저장소 오류 17:52:55, 패키지 설치 실패 17:53:35, systemd 재시도 17:53:56. 새 부팅에서 식별된 실패 저장소는 deb.debian.org, packages.cloud.google.com. 게스트 표본 19개에서 systemd 재시작 카운터는 최대 7회였다. 서비스 종료 코드 100을 확인했다. 모든 게스트 표본에서 docker와 nginx 실행 파일이 없었다. | [게스트 저널](../evidence/20261205_cp3_C_recreate/observed-boot.jsonl) |
| 잔존 앱 | 인증 GET /api/auth/me 성공 120/120건. 처리 앱은 a존 119건, b존 1건. b존이 외부 LB에서 처음 HEALTHY가 아니었던 표본(17:51:05) 이후 a존의 인증 성공은 81/81건이었다. a존 HEALTHY 58/58표본. | [요청](../evidence/20261205_cp3_C_recreate/observed-requests.jsonl) · [LB·MIG](../evidence/20261205_cp3_C_recreate/observed-members.jsonl) |
| 관리형 그룹 | 18:04:35 GCE system_event가 b존 VM을 unhealthy 사유로 재생성한다고 기록했다. 같은 작업 ID를 Compute 이력에서 1건 확인했다. 마지막 표본 18:04:41의 b존 상태는 MIG VERIFYING / TIMEOUT, 외부 LB UNHEALTHY였다. MIG 마지막 작업 오류는 WAITING_FOR_HEALTHY_TIMEOUT_EXCEEDED였다. | [감사 로그](../evidence/20261205_cp3_C_recreate/observed-audit.json) · [Compute 작업](../evidence/20261205_cp3_C_recreate/observed-operations.json) |

## 해석과 한계

앱 패키지를 런타임에 설치하는 현재 부팅 순서에서는 송신 차단 중 새 앱이 서비스 준비 단계까지 도달하지 못했다. 같은 구간에 이미 가동 중이던 a존이 외부 인증 요청을 처리했다. 요청 표본은 한 세션의 조회에 한정된다. 실패한 초기 SSH 조회, 새 키 검증 방법, 로그 분류, 재현 명령은 [실측 장부](../evidence/20261205_cp3_C_recreate/README.md)에 적었다.

AI 해석에서 주의할 점은 재생성 요청의 SUCCESS, 게스트 systemd 재시도, MIG 시스템 복구 이벤트를 각각 독립적인 증거로 판정해야 한다는 것이다. GCE ID가 유지됐고 새 부팅은 확인됐지만 부팅 디스크 ID는 비교하지 않았다.

## 사용자 결정

[새 복귀 plan](../evidence/20261205_cp3_C_recreate/rollback-after-observation.json)은 앱 송신 거부 규칙 1개 삭제다. C 규칙 해제 및 해제 후 정상화 확인은 사용자 승인 대기 중이다.
