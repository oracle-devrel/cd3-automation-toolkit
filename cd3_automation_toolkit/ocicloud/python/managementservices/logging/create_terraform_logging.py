#!/usr/bin/python3
# Copyright (c) 2026, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
# Read the Logging worksheet and generate separate log-group and service-log tfvars.

import datetime
import shutil
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from common.python.commonTools import commonTools
from ocicloud.python.ociCommonTools import ociCommonTools


# All logging services and group-only entries are read from this one worksheet.
LOGGING_SHEET = "Logging"


# OCI service names map to the existing Terraform input variables and module/file names.
LOGGING_VARIABLES = {
    "flowlogs": "vcn_flow_logs",
    "loadbalancer": "lb_logs",
    "objectstorage": "object_storage_logs",
    "filestorage": "file_storage_logs",
    "ocinetworkfirewall": "firewall_logs",
}
LOGGING_MODULES = {
    "flowlogs": "vcn-flow-logs",
    "loadbalancer": "lb-logs",
    "objectstorage": "object-storage-logs",
    "filestorage": "file-storage-logs",
    "ocinetworkfirewall": "firewall-logs",
}


def _cell(row, column, default=""):
    """Read a column by name and treat empty Excel cells as the supplied default."""
    # Column access uses its name rather than position; missing cells can use a default.
    value = row.get(column, "")
    # Pandas represents blank cells as NaN; treat that the same as an absent value.
    if value is None or str(value).strip().lower() == "nan":
        return default
    # Normalize surrounding whitespace while keeping the actual cell content as text.
    value = str(value).strip()
    return value if value else default


def logging_capture_filter_column(columns):
    """Find the optional capture-filter column without depending on capitalization."""
    for column in columns:
        if str(column).strip().lower() == "capture filter":
            return column
    return None


def _compartment(value):
    """Preserve OCIDs and normalize names to existing Terraform compartment map keys."""
    # Direct compartment OCIDs bypass Terraform name normalization.
    if value.startswith("ocid1."):
        return value
    # Keep the special root alias; other names must match compartment_ocids map keys.
    return "root" if value.lower() == "root" else commonTools.check_tf_variable(value)


def _tags(row, service_log=False):
    """Read group or service-log tag columns."""
    tags = {"defined_tags": [], "freeform_tags": []}
    for source_column in row.keys():
        columnname = str(source_column).strip()
        # Only optional Log tag columns belong to a service log; shared columns belong to groups.
        if service_log:
            if not columnname.lower().startswith("log "):
                continue
            columnname = columnname[4:]
        if columnname.lower() not in ("defined tags", "freeform tags"):
            continue
        columnvalue = _cell(row, source_column)
        if not columnvalue:
            continue
        if columnname.lower() in ociCommonTools.tagColumns:
            tempdict = ociCommonTools.split_tag_values(columnname, columnvalue, {})
            # Keep pairs suitable for group merging and retain equals signs inside tag values.
            for name, pairs in tempdict.items():
                for pair in pairs:
                    if len(pair) < 2 or not pair[0].strip():
                        raise ValueError("Invalid " + str(source_column) + ": use Key=Value separated by semicolons.")
                tempdict[name] = [[pair[0].strip(), "=".join(pair[1:]).strip()] for pair in pairs]
            tags.update(tempdict)
    return tags


def _backup_logging_file(output, resource, filename):
    """Archive an existing file using the shared service backup convention."""
    path = Path(output) / filename
    if not path.is_file():
        return
    try:
        # Back up an existing file before replacing it.
        commonTools.backup_file(str(output), resource, filename)
    except shutil.Error as error:
        # A second run within the same second can collide with the shared helper's timestamp.
        # Preserve both backups without changing the helper used by other services.
        if "already exists" not in str(error):
            raise
        timestamp = datetime.datetime.now().strftime("%d-%m-%H%M%S-%f")
        backup = Path(output) / ("backup_" + resource) / timestamp
        backup.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(backup / filename))




def _escape_logging_string(value):
    """Prepare a string for the ordinary quoted values used in the Jinja templates."""
    # Escape existing slashes before adding escapes for quotes and control characters.
    text = str(value).replace("\\", "\\\\").replace('"', '\\"')
    for code in range(32):
        text = text.replace(chr(code), "\\u" + format(code, "04x"))
    # Terraform must retain these sequences literally when they occur in Excel values.
    return text.replace("${", "$${").replace("%{", "%%{")




def logging_group_reference(value, compartment):
    """Return the group name, its compartment, and the reference written to tfvars."""
    # An OCID references an existing group; no group resource is generated for it.
    if value.startswith("ocid1.loggroup."):
        return value, None, value
    # Log groups and logs share the row's Compartment Name; compartment prefixes are unsupported.
    if "@" in value:
        raise ValueError("Log Group Name must be a name or log-group OCID; use Compartment Name for its compartment.")
    return value, _compartment(compartment), value


def logging_group_identity(region, compartment, name, ct):
    # Region and resolved compartment distinguish same-named groups in different locations.
    # Resolve available compartment aliases to OCIDs so a name and its OCID deduplicate together.
    compartment_ids = {
        _compartment(key): value
        for key, value in getattr(ct, "ntk_compartment_ids", {}).items()
    }
    compartment_key = _compartment(compartment)
    compartment_id = compartment_ids.get(compartment_key, compartment_key)
    return region, compartment_id, name


def create_terraform_logs(inputfile, outdir, service_dir, prefix, ct, regions=None, groups_only=False):
    """Read Logging rows and generate regional group and service-log tfvars."""
    filename = inputfile
    sheetName = LOGGING_SHEET
    file_loader = FileSystemLoader(f'{Path(__file__).parent}/templates')
    env = Environment(loader=file_loader, keep_trailing_newline=True, trim_blocks=True, lstrip_blocks=True)

    df, _ = commonTools.read_cd3(filename, sheetName)
    # Ignore completely empty rows before processing populated rows in worksheet order.
    df = df.dropna(how="all")
    # Collect service rows separately for each region while deduplicating groups across services.
    logs = {service: {} for service in LOGGING_VARIABLES}
    groups = {}
    group_keys = {}
    log_keys = {}
    for row_index in df.index:
        row = df.loc[row_index]
        region = _cell(row, "Region").lower()
        # Stop at the worksheet marker; examples or other rows below it are not input.
        if region in commonTools.endNames:
            break
        compartment = _cell(row, "Compartment Name")
        group = _cell(row, "Log Group Name")
        name = _cell(row, "Log Display Name")
        service = _cell(row, "Log Service")
        resource = _cell(row, "Source Resource Name")
        category = _cell(row, "Log Category")
        # Every group or service row needs a subscribed region, compartment and group reference.
        if region not in ct.all_regions or not compartment or not group:
            raise ValueError("Logging row " + str(row_index + 3) + ": valid Region, Compartment Name and Log Group Name are required.")
        # A row with no service-log fields manages only the group and its tags.
        group_only = not any((name, service, resource, category))
        tags = _tags(row)
        # Resolve the group in Compartment Name; an existing group OCID creates no group resource.
        group_name, group_compartment, group_reference = logging_group_reference(
            group, compartment
        )
        # An existing group OCID returns no group compartment, so it creates no group resource.
        if group_compartment is not None:
            identity = logging_group_identity(region, group_compartment, group_name, ct)
            group_key = commonTools.check_tf_variable(group_name)
            key_scope = (region, group_key)
            previous = group_keys.get(key_scope)
            # Repeated references reuse one group; distinct groups cannot share a creation key.
            if previous is not None and previous[0] != identity:
                print(
                    "Logging row " + str(row_index + 3) + ": Log Group Name " + repr(group_name)
                    + " conflicts with row " + str(previous[1]) + " for Terraform key " + repr(group_key)
                    + " in region " + region + ". Use a unique log group name within this region.\n"
                )
            group_keys.setdefault(key_scope, (identity, row_index + 3))
            # Repeated rows share one group per region/compartment/name, across all services.
            if identity not in groups:
                groups[identity] = {
                    "key": group_key,
                    "display_name": group_name,
                    "compartment_id": group_compartment,
                    "defined_tags": [],
                    "freeform_tags": [],
                }
            # Description is optional; omit it when the column is absent or the cell is blank.
            # A later blank row must not erase a supplied description for the same group.
            description = _cell(row, "Description")
            if description:
                groups[identity]["description"] = description
            # Every row for this group can supply shared group tags. Merge supplied keys
            # so a blank group-only or service row never clears tags from another row.
            # If a supplied key is repeated, the last non-empty cell containing it wins.
            for tag_type, pairs in tags.items():
                merged = dict(groups[identity][tag_type])
                merged.update(dict(pairs))
                groups[identity][tag_type] = list(merged.items())
        # Do not create a service-log entry for a group-only row.
        if group_only:
            continue
        # Read service-log tags independently; missing log-specific columns produce empty tags.
        log_tags = _tags(row, service_log=True)
        # Reject unsupported services or incomplete log rows before any output file is written.
        if service not in LOGGING_VARIABLES or not all((name, resource, category)):
            raise ValueError(
                "Logging row " + str(row_index + 3) + ": Log Display Name, supported Log Service, "
                "Source Resource Name and Log Category are required for a service log."
            )
        # Translate VCN::Subnet into the separate Terraform lookup inputs.
        vcn_id = None
        if service == "flowlogs" and "::" in resource:
            parts = [part.strip() for part in resource.split("::")]
            if len(parts) != 2 or not all(parts):
                raise ValueError("Logging row " + str(row_index + 3) + ": use VCN Name::Subnet Name.")
            # VCN::Subnet selects a subnet, so only subnet-level categories are valid for this format.
            if category not in ("all", "subnet"):
                raise ValueError("Logging row " + str(row_index + 3) + ": VCN::Subnet selections require Log Category all or subnet.")
            vcn_id, resource = parts
            # Each row represents one subnet; the former VCN::all fan-out shortcut is not supported.
            if resource.lower() == "all":
                raise ValueError("Logging row " + str(row_index + 3) + ": specify VCN Name::Subnet Name; ::all is not supported.")
        # Excel boolean text becomes the lowercase Terraform literal; an empty cell defaults to true.
        enabled = _cell(row, "Is Enabled", "true").lower()
        if enabled not in ("true", "false"):
            raise ValueError("Logging row " + str(row_index + 3) + ": Is Enabled must be True or False.")
        # Accept Excel numeric cells, default retention to 30 days, and enforce supported increments.
        retention = float(_cell(row, "Retention Duration (Days)", "30"))
        if retention not in (30, 60, 90, 120, 150, 180):
            raise ValueError("Logging row " + str(row_index + 3) + ": unsupported Retention Duration (Days).")
        # VNIC names are not resolved here, so a VNIC-category log must supply its VNIC OCID.
        if service == "flowlogs" and category == "vnic" and not resource.startswith("ocid1.vnic."):
            raise ValueError("Logging row " + str(row_index + 3) + ": VNIC logs require the VNIC OCID.")
        # Compartment Name scopes both the log and its group. Source Compartment Name
        # scopes source discovery only, falling back to Compartment Name when blank or absent.
        tempStr = {
            "key": service + "_" + commonTools.check_tf_variable(name),
            "display_name": name,
            "compartment_id": _compartment(compartment),
            "source_compartment_id": _compartment(_cell(row, "Source Compartment Name", compartment)),
            "log_group_id": group_reference,
            # These constants are controlled by this service-log workflow, not Excel inputs.
            "log_type": "SERVICE",
            "source_type": "OCISERVICE",
            "resource": resource,
            "vcn_id": vcn_id,
            "category": category,
            "service": service,
            "is_enabled": enabled,
            "retention_duration": int(retention),
        }
        # Read this optional column only for flow logs; absent or blank cells leave parameters unchanged.
        if service == "flowlogs":
            capture_filter_column = logging_capture_filter_column(row.keys())
            capture_filter = _cell(row, capture_filter_column) if capture_filter_column else ""
            if capture_filter:
                if not capture_filter.startswith("ocid1.capturefilter."):
                    parts = [part.strip() for part in capture_filter.split("@")]
                    if len(parts) != 2 or not all(parts):
                        raise ValueError(
                            "Logging row " + str(row_index + 3)
                            + ": Capture Filter must be an OCID or Compartment Name@Capture filter name."
                        )
                    # Terraform resolves names; normalize only the compartment map key.
                    capture_filter = _compartment(parts[0]) + "@" + parts[1]
                tempStr["capture_filter"] = capture_filter
        # Apply the selected service-log tags independently of the group's shared tags.
        tempStr.update(log_tags)
        key_scope = (region, service, tempStr["key"])
        if not groups_only and key_scope in log_keys:
            print(
                "Logging row " + str(row_index + 3) + ": Log Display Name " + repr(name)
                + " conflicts with row " + str(log_keys[key_scope]) + " for Terraform key "
                + repr(tempStr["key"]) + " in service " + service + ", region " + region
                + ". Use a unique log name for this service and region.\n"
            )
        log_keys.setdefault(key_scope, row_index + 3)
        # Keep each service's rows in input order within its region.
        logs[service].setdefault(region, []).append(tempStr)
    # Keep groups in their input order so existing Terraform keys stay stable.
    groups_by_region = {}
    for identity, group in groups.items():
        groups_by_region.setdefault(identity[0], []).append(group)

    # Create follows worksheet regions; export supplies its explicit regional selection.
    if regions is None:
        regions = list(groups_by_region)
        if not groups_only:
            for service_rows in logs.values():
                for region in service_rows:
                    if region not in regions:
                        regions.append(region)

    # Each resource keeps a separate auto.tfvars file in the same logging directory.
    resources = [("log-groups", "log-groups-template", "log_groups", groups_by_region)]
    if not groups_only:
        for service, variable in LOGGING_VARIABLES.items():
            resources.append((LOGGING_MODULES[service], "logs-template", variable, logs[service]))

    changed_regions = []
    for resource, template_name, variable_name, rows_by_region in resources:
        template = env.get_template(template_name)
        auto_tfvars_filename = prefix + "_" + resource + ".auto.tfvars"
        tfStr = {}
        for region in regions:
            reg_out_dir = Path(outdir) / region / service_dir
            outfile = reg_out_dir / auto_tfvars_filename
            rows = rows_by_region.get(region, [])
            # Remove an older file when this selected region no longer has entries.
            if not rows:
                if outfile.is_file():
                    _backup_logging_file(reg_out_dir, resource, auto_tfvars_filename)
                    if region not in changed_regions:
                        changed_regions.append(region)
                    print(str(outfile) + " removed because no entries remain.")
                continue

            keys = [row["key"] for row in rows]
            tfStr[region] = ""
            for row, key in zip(rows, keys):
                tempStr = row.copy()
                tempStr["key"] = key
                tempStr["count"] = 1
                # Escape quoted values while retaining the raw identity used by import commands.
                for columnname, columnvalue in tempStr.items():
                    if isinstance(columnvalue, str):
                        tempStr[columnname] = _escape_logging_string(columnvalue)
                for tag_type in ("defined_tags", "freeform_tags"):
                    tempStr[tag_type] = [
                        [_escape_logging_string(key), _escape_logging_string(value)]
                        for key, value in row[tag_type]
                    ]
                tfStr[region] += template.render(tempStr)

            # Render the file skeleton and write only this resource's selected regional output.
            label = "Log Groups" if resource == "log-groups" else "Logs"
            src = "  ##Add New " + label + " for " + region + " here##"
            tfStr[region] = template.render(count=0, region=region, variable_name=variable_name).replace(src, tfStr[region] + src, 1)
            reg_out_dir.mkdir(parents=True, exist_ok=True)
            _backup_logging_file(reg_out_dir, resource, auto_tfvars_filename)
            with open(outfile, "w") as oname:
                oname.write(tfStr[region])
            if region not in changed_regions:
                changed_regions.append(region)
            print(str(outfile) + " containing TF for " + resource + " has been created for region " + region)
    return changed_regions


def create_terraform_log_groups(inputfile, outdir, service_dir, prefix, ct, regions=None):
    """Generate only group tfvars using the same worksheet and group deduplication rules."""
    return create_terraform_logs(inputfile, outdir, service_dir, prefix, ct, regions=regions, groups_only=True)
