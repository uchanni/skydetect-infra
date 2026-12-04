variable "name" {
  type = string
}

variable "project_id" {
  type = string
}

variable "region" {
  type = string
}

variable "roles" {
  description = "VM 역할 목록 (역할마다 서비스 계정 1개)"
  type        = list(string)
  default     = ["app", "ai", "camera"]
}

variable "registry_repository" {
  description = "Artifact Registry 저장소 ID (bootstrap 에서 생성)"
  type        = string
}
