output "private_ip" {
  value = google_sql_database_instance.main.private_ip_address
}

output "instance_name" {
  value = google_sql_database_instance.main.name
}

output "db_user" {
  value = google_sql_user.app.name
}

output "secret_ids" {
  description = "시크릿 이름 → secret_id (값이 아니라 이름만)"
  value       = { for k, s in google_secret_manager_secret.s : k => s.secret_id }
}
