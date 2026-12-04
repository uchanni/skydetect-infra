output "web_bucket" {
  value = google_storage_bucket.web.name
}

output "ai_bucket" {
  value = google_storage_bucket.private["ai"].name
}

output "clips_bucket" {
  value = google_storage_bucket.private["clips"].name
}
