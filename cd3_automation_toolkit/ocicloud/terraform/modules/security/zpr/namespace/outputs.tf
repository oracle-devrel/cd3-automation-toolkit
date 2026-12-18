# Copyright (c) 2024, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
################################
## Outputs Block - Security
## Create ZPR Security Attribute Namespace
################################

output "zpr_namespace_tf_id" {
  value = oci_security_attribute_security_attribute_namespace.zpr_security_attribute_namespace.id
}
