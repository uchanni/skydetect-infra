variable "name" {
  type = string
}

variable "project_id" {
  type = string
}

variable "region" {
  type = string
}

variable "service_accounts" {
  description = "역할 → 서비스 계정 이메일 (app, ai, camera)"
  type        = map(string)
}

variable "retention_days" {
  description = "업로드 영상·산출물·클립 보존 기간(일)"
  type        = number
  default     = 30
}

variable "labels" {
  type = map(string)
}
