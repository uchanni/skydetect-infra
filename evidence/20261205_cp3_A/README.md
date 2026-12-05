# CP3 A · 기준 배포와 상태 확인

기준 코드 `ee5538a`. 승인된 [A plan 요약](../20261205_cp3_approval/baseline-summary.json)과 해시·대상 프로젝트·빈 본 스택 state를 확인했다. `terraform -chdir=terraform apply -input=false -no-color -lock-timeout=60s ../.build/cp3/cp3-baseline.tfplan`을 실행했다. 53개 주소 모두 생성 완료, 변경 0, 삭제 0. 시작 2026-12-05T16:20:05+09:00, 종료 2026-12-05T16:28:12+09:00, 487.4초. [적용 기록](apply.json)

## 로드밸런서와 MIG 대조

2026-12-05T16:29:39+09:00에 외부 앱 백엔드와 내부 AI 백엔드의 고유 VM이 각각 HEALTHY 2/2였다. 각 MIG의 목표 크기 2, stable, 실제 멤버 RUNNING·작업 NONE 조건과 VM 이름·존을 대조했다. apply 종료 후 최종 확인까지 약 86초. 상태 조회 완료 시각 기준이다. [조회 기록](health.jsonl)

| 역할 | VM | 존 | LB 상태 |
|---|---|---|---|
| app | skyd-app-2ct8 | asia-northeast3-a | HEALTHY |
| app | skyd-app-drkt | asia-northeast3-b | HEALTHY |
| ai | skyd-ai-ztpj | asia-northeast3-a | HEALTHY |
| ai | skyd-ai-snw1 | asia-northeast3-b | HEALTHY |

`gcloud compute backend-services get-health skyd-app --global`, `gcloud compute backend-services get-health skyd-ai --region=asia-northeast3`, 역할별 `gcloud compute instance-groups managed list-instances` 및 `describe`를 사용했다. 앱은 e2-medium, AI는 e2-standard-4다. 이번 확인에는 시험 영상 입력과 프론트 게시가 없다.

## 다음 승인 대상

B 저장 파일 `.build/cp3/cp3-b-prepare.tfplan`, SHA-256 `406a4d7c9b5404894ca1428a08aaf9c0c24ac7dac071373b89e5d45d26c725f1`. 실제 변경 집계 {'create': 10}. 승인안의 10개 주소·생성 동작 일치 여부 True. 기준 입력에 `-var=cp3_prepare_egress=true`를 추가해 plan만 생성했다. 거부 역할은 빈 집합이다. [B 주소·동작](B-summary.json)
