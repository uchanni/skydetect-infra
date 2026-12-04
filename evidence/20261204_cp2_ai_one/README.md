# CP2 AI 1대 전환 · 2026-12-04

원래 승인된 plan을 적용했을 때 Terraform은 AI 복구용 헬스 체크 삭제를 먼저 시도했다. GCP는 해당 체크를 AI 그룹이 참조하고 있어 HTTP 400으로 요청을 거절했다. 실패 후 실환경 조회에서 목표 2대, 복구 정책 연결 상태를 확인했다. 실패 시각과 자원별 plan 요약은 [전환 기록](transition.json)에 있다.

복구 절차는 (1) AI 자동 복구를 끄고 목표를 1대로 바꾸되 `retain_ai_repair_check=true`로 기존 헬스 체크를 보존하고, (2) 그룹 안정화와 정책 분리 확인 후 위 옵션을 기본값 false로 돌려 미사용 체크를 삭제하는 순서다. 첫 복구 plan을 실제로 생성해 변경 대상이 AI 그룹 한 개임을 확인했다. 그룹의 설정 전후 값은 원래 plan과 같으며, 읽기 전용 안정화 상태가 false에서 true로 달라졌다. 트래픽 헬스 체크와 앱 그룹은 두 단계의 전환 대상에서 제외된다.

두 단계 적용 완료. [적용 시각과 변경·삭제 건수](applied.json), [정책 분리 후 MIG 수렴](one-healthy.json), [단일 삭제 plan](repair-plan.json), [삭제 후 멤버·존·헬스](one-healthy-after.json)를 보존했다.
