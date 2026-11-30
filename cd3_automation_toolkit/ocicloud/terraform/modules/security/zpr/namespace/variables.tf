# Copyright (c) 2024, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
#################################
## Variables Block - Security
## Create ZPR Security Attribute Namespace
#################################

variable "zpr_configuration" {
  description = "ENABLE ZPR in tenancy"
  type        = string
  default     = null
}

variable "compartment_id" {
  description = "Compartment OCID"
  type        = string
}

variable "tenancy_ocid" {
  description = "Tenancy OCID"
  type        = string
}

variable "name" {
  description = "Name of the ZPR Security Attribute Namespace"
  type        = string
  default     = null
}

variable "description" {
  description = "Description of the ZPR Security Attribute Namespace"
  type        = string
  default     = null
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
