# CP4 본 스택 수정 후 재검사

2026-12-07 20:17:27–20:17:35 KST, 로컬 macOS arm64 1대, GCP VM 0대, 존·입력 영상 해당 없음. HCL 기준 84a087ec049bd3a61ba4a4b10a7ea71cf44627dd. 부모 b0dc1af에 기록된 수정 전 기준선과 같은 오프라인 명령·버전·변수 조건으로 Git 객체에서 꺼낸 38개 파일을 검사했다. 당시의 [재현 명령](../20261205_cp4_baseline/README.md)과 이번 [파일별 SHA-256, 도구 버전, 실행 인수·시각·종료 코드](manifest.json)를 함께 사용한다.

| 검사 | 수정 전 | 수정 후 | 결과 해석 |
|---|---|---|---|
| fmt / validate / mock | 통과 / 2루트 통과 / 10건 통과 | 통과 / 2루트 통과 / 10건 통과 | 본 스택과 bootstrap에서 backend 비활성, lock 읽기 전용 init. 테스트는 mock plan |
| TFLint 0.66.0 | 이슈 0 | 이슈 0, 오류 0 | 재귀 검사 1회 |
| Trivy 0.76.2 | 132 통과, 7 실패 | 133 통과, 1 실패, 주석으로 5건 제외 | 139건 중 web 버전 관리 1건 해결. Ignore finding 로그 5줄을 직접 집계 |
| Checkov 3.4.14 | 160 통과, 8 실패 | 161 통과, 2 실패, 5 건너뜀 | 168건, 파싱 오류 0. web 버전 관리 1건 해결 |

Terraform 1.17.3, TFLint Google 규칙 0.32.0. Trivy 번들 식별자는 수정 전과 같다. Trivy·Checkov 종료 코드는 각각 1이다. 이번 검사에서 남은 실패는 소스가 동일한 bootstrap의 tfstate 고객 키(GCP-0066), tfstate 접근 로그(CKV_GCP_62), 이미지 저장소 고객 키(CKV_GCP_84)다. 검토 회신의 예상 합계 4에는 tfstate 고객 키가 중복 기재됐다. 원본 대조 결과 두 도구 합산 3개의 판정이 남는다.

웹 버킷의 versioning과 이전 버전 7일 정리만 실제 구성 변경이다. 공개 읽기, 접근 로그, 고객 관리 키, SQL 클라이언트 인증서에 대한 자원별 사유와 잔여 위험은 [인계](../../handoff/20261207_CP4_local.md)에 있다. 로컬 구성 검사로 확인한 범위이며 GCS 롤백이나 수명주기 실행은 실측하지 않았다. 실제 tfvars를 제외하므로 Trivy의 필수 변수 미지정 경고도 남는다.

[Terraform 실행 출력](terraform-checks.txt) · [TFLint](tflint.json) · [Trivy 판정과 제외 로그](trivy.json) · [Checkov 판정](checkov.json)
