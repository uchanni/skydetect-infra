# 첫 bootstrap 실행 기록 보충

최초 오류의 터미널 원문과 수정 전 커밋은 보존되지 않았다. 아래는 중간 인계와 현재 코드로 재구성한 기록이다.

- 초기 구성은 `data "google_project" "this" { project_id = var.project_id }`로 프로젝트 번호를 조회했다. Cloud Resource Manager API를 사용할 수 있기 전에 조회가 실행되어 HTTP 403이 발생했다. 오류 문구 원문은 없다.
- 현재 `terraform/bootstrap/main.tf`에서는 예산을 구성할 때만 조회하고 `google_project_service.apis["cloudresourcemanager.googleapis.com"]`가 끝난 뒤 실행한다.
- 첫 apply 중에는 별도로 Secret Manager API 상태를 읽는 단계가 실패했다. 프로젝트에서 활성 API 목록을 조회해 해당 서비스의 활성화를 확인한 뒤 Terraform의 교체 표시를 해제했다. 당시 절차에 해당하는 명령을 아래에 재구성했다.

```sh
gcloud services list --enabled --project="<PROJECT_ID>" --format='value(config.name)'
terraform -chdir=terraform/bootstrap untaint 'google_project_service.apis["secretmanager.googleapis.com"]'
```

이후 plan에서 레지스트리와 예산 생성 2건이 남았고, 적용 후 14개 관리 자원의 재조회 결과는 변경 0건이었다. 최종 상태의 원본은 [verification.json](verification.json)에 있다. 다른 환경에서는 실제 서비스 활성화 상태와 현재 plan을 확인해야 같은 조치가 필요한지 판단할 수 있다.
