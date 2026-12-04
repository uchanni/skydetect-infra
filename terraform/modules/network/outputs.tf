output "network_id" {
  value = google_compute_network.vpc.id
}

output "network_self_link" {
  value = google_compute_network.vpc.self_link
}

output "subnet_ids" {
  description = "역할 → 서브넷 id"
  value       = { for k, s in google_compute_subnetwork.subnets : k => s.id }
}

output "private_services_connection" {
  description = "Cloud SQL 이 기다려야 하는 사설 연결"
  value       = google_service_networking_connection.private_services.id
}
