# Copyright (c) 2024, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
#################################
## Variables Block - Security
## Create ZPR Security Attribute
#################################

variable "name" {
  description = "Name of the ZPR Security Attribute"
  type        = string
  default     = null
}

variable "description" {
  description = "Description of the ZPR Security Attribute"
  type        = string
  default     = null
}
variable "security_attribute_namespace_id" {
  description = "Name or OCID of Security Attribute Namespace"
  type        = string
  default     = null
}

variable "validator_values" {
  type        = list(string)
  description = "Provide a list of allowed values to enforce an ENUM validator. Leave empty to allow any value."
}


variable "defined_tags" {
  type = map(any)
  default = { "Oracle-Tags.CreatedOn" = "$${oci.datetime}",
    "Oracle-Tags.CreatedBy" = "$${iam.principal.name}"
  }
}

variable "freeform_tags" {
  type    = map(any)
  default = {}
}

