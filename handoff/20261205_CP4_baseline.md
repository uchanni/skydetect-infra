# CP4 수정 전 정적 분석 인계 · 2026-12-05

## 1. 요약

main의 기준 커밋 `2fd67c26f420674a9afe50d9aa7157c58bce5a21`에서 CP4 계획 1~3단계를 완료했다. 수정 전 기준선까지 확보했고 조치 후 재검사와 정책 대조 시험은 후속 단계다.

## 2. 한 일과 조건

Terraform 트리 38개 파일을 Git 객체에서 꺼내 macOS arm64 로컬 호스트 한 대에서 검사했다. 본 스택·bootstrap·database/iam/network/storage 모듈이 대상이다. 테스트는 고정 provider 캐시와 mock plan을 사용했다. 입력 해시, 도구 버전, 사양, 실행 시각과 명령은 [증빙](../evidence/20261205_cp4_baseline/README.md)에 있다.

## 3. 시험 결과

| 시험 | 실측 결과 | 증빙 |
|---|---|---|
| 형식·구조·mock | fmt 통과, validate 2/2, mock 10/10 | [Terraform 출력](../evidence/20261205_cp4_baseline/terraform-checks.txt) |
| TFLint | 재귀 검사 1회, 이슈·실행 오류 각 0 | [TFLint](../evidence/20261205_cp4_baseline/tflint.json) |
| Trivy | 139개 판정 중 실패 7개. HIGH 1, MEDIUM 3, LOW 3 | [Trivy](../evidence/20261205_cp4_baseline/trivy.json) |
| Checkov | 168개 판정 중 실패 8개. 파싱 오류 0, 심각도 미제공 | [Checkov](../evidence/20261205_cp4_baseline/checkov.json) |

## 4. 발견 사항과 조치안

아래 줄 번호는 기준 커밋의 terraform/ 아래 경로다. 동일 자원을 두 도구가 지적한 경우에도 건수는 도구별로 유지했다.

| 대상·위치 | Trivy | Checkov | 코드 대조와 제안 |
|---|---|---|---|
| 공개 정적 파일 · modules/storage/main.tf 15–32 | GCP-0001 HIGH ×1 | CKV_GCP_114 ×1, CKV_GCP_28 ×1 | web_public의 allUsers 객체 읽기는 실제 설정이다. lb.tf 67–76의 CDN 원본인 web에만 필요하다고 설계했다. private 버킷은 공개 방지가 enforced다. 최우선으로 공개 권한이 web에만 붙는지와 프론트 배포 파일 범위를 회귀 검사한다. 직접 객체 접근을 허용하는 잔여 위험과 공개 설계의 예외 범위를 기록한다. |
| 버킷 접근 로그 · modules/storage/main.tf 15–26, 34–68 / bootstrap/main.tf 54–74 | GCP-0077 MEDIUM ×2 (web·private) | CKV_GCP_62 ×3 (web·private·tfstate) | 세 선언에 logging 대상이 없다. 민감도가 높은 state·AI의 읽기 추적을 우선해 필요한 이벤트와 보존 기간을 정하고, 비공개 수집 버킷·최소 쓰기 권한·보관 비용을 검토한다. 감사 로그를 대안으로 택하면 필요한 읽기 이벤트가 실제 수집되는지 따로 확인한다. |
| web 버전 관리 · modules/storage/main.tf 15–26 | GCP-0078 MEDIUM ×1 | CKV_GCP_78 ×1 | web에 versioning이 없다. 롤백을 위해 버전 관리와 비현행 버전 정리 기한을 함께 추가하는 방안을 먼저 검토한다. private·tfstate에는 이미 버전 관리가 있다. |
| 버킷 고객 관리 키 · bootstrap/main.tf 54–74 / modules/storage/main.tf 15–26, 34–68 | GCP-0066 LOW ×3 | — | tfstate·web·private에 고객 관리 키 지정이 없다. state·AI부터 별도 키 제어 필요성과 키 권한, 장애·복구 절차, 비용을 검토한다. 탐지로 평문 저장을 주장할 수 없다. |
| 이미지 저장소 키 · bootstrap/main.tf 76–93 | — | CKV_GCP_84 ×1 | 규칙 제목은 CSEK이나 설치된 검사 구현은 kms_key_name 존재 여부를 본다. 코드에 해당 값이 없다. 이미지용 고객 관리 키를 채택할지 버킷과 함께 결정하고, 미채택 시 키 통제 한계를 적는다. |
| Cloud SQL TLS · modules/database/main.tf 31–35 | — | CKV_GCP_6 ×1 | MySQL 8.4는 ENCRYPTED_ONLY, 앱 JDBC는 sslMode=REQUIRED다. Checkov 3.4.14의 해당 규칙은 ssl_mode 경로에서 MySQL에 TRUSTED_CLIENT_CERTIFICATE_REQUIRED를 요구한다. 전송 암호화와 클라이언트 인증서 요구를 별개로 판정한다. 상호 인증을 채택하려면 앱·복구 도구의 인증서 배포와 교체를 먼저 설계한다. |

## 5. 실패·한계

최초 플러그인 실행 실패 4건과 동일 조건 재시도 기록은 [실행 목록](../evidence/20261205_cp4_baseline/manifest.json)에 있다. Trivy에서 입력 변수가 정해지지 않은 부분과 소스의 조건부 자원은 실제 배포 수량·상태로 해석할 수 없다. 이번 단계에서 예외를 추가하거나 탐지를 억제하지 않았다.

## 6. 보고서에 쓸 수 있는 주장

- 기본 구조 검사와 mock 10건 통과 후에도 스토리지 공개 범위·접근 기록·키 관리에 대한 별도 검토 항목이 남았다. 분모와 판정은 위 결과표에서 확인할 수 있다.
- [CP3 복원본 연결 기록](../evidence/20261205_cp3_E_clone/connection.json)에서 한 시험 연결의 CA 검증과 TLS cipher를 확인했다. 이 증거는 모든 클라이언트의 인증서 강제를 입증하는 범위까지 확장할 수 없다.

## 7. AI 오류 기록 후보

자동 해석에서 CKV_GCP_6을 “DB 평문 연결 허용”으로 옮기거나 CKV_GCP_84 제목만 보고 CSEK 구성을 제안할 여지가 있다. 이번에는 설치된 두 규칙의 검사 필드와 HCL을 대조했다. 두 규칙 파일의 SHA-256은 manifest에 있다. 실제 AI 오류 건수에는 관찰된 사례만 산입한다.

## 8. 다음 작업

web 공개 범위와 전용 파일 배포를 확인한 뒤 버전 관리·접근 로그 조치안을 선택한다. 코드를 수정하면 같은 도구·범위로 재검사하고 잔여 항목에는 자원별 근거를 단다. 이후 [CP4 계획](20261205_CP4_local_plan.md)의 정상 입력 1종·위반 입력 4종으로 정책 검사를 진행한다.
