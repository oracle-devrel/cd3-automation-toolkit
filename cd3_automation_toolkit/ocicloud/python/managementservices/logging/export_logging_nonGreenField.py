#!/usr/bin/python3
# Copyright (c) 2026, Oracle and/or its affiliates. All rights reserved.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.

import json
import os
import shlex
import subprocess as sp
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter

import oci
from common.python.commonTools import commonTools
from ocicloud.python.ociCommonTools import ociCommonTools
from .create_terraform_logging import (
    LOGGING_SHEET,
    LOGGING_VARIABLES,
    LOGGING_MODULES,
    logging_group_identity,
    logging_group_reference,
    logging_capture_filter_column,
    _compartment,
    _backup_logging_file,
)


def _logging_source_details(resource, config, signer, clients, cache):
    """Resolve readable source names using cached OCI lookups, with OCID fallback."""
    # Read the service source rather than the log OCID; the source is what the worksheet references.
    source = resource.configuration.source
    source_id = source.resource
    # A log's configuration compartment is not a reliable source-resource lookup scope.
    # Resolve the source object's own compartment, independently of its log group.
    compartment_id = ""

    # Cache name lookups per region. If a source cannot be read, retain its usable OCID.
    def get_resource(service, operation, *args):
        key = (service, operation) + args
        # Look up each service/operation/OCID combination once per exported region.
        if key not in cache:
            try:
                # Create a service client lazily, only when a source requires that service's API.
                if service not in clients:
                    client_type = {
                        "network": oci.core.VirtualNetworkClient,
                        "loadbalancer": oci.load_balancer.LoadBalancerClient,
                        "filestorage": oci.file_storage.FileStorageClient,
                        "firewall": oci.network_firewall.NetworkFirewallClient,
                        "objectstorage": oci.object_storage.ObjectStorageClient,
                    }[service]
                    clients[service] = client_type(config=config, signer=signer,
                        retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY)
                # Fetch the requested source object and retain it for later rows referencing the same resource.
                cache[key] = getattr(clients[service], operation)(*args).data
            except oci.exceptions.ServiceError:
                # Keep the usable OCID when the resource is unavailable or inaccessible.
                # Cache failed lookups too, preventing repeated calls for an unreadable resource.
                cache[key] = None
        return cache[key]

    service = getattr(source, "service", None)
    if service == "objectstorage":
        # Bucket names are tenancy-wide; discover the namespace once, then read each bucket.
        namespace = get_resource("objectstorage", "get_namespace")
        if namespace:
            bucket = get_resource("objectstorage", "get_bucket", namespace, source_id)
            if bucket is not None:
                return source_id, bucket.compartment_id or ""
        return source_id, ""
    if service == "flowlogs":
        # A subnet source needs both its subnet and parent VCN names to form VCN::Subnet.
        if source_id.startswith("ocid1.subnet."):
            subnet = get_resource("network", "get_subnet", source_id)
            if subnet is not None:
                compartment_id = subnet.compartment_id or ""
                if subnet.display_name:
                    vcn = get_resource("network", "get_vcn", subnet.vcn_id)
                    if vcn is not None and vcn.display_name:
                        return vcn.display_name + "::" + subnet.display_name, compartment_id
        # VCN-level flow logs reference only the VCN display name, not an individual subnet.
        elif source_id.startswith("ocid1.vcn."):
            vcn = get_resource("network", "get_vcn", source_id)
            if vcn is not None:
                compartment_id = vcn.compartment_id or ""
                if vcn.display_name:
                    return vcn.display_name, compartment_id
        elif source_id.startswith("ocid1.vnic."):
            # Keep VNIC OCIDs as create inputs, but discover their actual source compartment.
            vnic = get_resource("network", "get_vnic", source_id)
            if vnic is not None:
                compartment_id = vnic.compartment_id or ""
    elif service in ("loadbalancer", "filestorage", "ocinetworkfirewall"):
        # Choose the existing OCI GET operation that exposes the source resource's display name.
        lookup = {
            "loadbalancer": ("loadbalancer", "get_load_balancer"),
            "filestorage": ("filestorage", "get_mount_target"),
            "ocinetworkfirewall": ("firewall", "get_network_firewall"),
        }[service]
        target = get_resource(lookup[0], lookup[1], source_id)
        if target is not None:
            compartment_id = target.compartment_id or ""
            if target.display_name:
                return target.display_name, compartment_id
    # If a usable name could not be resolved, keep the original OCID for subsequent Terraform generation.
    return source_id, compartment_id


def _logging_source_compartment_name(compartment_id, config, signer, ct, clients, cache):
    """Resolve the actual source compartment name, including unselected compartments."""
    if not compartment_id:
        return ""
    name = next((name for name, ocid in ct.ntk_compartment_ids.items()
                 if ocid == compartment_id), None)
    if name is not None:
        return name
    if compartment_id == config.get("tenancy"):
        return "root"
    # Share one identity client and cache each compartment lookup across service rows.
    key = ("source_compartment_name", compartment_id)
    if key not in cache:
        try:
            if "identity" not in clients:
                clients["identity"] = oci.identity.IdentityClient(
                    config=config, signer=signer,
                    retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
                )
            cache[key] = clients["identity"].get_compartment(compartment_id).data.name
        except oci.exceptions.ServiceError:
            # Preserve the discovered compartment OCID if its name cannot be read.
            cache[key] = compartment_id
    return cache[key]


def _logging_capture_filter_name(resource, config, signer, ct, clients, cache):
    """Resolve an existing flow-log filter to CompartmentName@CaptureFilterName."""
    source = resource.configuration.source
    if source.service != "flowlogs":
        return ""
    capture_filter_id = (source.parameters or {}).get("capture_filter")
    if not capture_filter_id:
        return ""
    # Logs sharing a capture filter need only one lookup per exported region.
    cache_key = ("capture_filter_name", capture_filter_id)
    if cache_key in cache:
        return cache[cache_key]
    try:
        # Reuse the network client already used to resolve flow-log source names.
        if "network" not in clients:
            clients["network"] = oci.core.VirtualNetworkClient(
                config=config, signer=signer,
                retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
            )
        capture_filter = clients["network"].get_capture_filter(capture_filter_id).data
        compartment_id = capture_filter.compartment_id
        compartment_name = next(
            (name for name, ocid in ct.ntk_compartment_ids.items() if ocid == compartment_id),
            None,
        )
        # The filter can be in a compartment outside the selected log compartments.
        if compartment_name is None:
            if compartment_id == config.get("tenancy"):
                compartment_name = "root"
            else:
                compartment_key = ("capture_filter_compartment", compartment_id)
                if compartment_key not in cache:
                    if "identity" not in clients:
                        clients["identity"] = oci.identity.IdentityClient(
                            config=config, signer=signer,
                            retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
                        )
                    cache[compartment_key] = clients["identity"].get_compartment(compartment_id).data.name
                compartment_name = cache[compartment_key]
        cache[cache_key] = compartment_name + "@" + capture_filter.display_name
    except oci.exceptions.ServiceError:
        # Continue the export without substituting an OCID into this name-only column.
        print("Unable to resolve the capture filter for log " + resource.display_name
              + "; Capture Filter is left blank.")
        cache[cache_key] = ""
    return cache[cache_key]


def print_logging(region, compartment, resource, values_for_column, sheet_dict, ct, group,
                  log_group_name=None, source_name=None, source_compartment_id=None,
                  capture_filter_name="", source_compartment_name=None):
    """Write a service-log row, using log-group tags in the shared tag columns."""
    # Fill columns by header name; special columns use readable references instead of raw API fields.
    capture_filter_column = logging_capture_filter_column(values_for_column)
    for header in values_for_column:
        if header == 'Region':
            values_for_column[header].append(region.capitalize())
        elif header == 'Compartment Name':
            values_for_column[header].append(compartment)
        elif header == 'Log Group Name':
            values_for_column[header].append(log_group_name or resource.log_group_id)
        elif header == 'Description':
            # The optional description belongs to the group, not the individual service log.
            values_for_column[header].append(group.description or "")
        elif header == 'Source Resource Name':
            values_for_column[header].append(source_name or resource.configuration.source.resource)
        # Prefer the actual source compartment; use its readable name when present in the compartment map.
        elif header == 'Source Compartment Name':
            # Never substitute the log compartment when source discovery failed.
            source_id = source_compartment_id or ""
            compartment_name = source_compartment_name
            if compartment_name is None:
                compartment_name = next((name for name, ocid in ct.ntk_compartment_ids.items() if ocid == source_id), source_id)
            values_for_column[header].append(compartment_name)
        elif header == capture_filter_column:
            # The optional column uses a readable compartment-qualified filter name.
            values_for_column[header].append(capture_filter_name)
        elif str(header).strip().casefold() in ('log defined tags', 'log freeform tags'):
            # Optional log-tag columns receive only this service log's tags.
            # Iterating existing workbook headers leaves absent optional columns untouched.
            ociCommonTools.export_tags(resource, header, values_for_column)
        elif str(header).strip().casefold() in ('defined tags', 'freeform tags'):
            # Shared tag columns continue to describe the group, independently of log tags.
            ociCommonTools.export_tags(group, header, values_for_column)
        # Other supported columns are populated through the shared Excel_Columns mapping helper.
        else:
            ociCommonTools.export_extra_columns([resource], header, sheet_dict, values_for_column)


def print_logging_group(region, compartment, group, values_for_column):
    """Write a group-only row, including groups that have no supported service logs."""
    # Populate only group fields and tags; leave all service-log columns blank on group-only rows.
    for header in values_for_column:
        if header == "Region":
            values_for_column[header].append(region.capitalize())
        elif header == "Compartment Name":
            values_for_column[header].append(compartment)
        elif header == "Log Group Name":
            values_for_column[header].append(group.display_name)
        elif header == "Description":
            # Export this field only when the user workbook contains the optional column.
            values_for_column[header].append(group.description or "")
        elif str(header).strip().casefold() in ('defined tags', 'freeform tags'):
            ociCommonTools.export_tags(group, header, values_for_column)
        else:
            values_for_column[header].append("")


def _restore_category_defaults(sheet):
    """Keep first-category formulas available for new rows after an export."""
    # Only templates containing our dependent-list names support automatic category defaults.
    if "CD3_LOG_CATEGORY_flowlogs" not in sheet.parent.defined_names:
        return
    headers = {cell.value: cell.column for cell in sheet[2] if cell.value}
    if "Log Service" not in headers or "Log Category" not in headers:
        return
    service_column = headers["Log Service"]
    category_column = headers["Log Category"]
    # Follow the category validation range rather than assuming a fixed column or row limit.
    last_row = 2
    for validation in sheet.data_validations.dataValidation:
        for cell_range in validation.sqref.ranges:
            if cell_range.min_col <= category_column <= cell_range.max_col:
                last_row = max(last_row, cell_range.max_row)
    service_letter = get_column_letter(service_column)
    for row in range(3, last_row + 1):
        category = sheet.cell(row, category_column)
        # Exported categories and manual selections remain literal values. Only empty rows
        # need a formula; their blank result is safe for the immediate Python create step.
        if sheet.cell(row, service_column).value in (None, "") and category.value in (None, ""):
            reference = "$" + service_letter + str(row)
            category.value = (
                '=IF(' + reference + '="","",IFERROR(INDEX(INDIRECT("CD3_LOG_CATEGORY_"&'
                + reference + '),1),""))'
            )


def _finish_logging_export(inputfile):
    """Clear previous duplicate warnings and restore category defaults after a successful export."""
    book = load_workbook(inputfile)
    sheet = book[LOGGING_SHEET]
    for row in sheet.iter_rows(min_row=3):
        for cell in row:
            if (
                cell.fill.patternType == "solid"
                and cell.fill.fgColor.type == "rgb"
                and cell.fill.fgColor.rgb == "FFFFC7CE"
            ):
                cell.fill = PatternFill()
    _restore_category_defaults(sheet)
    book.save(inputfile)
    book.close()


def _validate_logging_export(records, region):
    """Reject conflicting group or service-log keys before writing any export output."""
    for module, module_records in records.items():
        seen = {}
        for record in module_records:
            row = record["row"]
            key = row["key"]
            if key in seen:
                previous = seen[key]
                print(
                    "Logging export for region " + region + ": duplicate Terraform key " + repr(key)
                    + " in " + module + " for " + repr(previous["row"]["compartment_id"])
                    + " and " + repr(row["compartment_id"]) + ". Conflicting OCI resources: "
                    + previous["import_id"] + " and " + record["import_id"]
                    + ". Continuing with export\n"
                )
            seen[key] = record


def _logging_import_row(resource, compartment, group_name, source_name):
    """Build the same resource identity that create uses for Terraform map keys."""
    source = resource.configuration.source
    # Resolve the worksheet group reference using the shared create-workflow helper.
    _, _, group_reference = logging_group_reference(group_name.strip(), compartment)
    source_resource = (source_name or source.resource).strip()
    vcn_id = None
    # Create separates VCN::Subnet into these two fields before allocating Terraform keys.
    if source.service == "flowlogs" and "::" in source_resource:
        vcn_id, source_resource = [part.strip() for part in source_resource.split("::")]
    return {
        "key": source.service + "_" + commonTools.check_tf_variable(resource.display_name.strip()),
        "display_name": resource.display_name.strip(),
        "compartment_id": _compartment(compartment),
        "service": source.service,
        "log_group_id": group_reference,
        "resource": source_resource,
        "vcn_id": vcn_id,
        "category": source.category,
    }


def _write_import_scripts(output, records, state_addresses, ct):
    """Write separate import scripts for validated group and service-log keys."""
    # Keep a separate script for groups and for each service, even in the combined export.
    for module, module_records in records.items():
        commands = []
        # Pair each OCI import ID with exactly the key that create will write for the same row.
        for record in module_records:
            key = record["row"]["key"]
            address = "module." + module + "[" + json.dumps(key) + "]." + record["resource"]
            # Only generate an import for an address absent from the existing Terraform state.
            if address not in state_addresses:
                # Quote the executable, Terraform address and import ID so shell metacharacters stay literal.
                command = (
                    shlex.quote(ct.tf_or_tofu) + " import "
                    + shlex.quote(address) + " " + shlex.quote(record["import_id"])
                )
                commands.append(command)
        filename = "import_commands_" + module + ".sh"
        # Archive the previous script even when no new imports remain, preventing stale commands from being reused.
        # Keep a separate import backup folder for each service, as other exporters do.
        _backup_logging_file(output, "import_" + module, filename)
        # Create a script only when imports are pending; generating it does not execute Terraform imports.
        if commands:
            os.makedirs(output, exist_ok=True)
            executable = shlex.quote(ct.tf_or_tofu)
            with open(os.path.join(output, filename), "w") as script:
                # Initialize, import each resource, then show the resulting plan.
                script.write("#!/bin/bash\n")
                script.write(executable + " init\n")
                for command in commands:
                    script.write(command + "\n")
                script.write(executable + " plan\n")
            print("Created " + os.path.join(output, filename))
    # Archive the obsolete combined script now that each service has a separate import script.
    legacy = "import_commands_logging.sh"
    _backup_logging_file(output, "import_logging", legacy)


def _matches_export_tags(resource, export_tags):
    """Apply the existing defined-tag selection filter to an OCI resource."""
    # Without a tag selection, every otherwise-supported resource is eligible for export.
    if not export_tags:
        return True
    # Flatten OCI's nested defined-tag namespaces into the toolkit's Namespace.Key=Value filter format.
    resource_tags = []
    for namespace, entries in (resource.defined_tags or {}).items():
        for key, value in entries.items():
            resource_tags.append(namespace + "." + key + "=" + str(value))
    # The existing export filter matches any requested tag; this does not select which tags go into Excel.
    return any(tag in resource_tags for tag in export_tags)


def _get_logging_info(region, compartment, client, region_config, signer, ct,
                      values_for_column, sheet_mapping, records, groups_by_identity,
                      exported_group_ids, source_clients, source_cache, export_tags):
    """Read one compartment's groups and logs, populate worksheet rows and collect imports."""
    groups = oci.pagination.list_call_get_all_results(
        client.list_log_groups,
        compartment_id=ct.ntk_compartment_ids[compartment],
    ).data
    # Report this compartment separately without resetting the shared Excel rows.
    group_count = 0
    log_count = 0
    for group in groups:
        # Preserve groups in non-deleting states and deduplicate compartment aliases by OCID.
        if group.lifecycle_state in ("DELETING", "DELETED") or (region, group.id) in exported_group_ids:
            continue
        # List summaries already contain the exported fields; avoid a detail request
        # for every log and keep metadata lookups cached below.
        summaries = oci.pagination.list_call_get_all_results(
            client.list_logs, log_group_id=group.id
        ).data
        selected_logs = []
        for resource in summaries:
            source = resource.configuration.source if resource.configuration else None
            # Export supported SERVICE logs even when FAILED, INACTIVE or updating.
            # Lifecycle state must not hide their configuration or import commands.
            if (
                resource.lifecycle_state in ("DELETING", "DELETED")
                or resource.log_type != "SERVICE"
                or source is None
                or source.service not in LOGGING_VARIABLES
            ):
                continue
            # Keep the existing resource-selection filter; exported tag columns still come only from the group.
            if not _matches_export_tags(resource, export_tags):
                continue
            selected_logs.append(resource)
        # Retain a matching empty group, or a group needed by a selected log, even when group/log tags differ.
        if not selected_logs and not _matches_export_tags(group, export_tags):
            continue
        exported_group_ids.add((region, group.id))
        group_count += 1
        log_count += len(selected_logs)
        # A service row carries its group's name, compartment and tags.
        # Only groups without supported service logs need a separate group-only row.
        group_compartment_id = group.compartment_id or ct.ntk_compartment_ids[compartment]
        separate_group_row = not selected_logs
        # The group import points to its own row, or to the first service row representing it.
        group_excel_row = len(values_for_column["Region"]) + 3
        if separate_group_row:
            print_logging_group(region, compartment, group, values_for_column)
        # Build the group identity and Terraform key used by creation.
        group_row = {
            "key": commonTools.check_tf_variable(group.display_name.strip()),
            "display_name": group.display_name.strip(),
            "compartment_id": _compartment(compartment),
        }
        identity = logging_group_identity(region, compartment, group.display_name.strip(), ct)
        # Distinct OCI groups must not collapse into a single worksheet group reference.
        if identity in groups_by_identity and groups_by_identity[identity] != group.id:
            print(
                "Logging export for region " + region + ": duplicate log group " + repr(group.display_name)
                + " in compartment " + repr(compartment) + ". Conflicting OCI resources: "
                + groups_by_identity[identity] + " and " + group.id
                + ". Continuing with export\n"
            )
        # Schedule one group import per region/compartment/name, independent of its number of service logs.
        if identity not in groups_by_identity:
            records["log-groups"].append({
                "row": group_row,
                "excel_row": group_excel_row,
                "import_id": group.id,
                "resource": "oci_logging_log_group.log_group",
            })
            groups_by_identity[identity] = group.id
        for resource in selected_logs:
            source = resource.configuration.source
            source_name, source_compartment_id = _logging_source_details(
                resource, region_config, signer, source_clients, source_cache
            )
            # Export the source resource's compartment name, even outside the selected scope.
            source_compartment_name = _logging_source_compartment_name(
                source_compartment_id, region_config, signer, ct, source_clients, source_cache
            )
            # OCI places a log in its group compartment; export one compartment for both.
            log_compartment_id = group_compartment_id
            log_compartment = next(
                (name for name, ocid in ct.ntk_compartment_ids.items()
                 if ocid == log_compartment_id),
                log_compartment_id,
            )
            group_reference = group.display_name
            # Resolve capture filters only when the user added the optional column.
            capture_filter_name = ""
            if logging_capture_filter_column(values_for_column) is not None:
                capture_filter_name = _logging_capture_filter_name(
                    resource, region_config, signer, ct, source_clients, source_cache
                )
            print_logging(
                region, log_compartment, resource, values_for_column, sheet_mapping, ct, group,
                log_group_name=group_reference, source_name=source_name,
                source_compartment_id=source_compartment_id,
                source_compartment_name=source_compartment_name,
                capture_filter_name=capture_filter_name,
            )
            # Match create's resource identity before writing service-specific imports.
            row = _logging_import_row(
                resource, log_compartment, group_reference, source_name
            )
            # Store the current Excel row and OCI composite import ID for the service-specific script.
            records[LOGGING_MODULES[source.service]].append({
                "row": row,
                "excel_row": len(values_for_column["Region"]) + 2,
                "import_id": "logGroupId/" + group.id + "/logId/" + resource.id,
                "resource": "oci_logging_log.log",
            })
    print("Logging export for " + region + " / " + compartment + ": "
          + str(group_count) + " log groups, " + str(log_count) + " service logs.")


def export_logs(inputfile, outdir, service_dir, config, signer, ct,
                export_compartments=None, export_regions=None, export_tags=None):
    """Export OCI log groups and service logs into the single Logging worksheet."""
    # An omitted region/compartment selection exports no resources; tag filtering is optional.
    export_compartments = export_compartments or []
    export_regions = export_regions or []
    export_tags = export_tags or []
    # Load the Logging mapping beside this exporter, independent of an older shared installation.
    mapping_file = Path(__file__).resolve().parents[2] / "Excel_Columns"
    with mapping_file.open() as mappings:
        sheet_mapping = json.load(mappings)[LOGGING_SHEET]
    # Initialize output lists using the workbook's actual headers, preserving user column order.
    _, values_for_column = commonTools.read_cd3(inputfile, LOGGING_SHEET)
    print("\nCD3 Excel file should not be opened during export process.")
    print("Tab Logging will be overwritten during this export process.\n")
    # Export region by region, accumulating all rows before writing Excel once.
    region_outputs = []
    exported_group_ids = set()
    for region in export_regions:
        output = os.path.join(outdir, region, service_dir)
        # Imported addresses are skipped when writing scripts; this never modifies state.
        state_addresses = set()
        try:
            state_output = sp.check_output(
                [ct.tf_or_tofu, "state", "list"], cwd=output, stderr=sp.DEVNULL
            )
            state_addresses = set(state_output.decode().splitlines())
        # A new directory or unavailable state has no known addresses, so prepare imports for all exported records.
        except (OSError, sp.CalledProcessError):
            pass
        # Use a copy of the OCI configuration for this region, leaving the caller's configuration unchanged.
        region_config = dict(config, region=ct.region_dict[region])
        client = oci.logging.LoggingManagementClient(
            config=region_config,
            signer=signer,
            retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
        )
        # Collect import records separately for groups and each service while sharing one worksheet.
        records = {"log-groups": []}
        records.update({module: [] for module in LOGGING_MODULES.values()})
        # Reset clients and lookup caches per region to avoid mixing regional resource metadata.
        source_clients = {}
        source_cache = {}
        groups_by_identity = {}
        # List groups in each selected compartment and use SDK pagination so no result page is omitted.
        for compartment in export_compartments:
            _get_logging_info(
                region, compartment, client, region_config, signer, ct,
                values_for_column, sheet_mapping, records, groups_by_identity,
                exported_group_ids, source_clients, source_cache, export_tags,
            )
        _validate_logging_export(records, region)
        region_outputs.append((output, records, state_addresses))
    # Validate every selected region before backing up or writing any output files.
    for output, records, state_addresses in region_outputs:
        _write_import_scripts(output, records, state_addresses, ct)
    commonTools.write_to_cd3(values_for_column, inputfile, LOGGING_SHEET)
    _finish_logging_export(inputfile)
    print(str(len(values_for_column["Region"])) + " rows exported into Logging.")


def export_log_groups(inputfile, outdir, service_dir, config, signer, ct,
                      export_compartments=None, export_regions=None, export_tags=None):
    # Groups and their logs share the same worksheet and export workflow.
    return export_logs(inputfile, outdir, service_dir, config, signer, ct,
        export_compartments=export_compartments, export_regions=export_regions, export_tags=export_tags)
