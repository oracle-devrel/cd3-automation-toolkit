# auto.tfvars syntax for Security Module
These are the syntax and sample format for providing inputs to the modules via <b>*.auto.tfvars</b> files.
<b>"key"</b> must be unique to every resource that is created.
Comments preceed with <b>##</b>.


## KMS - Keys and Vaults

## 1.Vaults

- <b>Syntax</b>

```
    vaults = {
            ## key - Is a unique value to reference the resources respectively
            key = {
                    # Required
                    compartment_id            = string
                    display_name              = string
                    vault_type                = string

  
                    # Optional
                    replica_region            = optional(string)
                    defined_tags              = map
                    freeform_tags             = map
        }
    }
    
```

- <b>Example</b>

```
// Copyright (c) 2021, 2022, Oracle and/or its affiliates.
############################
# Security
# Create KMS Vault and Key
# Allowed Values:
# compartment_id can be the ocid or the name of the compartment hierarchy delimited by double hiphens "--"
# Example : compartment_id = "ocid1.compartment.oc1..aaaaaaaahwwiefb56epvdlzfic6ah6jy3xf3c"
# Sample import command:
# terraform import "module.vaults[\"<<vault name>>\"].oci_kms_vault.vault" <vault id>
############################
vaults = {
    vault1 = {
            compartment_id = "cd3_compartment"
            display_name = "vault1"
            vault_type = "VIRTUAL_PRIVATE"
            replica_region = "us-phoenix-1"
            defined_tags = {
                    "Oracle-Tags.CreatedOn"= "2021-10-20T15:03:19.457Z" ,
                    "Oracle-Tags.CreatedBy"= "oracleidentitycloudservice/abc@xyz.com"
                }
            },
    vault2 = {
            compartment_id = "cd3_compartment"
            display_name = "vault2"
            vault_type = "DEFAULT"
            defined_tags = {
                    "Oracle-Tags.CreatedOn"= "2021-10-20T15:03:19.457Z" ,
                    "Oracle-Tags.CreatedBy"= "oracleidentitycloudservice/abc@xyz.com"
                }
            },
##Add New Vaults for ashburn here##
}

```
        
## 2.Keys

 - <b>Syntax</b>

```
    keys = {
        key = {
                ## key - Is a unique value to reference the resources respectively
                # Required
                compartment_id        = string
                display_name          = string
                vault_name            = string
                algorithm             = string
                length                = int
                protection_mode       = string


                #optional
                curve_id                  = string
                is_auto_rotation_enabled  = string
                rotation_interval_in_days = int
                defined_tags              = map
                freeform_tags             = map               
                
            }
    }
    
```

- <b>Example</b>

```
// Copyright (c) 2021, 2022, Oracle and/or its affiliates.
############################
# Security
# Create KMS Vault and Key
# Allowed Values:
# compartment_id can be the ocid or the name of the compartment hierarchy delimited by double hiphens "--"
# Example : compartment_id = "ocid1.compartment.oc1..aaaaaaaahwwiefb56epvdlzfic6ah6jy3xf3c" 
# length : AES: 16, 24, or 32, RSA: 256, 384, or 512, ECDSA: 32, 48, or 66
# Sample import command:
# terraform import "module.keys[\"<< key name>>\"].oci_kms_key.key" managementEndpoint/<management_endpoint>/keys/<key id>
############################
keys = {
    key1 = {
            compartment_id = "cd3_compartment"
            display_name = "key1"
            vault_name = "vault1"
            algorithm = "AES"
            length = 32
            protection_mode = "HSM"
            is_auto_rotation_enabled = "true"
            rotation_interval_in_days = 100
            defined_tags = {
                    "Oracle-Tags.CreatedOn"= "2021-10-20T15:03:19.457Z" ,
                    "Oracle-Tags.CreatedBy"= "oracleidentitycloudservice/abc@xyz.com"
                }
            },
    key2 = {
            compartment_id = "cd3_compartment"
            display_name = "key2"
            vault_name = "vault1"
            algorithm = "AES"
            length = 32
            protection_mode = "HSM"
            defined_tags = {
                    "Oracle-Tags.CreatedOn"= "2021-10-20T15:03:19.457Z" ,
                    "Oracle-Tags.CreatedBy"= "oracleidentitycloudservice/abc@xyz.com"
                }
            },
    key3 = {
            compartment_id = "cd3_compartment"
            display_name = "key3"
            vault_name = "vault2"
            algorithm = "ECDSA"
            length = 32
            curve_id = "NIST_P256"
            protection_mode = "HSM"
            defined_tags = {
                    "Oracle-Tags.CreatedOn"= "2021-10-20T15:03:19.457Z" ,
                    "Oracle-Tags.CreatedBy"= "oracleidentitycloudservice/abc@xyz.com"
                }
            },
    ##Add New Keys for ashburn here##
}

```


## ZPR - Namespace, Attributes and Policies

## 3.ZPR

- <b>Syntax</b>

```
    zpr_namespaces = {
            ## key - Is a unique value to reference the resources respectively
            key = {
                    # Required
                    compartment_id            = string
                    name                      = string
                    description               = string

        }
    }
    zpr_attributes = {
            ## key - Is a unique value to reference the resources respectively
	    key = {
            	name                            = string
            	description                     = string
            	security_attribute_namespace_id = string
            	validator_values                = list
    	}
    }
    
```

- <b>Example</b>

```
// Copyright (c) 2021, 2022, Oracle and/or its affiliates.
############################
# Security
# Create ZPR Namespaces and Attributes
# Sample import commands:
# terraform import "module.zpr-namespaces[\"<<namespace terraform variable name>>\"].oci_security_attribute_security_attribute_namespace.zpr_security_attribute_namespace" <<namespace ocid>>
# terraform import "module.zpr-attributes[\"<<attribute terraform variable name>>\"].oci_security_attribute_security_attribute.zpr_security_attribute" <<attribute import id>>
############################
zpr_namespaces = {
    ns1 = {
            compartment_id = "root"
            name           = "ns1"
            description.   = "ZPR namespace"
          }
##Add New ZPR Namespaces for Phoenix here##
}

zpr_attributes = {
    fleet-update = {
            name                            = "fleet-update"
            description                     = "vm-maintenance"
            security_attribute_namespace_id = "ns1"
            validator_values                = []
    },
    sensitivity = {
            name                            = "sensitivity"
            description                     = "Security Attribute"
            security_attribute_namespace_id = "ns1"
            validator_values                = ["val1","val2"]
    },
##Add New ZPR Attributes for phoenix here##

}

```

## 4.ZPR-Policies

- <b>Syntax</b>

```
    zpr_policies = {
            ## key - Is a unique value to reference the resources respectively
            key = {
                    # Required
                    name                      = string
                    description               = string
                    statements                = list

        }
    }
    
```

- <b>Example</b>

```
// Copyright (c) 2021, 2022, Oracle and/or its affiliates.
############################
# Security
# Create ZPR Policies
# Sample import command:
# terraform import "module.zpr-policies[\"<<policy terraform variable name>>\"].oci_zpr_zpr_policy.zpr_policy" <<policy ocid>>
#############################
zpr_policies = {
    Policy1 = {
            name           = "policy1"
            description    = "ZPR Policy"
            statements     = ["statement1","statement2"]
          }
##Add New ZPR Policies for Phoenix here##
}

```

## Cloud Guard

**5. Cloud Guard Configs**

- <b>Syntax</b>

```
  cloud_guard_configs = {
  ## key - Is a unique value to reference the resources respectively
      key = {
         # Required
         compartment_id         = string
         reporting_region       = string
         status                 = string

         # Optional
         self_manage_resources  = string
      },
  }
```

- <b>Example</b>
```
    // Copyright (c) 2021, 2022, Oracle and/or its affiliates.
    ############################
    # Security
    # Create Cloud Guard and Alerts
    # Allowed Values:
    # compartment_id can be the ocid or the name of the compartment hierarchy delimited by double hiphens "--"
    # Example : compartment_id = "ocid1.compartment.oc1..aaaaaaaahwwiefb56epvdlzfic6ah6jy3xf3c" or compartment_id = "Network-root-cpt--Network" where "Network-root-cpt" is the parent of "Network" compartment
    # status : Valid values are DISABLED, ENABLED
    ############################
    cloud_guard_configs = {
        CD3-cloud_guard = {
                #Required
                compartment_id = "root"
                reporting_region = "us-phoenix-1"
                status = "ENABLED"
                
                #Optional
                self_manage_resources = false
               },
    ##Add New Cloud Guard Configurations for phoenix here##
    }
```

**6. Cloud Guard Targets**

- <b>Syntax</b>
```
    cloud_guard_targets = {
    ## key - Is a unique value to reference the resources respectively
        key = {
          # Required
          compartment_id      = string
          display_name        = string
          target_resource_id  = string
          target_resource_type= string
  
          # Optional
          state               = string
          description         = string
          target_detector_recipes  = [{
              {
                detector_recipe_id = string
              },]
          target_responder_recipes = [{
              {
                responder_recipe_id = string
              },]
          freeform_tags            = map
          defined_tags             = map
        },
    }
```

- <b>Example</b>
```
   // Copyright (c) 2021, 2022, Oracle and/or its affiliates.
    ############################
    # Security
    # Create Cloud Guard and Alerts
    # Allowed Values:
    # compartment_id can be the ocid or the name of the compartment hierarchy delimited by double hiphens "--"
    # Example : compartment_id = "ocid1.compartment.oc1..aaaaaaaahwwiefb56epvdlzfic6ah6jy3xf3c" or compartment_id = "Network-root-cpt--Network" where "Network-root-cpt" is the parent of "Network" compartment
    # target-resource-type : Valid values are COMPARTMENT, ERPCLOUD, HCMCLOUD.
    # state : Valid values are ACTIVE, CREATING, DELETED, DELETING, FAILED, INACTIVE, UPDATING
    ############################
    cloud_guard_targets = {
        CD3-cloudguard-target = {
                #Required
                compartment_id = "root"
                display_name = "CD3-cloudguard-target"
                target_resource_id = "root"
                target_resource_type = "COMPARTMENT"
                
                #Optional
                target_detector_recipes = [
                {
                detector_recipe_id = "OCI_Activity_Detector_Recipe"
                },
                {
                detector_recipe_id = "OCI_Configuration_Detector_Recipe"
                },
                {
                detector_recipe_id = "OCI_Threat_Detector_Recipe"
                }
                ]
                target_responder_recipes = [
                {
                responder_recipe_id = "OCI_Responder_Recipe"
                }
                ]
               },
    ##Add New Cloud Guard Targets for phoenix here##
    }
```

