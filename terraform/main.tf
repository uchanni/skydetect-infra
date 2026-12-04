# SkyDetect 인프라 (본 스택). 구성도는 docs/REPORT.md 참고.
# 1단계(현재): 네트워크, IAM, 데이터베이스, 저장소
# 2단계(다음): 앱·AI·카메라 VM(MIG), 외부·내부 로드밸런서, 모니터링·SLO

locals {
  labels = {
    service = "skydetect"
    owner   = var.owner
    env     = "assignment"
  }
}

module "network" {
  source          = "./modules/network"
  name            = var.name
  region          = var.region
  publisher_cidrs = var.publisher_cidrs
}

module "iam" {
  source              = "./modules/iam"
  name                = var.name
  project_id          = var.project_id
  region              = var.region
  registry_repository = "skydetect"
}

module "database" {
  source                      = "./modules/database"
  name                        = var.name
  region                      = var.region
  network_id                  = module.network.network_id
  private_services_connection = module.network.private_services_connection
  tier                        = var.db_tier
  availability_type           = var.db_availability_type
  reader_service_account      = module.iam.emails["app"]
  labels                      = local.labels
}

module "storage" {
  source           = "./modules/storage"
  name             = var.name
  project_id       = var.project_id
  region           = var.region
  service_accounts = module.iam.emails
  retention_days   = var.retention_days
  labels           = local.labels
}
