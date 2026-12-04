variable "project_id" {
  description = "본인 GCP 프로젝트 ID"
  type        = string
}

variable "region" {
  description = "리전 (서울)"
  type        = string
  default     = "asia-northeast3"
}

variable "owner" {
  description = "필수 라벨 owner 값 (소문자·숫자·하이픈)"
  type        = string
}

variable "billing_account" {
  description = "결제 계정 ID (예: 000000-000000-000000). 비우면 예산 알림을 만들지 않는다."
  type        = string
  default     = ""
}

variable "budget_amount" {
  description = "월 예산 금액"
  type        = number
  default     = 30000
}

variable "budget_currency" {
  description = "예산 통화. 결제 계정 통화와 같아야 한다."
  type        = string
  default     = "KRW"
}
