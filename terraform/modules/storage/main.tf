# 저장소 3종
#   web    : 프론트 정적 파일. LB 의 backend bucket(CDN) 원본이라 객체 공개 읽기가 필요하다 (알려진 예외).
#   ai     : AI 서버의 업로드·추적 산출물. AI VM 들이 gcsfuse 로 같은 버킷을 마운트해 상태를 공유한다.
#            팀 배포에서 VM 디스크(10GB)에 쌓이고 지워지지 않던 문제를 수명주기 규칙으로 해결.
#   clips  : 카메라 VM 의 clip-bridge 가 만든 클립. 앱 VM(backend)은 읽기만.

resource "random_id" "suffix" {
  byte_length = 3
}

locals {
  prefix = "${var.project_id}-${var.name}-${random_id.suffix.hex}"
}

# web 버킷은 Google 관리 키를 사용한다. 고객 관리 키의 권한·교체 운영은 후속 범위다.
# 정적 파일의 읽기 기록은 별도 로그 저장소와 보존 정책을 정한 후 도입한다.
#trivy:ignore:GCP-0066
#trivy:ignore:GCP-0077
resource "google_storage_bucket" "web" {
  #checkov:skip=CKV_GCP_62:정적 파일의 읽기 기록은 별도 로그 저장소와 보존 정책을 정한 후 도입한다.
  #checkov:skip=CKV_GCP_114:CDN 원본에는 프론트 배포 스크립트의 허용 목록을 통과한 정적 파일만 공개한다.
  name                        = "${local.prefix}-web"
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = true
  labels                      = var.labels

  versioning {
    enabled = true
  }

  # 이전 배포 파일은 7일 동안 복구할 수 있다.
  lifecycle_rule {
    condition {
      days_since_noncurrent_time = 7
      with_state                 = "ARCHIVED"
    }
    action {
      type = "Delete"
    }
  }

  website {
    main_page_suffix = "index.html"
    not_found_page   = "index.html" # SPA 라우팅
  }
}

# 정적 웹 원본 객체의 공개 읽기를 허용한다. 버킷 주소로도 직접 읽을 수 있다.
#trivy:ignore:GCP-0001
resource "google_storage_bucket_iam_member" "web_public" {
  #checkov:skip=CKV_GCP_28:정적 웹 원본에만 공개 객체 읽기를 허용한다.
  bucket = google_storage_bucket.web.name
  role   = "roles/storage.objectViewer"
  member = "allUsers"
}

# AI·클립 버킷은 Google 관리 키를 사용한다. 고객 관리 키의 권한·교체 운영은 후속 범위다.
# 영상 읽기 추적은 후속 Data Access 감사 로그 검증 대상으로 남긴다.
#trivy:ignore:GCP-0066
#trivy:ignore:GCP-0077
resource "google_storage_bucket" "private" {
  #checkov:skip=CKV_GCP_62:영상 읽기 추적은 후속 Data Access 감사 로그 검증 대상으로 남긴다.
  for_each = toset(var.enable_camera ? ["ai", "clips"] : ["ai"])

  name                        = "${local.prefix}-${each.value}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = true
  labels                      = var.labels

  versioning {
    enabled = true
  }

  # 현재 버전은 retention_days 뒤 삭제
  lifecycle_rule {
    condition {
      age = var.retention_days
    }
    action {
      type = "Delete"
    }
  }

  # 덮어쓰거나 지운 이전 버전은 7일 뒤 삭제 (복구 여유는 남기고 비용은 막는다)
  lifecycle_rule {
    condition {
      days_since_noncurrent_time = 7
      with_state                 = "ARCHIVED"
    }
    action {
      type = "Delete"
    }
  }
}

resource "google_storage_bucket_iam_member" "ai_rw" {
  bucket = google_storage_bucket.private["ai"].name
  role   = "roles/storage.objectUser"
  member = "serviceAccount:${var.service_accounts["ai"]}"
}

moved {
  from = google_storage_bucket_iam_member.clips_rw
  to   = google_storage_bucket_iam_member.clips_rw[0]
}

resource "google_storage_bucket_iam_member" "clips_rw" {
  count  = var.enable_camera ? 1 : 0
  bucket = google_storage_bucket.private["clips"].name
  role   = "roles/storage.objectUser"
  member = "serviceAccount:${var.service_accounts["camera"]}"
}

moved {
  from = google_storage_bucket_iam_member.clips_ro
  to   = google_storage_bucket_iam_member.clips_ro[0]
}

resource "google_storage_bucket_iam_member" "clips_ro" {
  count  = var.enable_camera ? 1 : 0
  bucket = google_storage_bucket.private["clips"].name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${var.service_accounts["app"]}"
}
