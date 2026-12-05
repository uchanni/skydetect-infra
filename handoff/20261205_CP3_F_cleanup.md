# CP3 · F 최종 정리 인계

기준 `0300481`. G를 생략하고 F에서 정리를 완료했다. 승인 plan 1회 적용, 삭제 63/63주소. 본 스택 state 0, 과제 실제 활성 자원 0. bootstrap 관리 주소 14개·state 버킷 및 고정 이미지 2/2개 확인. 원본·복원본 및 대상 SQL 백업 모두 목록 0건. DNS API 비활성화 뒤의 존 0건은 사전 전수 목록과 양쪽 존 삭제 감사 증빙으로 판정했다.

첫 apply 2026-12-05 16:20:05.431 KST부터 활성 자원 검증 완료 2026-12-05 19:54:52.724 KST까지 **3시간 34분 47.292초**. F apply 자체는 431.334초였다. 활성 시험 인벤토리와 소프트 삭제 보존은 별도 집계했다. 소프트 삭제 버킷은 이번 F 2개·이전 8개, 각 API 만료와 객체 버전별 확인 범위는 [실측 장부](../evidence/20261205_cp3_F_cleanup/README.md)에 있다. 계정 복구 가능 기간은 감사 시각 기준 추정치다.

[자원별 검증·이미지 digest](../evidence/20261205_cp3_F_cleanup/verification.json) · [버전별 만료](../evidence/20261205_cp3_F_cleanup/object-retention.json) · [총 가동 시간](../evidence/20261205_cp3_F_cleanup/timing.json)

## 최종 검토 보완 · 보고서 표 12

표의 생성 열은 첫 apply, 삭제 열은 마지막 destroy의 주소 수다. 회차 중간에 적용한 변경까지 합산하면 각 회차의 시작과 끝이 맞는다. 아래 수치는 Terraform 관리 주소 기준이다.

| 회차 | 첫 생성 | 중간 순증감 | 마지막 삭제 |
|---|---:|---|---:|
| 2차 | 63 | AI 1대 전환 시 그룹에서 자동 복구 정책을 분리한 뒤 AI 복구용 헬스 체크 1개 삭제 | 62 |
| 3차 | 52 | P2는 AI 템플릿 교체로 순증감 0. P3는 템플릿 교체와 AI 복구용 헬스 체크 1개 생성으로 순증 +1 | 53 |
| 4차 | 53 | B에서 DNS와 허용 규칙 등 10개 추가. C의 앱 송신 거부 규칙은 생성 후 복귀 때 삭제해 순증감 0 | 63 |

2차와 3차의 한 건은 모두 `google_compute_region_health_check.repair["ai"]`다. 표 12 각주에는 “AI 자동 복구 시험 중 2차에서는 복구용 헬스 체크 1개를 먼저 삭제했고, 3차에서는 1개를 추가했다”라고 쓸 수 있다. [2차 최초 배포](../evidence/20261204_cp2_F1/deployment.json) · [중간 삭제 주소](../evidence/20261204_cp2_ai_one/repair-plan.json) · [삭제 apply](../evidence/20261204_cp2_ai_one/applied.json) · [2차 최종 삭제](../evidence/20261205_cp2_cleanup/cleanup.json) · [3차 P1](../evidence/20261205_cp2_batch/P1/apply.json) · [P2 교체 주소](../evidence/20261205_cp2_batch/P2/plan.json.summary) · [P3 생성·교체 주소](../evidence/20261205_cp2_batch/P3/plan.json.summary) · [P3 apply](../evidence/20261205_cp2_batch/P3/apply.json) · [P4 최종 삭제](../evidence/20261205_cp2_batch/P4/apply.json) · [4차 최종 목록](../evidence/20261205_cp3_F_plan/plan-summary.json)

### 보고서·AI 활용 기록에 넘길 사실

- 6.2절에서 120/120은 외부 LB 인증 조회의 전체 성공 수다. 호스트 헤더로 확인한 처리 수는 a존 119건·b존 1건이며, b존이 정상 대상에서 빠진 뒤에는 a존이 81/81건을 처리했다. 드레이닝 300초는 앱 LB에서 읽은 설정값이며 재생성 지연에 기여한 시간은 따로 재지 않았다. [호스트별 요청](../evidence/20261205_cp3_C_recreate/observed-requests.jsonl) · [LB 설정](../evidence/20261205_cp3_C_service/draining.json)
- 5.4절 및 A5에는 마커 기준 RPO 0초(10초 간격), 복원 요청부터 첫 검증 성공 HTTP 응답까지 457.426초, 사고 ACK부터 같은 응답까지 740.460초로 기록한다. 운영 앱의 DB 전환은 미측정이다. E 검토의 존 표기도 정정한다. 인벤토리에서 원본과 복원본은 모두 서울 c존이었다. [측정값](../evidence/20261205_cp3_E_clone/summary.json) · [두 인스턴스의 존](../evidence/20261205_cp3_E_clone/deletion-candidate.json)
- AI 오류 후보는 B 검증기의 HTTP 모듈 이름 충돌, C 재부팅 후 기존 SSH 호스트 키 재사용 가정, E의 첫 사전 GET API 경로 오류다. 각 장부에 관측 증상과 수정 후 결과가 있다. 재생성 SUCCESS를 요청 수락으로 구분한 일, L4의 로컬 20초를 클라우드 RPO에서 제외한 일은 검증을 올바르게 수행한 사례다. [B](../evidence/20261205_cp3_B/README.md) · [C](../evidence/20261205_cp3_C_recreate/README.md) · [E](../evidence/20261205_cp3_E_clone/README.md) · [L4](20261205_CP3_L4_local.md)
- S4 미탐 17/1,024는 해당 형식의 더미 표본에 한정된다. 비용 절에서는 소프트 삭제 수량·만료 시각을 인용하고, 요금을 수치로 적을 때는 별도 산출 근거를 붙인다. 제출 ZIP과 미커밋 보고서·리뷰의 시크릿 검사는 최종 포장 시점에 수행한다. [더미 표본](../evidence/20261205_cp3_local_hook/README.md) · [보존 항목](../evidence/20261205_cp3_F_cleanup/README.md)
