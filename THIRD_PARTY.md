# 제3자 구성 요소와 출처

이 저장소는 캡스톤 팀 SkyDetect 서비스를 GCP에 다시 구축한 개인 과제이다. 애플리케이션 코드는 팀 저장소의 것이며, 이 저장소에는 복사하지 않았다. 아래에 사용한 외부 구성 요소, 라이선스, 배포 여부를 적는다.

## 1. 캡스톤 팀 저장소

| 저장소 | 고정 커밋 | 라이선스 | 이 저장소에 들어간 것 |
|---|---|---|---|
| [skydetect-ai](https://github.com/CAPSTONE-skydetect/skydetect-ai) | `11eb0e79070f3421e1605f67efed39c2a4287758` | MIT (Copyright (c) 2026 CAPSTONE-skydetect) | 없음. 커밋 주소만 `app/sources.lock`에 둔다 |
| [skydetect-backend](https://github.com/CAPSTONE-skydetect/skydetect-backend) | `3be783658820bebdfb43fbd1e5908d8dbf22f96b` | 라이선스 파일 없음 | 본인 변경 패치 1개 (`app/patches/skydetect-backend/0001-session-jdbc.patch`) |
| [skydetect-frontend](https://github.com/CAPSTONE-skydetect/skydetect-frontend) | `93419c279ef85dc388f73ad1dd21f46252591411` | 라이선스 파일 없음 | 본인 변경 패치 1개 (`app/patches/skydetect-frontend/0001-upload-only.patch`) |

- 팀 저장소는 읽기만 하였다. 브랜치, 푸시, PR, 포크를 만들지 않았다.
- 개인 과제에 팀 코드를 고정 커밋으로 빌드해 쓴다는 것을 팀원에게 알렸다.
- backend와 frontend는 라이선스가 없으므로 코드를 이 저장소에 올리지 않았다. `scripts/build_images.sh`와 `scripts/deploy_frontend.sh`가 빌드할 때 고정 커밋을 받아 패치를 적용한다.
- 패치 파일에는 변경 위치를 알려 주는 원본 문맥 몇 줄이 들어 있다. 패치에 더한 내용은 본인이 작성하였다.
- 빌드한 컨테이너 이미지는 본인 GCP 프로젝트의 비공개 Artifact Registry에만 올렸다. 공개 배포하지 않았다.
- 프론트 빌드 결과는 측정 기간에만 web 버킷으로 제공하였고, 스택을 지울 때 함께 삭제하였다. 팀의 촬영 영상과 화면 캡처 폴더(`public/demo`, `public/guide`)는 빌드에서 뺐다.
- AI 이미지에는 skydetect-ai 저장소의 분류 모델 파일(`models/multirocket_stack_classifier.joblib`)이 들어 있다. MIT 라이선스 범위이다.
- 보고서 그림 1(`docs/figures/fig1_upload_analysis.png`)은 캡스톤 배포의 화면 캡처이다. 그림 7(`docs/figures/fig7_cp1_browser.png`)은 이 과제의 1차 구축에서 캡처하였다.
- 측정에 쓴 드론 클립은 캡스톤에서 촬영한 영상이다. 저장소와 공개 버킷에 넣지 않았고, 해시만 증빙에 기록하였다.

### 본인 작업과 팀 작업의 구분

| 구분 | 내용 |
|---|---|
| 팀 작업 (캡스톤) | 분류 모델, 추적 알고리즘, AI 서버, Spring 백엔드, Vue 화면, 각 저장소의 Dockerfile |
| 본인 작업 (이 과제) | Terraform 전체(`terraform/`), VM 시작 스크립트와 nginx 게이트웨이 설정, 세션 공유와 화면 범위 패치, 빌드·배포 스크립트, 측정·시나리오 스크립트(`tests/`), 정책(`terraform/policy/`), CI, 보고서와 구성도 |

nginx 게이트웨이 설정(`terraform/startup/gateway.conf.tftpl`)은 새로 작성하였다. `/ai/`, `/ai-minirocket/`, `/healthz` 경로 배치와 프록시 제한 시간은 팀 저장소 `docker/gcp/gateway.conf.template`과 같게 맞추었다.

## 2. 서버에서 실행한 소프트웨어

이미지와 패키지는 실행할 때 공식 저장소에서 받았다. 이 저장소에는 포함하지 않았다.

| 구성 요소 | 쓰인 곳 | 라이선스 |
|---|---|---|
| Debian 12 (GCP `debian-cloud` 이미지) | 앱·AI VM 운영체제 | 패키지별 자유 소프트웨어 라이선스 |
| Docker Engine (`docker.io` 패키지) | 컨테이너 실행 | Apache-2.0 |
| nginx (Debian 패키지) | 앱 VM 게이트웨이, 세션 확인 | BSD-2-Clause |
| Cloud Storage FUSE (gcsfuse) | AI VM의 공유 버킷 마운트 | Apache-2.0 |
| Cloud SQL for MySQL 8.4 | 데이터베이스 (관리형 서비스) | GCP 서비스 약관 |

### 컨테이너 이미지 안의 주요 구성 요소

팀 Dockerfile과 의존성 목록이 정한 것이며, 비공개 레지스트리에만 두었다.

| 이미지 | 주요 구성 요소 | 라이선스 |
|---|---|---|
| backend | Eclipse Temurin 21 JRE | GPL-2.0 with Classpath Exception |
| | Spring Boot 4.1, Spring Session JDBC (본인 패치로 추가), springdoc-openapi | Apache-2.0 |
| | MySQL Connector/J | GPL-2.0 with Universal FOSS Exception |
| ai-multirocket | Python 3.14 (`python:3.14-slim`) | PSF-2.0 |
| | FastAPI, Pydantic | MIT |
| | Starlette, Uvicorn, NumPy, SciPy, pandas, scikit-learn, joblib, aeon | BSD-3-Clause |
| | Numba, llvmlite | BSD-2-Clause |
| | OpenCV (`opencv-python-headless`) | Apache-2.0 (휠에 포함된 FFmpeg는 LGPL-2.1) |
| 화면 (web 버킷) | Vue 3 | MIT |
| | hls.js | Apache-2.0 |
| | Vite (빌드 도구) | MIT |

## 3. 구축·검사 도구

배포물에 들어가지 않고 개발과 CI에서만 썼다.

| 도구 | 버전 | 쓰임 | 라이선스 |
|---|---|---|---|
| Terraform | 1.17.3 (CI) | 인프라 정의 | BUSL-1.1 |
| hashicorp/google, hashicorp/random provider | `.terraform.lock.hcl` 고정 | GCP 자원 | MPL-2.0 |
| TFLint, tflint-ruleset-google | 0.66.0, 0.32.0 | 린트 | MPL-2.0 |
| Trivy | 0.76.2 | 정적 분석 | Apache-2.0 |
| Checkov | 3.4.14 | 정적 분석 | Apache-2.0 |
| Conftest, Open Policy Agent | 0.71.1, 1.21.1 | 정책 검사 | Apache-2.0 |
| Gitleaks | 8.30.1 | 비밀값 검사 (훅, CI) | MIT |
| actions/checkout | v4.2.2 (커밋 고정) | CI | MIT |
| Playwright for Python | - | 브라우저 기능 시험 (`tests/cp1_browser.py`) | Apache-2.0 |
| MySQL 8.4 이미지 (`mysql:8.4`) | - | 로컬 세션·복원 시험 | GPL-2.0 |
| nginx 이미지 (digest 고정) | - | 로컬 게이트웨이 시험 | BSD-2-Clause |
| Google Chrome (headless) | - | 구성도 SVG를 PNG로 변환 | 독점 소프트웨어 (도구로만 사용) |

## 4. 문헌

보고서가 인용한 자료는 `docs/REPORT.md`의 참고문헌에 적었다.
