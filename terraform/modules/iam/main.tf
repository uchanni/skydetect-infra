# 역할별 서비스 계정. 기본 Compute 서비스 계정(편집자 권한)을 쓰지 않는다.
# 프로젝트 수준에는 로그·지표 쓰기만 주고, 버킷·시크릿·레지스트리 권한은 각 자원 단위로 준다.

resource "google_service_account" "role" {
  for_each     = toset(var.roles)
  account_id   = "${var.name}-${each.value}"
  display_name = "SkyDetect ${each.value} VM"
}

locals {
  project_roles = ["roles/logging.logWriter", "roles/monitoring.metricWriter"]
  bindings = {
    for pair in setproduct(var.roles, local.project_roles) :
    "${pair[0]}:${pair[1]}" => { role_name = pair[0], role = pair[1] }
  }
}

resource "google_project_iam_member" "observability" {
  for_each = local.bindings
  project  = var.project_id
  role     = each.value.role
  member   = "serviceAccount:${google_service_account.role[each.value.role_name].email}"
}

# 이미지 읽기: 레지스트리 저장소 하나에만
resource "google_artifact_registry_repository_iam_member" "reader" {
  for_each   = toset(var.roles)
  project    = var.project_id
  location   = var.region
  repository = var.registry_repository
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${google_service_account.role[each.value].email}"
}
