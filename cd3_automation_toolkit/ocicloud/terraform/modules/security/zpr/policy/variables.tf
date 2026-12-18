# Copyright (c) 2024, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
#################################
## Variables Block - Security
## Create ZPR Security Attribute
#################################

variable "name" {
  description = "Name of the ZPR Policy"
  type        = string
  default     = null
}

variable "description" {
  description = "Description of the ZPR Policy"
  type        = string
  default     = null
}

variable "tenancy_ocid" {
  description = "Tenancy OCID"
  type        = string
}

variable "statements" {
  description = "ZPR Policy Statements"
  type        = list(string)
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

