# CP3 C 앱 송신 차단 해제와 b존 복귀

2026-12-05, 실행 기준 `ef6c8a5` (main). 서울 a·b존 e2-medium 앱 VM 각 1대. 앱 MIG 목표 대수 2. 클립 입력 없음. 외부 HTTPS LB의 앱 백엔드와 기존 운영자 세션 GET /api/auth/me를 관측했다. 실행 직전에 a존은 HEALTHY, b존은 UNHEALTHY였다. 시각은 아래 KST, JSON은 UTC다.

| 사건 | KST | 관측 |
|---|---|---|
| Terraform apply 시작 | 18:12:36.683 | 승인 plan 해시 검증, 상태·요청 표본 수집 시작 |
| Terraform apply 완료 | 18:13:00.849 | 생성 0, 변경 0, 삭제 1. 실행 24.2초 |
| b존 직전 LB 표본 | 18:14:23.876 | UNHEALTHY |
| b존 최초 정상 표본 | 18:14:31.981 | HEALTHY |
| b존 연속 정상 확인 | 18:14:44.131 | HEALTHY |
| 관측 종료 | 18:14:44.134 | 인증 성공 13/13건 (a존 13건, b존 0건) |

외부 LB가 b존 skyd-app-drkt를 처음 HEALTHY로 보고한 시각은 18:14:31.981 KST였다. Terraform apply 완료 후 91.1초, 시작 후 115.3초였다. apply 완료부터 최초 HEALTHY 관측까지 인증 성공 9/9건 (a존 9건, b존 0건). apply 실행 시간까지 포함하면 인증 성공 12/12건 (a존 12건, b존 0건). a존 skyd-app-2ct8는 최초 정상 관측까지 LB 표본 12/12회에서 HEALTHY였다.

직전 b존 LB 상태는 18:14:23.876 UNHEALTHY였고, 18:14:44.131에 HEALTHY를 다시 확인했다. 최종 표본의 b존 MIG 작업 NONE, MIG 헬스 HEALTHY, 그룹 stable=true. 전 구간 인증 요청 시작 간격의 최댓값은 10.01초였다. LB·MIG 조회 오류 0회. 인증 성공 조건은 HTTP 200에 기존 로그인 사용자의 이름·역할 일치다. 응답 헤더 X-SkyDetect-App으로 처리 VM을 구분했다. 적용 직전 별도 대조 요청은 분모에서 제외했다. 구간은 요청 시작 시각으로 나눴고, 복귀 시각에는 최초 정상 조회의 완료 시각을 사용했다. 표본 사이의 정확한 전환 시점과 개별 미관측 요청의 결과는 알 수 없다.

## 실행 및 증빙

```sh
terraform -chdir=terraform apply -input=false -no-color -lock-timeout=60s ../.build/cp3/cp3-c-app-rollback.tfplan
gcloud compute firewall-rules list --filter=name=skyd-cp3-deny-app
gcloud compute backend-services get-health skyd-app --global
gcloud compute instance-groups managed list-instances skyd-app --region=asia-northeast3
gcloud compute instance-groups managed describe skyd-app --region=asia-northeast3
```

적용 전 저장 plan의 SHA-256 및 terraform show -json의 전체 managed 변경 주소를 대조했다. 삭제 대상은 `google_compute_firewall.cp3_deny["app"]` 하나였다. 같은 이름의 규칙을 적용 후 조회한 결과 0건이었다. 외부 인증 표본은 `tests/cp2_http.py`의 로그인 클라이언트로 10초 간격에 수집했다. LB·MIG도 목표 10초 간격으로 병렬 조회했다.

[이전 승인 plan과 해시](../20261205_cp3_C_recreate/rollback-after-observation.json) · [적용 전 대조](before.json) · [적용 결과](apply.json) · [규칙 부재](firewall.json) · [LB·MIG 표본](states.jsonl) · [인증 요청 장부](requests.jsonl) · [종료 시각](end.json) · [계산 결과](summary.json)
