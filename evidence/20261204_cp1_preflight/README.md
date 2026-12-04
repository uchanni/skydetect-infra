# CP1 배포 전 검증 · 2026-12-04

대상은 구현 커밋 `553a9f9`와 `app/sources.lock`의 세 팀 소스다. 모든 시간은 KST다. 영상 파일은 사용하지 않았다.

| 검증 | 시각 | 환경 및 분모 | 원본 |
|---|---|---|---|
| gateway | 19:21:41–19:22:06 | macOS Docker Desktop, nginx·Spring·MySQL 8.4·MultiRocket 각 1개, 클라우드 존 없음. 1회 실행의 단언 12/12 | [gateway.json](gateway.json) |
| 프론트 빌드 | 19:24:06–19:24:09 | 프론트 93419c2, npm ci, Vite 6.4.3. 빌드 1/1, 번들 10개 파일 검사 | [frontend.log](frontend.log) |
| IaC | 19:23:29–19:23:33 | 서울, 후보 존 a·b. 본 스택 1회 plan, 61개 생성, 변경·삭제 0. fmt·validate·tflint 종료 코드 0 | [plan-summary.json](plan-summary.json) |

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tests/gateway.py
scripts/deploy_frontend.sh
terraform -chdir=terraform fmt -recursive -check
terraform -chdir=terraform validate
tflint --chdir=terraform --recursive
# 실제 프로젝트와 owner, gateway.json의 로컬 검증 digest 2개를 비공개 tfvars에 지정
terraform -chdir=terraform plan -input=false -lock=false -out=cp1.tfplan
```

nginx가 실제 Spring에 세션 확인을 요청하고 실제 FastAPI 모델에 연결했다. 익명 GET은 두 AI 경로에서 401, 운영자 GET은 두 경로에서 200이었다. 운영자가 빈 업로드를 보내면 FastAPI 입력 검증이 422를 반환했다. 로컬 HTTP 클라이언트가 쿠키를 직접 전달해 속성을 검사했다. 클라우드 HTTPS 브라우저 동작 및 실제 파일 처리는 후속 시험이다.

첫 로컬 시험은 Spring과 nginx의 네트워크 공간을 분리했다. Spring 컨테이너를 중지하자 독립 컨테이너 IP에 대한 연결이 대기하면서 5초 클라이언트 제한에 걸렸다. 운영 템플릿의 루프백 연결을 그대로 재현하도록 두 프로세스가 네트워크 공간을 공유하게 수정했다. 헬스체크 경로의 연결·읽기 제한을 2초로 명시했고 재시험에서 같은 502 단언을 통과했다. AI 요청의 600초 제한은 유지했다. 프론트 빌드에는 500 kB 초과 JS 청크 경고가 남았다.
