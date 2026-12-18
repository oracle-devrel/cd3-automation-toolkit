# Copyright (c) 2024, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
################################
## Resource Block - Block Volume
## Create Block Volume
################################

resource "oci_core_volume" "block_volume" {
  availability_domain  = local.availability_domain
  compartment_id       = local.compartment_id
  freeform_tags        = var.freeform_tags
  defined_tags         = var.defined_tags
  display_name         = var.display_name
  is_auto_tune_enabled = var.is_auto_tune_enabled
  is_reservations_enabled = var.is_reservations_enabled
  vpus_per_gb          = var.vpus_per_gb
  kms_key_id           = var.kms_key_id
  size_in_gbs          = var.size_in_gbs
  dynamic "autotune_policies" {
    for_each = var.autotune_policies != null ? var.autotune_policies : []
    content {
      #Required
      autotune_type = autotune_policies.value.autotune_type
      #Optional
      max_vpus_per_gb = autotune_policies.value.max_vpus_per_gb
    }
  }
  dynamic "source_details" {
    for_each = var.source_details != null ? var.source_details : []
    content {
      #Required
      id   = (startswith(source_details.value.id, "ocid1.volume.oc") || startswith(source_details.value.id, "ocid1.volumebackup.oc") || startswith(source_details.value.id, "ocid1.blockvolumereplica.oc")) ? source_details.value.id : lookup(var.blockvolume_source_ocids, source_details.value.id, null)
      type = source_details.value.type
    }
  }
  dynamic "block_volume_replicas" {
    for_each = var.block_volume_replicas != null ? var.block_volume_replicas : []
    content {
      #Required
      availability_domain = block_volume_replicas.value.availability_domain
      #Optional
      display_name = block_volume_replicas.value.display_name
    }
  }
  block_volume_replicas_deletion = var.block_volume_replicas_deletion
  lifecycle {
    # ignore_changes = [freeform_tags]
  }
}

resource "oci_core_volume_attachment" "block_vol_instance_attachment" {
  for_each                            = var.attachment_details != null ? {for item in var.attachment_details:"${var.display_name}_${item.attach_to_instance}_attachment" => item }:{}
  attachment_type                     = each.value.attachment_type
  instance_id                         = each.value.attach_to_instance_ocid
  display_name                        = each.value.attachment_display_name
  device                              = each.value.device
  encryption_in_transit_type          = each.value.encryption_in_transit_type
  is_pv_encryption_in_transit_enabled = each.value.is_pv_encryption_in_transit_enabled
  is_read_only                        = each.value.is_read_only
  is_shareable                        = each.value.is_shareable
  use_chap                            = each.value.use_chap
  is_agent_auto_iscsi_login_enabled   = each.value.is_agent_auto_iscsi_login_enabled
  volume_id                           = oci_core_volume.block_volume.id

  lifecycle {
    ignore_changes = [timeouts]
  }
}

# Copyright (c) 2024, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
####################################
## Resource Block - Backup Policy
## Create Block Volume Backup Policy
####################################

locals {
  #existing_volume_id       = length(data.oci_core_volumes.all_volumes[0].volumes) > 0 ? length(regexall("ocid1.volume.oc*", data.oci_core_volumes.all_volumes[0].volumes[0].id)) > 0 ? data.oci_core_volumes.all_volumes[0].volumes[0].id : "" : ""
  policy_tf_compartment_id = var.policy_tf_compartment_id != null ? var.policy_tf_compartment_id : null
  current_policy_id        = var.block_tf_policy != null ? (lower(var.block_tf_policy) == "gold" || lower(var.block_tf_policy) == "silver" || lower(var.block_tf_policy) == "bronze" ? data.oci_core_volume_backup_policies.block_vol_backup_policy[0].volume_backup_policies.0.id : data.oci_core_volume_backup_policies.block_vol_custom_policy[0].volume_backup_policies.0.id) : ""
}

resource "oci_core_volume_backup_policy_assignment" "volume_backup_policy_assignment" {
  depends_on = [oci_core_volume.block_volume]
  count      = var.block_tf_policy != null ? 1 : 0
  asset_id   = data.oci_core_volumes.all_volumes[0].volumes[0].id
  policy_id  = local.current_policy_id
  lifecycle {
    ignore_changes = [timeouts]
  }
}