# Prepare private DNS and explicit allow paths before testing a role's deny rule.
variable "cp3_prepare_egress" {
  type    = bool
  default = false
}

variable "cp3_deny_roles" {
  type    = set(string)
  default = []
  validation {
    condition     = length(setsubtract(var.cp3_deny_roles, ["app", "ai"])) == 0 && length(var.cp3_deny_roles) <= 1
    error_message = "Test at most one role (app or ai) at a time."
  }
}

locals {
  cp3_dns = var.cp3_prepare_egress ? {
    googleapis = { zone = "googleapis.com.", target = "private.googleapis.com." }
    registry   = { zone = "pkg.dev.", target = "pkg.dev." }
  } : {}
}

# This optional API was disabled before CP3. Recheck exclusive use before removal.
resource "google_project_service" "cp3_dns" {
  count              = var.cp3_prepare_egress ? 1 : 0
  project            = var.project_id
  service            = "dns.googleapis.com"
  disable_on_destroy = true
}

resource "google_dns_managed_zone" "cp3" {
  for_each   = local.cp3_dns
  name       = "${var.name}-cp3-${each.key}"
  dns_name   = each.value.zone
  visibility = "private"
  private_visibility_config {
    networks {
      network_url = module.network.network_self_link
    }
  }
  depends_on = [google_project_service.cp3_dns]
}

resource "google_dns_record_set" "cp3_vip" {
  for_each     = local.cp3_dns
  managed_zone = google_dns_managed_zone.cp3[each.key].name
  name         = each.value.target
  type         = "A"
  ttl          = 30
  rrdatas      = [for i in range(4) : cidrhost("199.36.153.8/30", i)]
}

resource "google_dns_record_set" "cp3_wildcard" {
  for_each     = local.cp3_dns
  managed_zone = google_dns_managed_zone.cp3[each.key].name
  name         = "*.${each.value.zone}"
  type         = "CNAME"
  ttl          = 30
  rrdatas      = [google_dns_record_set.cp3_vip[each.key].name]
}

locals {
  cp3_allow = var.cp3_prepare_egress ? {
    google = { tags = ["app", "ai"], ranges = ["199.36.153.8/30", "34.126.0.0/18"], port = "443" }
    sql    = { tags = ["app"], ranges = ["${module.database.private_ip}/32"], port = "3306" }
    ai     = { tags = ["app"], ranges = ["${google_compute_address.ai.address}/32"], port = "8000" }
  } : {}
}

resource "google_compute_firewall" "cp3_allow" {
  for_each           = local.cp3_allow
  name               = "${var.name}-cp3-out-${each.key}"
  network            = module.network.network_id
  direction          = "EGRESS"
  priority           = 800
  target_tags        = each.value.tags
  destination_ranges = each.value.ranges
  allow {
    protocol = "tcp"
    ports    = [each.value.port]
  }
}

resource "google_compute_firewall" "cp3_deny" {
  for_each           = var.cp3_deny_roles
  name               = "${var.name}-cp3-deny-${each.key}"
  network            = module.network.network_id
  direction          = "EGRESS"
  priority           = 1000
  target_tags        = [each.key]
  destination_ranges = ["0.0.0.0/0"]
  deny {
    protocol = "all"
  }
  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
  lifecycle {
    precondition {
      condition     = var.cp3_prepare_egress
      error_message = "Prepare and verify DNS and allow paths before enabling a deny rule."
    }
  }
  depends_on = [google_compute_firewall.cp3_allow, google_dns_record_set.cp3_wildcard]
}
