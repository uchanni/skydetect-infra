terraform {
  required_version = ">= 1.6"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.0, < 8.0"
    }
    random = {
      source  = "hashicorp/random"
      version = ">= 3.6, < 4.0"
    }
  }

  # 원격 state (bootstrap 이 만든 버킷). 버킷 이름은 저장소에 두지 않고 init 때 넘긴다:
  #   terraform init -backend-config="bucket=<bootstrap 출력 tfstate_bucket>"
  backend "gcs" {
    prefix = "skydetect/main"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
