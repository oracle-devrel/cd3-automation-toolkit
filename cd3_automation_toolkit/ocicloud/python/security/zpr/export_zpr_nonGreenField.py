#!/usr/bin/python3
"""Export OCI ZPR security-attribute namespaces and attributes to CD3."""

import os
import sys
import subprocess as sp

import oci
from oci.security_attribute import SecurityAttributeClient

sys.path.append(os.getcwd() + "../")
from common.python.commonTools import *


def export_zpr_nongreenfield(inputfile, outdir, service_dir, config, signer, ct, export_compartments=[]):
    cd3file = inputfile
    sheetName = "ZPR"
    if ".xls" not in cd3file:
        print("\nAcceptable CD3 format: .xlsx")
        return

    df, values_for_column = commonTools.read_cd3(cd3file, sheetName)
    print("\nCD3 excel file should not be opened during export process!!!")
    print("Tab- ZPR would be overwritten during export process!!!\n")

    region = ct.home_region
    config["region"] = ct.region_dict[region]
    output_dir = outdir + "/" + region + "/" + service_dir
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    tf_or_tofu = ct.tf_or_tofu
    state_resources = []
    try:
        output = sp.check_output([tf_or_tofu, "state", "list"], cwd=output_dir, stderr=sp.DEVNULL)
        for item in output.decode("UTF-8").rstrip().split('\n'):
            state_resources.append(item.replace('"', '\\"'))
    except Exception:
        pass
    import_commands = []

    script_name = "import_commands_zpr.sh"
    script_file = output_dir + "/" + script_name
    if os.path.exists(script_file):
        commonTools.backup_file(output_dir, "import_zpr", script_name)

    compartment_name_by_id = {}
    for name, compartment_id in ct.ntk_compartment_ids.items():
        compartment_name_by_id.setdefault(compartment_id, name)
    selected_compartments = export_compartments or list(ct.ntk_compartment_ids)
    processed_compartments = set()
    client = SecurityAttributeClient(
        config=config,
        retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
        signer=signer,
    )

    for compartment_name in selected_compartments:
        compartment_id = ct.ntk_compartment_ids.get(compartment_name)
        if not compartment_id or compartment_id in processed_compartments:
            continue
        processed_compartments.add(compartment_id)
        namespaces = oci.pagination.list_call_get_all_results(
            client.list_security_attribute_namespaces,
            compartment_id=compartment_id,
            lifecycle_state="ACTIVE",
        ).data

        for namespace_summary in namespaces:
            namespace = client.get_security_attribute_namespace(namespace_summary.id).data
            namespace_tf_name = commonTools.check_tf_variable(namespace.name)
            namespace_resource = (
                f'module.zpr-namespaces[\\"{namespace_tf_name}\\"].'
                "oci_security_attribute_security_attribute_namespace.zpr_security_attribute_namespace"
            )
            if namespace_resource not in state_resources:
                import_commands.append(f'{tf_or_tofu} import "{namespace_resource}" {namespace.id}')

            attributes = oci.pagination.list_call_get_all_results(
                client.list_security_attributes,
                security_attribute_namespace_id=namespace.id,
                lifecycle_state="ACTIVE",
            ).data
            if not attributes:
                for col_header in values_for_column.keys():
                    if col_header == "Region":
                        values_for_column[col_header].append(region)
                    elif col_header == "Compartment Name":
                        values_for_column[col_header].append(compartment_name_by_id.get(namespace.compartment_id, compartment_name))
                    elif col_header == "ZPR Namespace":
                        values_for_column[col_header].append(namespace.name)
                    elif col_header == "Namespace Description":
                        values_for_column[col_header].append(namespace.description or "")
                    else:
                        values_for_column[col_header].append("")
                continue

            for attribute_summary in attributes:
                attribute = client.get_security_attribute(namespace.id, attribute_summary.name).data
                for col_header in values_for_column.keys():
                    if col_header == "Region":
                        values_for_column[col_header].append(region)
                    elif col_header == "Compartment Name":
                        values_for_column[col_header].append(compartment_name_by_id.get(namespace.compartment_id, compartment_name))
                    elif col_header == "ZPR Namespace":
                        values_for_column[col_header].append(namespace.name)
                    elif col_header == "Namespace Description":
                        values_for_column[col_header].append(namespace.description or "")
                    elif col_header == "ZPR Attribute":
                        values_for_column[col_header].append(attribute.name)
                    elif col_header == "Attribute Description":
                        values_for_column[col_header].append(attribute.description or "")
                    elif col_header == "Validator":
                        validator = getattr(attribute, "validator", None)
                        values_for_column[col_header].append(",".join(str(value) for value in getattr(validator, "values", []) or []))
                    else:
                        values_for_column[col_header].append("")
                attribute_tf_name = commonTools.check_tf_variable(attribute.name)
                attribute_resource = (
                    f'module.zpr-attributes[\\"{attribute_tf_name}\\"].'
                    "oci_security_attribute_security_attribute.zpr_security_attribute"
                )
                if attribute_resource not in state_resources:
                    import_id = f"securityAttributeNamespaces/{namespace.id}/securityAttributes/{attribute.name}"
                    import_commands.append(f'{tf_or_tofu} import "{attribute_resource}" {import_id}')

    commonTools.write_to_cd3(values_for_column, cd3file, sheetName)
    print(f"{len(values_for_column.get('Region', []))} rows exported into CD3 for ZPR namespaces and attributes.\n")

    if import_commands:
        with open(script_file, "w+") as import_file:
            import_file.write(f"######### Writing import for ZPR #########\n\n#!/bin/bash\n{tf_or_tofu} init\n")
            import_file.write("\n".join(import_commands))
            import_file.write(f"\n{tf_or_tofu} plan\n")
