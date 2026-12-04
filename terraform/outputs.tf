output "network_id" {
  value = module.network.network_id
}

output "service_accounts" {
  value = module.iam.emails
}

output "db_private_ip" {
  value = module.database.private_ip
}

output "secret_ids" {
  description = "시크릿 이름(값 아님)"
  value       = module.database.secret_ids
}

output "buckets" {
  value = {
    web   = module.storage.web_bucket
    ai    = module.storage.ai_bucket
    clips = module.storage.clips_bucket
  }
}
