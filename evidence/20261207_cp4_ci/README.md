# CP4 CI 로컬 검증 · 2026-12-07

기준 커밋 `7a1a44d2939bd3548bd29c972ba0695241a92bcf`의 추적 파일과 새 [CI 워크플로우](../../.github/workflows/ci.yml)를 임시 디렉터리에서 검사했다. push·pull_request 두 이벤트, 읽기 전용 contents 권한, 기존 Gitleaks와 새 CI의 문법을 확인했다. 워크플로우 SHA-256은 `9cc5febcced8434c8135794350cab6b63531fdd3ca158297b4b27ab98cd6b4ef`이다.

macOS arm64 1대, GCP VM 0대, 존 해당 없음. 최종 시험은 20:47:02–20:47:09 KST에 실행했다. actionlint 1.7.12, Terraform 1.17.3, Conftest 0.71.1(OPA 1.21.1)을 사용했다. 두 축약 입력의 SHA-256은 모두 `d86f62b0e4c64d2187ed1dc7b8fff7496c61971e2ddf39059ccf12ed38ef54bb`이다. 각각 과거 생성 plan과 CP4 당시 mock에서 왔고, 정책에 필요한 필드만 추린 결과가 같다.

| 로컬에서 실행한 명령 또는 단계 | 결과 |
|---|---|
| 워크플로우의 Install Terraform and Conftest | 공식 Linux 아카이브 2/2 다운로드·체크섬·압축 해제 성공 |
| actionlint .github/workflows/ci.yml .github/workflows/gitleaks.yml | 두 워크플로우 문법 검사 종료 0 |
| terraform fmt -check -diff -recursive terraform | 기준 트리 종료 0. 임시 트리에 서식 오류 파일 1개를 넣은 대조 시험은 종료 3 |
| python3 scripts/test_cp4_policy.py evidence/20261207_cp4_policy/historical.json | 16/16 기대 판정 일치. 12개는 의도한 차단, 4개는 통과 |
| conftest test --policy terraform/policy evidence/20261207_cp4_policy/current-mock.json | 저장된 mock 입력 1개에서 8개 검사 통과 |

초기 로컬 설치 시험에서는 macOS의 sha256sum이 긴 옵션과 암묵적 표준 입력을 받지 않아 실패했다. 최종 명령은 표준 입력을 명시한 `sha256sum -c -`로 검증했다. 설치 파일은 Ubuntu용, 검사 실행 파일은 같은 버전의 macOS용이다. GitHub 러너의 실행 증빙은 다음 push에서 생긴다. [단계별 시각과 종료 코드](results.json)
