variable "name" {
  type = string
}

variable "region" {
  type = string
}

variable "network_id" {
  type = string
}

variable "private_services_connection" {
  description = "사설 연결이 먼저 만들어지도록 의존성으로만 사용"
  type        = string
}

variable "tier" {
  description = "머신 사양. 측정 전에는 작게 두고 필요할 때 올린다."
  type        = string
  default     = "db-g1-small"
}

variable "availability_type" {
  description = "ZONAL(단일 존) 또는 REGIONAL(HA, 자동 페일오버, 비용 약 2배)"
  type        = string
  default     = "ZONAL"

  validation {
    condition     = contains(["ZONAL", "REGIONAL"], var.availability_type)
    error_message = "ZONAL 또는 REGIONAL 만 가능합니다."
  }
}

variable "deletion_protection" {
  description = "과제 요건(destroy 후 재생성) 때문에 기본 false. 운영이라면 true."
  type        = bool
  default     = false
}

variable "reader_service_account" {
  description = "시크릿을 읽을 서비스 계정 이메일 (앱 VM)"
  type        = string
}

variable "labels" {
  type = map(string)
}
