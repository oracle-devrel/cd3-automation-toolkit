# Copyright (c) 2026, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
#############################
# Data and Locals - Logging
# Optional Flowlog Capture Filter
# Resolve only named filters; direct OCIDs do not need a lookup.
#############################

locals {
  # Only named capture filters need data lookups; OCIDs pass directly to the log source.
  logging_named_capture_filters = {
    for key, log in var.vcn_flow_logs : key => {
      compartment_id = trimspace(split("@", log.capture_filter)[0])
      display_name   = trimspace(split("@", log.capture_filter)[1])
    }
    if log.capture_filter == null ? false : !startswith(log.capture_filter, "ocid1.capturefilter.")
  }
}

data "oci_core_capture_filters" "logging" {
  for_each = local.logging_named_capture_filters

  compartment_id = startswith(each.value.compartment_id, "ocid1.") ? each.value.compartment_id : (each.value.compartment_id == "root" ? var.tenancy_ocid : var.compartment_ocids[each.value.compartment_id])
  display_name   = each.value.display_name
  filter_type    = "FLOWLOG"
  state          = "AVAILABLE"

  lifecycle {
    postcondition {
      condition     = length(self.capture_filters) == 1
      error_message = "The capture filter must match exactly one available FLOWLOG filter in its specified compartment. Check its name or provide its OCID."
    }
  }
}

locals {
  logging_capture_filter_ocids = {
    for key, log in var.vcn_flow_logs : key => (
      log.capture_filter == null ? null : (
        startswith(log.capture_filter, "ocid1.capturefilter.") ? log.capture_filter : one(data.oci_core_capture_filters.logging[key].capture_filters[*].id)
      )
    )
  }
}

#############################
# Shared Lookup Inputs
# Resolve group and source compartments for all five services.
#############################

locals {
  # Inputs stay separate so each service keeps its own auto.tfvars file.
  logging_services = {
    vcn_flow_logs       = var.vcn_flow_logs
    lb_logs             = var.lb_logs
    object_storage_logs = var.object_storage_logs
    file_storage_logs   = var.file_storage_logs
    firewall_logs       = var.firewall_logs
  }

  # Resolve compartments of groups created by this configuration once.
  logging_managed_group_compartment_ocids = {
    for key, group in var.log_groups : key => (
      startswith(group.compartment_id, "ocid1.") ? group.compartment_id : (
        group.compartment_id == "root" ? var.tenancy_ocid : var.compartment_ocids[group.compartment_id]
      )
    )
  }

  # Named groups are resolved in the same compartment as their logs.
  logging_group_references = {
    for service, logs in local.logging_services : service => {
      for key, log in logs : key => {
        name           = trimspace(log.log_group_id)
        compartment_id = log.compartment_id
      }
    }
  }
  logging_group_compartment_ocids = {
    for service, references in local.logging_group_references : service => {
      for key, reference in references : key => (
        reference.compartment_id == null ? null : (
          startswith(reference.compartment_id, "ocid1.") ? reference.compartment_id : (
            reference.compartment_id == "root" ? var.tenancy_ocid : var.compartment_ocids[reference.compartment_id]
          )
        )
      )
    }
  }

  # Match a managed group by both its display name and its compartment.
  logging_named_group_keys = {
    for service, references in local.logging_group_references : service => {
      for key, reference in references : key => one([
        for group_key, group in var.log_groups : group_key
        if group.display_name == reference.name && local.logging_managed_group_compartment_ocids[group_key] == local.logging_group_compartment_ocids[service][key]
      ])
    }
  }
  # Names must match a group in this log's compartment; do not resolve keys across compartments.
  logging_local_group_keys = local.logging_named_group_keys

  # Source Compartment Name identifies the actual resource that emits the log.
  logging_source_compartments = {
    for service, logs in local.logging_services : service => {
      for key, log in logs : key => log.source_compartment_id != null ? log.source_compartment_id : log.compartment_id
    }
  }
  logging_source_compartment_ocids = {
    for service, compartments in local.logging_source_compartments : service => {
      for key, compartment in compartments : key => (
        compartment == null ? null : (
          startswith(compartment, "ocid1.") ? compartment : (
            compartment == "root" ? var.tenancy_ocid : var.compartment_ocids[compartment]
          )
        )
      )
    }
  }

  # Only resource names need data lookups; supplied OCIDs pass through unchanged.
  logging_vcn_named_sources = {
    for key, log in var.vcn_flow_logs : key => log
    if !startswith(log.resource, "ocid1.") && log.vcn_id == null
  }
  logging_vcn_subnet_sources = {
    for key, log in var.vcn_flow_logs : key => log if log.vcn_id != null
  }
  logging_lb_named_sources = {
    for key, log in var.lb_logs : key => log if !startswith(log.resource, "ocid1.")
  }
  logging_firewall_named_sources = {
    for key, log in var.firewall_logs : key => log if !startswith(log.resource, "ocid1.")
  }
  logging_mount_target_sources = {
    for key, log in var.file_storage_logs : key => log if !startswith(log.resource, "ocid1.")
  }
}

#############################
# Service Source Lookups
# VCN/subnet, load balancer, firewall and File Storage resource names.
#############################

data "oci_core_vcns" "logging_subnet_vcns" {
  for_each = {
    for key, log in local.logging_vcn_subnet_sources : key => log
    if !startswith(log.vcn_id, "ocid1.")
  }
  compartment_id = local.logging_source_compartment_ocids.vcn_flow_logs[each.key]
  display_name   = each.value.vcn_id
}

locals {
  logging_subnet_vcn_ocids = {
    for key, log in local.logging_vcn_subnet_sources :
    key => startswith(log.vcn_id, "ocid1.") ? log.vcn_id : one(data.oci_core_vcns.logging_subnet_vcns[key].virtual_networks[*].id)
  }
}

data "oci_core_subnets" "logging_vcn_subnets" {
  for_each       = local.logging_vcn_subnet_sources
  compartment_id = local.logging_source_compartment_ocids.vcn_flow_logs[each.key]
  vcn_id         = local.logging_subnet_vcn_ocids[each.key]
  display_name   = startswith(each.value.resource, "ocid1.") ? null : each.value.resource
  state          = "AVAILABLE"

  lifecycle {
    precondition {
      condition     = local.logging_subnet_vcn_ocids[each.key] != null
      error_message = "The VCN must match exactly one resource in Source Compartment Name. Check the VCN name or provide its OCID."
    }
    precondition {
      condition     = lower(each.value.resource) != "all"
      error_message = "Specify a subnet name or OCID within the selected VCN; the all-subnets shortcut is not supported."
    }
    postcondition {
      condition = length([
        for subnet in self.subnets : subnet
        if subnet.display_name == each.value.resource || subnet.id == each.value.resource
      ]) == 1
      error_message = "The subnet must match exactly one resource in the selected VCN and Source Compartment Name. Check its name or provide its OCID."
    }
  }
}

data "oci_core_subnets" "logging" {
  for_each = {
    for key, log in local.logging_vcn_named_sources : key => log
    if log.service == "flowlogs" && contains(["all", "subnet"], log.category)
  }
  compartment_id = local.logging_source_compartment_ocids.vcn_flow_logs[each.key]
  display_name   = each.value.resource
}

data "oci_core_vcns" "logging" {
  for_each = {
    for key, log in local.logging_vcn_named_sources : key => log
    if log.service == "flowlogs" && log.category == "vcn"
  }
  compartment_id = local.logging_source_compartment_ocids.vcn_flow_logs[each.key]
  display_name   = each.value.resource
}

data "oci_load_balancer_load_balancers" "logging" {
  for_each       = local.logging_lb_named_sources
  compartment_id = local.logging_source_compartment_ocids.lb_logs[each.key]
  display_name   = each.value.resource
}

data "oci_network_firewall_network_firewalls" "logging" {
  for_each       = local.logging_firewall_named_sources
  compartment_id = local.logging_source_compartment_ocids.firewall_logs[each.key]
  display_name   = each.value.resource
}

data "oci_identity_availability_domains" "logging" {
  count          = length(local.logging_mount_target_sources) > 0 ? 1 : 0
  compartment_id = var.tenancy_ocid
}

locals {
  logging_mount_target_requests = {
    for request in flatten([
      for key, log in local.logging_mount_target_sources : [
        for ad in data.oci_identity_availability_domains.logging[0].availability_domains : {
          key                 = jsonencode([key, ad.name])
          log_key             = key
          availability_domain = ad.name
          display_name        = log.resource
        }
      ]
    ]) : request.key => request
  }
}

data "oci_file_storage_mount_targets" "logging" {
  for_each            = local.logging_mount_target_requests
  availability_domain = each.value.availability_domain
  compartment_id      = local.logging_source_compartment_ocids.file_storage_logs[each.value.log_key]
  display_name        = each.value.display_name
}

locals {
  logging_vcn_subnet_resources = {
    for key, log in local.logging_vcn_subnet_sources : key => one([
      for subnet in data.oci_core_subnets.logging_vcn_subnets[key].subnets : subnet.id
      if subnet.display_name == log.resource || subnet.id == log.resource
    ])
  }
  logging_mount_target_candidates = {
    for key, log in local.logging_mount_target_sources : key => flatten([
      for request_key, request in local.logging_mount_target_requests :
      data.oci_file_storage_mount_targets.logging[request_key].mount_targets[*].id if request.log_key == key
    ])
  }
}

#############################
# Existing Log Group Lookups
# Skip lookup when an OCID or a group from this configuration is available.
#############################

data "oci_logging_log_groups" "vcn_flow_logs" {
  for_each = {
    for key, log in var.vcn_flow_logs : key => log
    if !startswith(log.log_group_id, "ocid1.loggroup.") && local.logging_local_group_keys.vcn_flow_logs[key] == null
  }
  compartment_id = local.logging_group_compartment_ocids.vcn_flow_logs[each.key]
  display_name   = local.logging_group_references.vcn_flow_logs[each.key].name

  lifecycle {
    postcondition {
      condition     = length(self.log_groups) == 1
      error_message = "Log Group Name must resolve to exactly one existing group in the selected group compartment, or use its OCID."
    }
  }
}

data "oci_logging_log_groups" "lb_logs" {
  for_each = {
    for key, log in var.lb_logs : key => log
    if !startswith(log.log_group_id, "ocid1.loggroup.") && local.logging_local_group_keys.lb_logs[key] == null
  }
  compartment_id = local.logging_group_compartment_ocids.lb_logs[each.key]
  display_name   = local.logging_group_references.lb_logs[each.key].name

  lifecycle {
    postcondition {
      condition     = length(self.log_groups) == 1
      error_message = "Log Group Name must resolve to exactly one existing group in the selected group compartment, or use its OCID."
    }
  }
}

data "oci_logging_log_groups" "object_storage_logs" {
  for_each = {
    for key, log in var.object_storage_logs : key => log
    if !startswith(log.log_group_id, "ocid1.loggroup.") && local.logging_local_group_keys.object_storage_logs[key] == null
  }
  compartment_id = local.logging_group_compartment_ocids.object_storage_logs[each.key]
  display_name   = local.logging_group_references.object_storage_logs[each.key].name

  lifecycle {
    postcondition {
      condition     = length(self.log_groups) == 1
      error_message = "Log Group Name must resolve to exactly one existing group in the selected group compartment, or use its OCID."
    }
  }
}

data "oci_logging_log_groups" "file_storage_logs" {
  for_each = {
    for key, log in var.file_storage_logs : key => log
    if !startswith(log.log_group_id, "ocid1.loggroup.") && local.logging_local_group_keys.file_storage_logs[key] == null
  }
  compartment_id = local.logging_group_compartment_ocids.file_storage_logs[each.key]
  display_name   = local.logging_group_references.file_storage_logs[each.key].name

  lifecycle {
    postcondition {
      condition     = length(self.log_groups) == 1
      error_message = "Log Group Name must resolve to exactly one existing group in the selected group compartment, or use its OCID."
    }
  }
}

data "oci_logging_log_groups" "firewall_logs" {
  for_each = {
    for key, log in var.firewall_logs : key => log
    if !startswith(log.log_group_id, "ocid1.loggroup.") && local.logging_local_group_keys.firewall_logs[key] == null
  }
  compartment_id = local.logging_group_compartment_ocids.firewall_logs[each.key]
  display_name   = local.logging_group_references.firewall_logs[each.key].name

  lifecycle {
    postcondition {
      condition     = length(self.log_groups) == 1
      error_message = "Log Group Name must resolve to exactly one existing group in the selected group compartment, or use its OCID."
    }
  }
}

#############################
# Resolved Values for Module Calls
# Select supplied OCIDs, newly created groups or existing-resource lookups.
#############################

locals {
  logging_vcn_log_group_ocids = {
    for key, log in var.vcn_flow_logs : key => (
      startswith(log.log_group_id, "ocid1.loggroup.") ? log.log_group_id : (
        local.logging_local_group_keys.vcn_flow_logs[key] != null ?
        module.log-groups[local.logging_local_group_keys.vcn_flow_logs[key]].log_group_tf_id :
        one(data.oci_logging_log_groups.vcn_flow_logs[key].log_groups[*].id)
      )
    )
  }
  logging_lb_log_group_ocids = {
    for key, log in var.lb_logs : key => (
      startswith(log.log_group_id, "ocid1.loggroup.") ? log.log_group_id : (
        local.logging_local_group_keys.lb_logs[key] != null ?
        module.log-groups[local.logging_local_group_keys.lb_logs[key]].log_group_tf_id :
        one(data.oci_logging_log_groups.lb_logs[key].log_groups[*].id)
      )
    )
  }
  logging_object_storage_log_group_ocids = {
    for key, log in var.object_storage_logs : key => (
      startswith(log.log_group_id, "ocid1.loggroup.") ? log.log_group_id : (
        local.logging_local_group_keys.object_storage_logs[key] != null ?
        module.log-groups[local.logging_local_group_keys.object_storage_logs[key]].log_group_tf_id :
        one(data.oci_logging_log_groups.object_storage_logs[key].log_groups[*].id)
      )
    )
  }
  logging_file_storage_log_group_ocids = {
    for key, log in var.file_storage_logs : key => (
      startswith(log.log_group_id, "ocid1.loggroup.") ? log.log_group_id : (
        local.logging_local_group_keys.file_storage_logs[key] != null ?
        module.log-groups[local.logging_local_group_keys.file_storage_logs[key]].log_group_tf_id :
        one(data.oci_logging_log_groups.file_storage_logs[key].log_groups[*].id)
      )
    )
  }
  logging_firewall_log_group_ocids = {
    for key, log in var.firewall_logs : key => (
      startswith(log.log_group_id, "ocid1.loggroup.") ? log.log_group_id : (
        local.logging_local_group_keys.firewall_logs[key] != null ?
        module.log-groups[local.logging_local_group_keys.firewall_logs[key]].log_group_tf_id :
        one(data.oci_logging_log_groups.firewall_logs[key].log_groups[*].id)
      )
    )
  }

  # Flow logs accept a subnet within a VCN, a direct resource OCID, or a resource name.
  logging_vcn_source_ocids = {
    for key, log in var.vcn_flow_logs : key => (
      log.vcn_id != null ? local.logging_vcn_subnet_resources[key] : (
        startswith(log.resource, "ocid1.") ? log.resource : (
          log.category == "vcn" ? one(data.oci_core_vcns.logging[key].virtual_networks[*].id) :
          one(data.oci_core_subnets.logging[key].subnets[*].id)
        )
      )
    )
  }
  logging_lb_source_ocids = {
    for key, log in var.lb_logs : key => (
      startswith(log.resource, "ocid1.") ? log.resource : one(data.oci_load_balancer_load_balancers.logging[key].load_balancers[*].id)
    )
  }
  logging_file_storage_source_ocids = {
    for key, log in var.file_storage_logs : key => (
      startswith(log.resource, "ocid1.") ? log.resource : one(local.logging_mount_target_candidates[key])
    )
  }
  logging_firewall_source_ocids = {
    for key, log in var.firewall_logs : key => (
      startswith(log.resource, "ocid1.") ? log.resource : one(flatten([
        for collection in data.oci_network_firewall_network_firewalls.logging[key].network_firewall_collection : collection.items[*].id
      ]))
    )
  }

  # Keep other source parameters and add the capture filter only when supplied.
  logging_vcn_source_parameters = {
    for key, log in var.vcn_flow_logs : key => (
      local.logging_capture_filter_ocids[key] == null ? log.source_parameters : merge(
        log.source_parameters == null ? {} : log.source_parameters,
        { capture_filter = local.logging_capture_filter_ocids[key] }
      )
    )
  }
}

# Compartment Name sets the log configuration compartment. Source Compartment Name
# is resolved separately above and is used only for source-resource discovery.
locals {
  logging_log_compartment_ocids = {
    for service, logs in local.logging_services : service => {
      for key, log in logs : key => (
        log.compartment_id == null ? null : (
          startswith(log.compartment_id, "ocid1.") ? log.compartment_id : (
            log.compartment_id == "root" ? var.tenancy_ocid : var.compartment_ocids[log.compartment_id]
          )
        )
      )
    }
  }
}

# Existing group OCIDs must belong to the same compartment as their logs.
# Read each distinct group once, even when several service rows reference it.
data "oci_logging_log_group" "logging_existing_groups" {
  for_each = toset(flatten([
    for service, logs in local.logging_services : [
      for key, log in logs : log.log_group_id
      if startswith(log.log_group_id, "ocid1.loggroup.")
    ]
  ]))
  log_group_id = each.key

  lifecycle {
    postcondition {
      condition = alltrue(flatten([
        for service, logs in local.logging_services : [
          for key, log in logs : (
            local.logging_log_compartment_ocids[service][key] == null ||
            local.logging_log_compartment_ocids[service][key] == self.compartment_id
          ) if log.log_group_id == each.key
        ]
      ]))
      error_message = "The referenced log group must belong to Compartment Name. Logs and their log group must use the same compartment."
    }
  }
}

#############################
# Module Block - Logging
# Create Log Groups and Logs
#############################

module "log-groups" {
  source   = "./modules/managementservices/log-group"
  for_each = var.log_groups

  #Required
  compartment_id = local.logging_managed_group_compartment_ocids[each.key]
  display_name   = each.value.display_name

  #Optional
  description   = each.value.description
  defined_tags  = each.value.defined_tags
  freeform_tags = each.value.freeform_tags
}

module "vcn-flow-logs" {
  depends_on = [data.oci_logging_log_group.logging_existing_groups]
  source   = "./modules/managementservices/log"
  for_each = var.vcn_flow_logs

  #Required
  display_name      = each.value.display_name
  log_group_id      = local.logging_vcn_log_group_ocids[each.key]
  log_type          = each.value.log_type
  source_category   = each.value.category
  source_resource   = local.logging_vcn_source_ocids[each.key]
  source_service    = each.value.service
  source_type       = each.value.source_type
  source_parameters = local.logging_vcn_source_parameters[each.key]

  #Optional
  compartment_id         = local.logging_log_compartment_ocids.vcn_flow_logs[each.key]
  log_is_enabled         = each.value.is_enabled
  log_retention_duration = each.value.retention_duration
  defined_tags           = each.value.defined_tags
  freeform_tags          = each.value.freeform_tags
}

module "lb-logs" {
  depends_on = [data.oci_logging_log_group.logging_existing_groups]
  source   = "./modules/managementservices/log"
  for_each = var.lb_logs

  #Required
  display_name      = each.value.display_name
  log_group_id      = local.logging_lb_log_group_ocids[each.key]
  log_type          = each.value.log_type
  source_category   = each.value.category
  source_resource   = local.logging_lb_source_ocids[each.key]
  source_service    = each.value.service
  source_type       = each.value.source_type
  source_parameters = each.value.source_parameters

  #Optional
  compartment_id         = local.logging_log_compartment_ocids.lb_logs[each.key]
  log_is_enabled         = each.value.is_enabled
  log_retention_duration = each.value.retention_duration
  defined_tags           = each.value.defined_tags
  freeform_tags          = each.value.freeform_tags
}

module "object-storage-logs" {
  depends_on = [data.oci_logging_log_group.logging_existing_groups]
  source   = "./modules/managementservices/log"
  for_each = var.object_storage_logs

  #Required
  display_name      = each.value.display_name
  log_group_id      = local.logging_object_storage_log_group_ocids[each.key]
  log_type          = each.value.log_type
  source_category   = each.value.category
  source_resource   = each.value.resource
  source_service    = each.value.service
  source_type       = each.value.source_type
  source_parameters = each.value.source_parameters

  #Optional
  compartment_id         = local.logging_log_compartment_ocids.object_storage_logs[each.key]
  log_is_enabled         = each.value.is_enabled
  log_retention_duration = each.value.retention_duration
  defined_tags           = each.value.defined_tags
  freeform_tags          = each.value.freeform_tags
}

module "file-storage-logs" {
  depends_on = [data.oci_logging_log_group.logging_existing_groups]
  source   = "./modules/managementservices/log"
  for_each = var.file_storage_logs

  #Required
  display_name      = each.value.display_name
  log_group_id      = local.logging_file_storage_log_group_ocids[each.key]
  log_type          = each.value.log_type
  source_category   = each.value.category
  source_resource   = local.logging_file_storage_source_ocids[each.key]
  source_service    = each.value.service
  source_type       = each.value.source_type
  source_parameters = each.value.source_parameters

  #Optional
  compartment_id         = local.logging_log_compartment_ocids.file_storage_logs[each.key]
  log_is_enabled         = each.value.is_enabled
  log_retention_duration = each.value.retention_duration
  defined_tags           = each.value.defined_tags
  freeform_tags          = each.value.freeform_tags
}

module "firewall-logs" {
  depends_on = [data.oci_logging_log_group.logging_existing_groups]
  source   = "./modules/managementservices/log"
  for_each = var.firewall_logs

  #Required
  display_name      = each.value.display_name
  log_group_id      = local.logging_firewall_log_group_ocids[each.key]
  log_type          = each.value.log_type
  source_category   = each.value.category
  source_resource   = local.logging_firewall_source_ocids[each.key]
  source_service    = each.value.service
  source_type       = each.value.source_type
  source_parameters = each.value.source_parameters

  #Optional
  compartment_id         = local.logging_log_compartment_ocids.firewall_logs[each.key]
  log_is_enabled         = each.value.is_enabled
  log_retention_duration = each.value.retention_duration
  defined_tags           = each.value.defined_tags
  freeform_tags          = each.value.freeform_tags
}

