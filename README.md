# SkyDetect 인프라

캡스톤 서비스 SkyDetect(감시 카메라 영상 속 작은 비행 물체를 추적하여 새와 드론을 판정)를 GCP 서울 리전에 Terraform으로 다시 구축하고, 가용성과 성능을 측정한 개인 과제이다. 우선순위는 가용성, 그다음이 성능과 확장이다.

- 공개 저장소: https://github.com/uchanni/skydetect-infra
- 보고서: [docs/REPORT.md](docs/REPORT.md)
- AI 활용 기록: [ai-log.md](ai-log.md)
- 외부 구성 요소와 라이선스: [THIRD_PARTY.md](THIRD_PARTY.md)

## 구성

![전체 아키텍처](docs/diagrams/architecture.png)

- 외부 HTTPS LB 하나가 정적 화면(Cloud Storage와 Cloud CDN)과 앱 계층으로 요청을 나눈다.
- 앱(nginx 게이트웨이와 Spring 백엔드)과 AI 서버는 각각 지역 관리형 인스턴스 그룹으로 두고, 서울 a·b 존에 한 대씩 배치하였다. 헬스 체크가 실패한 VM은 자동으로 다시 만든다.
- AI 서버는 내부 LB 뒤에 있으며, 업로드와 결과 파일은 gcsfuse로 마운트한 공유 버킷에 둔다. 어느 서버가 요청을 받아도 같은 파일을 읽는다.
- 로그인 세션은 Cloud SQL(MySQL 8.4)에 저장하여 앱 서버 두 대가 공유한다. nginx가 AI 요청마다 세션을 확인한다.
- VM에는 외부 IP가 없다. 외부로 나가는 통신은 Cloud NAT를 거치며, 비밀번호는 Secret Manager에서 읽는다.

## 주요 결과

| 항목 | 결과 | 보고서 |
|---|---|---|
| 삭제 후 재생성 | 빈 상태에서 네 번 구축. 자원 생성 약 9분, HTTPS 준비까지 약 17분 | 4.5절 |
| S1 AI 서버 한 대 정지 | 새 요청 재개: 수동 15분 51초 → 자동 53~64초. 정상 대수 회복: 15분 28초 → 10분 42~50초 | 6.1절 |
| DB 시점 복구 | 지운 행 모두 복원. RPO 0초(마커 간격 10초), RTO 457초 (1회) | 5.4절 |
| S4 보안 | 익명 AI 요청 차단, 비밀값 커밋 차단과 이력 정리, 앱 VM 외부 통신 10/10 차단 | 6.2절 |
| AI 2대의 처리량 | 동시성 4에서 1대의 1.22배, 동시성 8에서 0.90배. 부하가 한쪽 VM에 쏠렸고 원인은 찾지 못하였다 | 5.1절 |
| 정적 분석 | Trivy 실패 7 → 1, Checkov 8 → 2. 1건을 고치고 나머지는 자원 단위로 사유를 달았다 | 4.7절 |
| 월 비용 | 상시 운영 시 약 57만 원(고정비). 측정할 때만 띄우고 끝나면 지웠다 | 7.1절 |

## 저장소 구조

```
terraform/            본 스택 (network, iam, database, storage 모듈, compute, lb)
terraform/bootstrap/  state 버킷, 이미지 저장소, 예산 알림
terraform/startup/    VM 시작 스크립트, nginx 게이트웨이 설정
terraform/policy/     Conftest 정책 (공개 SSH, 외부 IP, 머신 유형, 라벨)
app/                  팀 저장소 고정 커밋(sources.lock)과 본인 패치
scripts/              이미지 빌드, 화면 배포, pre-commit 훅, 정책 입력 생성, 증빙 그래프, 보고서 PDF
tests/                기능·부하·복원·시나리오 측정 스크립트
evidence/             측정 증빙 (IP·계정 마스킹)
docs/                 보고서, 구성도
reviews/, handoff/    검토 기록과 작업 인계
```

## 애플리케이션 소스

SkyDetect 애플리케이션 소스는 이 저장소에 넣지 않았다. 백엔드와 프론트엔드 저장소에는 라이선스가 없어 복사·재배포할 권한이 없고, 팀 공동 작업물이기 때문이다. 공개된 팀 저장소 세 곳의 커밋 SHA를 `app/sources.lock`에 고정하고, 바꾼 부분만 `app/patches/`에 패치로 두었다. `scripts/build_images.sh`가 고정 커밋을 받아 패치를 적용해 이미지를 만든다. 출처와 라이선스는 [THIRD_PARTY.md](THIRD_PARTY.md)에 있다.

## 실행 방법

필요한 것: GCP 프로젝트와 결제 계정, gcloud, Terraform 1.6 이상, Docker buildx, Node.js(화면 빌드).

1. 인증

```bash
gcloud auth login
```

```bash
gcloud auth application-default login
```

2. bootstrap (state 버킷, 이미지 저장소, 예산 알림)

```bash
cp terraform/bootstrap/terraform.tfvars.example terraform/bootstrap/terraform.tfvars
```

값을 채운 뒤 적용한다.

```bash
terraform -chdir=terraform/bootstrap init && terraform -chdir=terraform/bootstrap apply
```

3. 이미지 빌드와 업로드. 팀 저장소의 고정 커밋을 받아 패치를 적용한다.

```bash
scripts/build_images.sh && scripts/build_images.sh --push
```

4. 본 스택. `terraform.tfvars`에 프로젝트, 이미지 digest를 채운다.

```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
```

```bash
terraform -chdir=terraform init -backend-config="bucket=$(terraform -chdir=terraform/bootstrap output -raw tfstate_bucket)"
```

```bash
terraform -chdir=terraform plan -out=main.tfplan && terraform -chdir=terraform apply main.tfplan
```

5. 화면 배포

```bash
scripts/deploy_frontend.sh --publish
```

6. 정리

```bash
terraform -chdir=terraform destroy
```

비용을 줄이는 변수: `db_availability_type`(ZONAL/REGIONAL), `enable_camera`. 실제 `terraform.tfvars`, state, plan 파일은 커밋하지 않는다(`.gitignore`).

## 검사

```bash
terraform fmt -check -recursive terraform && terraform -chdir=terraform validate
```

```bash
conftest test --policy terraform/policy evidence/20261207_cp4_policy/current-mock.json
```

커밋 전 비밀값 검사(Gitleaks 8.30.1 필요):

```bash
git config --local core.hooksPath scripts/hooks
```

GitHub Actions는 push와 PR마다 fmt 검사, 정책 검사, Gitleaks 전체 이력 검사를 돌린다.
