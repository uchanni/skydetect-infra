"""Project a creation plan from stdin to the public, minimal CP4 policy input."""
import ipaddress
import json
import sys


def unknown(mask):
    if isinstance(mask, list):
        return any(unknown(item) for item in mask)
    if isinstance(mask, dict):
        return any(unknown(item) for item in mask.values())
    return mask is True


def unknown_fields(mask, fields):
    if isinstance(mask, dict):
        return any(unknown(mask.get(field)) for field in fields)
    return unknown(mask)


def template(change):
    after = change["after"]
    mask = change["after_unknown"]
    keys = ("service", "owner", "env")
    nics = after.get("network_interface")
    nic_masks = mask.get("network_interface", [])
    pending = nic_masks is True or unknown(mask.get("machine_type"))
    labels_mask = mask.get("labels", {})
    pending |= unknown_fields(labels_mask, keys)
    if isinstance(nic_masks, list):
        pending |= any(unknown_fields(m, ("access_config", "ipv6_access_config")) for m in nic_masks)
    labels = after.get("labels") or {}
    return {
        "unknown": pending,
        "machine": after.get("machine_type"),
        "labels_present": {k: bool(str(labels.get(k) or "").strip()) for k in keys},
        "external_configs": None if nics is None else [
            sum(len(n.get(k) or []) for k in ("access_config", "ipv6_access_config"))
            for n in nics
        ],
    }


def firewall(change):
    after = change["after"]
    mask = change["after_unknown"]
    keys = ("direction", "disabled", "allow", "source_ranges", "source_tags", "source_service_accounts")
    ranges = [ipaddress.ip_network(net, strict=False) for net in after.get("source_ranges") or [] if net]
    selectors = bool(after.get("source_tags") or after.get("source_service_accounts"))
    return {
        "unknown": any(unknown(mask.get(k)) or k not in after for k in keys),
        "direction": after.get("direction"),
        "disabled": after.get("disabled"),
        "source_ranges": [{"family": net.version, "prefix": net.prefixlen} for net in ranges],
        "has_source_selector": selectors,
        "allow": [{"protocol": rule.get("protocol"), "ports": rule.get("ports") or []}
                  for rule in after.get("allow") or []],
    }


def project(plan):
    result = {"templates": [], "firewalls": []}
    for resource in plan["resource_changes"]:
        change = resource["change"]
        if resource["mode"] != "managed" or change.get("after") is None:
            continue
        address = resource["address"]
        if resource["type"] == "google_compute_firewall":
            group, values = "firewalls", firewall(change)
        elif address in ('google_compute_instance_template.service["app"]',
                         'google_compute_instance_template.service["ai"]'):
            group, values = "templates", template(change)
        else:
            continue
        result[group].append({"address": address, **values})
    return result


if __name__ == "__main__":
    print(json.dumps(project(json.load(sys.stdin)), indent=2))
