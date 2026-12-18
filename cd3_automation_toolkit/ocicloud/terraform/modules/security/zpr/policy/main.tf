resource "oci_zpr_zpr_policy" "zpr_policy" {
  #Required
  compartment_id = var.tenancy_ocid
  description    = var.description
  name           = var.name
  statements     = var.statements

  #Optional
  defined_tags  = var.defined_tags
  freeform_tags = var.freeform_tags

}
