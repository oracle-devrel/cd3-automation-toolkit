resource "oci_security_attribute_security_attribute" "zpr_security_attribute" {
  #Required
  description                     = var.description
  name                            = var.name
  security_attribute_namespace_id = var.security_attribute_namespace_id

  #Optional
  dynamic "validator" {
    for_each = length(var.validator_values) > 0 ? [1] : []
    content {
      validator_type = "ENUM"
      values         = var.validator_values
    }
  }
}