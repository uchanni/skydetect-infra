output "tfstate_bucket" {
  description = "본 스택 backend 설정에 넣을 state 버킷 이름"
  value       = google_storage_bucket.tfstate.name
}

output "image_repository" {
  description = "이미지 경로 접두어"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}
