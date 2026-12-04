# SkyDetect 인프라 (본 스택). 구성도는 docs/REPORT.md 참고.
# CP1은 compute.tf와 lb.tf에서 앱·AI VM과 두 로드밸런서를 연결한다.

locals {
  labels = {
    service = "skydetect"
    owner   = var.owner
    env     = "assignment"
  }
}

module "network" {
  source          = "./modules/network"
  enable_camera   = var.enable_camera
  name            = var.name
  region          = var.region
  publisher_cidrs = var.publisher_cidrs
}

module "iam" {
  source              = "./modules/iam"
  roles               = var.enable_camera ? ["app", "ai", "camera"] : ["app", "ai"]
  name                = var.name
  project_id          = var.project_id
  region              = var.region
  registry_repository = "skydetect"
}

module "database" {
  depends_on                  = [module.network]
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
  enable_camera    = var.enable_camera
  name             = var.name
  project_id       = var.project_id
  region           = var.region
  service_accounts = module.iam.emails
  retention_days   = var.retention_days
  labels           = local.labels
}
