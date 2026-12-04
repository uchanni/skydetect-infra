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

variable "autoheal" {
  description = "역할별 MIG 애플리케이션 자동 복구. 1대 기준 시험에서는 AI를 끈다."
  type        = object({ app = bool, ai = bool })
  default     = { app = false, ai = false }
}

# When disabling AI autohealing, first detach the policy with this switch on.
# After MIG convergence, clear the switch to delete the unused check.
variable "retain_ai_repair_check" {
  type    = bool
  default = false
}

variable "ai_storage" {
  description = "M3 단일 VM 비용 비교에만 local을 사용한다."
  type        = string
  default     = "gcsfuse"
  validation {
    condition     = contains(["gcsfuse", "local"], var.ai_storage)
    error_message = "ai_storage must be gcsfuse or local."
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
        shared = var.ai_storage == "gcsfuse"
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
  for_each                         = local.roles
  name                             = "${var.name}-${each.key}"
  region                           = var.region
  distribution_policy_target_shape = "EVEN"
  distribution_policy_zones        = [for suffix in ["a", "b"] : "${var.region}-${suffix}"]
  base_instance_name               = "${var.name}-${each.key}"
  target_size                      = var.group_sizes[each.key]
  version { instance_template = google_compute_instance_template.service[each.key].self_link }
  named_port {
    name = "http"
    port = each.value.port
  }
  dynamic "auto_healing_policies" {
    for_each = var.autoheal[each.key] ? [each.key] : []
    content {
      health_check      = google_compute_region_health_check.repair[each.key].id
      initial_delay_sec = 600
    }
  }
  # M3 changes the template only for AI. Roll it out before measuring the next mode.
  update_policy {
    type                  = "PROACTIVE"
    minimal_action        = "REPLACE"
    max_surge_fixed       = 2
    max_unavailable_fixed = 0
  }
  lifecycle {
    precondition {
      condition     = each.key != "ai" || var.ai_storage == "gcsfuse" || var.group_sizes.ai == 1
      error_message = "Local AI storage requires exactly one worker."
    }
  }
  depends_on = [module.storage, module.database, module.iam, module.network]
}
