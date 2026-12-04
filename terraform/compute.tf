variable "image_digests" {
  description = "검증한 linux/amd64 이미지의 레지스트리 digest"
  type        = object({ app = string, ai = string })
  validation {
    condition     = alltrue([for digest in values(var.image_digests) : can(regex("^sha256:[a-f0-9]{64}$", digest))])
    error_message = "두 이미지 모두 sha256 digest를 지정하세요."
  }
}

variable "group_sizes" {
  type    = object({ app = number, ai = number })
  default = { app = 1, ai = 1 }
  validation {
    condition     = alltrue([for size in values(var.group_sizes) : contains([1, 2], size)])
    error_message = "기준값과 이중화 실험은 1대 또는 2대로 설정하세요."
  }
}

locals {
  roles = {
    app = { image = "backend", machine = "e2-medium", port = 80 }
    ai  = { image = "ai-multirocket", machine = "e2-standard-4", port = 8000 }
  }
  registry = "${var.region}-docker.pkg.dev/${var.project_id}/skydetect"
  gateway  = templatefile("${path.module}/startup/gateway.conf.tftpl", { ai_ip = google_compute_address.ai.address })
}

data "google_compute_image" "debian" {
  family  = "debian-12"
  project = "debian-cloud"
}

resource "google_compute_instance_template" "service" {
  for_each     = local.roles
  name_prefix  = "${var.name}-${each.key}-"
  machine_type = each.value.machine
  region       = var.region
  tags         = [each.key]
  labels       = merge(local.labels, { tier = each.key })

  disk {
    source_image = data.google_compute_image.debian.self_link
    disk_size_gb = 30
    disk_type    = "pd-balanced"
    auto_delete  = true
    boot         = true
  }
  network_interface {
    subnetwork = module.network.subnet_ids[each.key]
  }
  service_account {
    email  = module.iam.emails[each.key]
    scopes = ["cloud-platform"]
  }
  shielded_instance_config {
    enable_secure_boot          = true
    enable_vtpm                 = true
    enable_integrity_monitoring = true
  }
  metadata = { enable-oslogin = "TRUE", block-project-ssh-keys = "TRUE" }
  metadata_startup_script = templatefile("${path.module}/startup/install.sh.tftpl", {
    runtime = join("\n", [
      templatefile("${path.module}/startup/common.sh.tftpl", {
        registry = split("/", local.registry)[0]
        image    = "${local.registry}/${each.value.image}@${var.image_digests[each.key]}"
      }),
      each.key == "ai" ? templatefile("${path.module}/startup/ai.sh.tftpl", {
        bucket = module.storage.ai_bucket
        }) : templatefile("${path.module}/startup/app.sh.tftpl", {
        project         = var.project_id
        database_ip     = module.database.private_ip
        database_user   = module.database.db_user
        db_secret       = module.database.secret_ids["db-password"]
        operator_secret = module.database.secret_ids["operator-password"]
        gateway         = local.gateway
      })
    ])
  })
  lifecycle { create_before_destroy = true }
}

resource "google_compute_region_instance_group_manager" "service" {
  for_each                  = local.roles
  name                      = "${var.name}-${each.key}"
  region                    = var.region
  distribution_policy_zones = [for suffix in ["a", "b"] : "${var.region}-${suffix}"]
  base_instance_name        = "${var.name}-${each.key}"
  target_size               = var.group_sizes[each.key]
  version { instance_template = google_compute_instance_template.service[each.key].self_link }
  named_port {
    name = "http"
    port = each.value.port
  }
  depends_on = [module.storage, module.database, module.iam, module.network]
}
