# Cloud SQL MySQL 8.4: 사설 IP 전용, 암호화 연결 강제, 자동 백업 + PITR(바이너리 로그).
# availability_type 을 ZONAL → REGIONAL 로 바꿔 페일오버 전후를 비교한다.
# 비밀번호는 random_password 로 만들고 Secret Manager 에만 노출한다.
# (값은 tfstate 에도 남으므로 state 버킷 접근을 제한한다 — 리포트에 기록)

resource "random_password" "db" {
  length  = 24
  special = false
}

resource "random_password" "operator" {
  length  = 20
  special = false
}

resource "google_sql_database_instance" "main" {
  #checkov:skip=CKV_GCP_6:MySQL 전송 암호화는 ENCRYPTED_ONLY로 강제한다. 클라이언트 인증서 배포·교체는 후속 범위다.
  name                = "${var.name}-db"
  region              = var.region
  database_version    = "MYSQL_8_4"
  deletion_protection = var.deletion_protection

  settings {
    edition           = "ENTERPRISE"
    tier              = var.tier
    availability_type = var.availability_type
    disk_type         = "PD_SSD"
    disk_size         = 10
    disk_autoresize   = true
    user_labels       = var.labels

    ip_configuration {
      ipv4_enabled                                  = false
      private_network                               = var.network_id
      ssl_mode                                      = "ENCRYPTED_ONLY"
      enable_private_path_for_google_cloud_services = true
    }

    backup_configuration {
      enabled                        = true
      binary_log_enabled             = true
      start_time                     = "18:00" # UTC = 03:00 KST
      transaction_log_retention_days = 7
      backup_retention_settings {
        retained_backups = 7
      }
    }

    maintenance_window {
      day  = 7
      hour = 18
    }

    database_flags {
      name  = "local_infile"
      value = "off"
    }
    database_flags {
      name  = "skip_show_database"
      value = "on"
    }

    insights_config {
      query_insights_enabled = true
    }
  }

  depends_on = [var.private_services_connection]
}

resource "google_sql_database" "app" {
  name     = "skydetect"
  instance = google_sql_database_instance.main.name
}

resource "google_sql_user" "app" {
  name     = "skydetect"
  instance = google_sql_database_instance.main.name
  password = random_password.db.result
}

# --- 시크릿 ---

locals {
  secrets = {
    "db-password"       = random_password.db.result
    "operator-password" = random_password.operator.result
  }
}

resource "google_secret_manager_secret" "s" {
  for_each  = toset(["db-password", "operator-password"])
  secret_id = "${var.name}-${each.key}"
  labels    = var.labels

  replication {
    user_managed {
      replicas {
        location = var.region
      }
    }
  }
}

resource "google_secret_manager_secret_version" "s" {
  for_each    = toset(["db-password", "operator-password"])
  secret      = google_secret_manager_secret.s[each.key].id
  secret_data = local.secrets[each.key]
}

# 앱 VM 만 시크릿을 읽는다
resource "google_secret_manager_secret_iam_member" "reader" {
  for_each  = toset(["db-password", "operator-password"])
  secret_id = google_secret_manager_secret.s[each.key].id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${var.reader_service_account}"
}
