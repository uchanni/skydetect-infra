mock_provider "google" {}
mock_provider "random" {}

variables {
  project_id    = "offline-cp3"
  owner         = "student"
  image_digests = { app = "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", ai = "sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb" }
  group_sizes   = { ai = 2, app = 2 }
  autoheal      = { ai = true, app = true }
}

run "baseline" {
  command = plan
  assert {
    condition     = length(google_project_service.cp3_dns) + length(google_dns_managed_zone.cp3) + length(google_compute_firewall.cp3_allow) + length(google_compute_firewall.cp3_deny) == 0
    error_message = "Baseline must not prepare or enforce egress."
  }
}

run "prepare" {
  command = plan
  variables { cp3_prepare_egress = true }
  assert {
    condition     = length(google_dns_managed_zone.cp3) == 2 && length(google_dns_record_set.cp3_vip) == 2 && length(google_dns_record_set.cp3_wildcard) == 2 && length(google_compute_firewall.cp3_allow) == 3 && length(google_compute_firewall.cp3_deny) == 0
    error_message = "Expected both private zones and all allow paths before enforcement."
  }
}

run "app_only" {
  command = plan
  variables {
    cp3_prepare_egress = true
    cp3_deny_roles     = ["app"]
  }
  assert {
    condition     = keys(google_compute_firewall.cp3_deny) == ["app"] && google_compute_firewall.cp3_deny["app"].target_tags == toset(["app"]) && google_compute_firewall.cp3_allow["sql"].priority < google_compute_firewall.cp3_deny["app"].priority
    error_message = "Only app should receive the lower-precedence deny rule."
  }
}

run "ai_only" {
  command = plan
  variables {
    cp3_prepare_egress = true
    cp3_deny_roles     = ["ai"]
  }
  assert {
    condition     = keys(google_compute_firewall.cp3_deny) == ["ai"] && google_compute_firewall.cp3_deny["ai"].target_tags == toset(["ai"]) && google_compute_firewall.cp3_deny["ai"].log_config[0].metadata == "INCLUDE_ALL_METADATA"
    error_message = "Only AI should receive the logged deny rule."
  }
}
run "unprepared" {
  command = plan
  variables { cp3_deny_roles = ["ai"] }
  expect_failures = [google_compute_firewall.cp3_deny["ai"]]
}
