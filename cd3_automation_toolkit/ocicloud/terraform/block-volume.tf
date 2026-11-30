# Copyright (c) 2024, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
############################
# Module Block - BlockVolume
# Create BlockVolume and Block Volume Backup Policy
############################
/*
data "oci_core_instances" "instance" {
  depends_on = [module.instances]
  for_each       = var.blockvolumes != null ? var.blockvolumes : {}
  compartment_id = each.value.compartment_id != null ? (length(regexall("ocid1.compartment.oc*", each.value.compartment_id)) > 0 ? each.value.compartment_id : var.compartment_ocids[each.value.compartment_id]) : null
  display_name   =  one(each.value.attach_to_instance)
  state = "RUNNING"
}
*/
locals {
  block_volume_attachment_details = {
    for volume_name, volume in(var.blockvolumes != null ? var.blockvolumes : {}) :
    volume_name => volume.attachment_details == null ? null : [
      for attachment in volume.attachment_details : merge(attachment, {
        attach_to_instance_ocid = startswith(attachment.attach_to_instance, "ocid1.instance.") ? attachment.attach_to_instance : merge(module.instances.*...)[attachment.attach_to_instance]["instance_tf_id"]
      })
    ]
  }
  block_volume_instance_ocids = {
    for volume_name, attachments in local.block_volume_attachment_details :
    volume_name => attachments == null ? [] : [for attachment in attachments : attachment.attach_to_instance]
  }
}


module "block-volumes" {
  source             = "./modules/storage/block-volume"
  for_each           = var.blockvolumes != null ? var.blockvolumes : {}
  availability_domain            = each.value.availability_domain != "" && each.value.availability_domain != null ? data.oci_identity_availability_domains.availability_domains.availability_domains[each.value.availability_domain].name : null
  compartment_id                 = each.value.compartment_id != null ? (length(regexall("ocid1.compartment.oc*", each.value.compartment_id)) > 0 ? each.value.compartment_id : var.compartment_ocids[each.value.compartment_id]) : null
  vpus_per_gb                    = each.value.vpus_per_gb != null ? each.value.vpus_per_gb : null
  defined_tags                   = each.value.defined_tags
  display_name                   = each.value.display_name
  freeform_tags                  = each.value.freeform_tags
  is_auto_tune_enabled           = each.value.is_auto_tune_enabled
  kms_key_id                     = each.value.kms_key_id
  size_in_gbs                    = each.value.size_in_gbs != null ? each.value.size_in_gbs : null
  block_tf_policy                = each.value.backup_policy != null ? each.value.backup_policy : null
  policy_tf_compartment_id       = each.value.policy_compartment_id != null ? (length(regexall("ocid1.compartment.oc*", each.value.policy_compartment_id)) > 0 ? each.value.policy_compartment_id : var.compartment_ocids[each.value.policy_compartment_id]) : null
  autotune_policies              = each.value.autotune_policies
  source_details                 = each.value.source_details
  block_volume_replicas          = each.value.block_volume_replicas
  block_volume_replicas_deletion = each.value.block_volume_replicas_deletion
  is_reservations_enabled        = each.value.is_reservations_enabled != null ? each.value.is_reservations_enabled : null
  attachment_details             = local.block_volume_attachment_details[each.key]
  blockvolume_source_ocids            = var.blockvolume_source_ocids
}