variable "name" {
  description = "자원 이름 접두어"
  type        = string
}

variable "region" {
  type = string
}

variable "subnet_cidrs" {
  description = "역할별 서브넷 CIDR"
  type        = map(string)
  default = {
    app    = "10.10.1.0/24"
    ai     = "10.10.2.0/24"
    camera = "10.10.3.0/24"
  }
}

variable "flow_log_sampling" {
  description = "VPC Flow Logs 샘플링 비율 (0~1). 높을수록 로그 비용 증가"
  type        = number
  default     = 0.5
}

variable "publisher_cidrs" {
  description = "RTSP 송출을 허용할 공인 IP 대역 (예: 현장 노트북 /32). 비우면 RTSP 포트를 열지 않는다."
  type        = list(string)
  default     = []
}

variable "webrtc_viewer_cidrs" {
  description = "WebRTC 미디어(8189)를 허용할 대역. 관제 기관 대역을 알면 좁힌다."
  type        = list(string)
  default     = []
}

variable "enable_camera" {
  description = "카메라 연동용 네트워크·권한·저장소를 생성한다."
  type        = bool
  default     = false
}
