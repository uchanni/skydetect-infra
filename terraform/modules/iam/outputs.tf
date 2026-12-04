output "emails" {
  description = "역할 → 서비스 계정 이메일"
  value       = { for k, sa in google_service_account.role : k => sa.email }
}
