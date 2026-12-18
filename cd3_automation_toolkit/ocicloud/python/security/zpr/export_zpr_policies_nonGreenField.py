#!/usr/bin/python3
"""Export OCI ZPR policies to CD3."""

import os
import sys
import subprocess as sp

import oci
from oci.zpr import ZprClient

sys.path.append(os.getcwd() + "../")
from common.python.commonTools import *


def export_zpr_policies_nongreenfield(inputfile, outdir, service_dir, config, signer, ct):
    cd3file = inputfile
    sheetName = "ZPR-Policies"
    if ".xls" not in cd3file:
        print("\nAcceptable CD3 format: .xlsx")
        return

    df, values_for_column = commonTools.read_cd3(cd3file, sheetName)
    print("\nCD3 excel file should not be opened during export process!!!")
    print("Tab- ZPR-Policies would be overwritten during export process!!!\n")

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
    script_name = "import_commands_zpr_policies.sh"
    script_file = output_dir + "/" + script_name
    if os.path.exists(script_file):
        commonTools.backup_file(output_dir, "import_zpr_policies", script_name)

    client = ZprClient(config=config, retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY, signer=signer)
    policies = oci.pagination.list_call_get_all_results(
        client.list_zpr_policies,
        compartment_id=config["tenancy"],
        lifecycle_state="ACTIVE",
    ).data
    import_commands = []
    for policy_summary in policies:
        policy = client.get_zpr_policy(policy_summary.id).data
        for col_header in values_for_column.keys():
            if col_header == "Region":
                values_for_column[col_header].append(region)
            elif col_header == "ZPR Policy Name":
                values_for_column[col_header].append(policy.name)
            elif col_header == "Policy Description":
                values_for_column[col_header].append(policy.description or "")
            elif col_header == "Policy Statements":
                values_for_column[col_header].append("\n".join(policy.statements or []))
            else:
                values_for_column[col_header].append("")
        policy_tf_name = commonTools.check_tf_variable(policy.name)
        policy_resource = f'module.zpr-policies[\\"{policy_tf_name}\\"].oci_zpr_zpr_policy.zpr_policy'
        if policy_resource not in state_resources:
            import_commands.append(f'{tf_or_tofu} import "{policy_resource}" {policy.id}')

    commonTools.write_to_cd3(values_for_column, cd3file, sheetName)
    print(f"{len(values_for_column.get('Region', []))} rows exported into CD3 for ZPR policies.\n")

    if import_commands:
        with open(script_file, "w+") as import_file:
            import_file.write(f"######### Writing import for ZPR policies #########\n\n#!/bin/bash\n{tf_or_tofu} init\n")
            import_file.write("\n".join(import_commands))
            import_file.write(f"\n{tf_or_tofu} plan\n")
