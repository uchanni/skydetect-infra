# CP3 F · 최종 정리 실측

기준 커밋 `0300481`. 서울 앱 e2-medium 2대·AI e2-standard-4 2대, 원본 SQL db-g1-small, 본 스택과 B의 준비 자원이 대상이었다. 입력 클립 없음. G 생략 결정에 따라 승인된 저장 plan SHA-256 `707c51e435d3cc97587a67e68228ba97e9567d9e53e3e1395db08c26ca0e7956`을 재확인하고 1회 적용했다.

| 사건 | 시각 KST |
|---|---|
| A 첫 apply 시작 | 2026-12-05 16:20:05.431 |
| F 삭제 apply 시작 | 2026-12-05 19:47:23.849 |
| F apply 완료 (0/0/63) | 2026-12-05 19:54:35.183 |
| 실제 활성 자원 0 및 보존 대상 확인 완료 | 2026-12-05 19:54:52.724 |

삭제 apply 431.334초. 첫 apply부터 검증 완료까지 **3시간 34분 47.292초**. 5시간 상한까지 1시간 25분 12.708초가 남았다. 소프트 삭제나 복구 가능 기간이 별도로 남는 자원은 아래에 기록했다.

### 검증 결과

- 본 스택 state 0주소. destroy 완료 63/63주소와 승인 목록을 대조했다.
- 과제 VM, 디스크, 스냅샷, MIG·인스턴스 그룹, 템플릿, LB 프런트·백엔드·인증서·헬스 체크·전달 규칙, IP, NAT·라우터·방화벽·서브넷·VPC·피어링, 원본·복원본 SQL, 원본·복원본 관련 백업, 시크릿, 시험 서비스 계정·IAM 바인딩, 활성 시험 버킷 모두 0건. SQL 기존 자동 백업 1796455521518 및 주문형 1796463230668의 프로젝트 목록 일치 건수도 각각 0이다. PSA의 ABANDON 설정 때문에 원래 네트워크 대상으로 서비스 연결 API 응답과 VPC 피어링을 따로 대조했다.
- DNS API 활성 목록 0건. 비활성화 후 존 목록 API는 조회할 수 없으므로, 적용 직전 프로젝트 전체 존 2개·사용자 레코드 4개, 승인 주소 전체 삭제 완료, GCP 감사 로그의 동일한 2개 존 삭제 성공을 대조해 잔여 0개로 판정했다.
- bootstrap 관리 주소 14개가 사전 목록과 일치했다. 실제 상태를 새로 읽은 bootstrap Terraform plan 종료 코드 0, 원격 state 버킷 활성, 배포에 고정한 backend·ai-multirocket 이미지 digest 2/2건 일치.

### 소프트 삭제 및 복구 가능 기간

버킷 이름에서 프로젝트 식별자를 생략했다. 아래 만료는 API의 hardDeleteTime을 KST로 바꾼 값이다. 이번 F 대상 2개, 이전 시험에서 보존 중인 버킷 8개다.

| 버킷 식별 접미사 | 구분 | 소프트 삭제 KST | 영구 삭제 예정 KST |
|---|---|---|---|
| 5f165b-web | 이전 시험 | 2026-12-04 19:50:34.453 | 2026-12-11 19:51:33.646 |
| 5f165b-clips | 이전 시험 | 2026-12-04 19:50:35.066 | 2026-12-11 19:51:34.222 |
| 5f165b-ai | 이전 시험 | 2026-12-04 19:50:34.732 | 2026-12-11 19:51:34.414 |
| ee1e4e-web | 이전 시험 | 2026-12-05 00:03:33.144 | 2026-12-12 00:04:32.315 |
| ee1e4e-clips | 이전 시험 | 2026-12-05 00:03:39.353 | 2026-12-12 00:04:39.050 |
| ee1e4e-ai | 이전 시험 | 2026-12-05 00:03:41.630 | 2026-12-12 00:04:40.783 |
| 7ef39c-web | 이전 시험 | 2026-12-05 03:57:34.618 | 2026-12-12 03:58:33.302 |
| 7ef39c-ai | 이전 시험 | 2026-12-05 03:57:55.645 | 2026-12-12 03:58:55.316 |
| caf743-web | 이번 F | 2026-12-05 19:50:57.676 | 2026-12-12 19:51:57.034 |
| caf743-ai | 이번 F | 2026-12-05 19:51:07.459 | 2026-12-12 19:52:06.608 |

AI 버킷은 삭제 전 활성·비현재 버전 17건, 이미 소프트 삭제된 버전 3건이었다. 20/20개 버전의 hardDeleteTime을 확보했다. 만료 범위는 2026-12-12 16:52:47.742–19:51:06.574 KST다. 이번 web 버킷은 삭제 직전 객체 버전 0건, 소프트 삭제 버전 0건이었다. 버킷 소프트 삭제 전에 객체 버전별 만료 시각을 기록했다. 버킷 만료는 해당 버킷 객체들의 보존 상한이다. 이전 시험 버킷의 내부 목록은 재조회하지 않았다. [객체 버전별 관측](object-retention.json) · [Cloud Storage 버킷 보존 동작](https://docs.cloud.google.com/storage/docs/use-soft-deleted-buckets)

IAM 계정은 활성 목록 0건이다. 삭제 후 복구 가능 기간은 감사 로그 이벤트 시각에 30일을 더한 추정값이다. 이는 GCS가 반환하는 확정 만료 필드와 구분한다. [IAM 계정 복구 기간](https://docs.cloud.google.com/iam/docs/service-accounts-delete-undelete)

- skyd-app 삭제 시각 2026-12-05 19:51:07.250 KST, 30일 복구 가능 기간의 추정 끝 2027-01-04 19:51:07.250 KST.
- skyd-ai 삭제 시각 2026-12-05 19:51:07.250 KST, 30일 복구 가능 기간의 추정 끝 2027-01-04 19:51:07.250 KST.

### 재현 및 원본

```sh
terraform -chdir=terraform apply -input=false -no-color -lock-timeout=60s ../.build/cp3/cp3-f-destroy.tfplan
terraform -chdir=terraform state list
terraform -chdir=terraform/bootstrap state list
terraform -chdir=terraform/bootstrap plan -input=false -lock=false -detailed-exitcode
gcloud sql backups list --instance=-
gcloud services list --enabled --filter=config.name=dns.googleapis.com
```

Compute 리소스별 list, SQL·Secret Manager·IAM·Artifact Registry list/describe, GCS buckets.list의 활성·softDeleted 페이지 전체, Service Networking connections.list 및 관리자 활동 로그를 조회했다. [apply 완료 주소](apply.json) · [실제 자원별 건수 및 보존 대상](verification.json) · [삭제 이벤트](deletion-audit.json) · [시간 계산](timing.json)
