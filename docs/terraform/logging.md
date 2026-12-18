# auto.tfvars syntax for Logging Module
These are the syntax and sample format for providing inputs to the modules via <b>*.auto.tfvars</b> files.
<b>"key"</b> must be unique to every resource that is created.
Comments preceed with <b>##</b>.

## Log Groups

## 1.Log Groups

- <b>Syntax</b>
  
```
    log_groups = {
        ## key - Is a unique value to reference the resources respectively
        key = {
            # Required
            compartment_id = string
            display_name   = string
    
            # Optional
            description    = string
            defined_tags   = map
            freeform_tags  = map
          }
    }
```

- <b>Example</b>
```
# Copyright (c) 2026, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
############################
# Logging
# Log Groups - tfvars
# Allowed Values:
# compartment_id can be a compartment OCID or a compartment hierarchy name delimited by double hyphens "--"
# Example: compartment_id = "ocid1.compartment.oc1..<<compartment id>>" or compartment_id = "AppDev--Prod" where "AppDev" is the parent of "Prod"
# Log groups and their logs must be in the same compartment
# Sample import command for a Log Group:
# terraform import "module.log-groups[\"<<log group terraform variable name>>\"].oci_logging_log_group.log_group" <<log group ocid>>
############################

log_groups = {
  "cislz-logs-group" = {
    compartment_id = "cislz-security-cmp"
    display_name   = "cislz-logs-group"
    
  }
  ##Add New Log Groups for phoenix here##
}
```

## 2.VCN Flow Logs

- <b>Syntax</b>
  
```
    vcn_flow_logs = {
        ## key - Is a unique value to reference the resources respectively
        key = {
            compartment_id           = string
	        source_compartment_id.   = string
            display_name             = string
            log_group_id             = string
            log_type                 = string
    
            category                 = string
            resource                 = string
            service                  = string
            source_type              = string
            is_enabled               = bool
            retention_duration       = number
            defined_tags             = map
            freeform_tags            = map
        }
    
    }

```

- <b>Example</b>
```
# Copyright (c) 2026, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
############################
# Logging
# Allowed Values:
# compartment_id and source_compartment_id can be compartment OCIDs or compartment hierarchy names delimited by double hyphens "--"
# Example: compartment_id = "ocid1.compartment.oc1..<<compartment id>>" or compartment_id = "AppDev--Prod" where "AppDev" is the parent of "Prod"
# compartment_id identifies the log compartment; the log group must be in the same compartment
# source_compartment_id scopes source name lookup; if omitted or null, compartment_id is used
# Sample import command for a Service Log:
# terraform import "module.vcn-flow-logs[\"<<log terraform variable name>>\"].oci_logging_log.log" "logGroupId/<<log group ocid>>/logId/<<log ocid>>"
############################

vcn_flow_logs = {
  "flowlogs_subnets-flow-log" = {
    compartment_id           = "ToolkitTest"
    source_compartment_id    = "ToolkitTest"
    display_name             = "subnets-flow-log"
    log_group_id             = "cislz-logs-group"
    log_type                 = "SERVICE"
    category                 = "all"
    resource                 = "ocid1.subnet.oc1.phx.aaaaaaaa2gtu44yt4y2l3kwckebbjxgdfqfwfnitolnza"
    service                  = "flowlogs"
    source_type              = "OCISERVICE"
    is_enabled               = true
    retention_duration       = 30
    defined_tags = {
      "Oracle-Tags.CreatedOn" = "2021-07-16T06:29:18.060Z",
      "Oracle-Tags.CreatedBy" = "oracleidentitycloudservice/abc@oracle.com",
    }
  }    
```

## 3.Load Balancer Logs

- <b>Syntax</b>
  
```
    lb_logs = {
        ## key - Is a unique value to reference the resources respectively
        key = {
            compartment_id           = string
	        source_compartment_id.   = string
            display_name             = string
            log_group_id             = string
            log_type                 = string
    
            category                 = string
            resource                 = string
            service                  = string
            source_type              = string
            is_enabled               = bool
            retention_duration       = number
            defined_tags             = map
            freeform_tags            = map
        }
    
    }

```

- <b>Example</b>
```
# Copyright (c) 2026, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
############################
# Logging
# Allowed Values:
# compartment_id and source_compartment_id can be compartment OCIDs or compartment hierarchy names delimited by double hyphens "--"
# Example: compartment_id = "ocid1.compartment.oc1..<<compartment id>>" or compartment_id = "AppDev--Prod" where "AppDev" is the parent of "Prod"
# compartment_id identifies the log compartment; the log group must be in the same compartment
# source_compartment_id scopes source name lookup; if omitted or null, compartment_id is used
# Sample import command for a Service Log:
# terraform import "module.lb-logs[\"<<log terraform variable name>>\"].oci_logging_log.log" "logGroupId/<<log group ocid>>/logId/<<log ocid>>"
############################

lb_logs = {
  "loadbalancer_lb1-error-log" = {
    compartment_id           = "ToolkitTest"
    source_compartment_id    = "ToolkitTest"
    display_name             = "lb1-error-log"
    log_group_id             = "cislz-logs-group"
    log_type                 = "SERVICE"
    category                 = "error"
    resource                 = "ocid1.loadbalancer.phx.aaaaaaaa2gtu44yt4y2bjxgdfqfwfnitolnza"
    service                  = "loadbalancer"
    source_type              = "OCISERVICE"
    is_enabled               = true
    retention_duration       = 30
    defined_tags = {
      "Oracle-Tags.CreatedOn" = "2021-07-16T06:29:18.060Z",
      "Oracle-Tags.CreatedBy" = "oracleidentitycloudservice/abc@oracle.com",
    }
  }    
```

## 4.Object Storage Logs

- <b>Syntax</b>
  
```
    object_storage_logs = {
        ## key - Is a unique value to reference the resources respectively
        key = {
            compartment_id           = string
	        source_compartment_id.   = string
            display_name             = string
            log_group_id             = string
            log_type                 = string
    
            category                 = string
            resource                 = string
            service                  = string
            source_type              = string
            is_enabled               = bool
            retention_duration       = number
            defined_tags             = map
            freeform_tags            = map
        }
    
    }

```

- <b>Example</b>
```
# Copyright (c) 2026, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
############################
# Logging
# Allowed Values:
# compartment_id and source_compartment_id can be compartment OCIDs or compartment hierarchy names delimited by double hyphens "--"
# Example: compartment_id = "ocid1.compartment.oc1..<<compartment id>>" or compartment_id = "AppDev--Prod" where "AppDev" is the parent of "Prod"
# compartment_id identifies the log compartment; the log group must be in the same compartment
# source_compartment_id scopes source name lookup; if omitted or null, compartment_id is used
# Sample import command for a Service Log:
# terraform import "module.object-storage-logs[\"<<log terraform variable name>>\"].oci_logging_log.log" "logGroupId/<<log group ocid>>/logId/<<log ocid>>"
############################

object_storage_logs = {
  "objectstorage_bucket1-write-log" = {
    compartment_id           = "ToolkitTest"
    source_compartment_id    = "ToolkitTest"
    display_name             = "bucket1-write-log"
    log_group_id             = "cislz-logs-group"
    log_type                 = "SERVICE"
    category                 = "write"
    resource                 = "bucket1"
    service                  = "objectstorage"
    source_type              = "OCISERVICE"
    is_enabled               = true
    retention_duration       = 30
    defined_tags = {
      "Oracle-Tags.CreatedOn" = "2021-07-16T06:29:18.060Z",
      "Oracle-Tags.CreatedBy" = "oracleidentitycloudservice/abc@oracle.com",
    }
  }    
```

## 5.File Storage Logs

- <b>Syntax</b>
  
```
    file_storage_logs = {
        ## key - Is a unique value to reference the resources respectively
        key = {
            compartment_id           = string
	        source_compartment_id.   = string
            display_name             = string
            log_group_id             = string
            log_type                 = string
    
            category                 = string
            resource                 = string
            service                  = string
            source_type              = string
            is_enabled               = bool
            retention_duration       = number
            defined_tags             = map
            freeform_tags            = map
        }
    
    }

```

- <b>Example</b>
```
# Copyright (c) 2026, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
############################
# Logging
# Allowed Values:
# compartment_id and source_compartment_id can be compartment OCIDs or compartment hierarchy names delimited by double hyphens "--"
# Example: compartment_id = "ocid1.compartment.oc1..<<compartment id>>" or compartment_id = "AppDev--Prod" where "AppDev" is the parent of "Prod"
# compartment_id identifies the log compartment; the log group must be in the same compartment
# source_compartment_id scopes source name lookup; if omitted or null, compartment_id is used
# Sample import command for a Service Log:
# terraform import "module.file-storage-logs[\"<<log terraform variable name>>\"].oci_logging_log.log" "logGroupId/<<log group ocid>>/logId/<<log ocid>>"
############################

file_storage_logs = {
  "filestorage_MT1-log" = {
    compartment_id           = "ToolkitTest"
    source_compartment_id    = "ToolkitTest"
    display_name             = "MT1-log"
    log_group_id             = "cislz-logs-group"
    log_type                 = "SERVICE"
    category                 = "write"
    resource                 = "MT1"
    service                  = "filestorage"
    source_type              = "OCISERVICE"
    is_enabled               = true
    retention_duration       = 30
    defined_tags = {
      "Oracle-Tags.CreatedOn" = "2021-07-16T06:29:18.060Z",
      "Oracle-Tags.CreatedBy" = "oracleidentitycloudservice/abc@oracle.com",
    }
  }    
```


## 6.Network Firewall Logs

- <b>Syntax</b>
  
```
    firewall_logs = {
        ## key - Is a unique value to reference the resources respectively
        key = {
            compartment_id           = string
	        source_compartment_id.   = string
            display_name             = string
            log_group_id             = string
            log_type                 = string
    
            category                 = string
            resource                 = string
            service                  = string
            source_type              = string
            is_enabled               = bool
            retention_duration       = number
            defined_tags             = map
            freeform_tags            = map
        }
    
    }

```

- <b>Example</b>
```
# Copyright (c) 2026, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
############################
# Logging
# Allowed Values:
# compartment_id and source_compartment_id can be compartment OCIDs or compartment hierarchy names delimited by double hyphens "--"
# Example: compartment_id = "ocid1.compartment.oc1..<<compartment id>>" or compartment_id = "AppDev--Prod" where "AppDev" is the parent of "Prod"
# compartment_id identifies the log compartment; the log group must be in the same compartment
# source_compartment_id scopes source name lookup; if omitted or null, compartment_id is used
# Sample import command for a Service Log:
# terraform import "module.firewall-logs[\"<<log terraform variable name>>\"].oci_logging_log.log" "logGroupId/<<log group ocid>>/logId/<<log ocid>>"
############################

firewall_logs = {
  "ocinetworkfirewall_OCI-FWL_traffic-log" = {
    compartment_id           = "ToolkitTest"
    source_compartment_id    = "ToolkitTest"
    display_name             = "OCI-FWL_traffic-log"
    log_group_id             = "cislz-logs-group"
    log_type                 = "SERVICE"
    category                 = "trafficlog"
    resource                 = "OCI-FWL"
    service                  = "ocinetworkfirewall"
    source_type              = "OCISERVICE"
    is_enabled               = true
    retention_duration       = 30
    defined_tags = {
      "Oracle-Tags.CreatedOn" = "2021-07-16T06:29:18.060Z",
      "Oracle-Tags.CreatedBy" = "oracleidentitycloudservice/abc@oracle.com",
    }
  }    
```