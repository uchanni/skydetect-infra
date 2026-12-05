# CP3 F · 본 스택 destroy 승인안

기준 커밋 `297b2b9`, 2026-12-05 KST. 19:43:26에 저장 plan이 기록됐고 19:44:13까지 사전 인벤토리를 대조했다. 대상은 서울 앱·AI 각각 2대 구성과 원본 Cloud SQL을 포함하는 과제 본 스택이다. 입력 영상 없음. 실행 범위는 계획 생성 및 조회다.

| 삭제 주소 묶음 | 개수 |
|---|---:|
| 기준 루트 (MIG·LB·템플릿·주소·인증서 등) | 18 |
| 네트워크 | 11 |
| DB·시크릿 등 database 모듈 | 11 |
| 서비스 계정·IAM | 8 |
| 시험 버킷 2개와 버킷 IAM 등 storage 모듈 | 5 |
| B 준비 (송신 허용 3, DNS API 1, 사설 존 2, 레코드 4) | 10 |
| **합계** | **63** |

생성 0, 변경 0, 삭제 63. 앱·AI 그룹 소속 VM은 그룹 제거의 영향으로 삭제된다. SQL `skyd-db`는 RUNNABLE이며 진행 중인 SQL 작업은 0건, E 복원본은 활성 목록 0건이다. 원본 삭제는 서비스 데이터 및 시험 마커에도 영향을 준다. STANDARD 백업은 자동 1건 및 주문형 `1796463230668` 1건이 현재 SUCCESSFUL이다. 실환경 retainBackupsOnDelete=false, finalBackupConfig 미설정이므로 원본 삭제 시 두 백업도 자동 삭제될 예정이다. 별도 백업 삭제 요청이나 보존 정책 변경은 이 plan의 작업이 아니다. [Cloud SQL 표준 백업 동작](https://docs.cloud.google.com/sql/docs/mysql/backup-recovery/backup-options)

본 스택의 web·AI 버킷은 force_destroy=true, 소프트 삭제 보존 기간 7일이다. PSA 연결 설정은 ABANDON이므로 적용한다면 state와 실제 네트워크·피어링 잔여분을 각각 확인해야 한다. Cloud DNS API 비활성화가 포함된다. 프로젝트에서 과제 존 2개와 예상 사용자 레코드 4개만 조회됐고 다른 존·서버 정책·응답 정책은 0개다. 적용 시 별도 bootstrap의 관리 주소 14개(조회 전용 주소 포함 state 항목은 15개), 예산 알림 및 레지스트리는 유지 대상이다. 레지스트리가 반환한 버전 행은 6개이며, 그중 배포에 고정한 2개 digest가 모두 일치했다.

```sh
terraform -chdir=terraform plan -destroy -input=false -lock=false -no-color -var-file=../.build/cp3/baseline.tfvars.json -var=cp3_prepare_egress=true '-var=cp3_deny_roles=[]' -out=../.build/cp3/cp3-f-destroy.tfplan
```

저장 plan SHA-256 `707c51e435d3cc97587a67e68228ba97e9567d9e53e3e1395db08c26ca0e7956`. 본 스택의 terraform show -json 결과에서 managed 주소별 동작을 검사했다. bootstrap state 목록, 레지스트리 image list, Cloud SQL 원본 설정·백업·진행 중 작업·인스턴스 목록과 Cloud DNS 존·레코드·정책을 읽기 전용으로 조회했다. 바이너리 plan은 로컬에 보관한다. [전체 삭제 주소](plan-summary.json) · [원본 SQL과 백업](before-sql.json) · [DNS 사용처](before-dns.json) · [보존 대상](preserved.json)
