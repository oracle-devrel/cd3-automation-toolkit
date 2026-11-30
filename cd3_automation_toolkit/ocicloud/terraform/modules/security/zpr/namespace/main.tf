resource "oci_zpr_configuration" "zpr_configuration" {
  #Required
  count          = var.zpr_configuration == "ENABLE" ? 1 : 0
  compartment_id = var.tenancy_ocid

  #Optional
  defined_tags  = var.defined_tags
  freeform_tags = var.freeform_tags
  zpr_status    = "ENABLED"
}

resource "oci_security_attribute_security_attribute_namespace" "zpr_security_attribute_namespace" {
  #Required
  compartment_id = var.compartment_id != null ? var.compartment_id : var.tenancy_ocid
  description    = var.description
  name           = var.name

  #Optional
  defined_tags  = var.defined_tags
  freeform_tags = var.freeform_tags
}

