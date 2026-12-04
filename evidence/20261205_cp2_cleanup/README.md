# CP2 시험 스택 정리 · 2026-12-05

F4·M1 증빙 커밋 `5bddf14`. 승인한 `cp2-ai-one-cleanup.tfplan`의 SHA-256과 62개 delete 작업을 확인하고 본 스택에 적용했다. 입력 영상과 추론 요청을 사용하지 않은 정리 검증이다.

| 확인 항목 | 결과 | 근거 |
|---|---|---|
| Terraform apply | 2026-12-04T23:59:56+0900 ~ 2026-12-05T00:07:07+0900, 생성 0 · 변경 0 · 삭제 62 | [실행 기록](cleanup.json) · [승인 plan](../20261204_cp2_M1/cleanup-plan.json) |
| 본 스택과 GCP | 본 state 항목 0개. 활성 시험 자원 0건. 시험 SQL 백업 0개 | [자원별 실조회](active-inventory.json) · [SQL 백업](sql-backups.json) |
| bootstrap | 기존 managed 주소 14/14 일치. 원격 state 버킷 정상. provider를 새로 조회한 일반 plan의 변경 0건(exit 0) | [대조 기록](bootstrap-registry.json) |
| Artifact Registry | backend와 ai-multirocket 두 패키지의 CP2 배포 digest 2/2 일치 | [digest 기록](bootstrap-registry.json) |

최종 검증 2026-12-05T00:07:43+09:00. 최초 CP2 apply 시작부터 정리 완료까지 2시간 43분 49초. 이 시간은 스택 가동 구간을 산정하기 위한 벽시계 시간이다. 실청구액과 자원별 과금 시간은 따로 측정하지 않았다.

이번 시험 버킷 3개가 소프트 삭제 보존 상태다. GCP가 반환한 최종 삭제 예정 시각은 2026-12-12 00:04:32~2026-12-12 00:04:40 KST다. 보존된 객체에는 만료 전까지 저장 비용이 발생할 수 있다. 유지 대상인 bootstrap의 state 버킷과 레지스트리도 저장 비용 대상이다. [버킷별 보존 시각](storage-retention.json)

## 검증 방법

1. `terraform -chdir=terraform show -json cp2-ai-one-cleanup.tfplan`을 메모리에서 검사해 개인 프로젝트의 62개 삭제인지 확인했다. 이어서 `terraform -chdir=terraform apply -input=false cp2-ai-one-cleanup.tfplan`을 실행하고 `terraform -chdir=terraform state list`로 본 state를 조회했다.
2. 같은 프로젝트의 `gcloud compute … list`로 전 존·리전의 시험 이름 접두어 `skyd-`를 조회했다. VM·디스크·스냅샷·템플릿·그룹·주소·전달 규칙·백엔드·헬스 체크·인증서·프록시·URL 맵·라우터·방화벽·서브넷·VPC를 검사했다. NAT는 라우터, SQL의 사용자·데이터베이스는 상위 인스턴스와 함께 제거되는 자원이다.
3. `gcloud sql instances list`, `gcloud sql backups list --instance=-`, `gcloud secrets list`, `gcloud iam service-accounts list`를 조회했다. 프로젝트·Artifact Registry IAM 정책에서 시험 VM 서비스 계정에 부여한 바인딩을 확인했다. Storage JSON API의 buckets.list를 일반 목록과 `softDeleted=true` 목록으로 각각 호출해 삭제 전 state의 시험 버킷 3개 이름과 대조했다.
4. `terraform -chdir=terraform/bootstrap state list`에서 data source를 빼고 초기 증빙 및 정리 전후 주소 목록을 대조했다. 11개 API, state 버킷, Artifact Registry 저장소, 월 5만 원 예산 알림이 관리 자원 14개다. `terraform -chdir=terraform/bootstrap plan -input=false -lock=false -detailed-exitcode`로 실제 구성 차이도 확인했다.
5. `gcloud artifacts docker images list <저장소>`로 패키지를 열거하고 각 이미지에 대해 `gcloud artifacts docker images describe <이미지>@<고정 digest>`를 호출했다. 배포에 사용한 digest와 대조했다.
