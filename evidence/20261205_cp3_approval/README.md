# CP3 L5 승인 전 검증

- 2026-12-05 16:11:54 KST에 서울 리전의 원격 본 스택 state를 사용해 기준 plan 한 건을 만들었다. 실행 명령은 `terraform -chdir=terraform plan -lock=false -input=false -no-color -var-file=../.build/cp3/baseline.tfvars.json -out=../.build/cp3/cp3-baseline.tfplan`이다. 입력에는 이전에 검증한 이미지 digest·머신 구성·리전·소유자가 들어간다. 원본 바이너리와 상세 출력은 Git에서 제외한 로컬 경로에 보관한다.
- [실제 plan 요약](baseline-summary.json)에는 53개 관리 자원의 정확한 주소·동작, 배포 설정, 파일 SHA-256과 시각만 남겼다. 원격 본 스택 관리 주소 0개, bootstrap 관리 주소 14개 및 data 주소 1개. 전역 CPU 사용/한도 0/12, 서울 CPU 0/100, 서울 E2 0/24. Cloud DNS API는 조회 당시 비활성이었다.
- `terraform -chdir=terraform fmt -check -recursive`, `terraform -chdir=terraform validate -no-color`, `tflint --chdir=terraform --no-color` 통과. `terraform -chdir=terraform test -filter=tests/cp3_egress.tftest.hcl -no-color` 모의 plan 5/5 통과. 기본, DNS·허용 경로 준비, 앱만 거부, AI만 거부, 준비 없이 거부 활성화 시 실패를 검사했다.
- `checkov -f terraform/cp3_egress.tf --framework terraform --skip-download --output json --quiet` 결과는 판정 31건 통과, 실패·생략·구문 오류 0건이다. 검사 대상은 신규 송신 설정 파일이다.
- 이번 단계에서는 클라우드 부팅, 방화벽 차단, PITR, destroy, 재생성 또는 비용을 실측하지 않았다. [단계별 승인안](../../handoff/20261205_CP3_approval.md)
