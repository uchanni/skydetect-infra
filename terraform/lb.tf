resource "google_compute_address" "ai" {
  name         = "${var.name}-ai-ilb"
  region       = var.region
  address_type = "INTERNAL"
  subnetwork   = module.network.subnet_ids["ai"]
}

resource "google_compute_region_health_check" "ai" {
  name   = "${var.name}-ai-health"
  region = var.region
  http_health_check {
    port         = 8000
    request_path = "/health"
  }
}

resource "google_compute_region_backend_service" "ai" {
  name                  = "${var.name}-ai"
  region                = var.region
  network               = module.network.network_id
  protocol              = "TCP"
  load_balancing_scheme = "INTERNAL"
  health_checks         = [google_compute_region_health_check.ai.id]
  backend {
    group          = google_compute_region_instance_group_manager.service["ai"].instance_group
    balancing_mode = "CONNECTION"
  }
}

resource "google_compute_forwarding_rule" "ai" {
  name                  = "${var.name}-ai"
  region                = var.region
  network               = module.network.network_id
  subnetwork            = module.network.subnet_ids["ai"]
  load_balancing_scheme = "INTERNAL"
  ports                 = ["8000"]
  ip_address            = google_compute_address.ai.address
  backend_service       = google_compute_region_backend_service.ai.id
}

resource "google_compute_health_check" "app" {
  name = "${var.name}-spring-health"
  http_health_check {
    port         = 80
    request_path = "/healthz"
  }
}

resource "google_compute_backend_service" "app" {
  name                  = "${var.name}-app"
  protocol              = "HTTP"
  port_name             = "http"
  load_balancing_scheme = "EXTERNAL_MANAGED"
  timeout_sec           = 600
  enable_cdn            = false
  health_checks         = [google_compute_health_check.app.id]
  backend {
    group          = google_compute_region_instance_group_manager.service["app"].instance_group
    balancing_mode = "UTILIZATION"
  }
  log_config {
    enable      = true
    sample_rate = 1
  }
}

resource "google_compute_backend_bucket" "web" {
  name        = "${var.name}-web"
  bucket_name = module.storage.web_bucket
  enable_cdn  = true
  cdn_policy { cache_mode = "USE_ORIGIN_HEADERS" }
}

resource "google_compute_url_map" "web" {
  name            = "${var.name}-routes"
  default_service = google_compute_backend_bucket.web.id
  host_rule {
    hosts        = ["*"]
    path_matcher = "site"
  }
  path_matcher {
    name            = "site"
    default_service = google_compute_backend_bucket.web.id
    path_rule {
      paths   = ["/api", "/api/*", "/ai", "/ai/*", "/ai-minirocket", "/ai-minirocket/*"]
      service = google_compute_backend_service.app.id
    }
    path_rule {
      paths   = ["/"]
      service = google_compute_backend_bucket.web.id
      route_action {
        url_rewrite { path_prefix_rewrite = "/index.html" }
      }
    }
  }
}

resource "google_compute_global_address" "web" {
  name = "${var.name}-web"
}

locals {
  https_host = "${replace(google_compute_global_address.web.address, ".", "-")}.sslip.io"
}

resource "google_compute_managed_ssl_certificate" "web" {
  name = "${var.name}-web-cert"
  managed { domains = [local.https_host] }
}

resource "google_compute_target_https_proxy" "web" {
  name             = "${var.name}-web"
  url_map          = google_compute_url_map.web.id
  ssl_certificates = [google_compute_managed_ssl_certificate.web.id]
}

resource "google_compute_global_forwarding_rule" "web" {
  name                  = "${var.name}-https"
  target                = google_compute_target_https_proxy.web.id
  ip_address            = google_compute_global_address.web.address
  port_range            = "443"
  load_balancing_scheme = "EXTERNAL_MANAGED"
}

output "site_url" {
  value = "https://${local.https_host}"
}

# More conservative than the traffic checks. A briefly busy VM should not be recreated.
resource "google_compute_region_health_check" "repair" {
  for_each = {
    for role, cfg in local.roles : role => cfg
    if var.autoheal[role] || (role == "ai" && var.retain_ai_repair_check)
  }
  name                = "${var.name}-${each.key}-repair"
  region              = var.region
  check_interval_sec  = 10
  timeout_sec         = 5
  unhealthy_threshold = 6
  healthy_threshold   = 2
  http_health_check {
    port         = each.value.port
    request_path = each.key == "ai" ? "/health" : "/healthz"
  }
}
