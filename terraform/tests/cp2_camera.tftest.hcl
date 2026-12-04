# Offline resource inventories only. All providers are mocked and all runs use plan.
mock_provider "google" {}
mock_provider "random" {}

variables {
  project_id    = "offline-cp2-example"
  owner         = "student"
  image_digests = { app = "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", ai = "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb" }
  group_sizes   = { app = 2, ai = 1 }
  autoheal      = { app = true, ai = false }
}

run "p1_default" {
  command = plan
  assert {
    condition     = !contains(keys(module.network.subnet_ids), "camera") && !contains(keys(module.iam.emails), "camera") && module.storage.clips_bucket == null
    error_message = "Camera subnet, account and clips bucket must be absent by default."
  }
}

run "p2_local" {
  command = plan
  variables {
    ai_storage = "local"
  }
}

run "p3_dual" {
  command = plan
  variables {
    group_sizes = { app = 2, ai = 2 }
    autoheal    = { app = true, ai = true }
  }
}

run "camera_off_with_publisher" {
  command = plan
  variables {
    publisher_cidrs = ["192.0.2.1/32"]
  }
}

run "camera_on_with_publisher" {
  command = plan
  variables {
    enable_camera   = true
    publisher_cidrs = ["192.0.2.1/32"]
  }
  assert {
    condition     = contains(keys(module.network.subnet_ids), "camera") && contains(keys(module.iam.emails), "camera")
    error_message = "Opt-in camera network and identity must be present."
  }
}
