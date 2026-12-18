module "zpr-namespaces" {
  source   = "./modules/security/zpr/namespace"
  for_each = (var.zpr_namespaces != null || var.zpr_namespaces != {}) ? var.zpr_namespaces : {}

  #Required
  zpr_configuration = each.value.zpr_configuration
  tenancy_ocid      = var.tenancy_ocid
  compartment_id    = each.value.compartment_id != null ? (length(regexall("ocid1.compartment.oc*", each.value.compartment_id)) > 0 ? each.value.compartment_id : var.compartment_ocids[each.value.compartment_id]) : null
  description       = each.value.description != "" ? each.value.description : each.value.name
  name              = each.value.name

  #Optional
  defined_tags  = each.value.defined_tags
  freeform_tags = each.value.freeform_tags

}

module "zpr-attributes" {
  source   = "./modules/security/zpr/attribute"
  for_each = (var.zpr_attributes != null || var.zpr_attributes != {}) ? var.zpr_attributes : {}

  #Required
  security_attribute_namespace_id = length(regexall("ocid1.sanamespace.oc*", each.value.security_attribute_namespace_id)) > 0 ? each.value.security_attribute_namespace_id : merge(module.zpr-namespaces.*...)[each.value.security_attribute_namespace_id]["zpr_namespace_tf_id"]
  description                     = each.value.description != "" ? each.value.description : each.value.name
  name                            = each.value.name

  validator_values = each.value.validator_values
}

module "zpr-policies" {
  source   = "./modules/security/zpr/policy"
  for_each = (var.zpr_policies != null || var.zpr_policies != {}) ? var.zpr_policies : {}

  #Required
  tenancy_ocid = var.tenancy_ocid
  description  = each.value.description != "" ? each.value.description : each.value.name
  name         = each.value.name
  statements   = each.value.statements

  #Optional
  defined_tags  = each.value.defined_tags
  freeform_tags = each.value.freeform_tags

}

