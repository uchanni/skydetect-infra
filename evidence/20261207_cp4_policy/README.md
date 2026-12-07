# CP4 생성 plan과 mock plan 정책 대조

정책 커밋 83a36d299cdea8563adaf2fd5c38dd1a2cb4966c. Conftest 0.71.1, OPA 1.21.1, Terraform 1.17.3, macOS arm64 로컬 1대. GCP 사용 0대, 존·영상 입력 해당 없음. [실행 시각·원본 plan SHA-256·사례별 종료 코드와 메시지](verdicts.json), [축약 입력별 SHA-256](inputs.sha256)을 보관했다.

정상 입력은 승인 후 배포했던 CP3 A 생성 plan이다. 저장 파일 SHA-256은 [당시 승인 요약](../20261205_cp3_approval/baseline-summary.json)과 일치했다. 추가 정상 입력은 84a087e의 HCL로 기존 CP2 p1_default를 mock plan한 결과다. 각 입력에 앱·AI 템플릿 2개와 방화벽 4개가 들어 있다. 두 plan은 CP3 배포와 현재 코드의 로컬 평가라는 서로 다른 조건에서 얻었다.

[입력 추출기](../../scripts/cp4_policy_input.py)는 주소·머신 타입, 필수 라벨 존재 여부, NIC별 외부 IP 구성 개수, 방화벽 방향·출발지 범위의 IP 버전과 접두 길이·프로토콜·포트, 정책 판정에 쓰는 필드의 미확정 여부만 취한다. 넓이 /0인 출발지와 출발지 선택자 생략을 판별한다. IPv4·IPv6 외부 구성의 개수와 미확정 처리는 추출기 입력을 바꿔 각각 확인했다. 규칙 범위는 전체 인터넷에 연 SSH, 두 서비스 템플릿에 설정한 외부 IP·머신 타입·필수 라벨이다.

재현은 저장소 루트에서 아래와 같이 한다. 첫 줄은 로컬에 원래 plan과 해당 provider가 존재할 때만 필요하다. 표준 출력으로 전달되는 원본 plan은 파일로 저장하지 않는다. 등록된 축약본으로도 대조 시험 전체를 재실행할 수 있다.

```sh
terraform -chdir=terraform show -json ../.build/cp3/cp3-baseline.tfplan | python3 scripts/cp4_policy_input.py
python3 scripts/test_cp4_policy.py evidence/20261207_cp4_policy/historical.json
conftest test --policy terraform/policy --output json evidence/20261207_cp4_policy/current-mock.json
```

현재 HCL의 mock을 다시 만들 때는 오프라인 init한 루트에서 아래 파이프라인으로 단일 테스트의 test_plan을 고른다. 전체 verbose 출력은 저장하지 않는다.

```sh
terraform -chdir=terraform test -filter=tests/cp2_camera.tftest.hcl -json -verbose |
  jq -cs 'map(select(.["@testrun"] == "p1_default" and has("test_plan")) | .test_plan) | if length == 1 then .[0] else error("missing or duplicate test plan") end' |
  python3 scripts/cp4_policy_input.py
```

| 사례 | 정책 판정 |
|---|---|
| [CP3 정상](historical.json), [현재 mock 정상](current-mock.json) | 각각 종료 0, 위반 0 |
| 전체 인터넷에 SSH 허용 | CP4-SSH, iap_ssh에서 종료 1 |
| 앱 NIC에 외부 IP 구성 | CP4-IP, app에서 종료 1 |
| AI 머신 타입 변경 | CP4-MACHINE, ai에서 종료 1 |
| 앱 owner 라벨 제거 | CP4-LABEL, app의 owner에서 종료 1 |

핵심 4개 위반은 각각 축약 입력 한 조건만 바꾸었다. 추가 11개에는 전체 포트·22 포함 범위·전체 프로토콜, 출발지·방향 생략, 비활성·송신·UDP 대조, 미확정 값과 빈 자원 목록이 있다. 두 정상까지 총 17/17이 기대 판정과 일치했다. 초기 Rego 초안은 disabled가 null인 정상 생성 plan에서 공개 SSH를 열어도 종료 0이었다. 명시적으로 비활성화된 규칙만 제외하도록 수정한 뒤 같은 위반에서 종료 1과 예상 주소를 확인했다.
