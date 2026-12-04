# 네트워크: 역할별 서브넷, 외부 IP 없는 VM 의 이그레스(NAT), 방화벽, Cloud SQL 사설 연결.
#
# 접근 경로 (허용하는 것만 연다)
#   인터넷 → 외부 LB → 앱(80)          : LB/헬스체크 대역만 앱 태그로
#   앱 → AI(8000), 카메라 → AI(8000)  : 내부 태그 기반
#   앱 → 카메라(8080 clip-bridge, 8888 HLS, 8889 WHEP)
#   송출 노트북 → 카메라(8554 RTSP)     : publisher_cidrs 만
#   브라우저 → 카메라(8189): 시청 CIDR을 지정했을 때만 허용
#   관리자 SSH                         : IAP 대역만

locals {
  # Google 프론트엔드 LB·헬스체크가 오는 대역
  lb_health_ranges = ["35.191.0.0/16", "130.211.0.0/22"]
  # IAP TCP 포워딩 대역
  iap_range = "35.235.240.0/20"
}

resource "google_compute_network" "vpc" {
  name                    = "${var.name}-vpc"
  auto_create_subnetworks = false
  routing_mode            = "REGIONAL"
}

resource "google_compute_subnetwork" "subnets" {
  for_each = { for role, cidr in var.subnet_cidrs : role => cidr if var.enable_camera || role != "camera" }

  name                     = "${var.name}-${each.key}"
  region                   = var.region
  network                  = google_compute_network.vpc.id
  ip_cidr_range            = each.value
  private_ip_google_access = true

  # VPC Flow Logs: 비정상 외부 통신 탐지(S4)에 사용
  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = var.flow_log_sampling
    metadata             = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_router" "router" {
  name    = "${var.name}-router"
  region  = var.region
  network = google_compute_network.vpc.id
}

resource "google_compute_router_nat" "nat" {
  name                               = "${var.name}-nat"
  router                             = google_compute_router.router.name
  region                             = var.region
  nat_ip_allocate_option             = "AUTO_ONLY"
  source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"

  log_config {
    enable = true
    filter = "ERRORS_ONLY"
  }
}

# --- 인바운드 방화벽 ---

resource "google_compute_firewall" "lb_to_app" {
  name          = "${var.name}-allow-lb-to-app"
  network       = google_compute_network.vpc.id
  direction     = "INGRESS"
  source_ranges = local.lb_health_ranges
  target_tags   = ["app"]

  allow {
    protocol = "tcp"
    ports    = ["80"]
  }
}

resource "google_compute_firewall" "hc_to_ai" {
  name          = "${var.name}-allow-hc-to-ai"
  network       = google_compute_network.vpc.id
  direction     = "INGRESS"
  source_ranges = local.lb_health_ranges
  target_tags   = ["ai"]

  allow {
    protocol = "tcp"
    ports    = ["8000"]
  }
}

resource "google_compute_firewall" "internal_to_ai" {
  name        = "${var.name}-allow-internal-to-ai"
  network     = google_compute_network.vpc.id
  direction   = "INGRESS"
  source_tags = var.enable_camera ? ["app", "camera"] : ["app"]
  target_tags = ["ai"]

  allow {
    protocol = "tcp"
    ports    = ["8000"]
  }
}

moved {
  from = google_compute_firewall.app_to_camera
  to   = google_compute_firewall.app_to_camera[0]
}

resource "google_compute_firewall" "app_to_camera" {
  count       = var.enable_camera ? 1 : 0
  name        = "${var.name}-allow-app-to-camera"
  network     = google_compute_network.vpc.id
  direction   = "INGRESS"
  source_tags = ["app"]
  target_tags = ["camera"]

  allow {
    protocol = "tcp"
    ports    = ["8080", "8888", "8889"]
  }
}

moved {
  from = google_compute_firewall.hc_to_camera
  to   = google_compute_firewall.hc_to_camera[0]
}

resource "google_compute_firewall" "hc_to_camera" {
  count         = var.enable_camera ? 1 : 0
  name          = "${var.name}-allow-hc-to-camera"
  network       = google_compute_network.vpc.id
  direction     = "INGRESS"
  source_ranges = local.lb_health_ranges
  target_tags   = ["camera"]

  allow {
    protocol = "tcp"
    ports    = ["8080"]
  }
}

resource "google_compute_firewall" "rtsp_publish" {
  count         = var.enable_camera && length(var.publisher_cidrs) > 0 ? 1 : 0
  name          = "${var.name}-allow-rtsp-publish"
  network       = google_compute_network.vpc.id
  direction     = "INGRESS"
  source_ranges = var.publisher_cidrs
  target_tags   = ["camera"]

  allow {
    protocol = "tcp"
    ports    = ["8554"]
  }
}

resource "google_compute_firewall" "webrtc_media" {
  count         = var.enable_camera && length(var.webrtc_viewer_cidrs) > 0 ? 1 : 0
  name          = "${var.name}-allow-webrtc-media"
  network       = google_compute_network.vpc.id
  direction     = "INGRESS"
  source_ranges = var.webrtc_viewer_cidrs
  target_tags   = ["camera"]

  allow {
    protocol = "udp"
    ports    = ["8189"]
  }
  allow {
    protocol = "tcp"
    ports    = ["8189"]
  }
}

resource "google_compute_firewall" "iap_ssh" {
  name          = "${var.name}-allow-iap-ssh"
  network       = google_compute_network.vpc.id
  direction     = "INGRESS"
  source_ranges = [local.iap_range]
  target_tags   = var.enable_camera ? ["app", "ai", "camera"] : ["app", "ai"]

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }
}

# --- Cloud SQL 사설 IP 연결 (Private Service Access) ---

resource "google_compute_global_address" "private_services" {
  name          = "${var.name}-psa-range"
  purpose       = "VPC_PEERING"
  address_type  = "INTERNAL"
  prefix_length = 20
  network       = google_compute_network.vpc.id
}

resource "google_service_networking_connection" "private_services" {
  network                 = google_compute_network.vpc.id
  service                 = "servicenetworking.googleapis.com"
  reserved_peering_ranges = [google_compute_global_address.private_services.name]
  deletion_policy         = "ABANDON"
}
