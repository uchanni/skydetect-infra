package main

import rego.v1

machines := {
    "google_compute_instance_template.service[\"app\"]": "e2-medium",
    "google_compute_instance_template.service[\"ai\"]": "e2-standard-4",
}

deny contains "CP4-INPUT missing app/AI template" if {
    some address in object.keys(machines)
    count([t | some t in input.templates; t.address == address]) != 1
}

deny contains "CP4-INPUT missing firewall inventory" if {
    count(object.get(input, "firewalls", [])) == 0
}

deny contains "CP4-INPUT missing IAP SSH firewall" if {
    not some_iap_firewall
}

some_iap_firewall if {
    some f in input.firewalls
    f.address == "module.network.google_compute_firewall.iap_ssh"
}

deny contains sprintf("CP4-INPUT unknown fields %s", [r.address]) if {
    some group in ["templates", "firewalls"]
    some r in input[group]
    object.get(r, "unknown", true)
}

world_source(f) if {
    some net in f.source_ranges
    net.prefix == 0
}

world_source(f) if {
    count(f.source_ranges) == 0
    f.has_source_selector == false
}

ssh_port(port) if {
    to_number(port) == 22
}

ssh_port(port) if {
    bounds := split(port, "-")
    count(bounds) == 2
    to_number(bounds[0]) <= 22
    to_number(bounds[1]) >= 22
}

ssh_allowed(rule) if {
    lower(rule.protocol) == "all"
}

ssh_allowed(rule) if {
    lower(rule.protocol) in {"tcp", "6"}
    count(rule.ports) == 0
}

ssh_allowed(rule) if {
    lower(rule.protocol) in {"tcp", "6"}
    some port in rule.ports
    ssh_port(port)
}

deny contains sprintf("CP4-SSH %s", [f.address]) if {
    some f in input.firewalls
    object.get(f, "direction", null) != "EGRESS"
    object.get(f, "disabled", null) != true
    world_source(f)
    some rule in f.allow
    ssh_allowed(rule)
}

private_nics(t) if {
    is_array(t.external_configs)
    count(t.external_configs) > 0
    every count_external in t.external_configs { count_external == 0 }
}

deny contains sprintf("CP4-IP %s", [t.address]) if {
    some t in input.templates
    not private_nics(t)
}

deny contains sprintf("CP4-MACHINE %s", [t.address]) if {
    some t in input.templates
    object.get(t, "machine", null) != machines[t.address]
}

deny contains sprintf("CP4-LABEL %s %s", [t.address, key]) if {
    some t in input.templates
    some key in ["service", "owner", "env"]
    object.get(object.get(t, "labels_present", {}), key, false) != true
}
