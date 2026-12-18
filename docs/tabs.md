## Compartments Tab


Use this tab to create and manage compartments in the OCI tenancy. This can be triggered by selecting ```Identity``` from the setUpCloud   menu.

<span style="color: teal; font-weight: bold;">Output File:</span> 
```<outdir>/<region>/<service_dir>/<prefix>_compartments.auto.tfvars``` (here *<region\>* is the home region directory).

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Identity & Security -> Compartments```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_compartments/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>




!!! Note

    - If some compartment specified in excel is already existing in OCI, then Terraform Apply indicates creation of that compartment - this can be ignored as Terraform will only modify the existing Compartments (with additional information, if there are any eg: description) and not create a new/duplicate one.<br>
    - Terraform destroy on compartments or removing the compartments details from <b><i>*_compartments.auto.tfvars</i></b> will not delete them from OCI Console by default. Inorder to destroy them from OCI either - 
    - Add an additional column - <b><i>enable_delete</i></b> in Compartments Tab of CD3 Excel sheet with the value <b>"true"</b> for the compartments that needs to be deleted on terraform destroy. Execute the toolkit menu option to Create Compartments.</li>
    (OR)<br>
    - Add <b><i>enable_delete = true</i></b> parameter to each of the compartment that needs to be deleted in <b><i>*_compartments.auto.tfvars</i></b></li>
  </ul>
</blockquote>



## Groups Tab

Use this tab to create and manage Groups in the OCI tenancy. This can be triggered by selecting ```Identity``` from the setUpCloud   menu and next the `Add/Modify/Delete Groups` sub-option.

The toolkit supports groups in IDCS, default and custom IAM domains now. 

<span style="color: teal; font-weight: bold;">Output File:</span> 
```<outdir>/<region>/<service_dir>/<prefix>_groups.auto.tfvars``` (here *<region\>* is the home region directory).

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Identity & Security -> Groups```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_groups/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>

**Note:**

1. Use this tab to assign users to different groups respectively. Mention the usernames as comma separated values under the column "Members".
2. Domain details should be mentioned in column "Domain Name" in the format of compartment@domain.
3. Entire path of the compartment can be mentioned with double column (::) separated. Format given below

    ```root::subcompartment1:subcompartment2@domain```

4. Domain Name can be left blank for group creation in IDCS and default domain.
5. Name is a mandatory field.
6. The Default Administrator groups ("Domain_Administrators", "All Domain Users", "Administrators")  are skipped while export of groups from Identity Domain tenancies.
  

!!! Important

    Check point no: **11** in the [Known Behaviour](./knownbehaviour.md#terraform-behavior) section for details on Terraform's behavior when exporting normal and dynamic groups.



## Policies Tab

Use this tab to create and manage policies in the OCI tenancy. This can be triggered by selecting ```Identity``` from the setUpCloud  menu and next the `Add/Modify/Delete Policies` sub-option.

<span style="color: teal; font-weight: bold;">Output File:</span> 
```<outdir>/<region>/<service_dir>/<prefix>_policies.auto.tfvars``` (here *<region\>* is the home region directory).

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Identity & Security -> Policies```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_groups/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>



## Users Tab

Use this tab to create and manage users in the OCI tenancy. This can be triggered by selecting ```Identity``` from the setUpCloud  menu and next the `Add/Modify/Delete Users` sub-option.



The toolkit supports users in IDCS, default and custom IAM domains now. 

**Note:**

1. Domain details should be mentioned in column "Domain Name" in the format of compartment@domain.
2. Entire path of the compartment can be mentioned with double column (::) separated. Format given below

      ```root::subcompartment1:subcompartment2@domain```

3. Domain Name can be left blank for group creation in IDCS and default domain.
4. User Name, Family Name and User Email are mandatory fields for IAM domains.
5. User Name and Description are mandatory fields for IDCS. User Email is optional.
6. Mention the capabilities which needs to be enabled under "Enable Capabilities" column and the rest will be disabled. Currently terraform doesn't support Database Passwords and Oauth 2.0 Client Credentials in IDCS, so by default those will be enabled.

<span style="color: teal; font-weight: bold;">Output File:</span> 
```<outdir>/<region>/<service_dir>/<prefix>_users.auto.tfvars``` (here *<region\>* is the home region directory).

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Identity & Security -> Users```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_users/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>




## Network Sources Tab
  
Use this tab to create and manage Network Sources in the OCI tenancy. This can be triggered by selecting ```Identity``` from the setUpCloud  menu and next the `Add/Modify/Delete Network Sources` sub-option.


<span style="color: teal; font-weight: bold;">Output File:</span> 
```<outdir>/<region>/<service_dir>/<prefix>_networksources.auto.tfvars``` (here *<region\>* is the home region directory).

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Identity & Security -> Network Sources```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_networksources/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>


!!! Note 
    Network Source creation/updation is supported only in the home region.  
    

## Tags Tab

Use this Tab to create tags - Namespaces, Key-Value pairs, Default and Cost Tracking Tags. This can be triggered by selecting `Governance` from the setUpCloud  menu and next `Tags` sub-option.

<span style="color: teal; font-weight: bold;">Output Files:</span> 

```
 <outdir>/<region>/<service_dir>/<prefix>_tags-defaults.auto.tfvars

 <outdir>/<region>/<service_dir>/<prefix>_tags-namespaces.auto.tfvars

 <outdir>/<region>/<service_dir>/<prefix>_tags-keys.auto.tfvars 

```
<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Governance -> Tag Namespaces```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_Tagging/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>

  


## a. VCNs Tab

**Note:**

1. Mention value for column 'Hub/Spoke/Peer/None' in VCNs tab as None for utilising DRGv2 functionality (where DRG is directly attached to all VCNs and hub/spoke model is not required)

2. Declare the DRG for the VCN in 'DRG Required' column of VCNs tab and then declare the attachment in DRGs tab also. Toolkit verifies the declaration in VCNs tab and then creates the DRG while reading the DRGs tab.

## b. DRGs Tab

**Note:**

1. Only VCN and RPC attachments are supported via CD3 as of now for DRGv2. Create attachments for VC and IPSec via OCI console.
2. Network export will also export only VCN and RPC attachments to CD3 excel sheet as of now.
3. Create a Route Table for DRG which is not attached to any attachment by keeping 'Attached To' column in DRGs tab empty.
4. Create an Import Route Distribution which is attached to some Route Table in DRG.

## c. VCN Info tab

This is an important tab and contains general information about networking to be setup.

## d. DHCP tab
This contains information about DHCP options to be created for each VCN.

## e. SubnetsVLANs tab

**Notes:**

1. Name of the VCNs, subnets etc are all case-sensitive. Specify the same names in all required places. Avoid trailing spaces for a resource Name.
2. A subnet or a vlan will be created based on the column - 'Subnet or VLAN'. When VLAN is specified, vlan tag can also be specified with sytanx as ```VLAN::<vlan_tag>```
3. Column NSGs is read only for type VLAN.
4. Columns - DHCP Option Name, Seclist Names, Add Default Seclist and DNS Label are applicable only for type Subnet.
5. Default Route Rules created are :

    <b>a.</b> Based on the values entered in columns ‘configure SGW route’, ‘configure NGW route’, ‘configure IGW route’, 'configure Onprem route' and 'configure VCNPeering route'  in Subnets sheet; if the value entered is ‘y’, it will create a route for the object in that subnet.
    
      Eg if ‘configure IGW’ in Subnets sheet is ‘y’ then it will read parameter ‘igw_destination’ in VCN Info tab and create a rule in the subnet with destination object as IGW of the VCN and destination CIDR as value of igw_destnation field.
        
      If comma separated values are entered in the igw_destination in VCN Info tab then the tool creates route rule for each destination cidr for IGW in that subnet.Tool works similarly for ‘configure NGW’ in Subnets tab and ‘ngw_destination’ in VCN Info tab. For SGW, route rule is added either 'all services' or object storage in that region.

    <b>b.</b>  For a hub spoke model, tool automatically creates route tables attached with the DRG and each LPG in the hub VCN peered with spoke VCN.
     ‘onprem_destinations’ in VCN Info tab specifies the On Prem Network CIDRs.

6. The below Default Security Rules are created:

      <b>a.</b>  Egress rule allowing all protocols for 0.0.0.0/0 is opened.

      <b>b.</b>  Ingress rule allowing all protocols for subnet CIDR is opened. This is to allow communication between VMs with in the same subnet.

7. Default Security List of the VCN is attached to the subnet if ‘add_default_seclist’ parameter in Subnets tab is set to ‘y’.

8. Components- IGW, NGW, DRG, SGW, LPGs and NSGs are created in same compartment as the VCN.

9. VCN names need to be unique for the same region. Automation ToolKit does not support duplicate values at the moment. However you can have same VCN names across different regions.

<span style="color: teal; font-weight: bold;">Output Files:</span> 

| File name | Description |
| --- | --- |
| <prefix\>_major-objects.auto.tfvars | Contains TF for all VCNs and components- IGW, NGW, SGW, DRG, LPGs.|
| <prefix\>_custom-dhcp.auto.tfvars	|Contains TF for all DHCP options for all VCNs.|
| <br><prefix\>_routetables.auto.tfvars<br><prefix\>_default-routetables.auto.tfvars<br><prefix\>_drg-routetables.auto.tfvars<br><prefix\>_drg-distributions.auto.tfvars<br><prefix\>_drg-data.auto.tfvars</br></br></br></br></br> | <br>Contains TF for route rules for each route table.</br></br> |
| <br><prefix\>_seclists.auto.tfvars<br><prefix\>_default-seclists.auto.tfvars</br></br> | <br>Contains TF for security rules for each security list. |
|<prefix\>_subnets.auto.tfvars|	Contains TF for all subnets for all VCNs.|
|<prefix\>_vlans.auto.tfvars|	Contains TF for all VLANs for all VCNs.|
|<prefix\>_default-dhcp.auto.tfvars	|Contains TF for default DHCP options of each VCN in each region |
|<br><prefix\>_nsgs.auto.tfvars<br><prefix\>_nsg-rules.auto.tfvars</br></br>| Contains TF for NSGs in each region |

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Networking -> Virtual Cloud Networks```

      
  

## f. Rules
After running Create Network, export the Security Rules, Route Rules, DRG Route Rules (using create_resources (Greenfield) Workflow) into the excel sheet and then modify the respective sheet to do any further modification to the rules.

## g. NSGs
Use NSGs tab to add/modify/delete NSG rules and NSGs.


## DNS-Views-Zones-Records-Tab
Below are the details about specific columns to fill the sheet for DNS-Views-Zones-Records-Tab

1. "Compartment Name"- Compartment name for the  Views/Zones

2. "View Name"- Should be unique in a region

3. "Zone" - Zone Name under the specified view

4. "Domain" - Full domain name (including zone name)

5. "RType" -  Select the RType from the list

6. "RDATA" - Provide multi values as supported by the specified RType, separated by newline.
    <a href="https://docs.oracle.com/en-us/iaas/Content/DNS/Reference/supporteddnsresource.htm">Click here to read more about RType and RDATA. </a> 

6. "Defined Tags" - Specify the defined tag key and its value in the format - *<Namespace\>.<TagKey\>=<Value\>*  else leave it empty.
    Multiple Tag Key , Values can be specified using semi-colon (;) as the delimeter. 
    Example: Operations.CostCenter=01;Users.Name=user01

7. There must be only Single Row  for Domain and RType combination

8. Rows are duplicated in case of multiple child resources


Use this Tab to create tags - Namespaces, Key-Value pairs, Default and Cost Tracking Tags. This can be triggered by selecting `Governance` from the setUpCloud  menu and next `Tags` sub-option.

<span style="color: teal; font-weight: bold;">Output Files:</span>```<outdir>/<region>/<service_dir>/<prefix>_dns*.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Networking -> DNS management```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_dns/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>

  
<br>


## Firewall Tabs

OCI Network Firewall can be created using [CD3-Firewall-template.xlsx](https://github.com/oracle-devrel/cd3-automation-toolkit/blob/main/cd3_automation_toolkit/example/CD3-Firewall-template.xlsx).
After the required details are filled in, choose `OCI Firewall` under the setUpCloud  menu to create the Firewall and its policy. 

It is recommended to execute the validator script for Firewall, to validate the input values before proceeding to create.

<span style="color: teal; font-weight: bold;">Output File:</span> 
```<outdir>/<region>/<service_dir>/<prefix>_firewall*.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Identity & Security -> Network Firewalls```



## DNS-Resolvers-Tab

Existing Resolvers need to be exported first before making any changes to them.
Below are the details about specific columns to fill the sheet for DNS-Resolvers-Tab

1. "Compartment Name" - Compartment name for VCN

2. "Display Name" -  Display Name is same as the VCN Name by default.

3. "Associated Private Views" - Format: *<view_compartment\>@<view_name\>*. Multiple views are seperated by newline in the same cell(\n is not supported).

4. "Endpoint Display Name" - Provide endpoint display name, new row need to be created for each endpoint in a resolver. Duplicate Names are not allowed for a single resolver.

5. "Endpoint Type:IP Address" - Format Type:IP, Type could be Forwarding or Listening. IP can be left as null if not predefined.

6. "Endpoint NSGs"- NSGs attached to the endpint.

7. "Rules" - Format: Type::Clients::Destination IP. Multiple rules are seperated by newline in the same cell(\n is not supported)(Rules are processed only for Forwarding Endpoints)

8. "Defined Tags" - Specify the defined tag key and its value in the format - *<Namespace\>.<TagKey\>=<Value\>*  else leave it empty.
   Multiple Tag Key , Values can be specified using semi colon (;) as the delimeter. 
   Example: Operations.CostCenter=01;Users.Name=user01 

9. Associated Private Views can be null/blank


<span style="color: teal; font-weight: bold;">Output File:</span> 
```<outdir>/<region>/<service_dir>/<prefix>_dns*.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Networking -> Virtual Cloud Network -> VCN Information```





## DedicatedVMHosts Tab

Fill up the details in **'DedicatedVMHosts'** sheet and follow the options below.

On choosing **"Compute"** in the setUpCloud  menu and **"Add/Modify/Delete Dedicated VM Hosts"** submenu will allow to launch your VM on a dedicated host.

<span style="color: teal; font-weight: bold;">Output Files:</span>```<outdir>/<region>/<service_dir>/<prefix>_dedicatedvmhosts.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Compute -> Dedicated Virtual Machine Hosts```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_dedicatedvmhosts/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>



## Instances Tab

!!! Note 
    Support for multiple vnics to single instance is extended

**CD3 Tab Specifications:**

1. "Display Name" column is case sensitive. Specified value will be the display name of Instance in OCI console.

2. Optional columns can also be left blank - like Fault Domain, IP Address. They will take default values when left empty.

3. Leave columns: Backup Policy, NSGs, DedicatedVMHost blank if instance doesn't need to be part of any of these. Instances can be made a part of Backup Policy and NSGs later by choosing appropriate option in the setUpCloud menu.

    >Note:
    The column "SSH Key Var Name" accepts SSH key value directly or the name of variable declared in *variables.tf* under the  **instance_ssh_keys** variable containing the key value. Make sure to have an entry in *variables_<region\>.tf* file with the name you enter in SSH Key Var Name field of the Excel sheet and put the value as SSH key value.

    >For Eg: If you enter the SSH Key Var Name as **ssh_public_key**, make an entry in *variables_<region\>.tf* file as shown below:

        
          variable  'instance_ssh_keys'  {
          type = map(any)
          default = {
          ssh_public_key = "<SSH PUB KEY STRING HERE>"
          # Use '\n' as the delimiter to add multiple ssh keys.
          # Example: ssh_public_key = "ssh-rsa AAXXX......yhdlo\nssh-rsa AAxxskj...edfwf"
          #START_instance_ssh_keys#
          # exported instance ssh keys
          #instance_ssh_keys_END#
            }
          }

4. Enter "Network Details" column value as: ```<compartment-name>@<vcn-name>::<subnet-name>```

5. Enter remote execute script(Ansible/Shell) name. Shell scripts should be named with *.sh and ansible with *.yaml or *.yml inside 'scripts' folder within the region/service dir. This feature is tested against OL8.  

6. Create a column called 'Cloud Init Script' to execute scripts (located under 'scripts' folder within the region/service dir) as part of cloud-init.   

7. Source Details column of the excel sheet accepts both image and boot volume as the source for instance to be launched.
Format - 
  ```
    image::<variable containing ocid of image> or
    bootVolume::<variable containing ocid of boot volume>
  ```

 8.  Make sure to have an entry in *variables_<region\>.tf* file for the value you enter in Source Details field of the Excel sheet.
  Ex: If you enter the Source Details as image::Linux, make an entry in *variables_<region\>.tf* file under the **instance_source_ocids** variable as shown below:


        variable 'instance_source_ocids' {
        type = map(any)
        Linux    = "<LATEST LINUX OCID HERE>"
        Windows  = "<LATEST WINDOWS OCID HERE>"
        PaloAlto = "Palo Alto Networks VM-Series Next Generation Firewall"
        #START_instance_source_ocids#
        # exported instance image ocids
        #instance_source_ocids_END#
        }

9. Mention shape to be used in Shape column of the excel sheet. If Flex shape is to be used format is:```shape::ocpus```

      eg: ```VM.Standard.E3.Flex::5```


10. Custom Policy Compartment Name : Specify the compartment name where the Custom Policy is created.

!!! Info
    **For secondary vnic, below are the allowed columns names**
    <br>Secondary VNIC Network Details
    <br>Secondary VNIC IP Addresses
    <br>Secondary VNIC NSGs
    <br>Secondary VNIC Skip Source Dest Check
    <br>Secondary VNIC Pub Address
    <br>Secondary VNIC Display Names
    <br>Secondary VNIC Hostname Labels
    <br>Secondary VNIC Private DNS
    <br>Secondary VNIC Physical NIC Index
    <br>Secondary VNIC Defined Tags
    <br>Secondary VNIC Freeform Tags
    <br>Are Legacy Imds Endpoints Disabled<br>    


* While export of instances, it will fetch details for both the primary and secondary VNICs attached to the instance.


On choosing **"Compute"** in the setUpCloud  menu and **"Add/Modify/Delete Instances/Boot Backup Policy"** submenu will allow to launch your VM on OCI tenancy.

<span style="color: teal; font-weight: bold;">Output Files:</span> ```<outdir>/<region>/<service_dir>/<prefix>_instances.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Compute -> Instances```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;"></a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_instances/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>




## BlockVolumes Tab

This tab in CD3 excel sheet is used when you need to create block volumes and attach them to the instances in the OCI tenancy. 

Automation Tool Kit also supports sharing of volumes. To create a block volume attached to multiple instances, create 2 rows in the excel sheet with first row containing data for all columns and second row containing data only for columns(specific to attachment) - Attached To Instance, Is Readonly, Is Shareable, Is Reservations Enabled, Attach Type(iscsi|paravirtualized), Is PV Encryption In Transit Enabled. Other columns in this row will not be read by the toolkit. 

Selecting `Storage` from the setUpCloud  menu and then choosing `Add/Modify/Delete Block Volumes/Block Backup Policy` allows you to create block volumes in your OCI tenancy.

<span style="color: teal; font-weight: bold;">Output Files:</span> 

  ```<outdir>/<region>/<service_dir>/<prefix>_blockvolumes.auto.tfvars```

  ```<outdir>/<region>/<service_dir>/<prefix>_block-backup-policy.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Block Storage -> Block Volumes```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_blockvolumes/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt; and  &lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_BlockBackupPolicy/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>




## FSS Tab


Use this Tab to create File systems in OCI. This can be triggered by selecting `Storage` from the setUpCloud  menu and next `Add/Modify/Delete File Systems` sub-option.


!!! Note 
    Freeform and Defined Tags - If specified, applies to FSS object only and not to other components like Mount Target.


<span style="color: teal; font-weight: bold;">Output Files:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_fss.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Block Storage -> Block Volumes```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_blockvolumes/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> and  <code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_BlockBackupPolicy/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>



!!! Important  
    As of the CD3 v2025.1.0, the export of FSS is supported only by region and compartment, not based on Tags. 


## Load Balancers

Automation Tool Kit allows you to create Load Balancers. Components that you can create using the Tool Kit include:

| Resource | Tab Name |
|---|---|
|Load Balancers<br>Hostnames<br>Cipher Suites<br>Certificates| LB-Hostname-Certs |
|Backend Sets and Backend Servers|BackendSet-BackendServer|
|Rule Set|RuleSet|
|Path Route Set|PathRouteSet|
|Listeners|LB-Listeners|

!!! Note
    While exporting and syncing the tfstate file for Load Balancer objects, the user may be notified that a few components will be modified on apply. In such scenarios, add the attributes that the Terraform notifies to be changed to the appropriate CD3 Tab of Load Balancer and Jinja2 Templates (as a non-default attribute) and re-run the export.

Selecting `Load Balancers` in the setUpCloud  menu will allow to create load balancers in OCI tenancy.

**Load Balancers, Hostnames , Certificates and Cipher Suites:**

Use the tab LB-Hostname-Certs of CD3 Excel to create the following components of Load Balancer:

Load Balancers
Hostnames
Cipher Suites
Certificates

Certificates, Hostnames and Cipher Suites are optional. Leave the related columns empty if they are not required.

## LB-Hostname-Certs Tab

<span style="color: teal; font-weight: bold;">Output Files:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_lb-hostname-certs.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Networking → Load Balancers```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_lb-hostname-certs/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>



## LB-Backend Set and Backend Servers Tab

Use the tab `LB-BackendSet-BackendServer` of CD3 Excel to create the following components of Load Balancer:

- Backend Sets
- Backend Servers


<span style="color: teal; font-weight: bold;">Output Files:</span>   ```<outdir>/<region>/<service_dir>/<prefix>_lb-backendset-backendserver.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Networking → Load Balancers```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_lb-backendset-backendserver/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>



## LB-RuleSet Tab

Use the tab `LB-RuleSet` of CD3 Excel to create Rule Sets for Load Balancers:

<span style="color: teal; font-weight: bold;">Output Files:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_lb-ruleset.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Networking → Load Balancers```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_lb-ruleset/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>



## LB-Path Route Set Tab

Use the tab `LB-PathRouteSet` of CD3 Excel to create Path Route Sets for Load Balancers:


<span style="color: teal; font-weight: bold;">Output Files:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_lb-pathrouteset.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Networking → Load Balancers```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_lb-ruleset/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>



## LB-Routing Policy Tab

Use the tab `LB-RoutingPolicy` of CD3 Excel to create Routing Policies for Load Balancers:

<span style="color: teal; font-weight: bold;">Output Files:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_lb-routingpolicy.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Networking → Load Balancers```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_lb-routingpolicy/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>



## LB-Listeners Tab

Use the tab `LB-Listener` of CD3 Excel to create listener for Load Balancer:

<span style="color: teal; font-weight: bold;">Output Files:</span>   ```<outdir>/<region>/<service_dir>/<prefix>_lb-listener.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Networking → Load Balancers```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_LB-Listener/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>



## DBSystems-VM-BM Tab

This helps you to create DB Systems hosted on Virtual Machine and Bare Metal. This can be configured based on the shape chosen in the tab.


>Note:
The column "SSH Key Var Name" accepts SSH key value directly or the name of variable declared in *variables.tf* under the  **dbsystem_ssh_keys** variable containing the key value. Make sure to have an entry in *variables_<region\>.tf* file with the name you enter in SSH Key Var Name field of the Excel sheet and put the value as SSH key value.

>For Eg: If you enter the SSH Key Var Name as **ssh_public_key**, make an entry in *variables_<region\>.tf* file as shown below:

    variable "dbsystem_ssh_keys" {
    type = map(any)
    default = {
    ssh_public_key = "<SSH PUB KEY STRING HERE>"
    # Use ',' as the delimiter to add multiple ssh keys.
    # Example: ssh_public_key = ["ssh-rsa AAXXX......yhdlo","ssh-rsa AAxxskj...edfwf"]
    #START_dbsystem_ssh_keys#
    # exported dbsystem ssh keys
    #dbsystem_ssh_keys_END#
       }
    }
  
Selecting `Database` in the setUpCloud  menu and `Add/Modify/Delete Virtual Machine or Bare Metal DB Systems` sub-option will allow to create DB Systems hosted on Virtual Machine and Bare Metal.


<span style="color: teal; font-weight: bold;">Output Files:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_dbsystem-vm-bm.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Oracle Database → Oracle Base Database Service → DB Systems ```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_dbsystems-vm-bm/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code>


## ExaCS

Users can create ExaCS in OCI by utilizing Exa-Infra and Exa-VM Cluster tabs in CD3 excel sheet.


>Note:
The column "SSH Key Var Name" accepts SSH key value directly or the name of variable declared in *variables.tf* under the  **exacs_ssh_keys** variable containing the key value. Make sure to have an entry in *variables_<region\>.tf* file with the name you enter in SSH Key Var Name field of the Excel sheet and put the value as SSH key value.

>For Eg: If you enter the SSH Key Var Name as **ssh_public_key**, make an entry in variables_<region\>.tf file as shown below:

      variable "exacs_ssh_keys" {
        type = map(any)
        default = {
          ssh_public_key = "<SSH PUB KEY STRING HERE>"
          # Use ',' as the delimiter to add multiple ssh keys.
          # Example: ssh_public_key = ["ssh-rsa AAXXX......yhdlo","ssh-rsa AAxxskj...edfwf"]
          #START_exacs_ssh_keys#
          # exported exacs ssh keys
          #exacs_ssh_keys_END#
        }
      }

On choosing **"Database"** in the setUpCloud  menu and **"Add/Modify/Delete EXA Infra and EXA VM Clusters"** submenu will allow to create ExaCS in OCI tenancy.


<span style="color: teal; font-weight: bold;">Output Files:</span>  

```
   <outdir>/<region>/<service_dir>/<prefix>_exa-infra.auto.tfvars
   <outdir>/<region>/<service_dir>/<prefix>_exa-vmclusters.auto.tfvars
```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span> ```Oracle Database -> Exadata Infrastructure and Exadata VM Clusters```

<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_exa-infra/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> and 
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_exa-vmclusters/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 

For details on known Terraform behavior when working with OCI CDBs with Database Management enabled, refer to point 13 in <a href ="../knownbehaviour">Known Behaviour</a> page


## ADB Tab

Use this Tab to create Autonomous Database Warehouse or Autonomous Database Transaction Processing in the OCI tenancy.

Selecting `Database` in the setUpCloud  menu and `Add/Modify/Delete ADBs` submenu will enable creation of Autonomous Database Warehouse or Autonomous Database Transaction Processing in the OCI tenancy.

<span style="color: teal; font-weight: bold;">Output Files:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_adb.auto.tfvars```


<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Oracle Database -> Autonomous Database```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_adb/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 


!!! Note 
    Currently toolkit supports ADB creation in Shared Infra only,



## MySQL Tabs

`Use this to create MySQL Database Systems and Configurations in the OCI tenancy.`


Selecting `Database` in the setUpCloud  menu and `Add/Modify/Delete MySQL DBs` submenu will enable the creation of MySQL Database Systems and Configurations in the OCI tenancy.

<span style="color: teal; font-weight: bold;">Output Files:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_mysql-dbsystems.auto.tfvars```


<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Databases -> HeatWave MySQL -> DB System```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_mysql/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 




### :clipboard: Excel sheet Columns and its Description
| Column | Description |
|---|---|
|Backup policy is enabled | Specifies if automatic backups are enabled.|
|Backup policy pitr policy is enabled | Specifies if PITR is enabled or disabled |
| Backup policy Retention in days | Number of days to retain an automatic backup. |
| Backup policy window start time | The start of a 30-minute window of time in which daily, automated backups occur. This should be in the format of the "Time" portion of an RFC3339-formatted timestamp. Any second or sub-second time data will be truncated to zero. At some point in the window, the system may incur a brief service disruption as the backup is performed. |
| Crash Recovery is Enabled Data Storage (in Gbs) | Whether to run the DB System with InnoDB Redo Logs and the Double Write Buffer enabled or disabled, and whether to enable or disable syncing of the Binary Logs. |
| Database Management is Enabled | Whether to enable monitoring via the Database Management service. |
| Deletion policy automatic backup retention | Specifies if any automatic backups created for a DB System should be retained or deleted when the DB System is deleted. |
| Deletion policy final backup | Specifies whether or not a backup is taken when the DB System is deleted. REQUIRE_FINAL_BACKUP: a backup is taken if the DB System is deleted. SKIP_FINAL_BACKUP: a backup is not taken if the DB System is deleted. |
| Deletion policy is deleted protected | Specifies whether the DB System can be deleted. Set to true to prevent deletion, false (default) to allow. |
| Maintenance window start time | The start time of the maintenance window. This string is of the format: "{day-of-week} {time-of-day}". "{day-of-week}" is a case-insensitive string like "mon", "tue", &c. "{time-of-day}" is the "Time" portion of an RFC3339-formatted timestamp. Any second or sub-second time data will be truncated to zero. If you set the read replica maintenance window to "" or if not specified, the read replica is set same as the DB system maintenance window. |
| Port | The port for primary endpoint of the DB System to listen on. |
| Port_x | The TCP network port on which X Plugin listens for connections. This is the X Plugin equivalent of port. |
| Source Type | The specific source identifier. Use BACKUP for creating a new database by restoring from a backup. Use IMPORTURL for creating a new database from a URL Object Storage PAR. |
| Configuration id | The OCID of the Configuration to be used for this DB System. |

!!! Important 
    For **`users_variable_name`** and **`users_variable_value`** in the excel sheet the accepted format for this field, **`<users_variable_name>_<users_variable_value>`**
    For example : **`BINLOG_ROW_METADATA`** is the user variable and **`FULL`** is the value then the accepted value in users_variable_name should be **`BINLOG_ROW_METADATA_FULL`** and its respective users_variable_value should be **`FULL`**

    | MySQL Configuration Variables | Supported Values |
    |---|---|
    |BINLOG_ROW_IMAGE |	FULL |
    | BINLOG_ROW_METADATA_FULL	| FULL |
    | BINLOG_ROW_METADATA_MINIMAL	| MINIMAL |
    | BINLOG_ROW_METADATA_FULL | FULL |
    | GROUP_REPLICATION_CONSISTENCY_BEFORE| BEFORE| 


    [Reference for OCI Mysql Configuration Variables](https://docs.oracle.com/en-us/iaas/mysql-database/doc/configuration-variables.html)


!!! Important
    - Currently Heatwave is not supported as part of CD3 deployment.
    - Creating a custom MySQL configuration and using it as part of a MySQL DB system simultaneously is not supported at the moment. You need to create the custom MySQL configuration first and then use it as part of the MySQL DB system.
    
        For example: If you are creating a custom MySQL configuration called "mysql-config-1" and want to use it as part of a MySQL DB system called "mysql-db-1", you must create the MySQL configuration "mysql-config-1" first and then use it when creating the MySQL DB system.



## Notifications Tab

Use [CD3-CIS-ManagementServices-template.xlsx](https://github.com/oracle-devrel/cd3-automation-toolkit/blob/main/cd3_automation_toolkit/example/CD3-CIS-ManagementServices-template.xlsx) to create/export/manage Notifications.

Selecting `Management Services` in the setUpCloud  menu and `Add/Modify/Delete Notification` and `Add/Modify/Delete Events` submenu will enable creation of notifications in OCI tenancy.


<span style="color: teal; font-weight: bold;">Output File:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_notifications.auto.tfvars```


<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Application Integration -> Notifications```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_notifications/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 

!!! Note
    - Notifications can not be configured for a particular resource OCID currently.
    - Export of Notifications supports ONS and FAAS(will put OCID for the function in the CD3). It will skip the event export if action type is OSS.



## Events Tab

Use [CD3-CIS-ManagementServices-template.xlsx](https://github.com/oracle-devrel/cd3-automation-toolkit/blob/main/cd3_automation_toolkit/example/CD3-CIS-ManagementServices-template.xlsx) to create/export/manage Events.

Selecting `Management Services` in the setUpCloud  menu and `Add/Modify/Delete Events` sub-option will enable creation of Events Rules in OCI tenancy.


<span style="color: teal; font-weight: bold;">Output File:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_events.auto.tfvars```


<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Observability & Management -> Events```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_events/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 



## Alarms Tab


Use [CD3-CIS-ManagementServices-template.xlsx](https://github.com/oracle-devrel/cd3-automation-toolkit/blob/main/cd3_automation_toolkit/example/CD3-CIS-ManagementServices-template.xlsx) to create/export/manage Alarms.

On choosing `Management Services` in the setUpCloud  menu and `Add/Modify/Delete Alarms` sub-option will allow to manage Alarms in OCI tenancy.

<span style="color: teal; font-weight: bold;">Output File:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_alarms.auto.tfvars```


<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Observability & Management ->  Monitoring → Alarms Definition```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_alarms/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 




## ServiceConnectors Tab

Use [CD3-CIS-ManagementServices-template.xlsx](https://github.com/oracle-devrel/cd3-automation-toolkit/blob/main/cd3_automation_toolkit/example/CD3-CIS-ManagementServices-template.xlsx) to create/export/manage Service Connectors.

The service connector resources provisioning can be initiated by updating the corresponding Excel sheet tab.

!!! Important
    CIS LZ recommends to create SCH to collect audit logs for all compartments, VCN Flow Logs and Object Storage Logs and send to a particular target that can be read by SIEM. CD3 SCH automation is aligned with CIZ LZ and allow the user to deploy/provision the recommended approach by filling in the suitable data in excel sheet.


<span style="color: teal; font-weight: bold;">Output File:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_serviceconnectors.auto.tfvars```


<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Observability & Management ->  Logging -> Connectors```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_serviceconnectors/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 

!!! Note
    - The service connector resources created via automation will not have the corresponding IAM policies between source and destination entities. It has to be created separately.
    - The user will get an option to create the **IAM policy** when you click on **Edit** for the respective service connector provisioned through terraform like in below screenshot:

    ![image](../images/tabs-1.png)

- Also, When the target kind is **'notifications'** the value for formatted messages parameter is set to **'true'** as default. Its set to **'false'** only when the source is 'streaming'.

!!! Important

    Check point no: **9** in the [Known Behaviour](./knownbehaviour.md#terraform-behavior) section for details on Terraform's behavior when exporting service connectors.


## Logging Tab

This enables VCN Flow Logs, Load Balancer, Object Storage, File Storage, and Network Firewall logs using the Logging tab in [CD3-CIS-ManagementServices-template.xlsx](https://github.com/oracle-devrel/cd3-automation-toolkit/blob/main/cd3_automation_toolkit/example/CD3-CIS-ManagementServices-template.xlsx).

Specify the log group name, log service, category, and source resource in the worksheet. Log groups and logs are created in Compartment Name. Source-resource lookup uses Source Compartment Name, falling back to Compartment Name when blank. Compartment names or OCIDs can be provided.
Log Group Name accepts a name or existing log-group OCID. Repeated references to the same named group in the same region and compartment create one log group resource.

Selecting `Management Services` in the setUpCloud  menu and `Add/Modify/Delete Logging` in submenu will enable creation of logs in OCI tenancy.

| Service | Source Resource Name | Log Category |
| --- | --- | --- |
| VCN Flow Logs | For subnet logs, provide VCN Name::Subnet Name or subnet OCID. For VCN-level logs, provide the VCN name or OCID. VNIC-level logs require a VNIC OCID.| all, subnet, vcn, vnic |
| Load Balancer | Load balancer name or OCID. Names are resolved in the source compartment.| access, error |
| Object Storage | Bucket name. The current implementation does not resolve bucket OCIDs.| read, write |
| File Storage | Mount target name or OCID. Names are resolved across availability domains in the source compartment.| nfslogs |
| Network Firewall | Firewall name or OCID. Names are resolved in the source compartment.| trafficlog, threatlog, tunnellog |



<span style="color: teal; font-weight: bold;">Output File for Log Groups:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_log-groups.auto.tfvars```

<span style="color: teal; font-weight: bold;">Output File for VCN Flow Logs:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_vcn-flow-logs.auto.tfvars```

<span style="color: teal; font-weight: bold;">Output File for Load Balancer Logs:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_lb-logs.auto.tfvars```

<span style="color: teal; font-weight: bold;">Output File for Object Storage Logs:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_object-storage-logs.auto.tfvars```

<span style="color: teal; font-weight: bold;">Output File for File Storage Logs:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_file-storage-logs.auto.tfvars```

<span style="color: teal; font-weight: bold;">Output File for Network Firewall Logs:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_firewall-logs.auto.tfvars```



<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Observability and Management -> Logging```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_log-groups/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 

## OKE Tab

Use this tab to create OKE components in OCI.

>Note:
The column "SSH Key Var Name" accepts SSH key value directly or the name of variable declared in *variables.tf* under the  **oke_ssh_keys** variable containing the key value. Make sure to have an entry in *variables_<region\>.tf* file with the name you enter in SSH Key Var Name field of the Excel sheet and put the value as SSH key value.

>For Eg: If you enter the SSH Key Var Name as **ssh_public_key**, make an entry in *variables_<region\>.tf* file as shown below:

    variable "oke_ssh_keys" {
    type = map(any)
    default = {
        ssh_public_key = "<SSH PUB KEY STRING HERE>"
        # Use '\n' as the delimiter to add multiple ssh keys.
        # Example: ssh_public_key = "ssh-rsa AAXXX......yhdlo\nssh-rsa AAxxskj...edfwf"
        #START_oke_ssh_keys#
        #oke_ssh_keys_END#
      }
    }

- For source details column, the format should be as below

  ```image::<variable containing ocid of image>```

  Make sure to have an entry in *variables_<region\>.tf* file for the value you enter in Source Details field of the Excel sheet.

  Eg: If you enter the Source Details as image::Linux, make an entry in *variables_<region\>.tf* file under the **oke_source_ocids** variable as shown below:

            variable "oke_source_ocids" {
              type = map(any)
              default = {
                Linux = "<OKE LINUX OCID HERE>"
                #START_oke_source_ocids#
                # exported oke image ocids
                #oke_source_ocids_END#
              }
            }
            
Selecting `Developer Services` in the setUpCloud  menu and `Add/Modify/Delete OKE Cluster and Nodepools` sub-option will allow to manage OKE components in OCI tenancy.

<br>


<span style="color: teal; font-weight: bold;">Output Files:</span>  
```
<outdir>/<region>/<service_dir>/<prefix>_oke_clusters.auto.tfvars
<outdir>/<region>/<service_dir>/<prefix>_oke_nodepools.auto.tfvars
``` 

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Developer Services -> Kubernetes Clusters (OKE)```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_oke/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 



!!! Note
    - CD3 Automation toolkit now supports multi availability domain placement for nodes in the nodepool from toolkit version v2026.1.0


**Known Observed behaviours:**

- It has been observed that the order of kubernetes labels change randomly during an export. In such situations a terraform plan detects it as a change to the kubernetes labels.
  
  
## SDDCs Tab
Use this tab to create OCVS in your tenancy. 

>Note:
>As of now the toolkit supports single cluster SDDC.
The column "SSH Key Var Name" accepts SSH key value directly or the name of variable declared in *variables.tf* under the  **sddc_ssh_keys** variable containing the key value. Make sure to have an entry in *variables_<region\>.tf* file with the name you enter in SSH Key Var Name field of the Excel sheet and put the value as SSH key value.

>For Eg: If you enter the SSH Key Var Name as **ssh_public_key**, make an entry in *variables_<region\>.tf* file as shown below:

    variable "sddc_ssh_keys" {
    type = map(any)
    default = {
        ssh_public_key = "<SSH PUB KEY STRING HERE>"
        # Use '\n' as the delimiter to add multiple ssh keys.
        # Example: ssh_public_key = "ssh-rsa AAXXX......yhdlo\nssh-rsa AAxxskj...edfwf"
        #START_sddc_ssh_keys#
        #sddc_ssh_keys_END#
      }
    }


Management and Workload Datastore volumes must be existing or created separately as part of **BlockVolumes** Tab.
All the Network related information for SDDCs will be provided in **SDDCs-Network** , where the vlan should be created in **SubnetsVLANs**

Selecting `Software-Defined Data Centers - OCVS` in setUpCloud menu, will read SDDCs tab and SDDCs-Network tab and create the corresponding resources

<span style="color: teal; font-weight: bold;">Output Files:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_sddcs.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Hybrid -> Software-Defined Data Centers```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_sddcs/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 



  
## Buckets Tab
  
This tab in cd3 excel sheet is used when you need to create Object storage buckets in the OCI tenancy.

Selecting `Storage` in the setUpCloud  menu and `Add/Modify/Delete Buckets` sub-option will enable the creation buckets in OCI Tenancy.

<span style="color: teal; font-weight: bold;">Output Files:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_buckets.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Storage -> Object Storage -> Bucket```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_buckets/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 


!!! Important
    Currently the creation of buckets with indefinite retention rule is not supported, only export is supported.
  

**CD3 Tab specifications:**
  
1. The Region, Compartment Name and Bucket Name fields are mandatory.
2. **Storage Tier:** Once created, this cannot be modified unless you delete and re-create the bucket.
3. **Object Versioning:** Once enabled, this can only be suspended and cannot be disabled while modifying.
4. **Retention Rule:** To enable retention rule:
  
     4.1.   &nbsp; The versioning should be disabled.
  
     4.2.   &nbsp; Specify the value in the format ```RuleName::TimeAmount::TimeUnit::Retention Rule Lock Enabled```.Multiple rules are seperated by newline in the same cell (\n is not supported).  
  
     4.3.   &nbsp; Retention Rule Lock Enabled: The time format of the lock should be as per RFC standards. Ex: ```YYYY-MM-DDThh:mm:ssZ``` (provide the value only if you want to  have the time rule locked enabled).
  
     4.4.   &nbsp; TimeAmount: It should be number of Days/Years. Maximun value is 500.
  
     4.5.   &nbsp; TimeUnit: It should be either in DAYS and YEARS.
  
  
5.  **Replication Policy:**  To enable replication policy: 
  
     5.1.   &nbsp; There should be a policy in place to allow region object storage service to manage objects for the bucket.
  
     5.2    &nbsp; The destination bucket should be already created in the tenancy and cannot have versioning enabled.
  
     5.2.   &nbsp; The destination bucket cannot have retention rules. 
  
     5.3.   &nbsp; The format should be *PolicyName::DestinationRegion::DestinationBucketName*.
  

6.  **Lifecycle Policy Name:**  Name of the lifecycle policy. Multiple rules can be mentioned in new rows keeping all other details same.
  
7.  **Lifecycle Target and Action:**  For Multipart-uploads,  Object filters are not required and Rule Period can only be in Days.
 
  
    > **_NOTE:_**  If you have Auto-tiering mode set to Enabled, you cannot create a object lifecycle policy rule with the action set as Infrequent Access. 
  
8. **Lifecycle Rule Period:** Its a combination of TimeAmount (It should be number of Days/Years) and TimeUnit (It should be either in DAYS and YEARS). The format should be                      *TimeAmount::TimeUnit*
  
9. **Lifecyle Exclusion Patterns/Lifecycle Inclusion Patterns/Lifecycle Inclusion Prefixes:** Add the object name filter patterns here.


## Budgets Tab

The Budgets tab in CD3 Excel sheet can be used to create OCI Budgets and Budget Alert rules.

Upon executing setUpCloud.py, choose `Cost Management` from the main menu and `Budgets` from its sub-options to create Budgets/Budget Alert Rules in OCI Tenancy.


<span style="color: teal; font-weight: bold;">Output Files:</span>   ```<outdir>/<region>/<service_dir>/<prefix>_budgets.auto.tfvars```

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Billing & Cost Management -> Cost Management -> Budget```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_budgets/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 




## Quotas Tab

The Quotas tab in CD3 Excel sheet can be used to create OCI Quota policies.

Upon executing setUpCloud.py, choose `Governance` from the main menu and `Quotas` from its sub-options to create Quota policies in OCI Tenancy.


<span style="color: teal; font-weight: bold;">Output Files:</span>   ```<outdir>/<region>/<service_dir>/<prefix>_quotas.auto.tfvars``` 

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Governance & Administration -> Tenancy Managememt -> Quota Policies```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_quotas/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 


  
## KMS Tab

The KMS tab in CD3 Excel sheet can be used to create OCI Vaults and Keys in the OCI tenancy.

Upon executing setUpCloud.py, choose `Security` from the main menu and `Add/Modify/Delete KMS (Keys/Vaults)` from its sub-options to create Keys/Vaults in OCI Tenancy.

<span style="color: teal; font-weight: bold;">Output File:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_kms.auto.tfvars``` 

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Identity & Security -> Key Management & Secret Management```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_kms/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 




**Toolkit currently supports:** 
 
 - Creation of **DEFAULT** or **VIRTUAL PRIVATE** vaults.

 - Replication of Default(Virtual) and Virtual Private Vaults across regions. 

!!! Important

    Check point no: **10** in [Known Behaviour](./knownbehaviour.md#terraform-behavior) for OCI Vault Replication resource terraform import behaviour. 
   
 - Creation of Master Encryption Keys (MEKs) for all the OCI supported Key shapes: AES, RSA and ECDSA.

 - Enabling Auto Rotation for the MEKs in Virtual Private Vaults.

 **Toolkit currently doesn't support:**

  - Dedicated Key Management
  
  - External Key Management

  - Private endpoints

  - Secrets 
  

## ZPR Tab

The ZPR tabs in CD3 Excel sheet can be used to create OCI ZPR namespaces, attributes and policies in the OCI tenancy.

Upon executing setUpCloud.py, choose `Security` from the main menu then `ZPR` from its sub-options and then `Add/Modify/Delete ZPR Namespaces and Attributes` to create ZPR namespace and attributes in OCI Tenancy.
Chose `Add/Modify/Delete ZPR Policies` to create ZPR policies in OCI Tenancy.

<span style="color: teal; font-weight: bold;">Output File:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_zpr.auto.tfvars``` 

<span style="color: teal; font-weight: bold;">Output File:</span>  ```<outdir>/<region>/<service_dir>/<prefix>_zpr-policies.auto.tfvars``` 

<span style="color: teal; font-weight: bold;">OCI Console Path:</span>  ```Identity & Security -> Zero Trust Packet Routing```


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_zpr/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 

<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<a href="#backup-info" title="When a menu option is re-run, existing .auto.tfvars files are automatically backed up to this path for easy recovery and comparison" style="text-decoration: none; color: teal; font-weight: normal;">(?)</a>
<code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_zpr-policies/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 


## Cloud Guard

There is currently no tab for cloud guard in the CD3 excel sheet.

Upon executing setUpCloud.py, choose `Security` from the main menu and `Enable Cloud Guard` from its sub-options will enable Cloud Guard for the tenancy from specified reporting region. It will also clone the Oracle Managed detector and responder recipes in the specified compartment and create a target for that compartment.

<span style="color: teal; font-weight: bold;">Output File:</span>

| File name | Description|
|---|---|
|cis-cloudguard.auto.tfvars | TF variables file for enabling cloud guard and creating target for specified compartment. |

<a href="../terraform/security">Click here to view sample auto.tfvars for Security components </a> 

<br>

<h3 id="backup-info">About Backup Path</h3>

When you re-run a menu option in the setUpCloud .py, any previously generated `.auto.tfvars` files will be automatically backed up to: <code>&lt;outdir&gt;/&lt;region&gt;/&lt;service_dir&gt;/backup_&lt;service&gt;/</code>.

These backups help you recover previous configurations in case of mistakes, rollbacks, or comparisons during repeated runs of the same operation.

<br>

## ADB-Azure

The ADB-Azure tab in CD3-Azure-template.xlsx can be used to create ADB@Azure in the Azure subscription.
This will automatically provision ADB in the linked OCI tenancy.

Upon executing setUpCloud.py, choose `Create DB @Azure` from the main menu and `Add/Modify/Delete ADB @Azure` from its sub-options to create ADB@Azure.

<span style="color: teal; font-weight: bold;">Output File:</span>  ```<outdir>/<prefix>_adb-azure.auto.tfvars``` 


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<code>&lt;outdir&gt;/backup_adb-azure/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 

<!--
## ADB-AWS

The ADB-AWS tab in CD3-AWS-template.xlsx can be used to create ADB@AWS in the AWS account.
This will automatically provision ADB in the linked OCI tenancy.

Upon executing setUpCloud.py, choose `Create DB @AWS` from the main menu and `Add/Modify/Delete ADB @AWS` from its sub-options to create ADB@AWS.

<span style="color: teal; font-weight: bold;">Output File:</span>  ```<outdir>/<prefix>_adb-aws.auto.tfvars``` 


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<code>&lt;outdir&gt;/backup_adb-aws/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 

-->

## ADB-GCP

The ADB-GCP tab in CD3-GCP-template.xlsx can be used to create ADB@GCP in the GCP account
This will automatically provision ADB in the linked OCI tenancy.

Upon executing setUpCloud.py, choose `Create DB @GCP` from the main menu and `Add/Modify/Delete ADB @GCP` from its sub-options to create ADB@GCP.

<span style="color: teal; font-weight: bold;">Output File:</span>  ```<outdir>/<prefix>_adb-gcp.auto.tfvars``` 


<span style="color: teal; font-weight: bold;">
  Backup Path for previous outputs:
</span>
<code>&lt;outdir&gt;/backup_adb-gcp/&lt;Date&gt;-&lt;Month&gt;-&lt;Time&gt;</code> 



