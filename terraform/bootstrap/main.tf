# 부트스트랩: 본 스택(terraform/)보다 먼저 한 번 실행한다.
# - 필요한 API 활성화
# - 원격 state 버킷 (본 스택의 tfstate 를 저장, 저장소에는 state 를 두지 않는다)
# - 컨테이너 이미지 저장소 (Artifact Registry)
# - 예산 알림
# 이 디렉터리의 state 는 로컬 파일이며 .gitignore 로 제외한다.

terraform {
  required_version = ">= 1.6"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.0, < 8.0"
    }
  }
}

provider "google" {
  project               = var.project_id
  region                = var.region
  billing_project       = var.project_id
  user_project_override = true
}

locals {
  labels = {
    service = "skydetect"
    owner   = var.owner
    env     = "assignment"
  }

  apis = [
    "compute.googleapis.com",
    "servicenetworking.googleapis.com",
    "sqladmin.googleapis.com",
    "secretmanager.googleapis.com",
    "artifactregistry.googleapis.com",
    "iam.googleapis.com",
    "iap.googleapis.com",
    "logging.googleapis.com",
    "monitoring.googleapis.com",
    "billingbudgets.googleapis.com",
    "cloudresourcemanager.googleapis.com",
  ]
}

resource "google_project_service" "apis" {
  for_each           = toset(local.apis)
  service            = each.value
  disable_on_destroy = false
}

# 본 스택의 원격 state 저장소. 버전 관리로 state 손상·삭제에 대비한다.
resource "google_storage_bucket" "tfstate" {
  name                        = "${var.project_id}-tfstate"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  labels                      = local.labels

  versioning {
    enabled = true
  }

  lifecycle_rule {
    condition {
      num_newer_versions = 20
    }
    action {
      type = "Delete"
    }
  }
}

resource "google_artifact_registry_repository" "images" {
  repository_id = "skydetect"
  location      = var.region
  format        = "DOCKER"
  description   = "SkyDetect 이미지 (팀 저장소 커밋 고정 빌드)"
  labels        = local.labels

  # 오래된 이미지 정리: 최근 10개 버전만 유지
  cleanup_policies {
    id     = "keep-recent"
    action = "KEEP"
    most_recent_versions {
      keep_count = 10
    }
  }

  depends_on = [google_project_service.apis]
}

# 예산 알림 (billing_account 를 비우면 만들지 않는다)
resource "google_billing_budget" "monthly" {
  count           = var.billing_account == "" ? 0 : 1
  billing_account = var.billing_account
  display_name    = "skydetect-assignment-budget"

  budget_filter {
    projects = ["projects/${data.google_project.this[0].number}"]
  }

  amount {
    specified_amount {
      currency_code = var.budget_currency
      units         = tostring(var.budget_amount)
    }
  }

  dynamic "threshold_rules" {
    for_each = [0.5, 0.9, 1.0]
    content {
      threshold_percent = threshold_rules.value
    }
  }

  depends_on = [google_project_service.apis]
}

data "google_project" "this" {
  count      = var.billing_account == "" ? 0 : 1
  project_id = var.project_id

  depends_on = [google_project_service.apis["cloudresourcemanager.googleapis.com"]]
}
