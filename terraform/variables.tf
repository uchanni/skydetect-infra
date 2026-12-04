variable "project_id" {
  description = "본인 GCP 프로젝트 ID"
  type        = string
}

variable "region" {
  description = "리전 (서울)"
  type        = string
  default     = "asia-northeast3"
}

variable "name" {
  description = "자원 이름 접두어"
  type        = string
  default     = "skyd"
}

variable "owner" {
  description = "필수 라벨 owner 값"
  type        = string
}

# --- 네트워크 ---

variable "publisher_cidrs" {
  description = "RTSP 송출을 허용할 공인 IP 대역 (예: [\"203.0.113.10/32\"])"
  type        = list(string)
  default     = []
}

# --- 데이터베이스 ---

variable "db_tier" {
  type    = string
  default = "db-g1-small"
}

variable "db_availability_type" {
  description = "ZONAL 또는 REGIONAL (HA)"
  type        = string
  default     = "ZONAL"
}

# --- 저장소 ---

variable "retention_days" {
  type    = number
  default = 30
}

variable "enable_camera" {
  description = "카메라 연동용 네트워크·권한·저장소를 생성한다."
  type        = bool
  default     = false
}
