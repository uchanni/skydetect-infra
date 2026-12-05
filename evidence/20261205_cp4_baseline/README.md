# CP4 Terraform 수정 전 로컬 검사

2026-12-05 20:17:44–20:20:03 KST. 목적은 코드 수정 전에 동일한 입력으로 재검사할 수 있는 기준을 남기는 것이다. 기준 커밋은 `2fd67c26f420674a9afe50d9aa7157c58bce5a21`, Terraform 트리는 `60b71694af6f76a47ffa42ddcbfc03f907760ee6`이다. macOS 26.4 arm64 호스트 1대에서 실행했다. 클라우드 VM 0대, 존·입력 영상은 해당 없음.

## 결과

| 검사 | 결과 | 분모 | 종료 코드 |
|---|---|---|---|
| Terraform fmt | 통과 | 추적된 terraform 트리 1개 재귀 검사 | 0 |
| init / validate | 본 스택·bootstrap 모두 성공. validate 오류·경고 각 0 | 2개 루트 | 각각 0 |
| Terraform mock plan | CP2 카메라 5/5, CP3 송신 5/5 통과 | 10개 run | 0 |
| TFLint | 이슈 0개, 실행 오류 0개 | 재귀 호출 1회. .tf를 포함한 디렉터리는 두 루트와 로컬 모듈 4개 | 0 |
| Trivy | 통과 132, 실패 7 (HIGH 1, MEDIUM 3, LOW 3) | 출력된 검사 판정 139건 | 1 |
| Checkov | 통과 160, 실패 8, 건너뜀 0, 파싱 오류 0 | 판정 168건, 도구 집계 자원 74개 | 1 |

Trivy·Checkov의 종료 코드 1은 탐지 결과다. 판정 한 건은 각 도구가 출력한 검사 단위이며 규칙 ID 하나가 여러 자원에서 반복될 수 있다. Checkov 오프라인 출력에서 실패 8건의 severity는 모두 null이었다. 코드 대조와 조치 우선순위는 [CP4 인계](../../handoff/20261205_CP4_baseline.md)에 있다.

## 입력과 재현 조건

Git 객체에서 커밋에 포함된 terraform 파일 38개만 빈 디렉터리로 복사했다. 파일별 SHA-256, lock 파일 2개, 규칙 플러그인 및 검사 번들 식별자, 명령별 인수·작업 경로·시각·종료 코드·원출력 해시는 [manifest.json](manifest.json)에 있다. 본 스택에는 google 7.46.2와 random 3.9.1, bootstrap에는 google 7.46.2를 사용했다. Terraform 1.17.3, TFLint 0.66.0과 Google 규칙 0.32.0, Trivy 0.76.2, Checkov 3.4.14였다.

아래 상대 경로의 기준은 임시 소스 루트다. init은 두 루트별로 별도의 빈 TF_DATA_DIR를 사용한다. TF_CLI_CONFIG_FILE의 provider_installation에는 로컬 filesystem_mirror만 두고 기존 provider 캐시를 가리켰다. init과 각 루트의 후속 검사에 같은 TF_DATA_DIR를 사용한다. CHECKPOINT_DISABLE=1로 설정하고 실제 tfvars, state, 저장 plan은 입력에서 제외했다. Google·random mock을 쓰는 10개 run의 command는 모두 plan이다.

```sh
terraform fmt -check -recursive terraform
# terraform/ 및 terraform/bootstrap/에서 각각 실행
terraform init -backend=false -lockfile=readonly -input=false -no-color
terraform validate -json
# terraform/에서 실행. .tflint.hcl은 임시 소스의 설정이다.
terraform test -no-color
tflint --recursive --config="$PWD/.tflint.hcl" --format=json
# 임시 소스 루트에서 실행
trivy config --skip-check-update --misconfig-scanners terraform --include-non-failures --format json --exit-code 1 terraform
checkov -d terraform --framework terraform --skip-download --download-external-modules false --output json
```

## 증빙과 한계

- [terraform-checks.txt](terraform-checks.txt)에 fmt·init·validate의 출력과 mock 10개의 이름·판정이 있다. 로컬 미러로 설치한 provider에 대해 init이 출력한 unauthenticated 표시도 보존했다.
- [tflint.json](tflint.json), [trivy.json](trivy.json), [checkov.json](checkov.json)에 성공·실패 판정을 보관했다. Trivy·Checkov는 원출력에서 코드 본문과 로컬 절대 경로 등을 제외하고 결과를 추출했다. Trivy 모듈 주소가 module.storage까지만 표시되는 경우 파일의 줄 번호로 선언을 구분한다.
- 최초 validate 2건, mock 및 TFLint는 샌드박스에서 플러그인 초기 통신에 실패했다. 동일 입력·옵션에서 로컬 플러그인 통신을 허용해 재실행했다. manifest의 preflight 항목이 첫 실패 기록이다.
- Trivy는 실제 변수 파일 없이 검사해 본 스택의 image_digests·owner·project_id와 bootstrap의 owner·project_id를 평가하지 못할 수 있다고 경고했다. 정적 판정은 배포 환경의 IAM, 조직 정책, 통신 동작을 검증하지 않는다. 전후 비교 때 같은 입력 범위와 규칙 버전을 유지한다.
