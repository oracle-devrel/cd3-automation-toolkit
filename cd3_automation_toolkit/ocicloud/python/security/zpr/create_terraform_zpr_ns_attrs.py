#!/usr/bin/python3
# Copyright (c) 2016, 2019, Oracle and/or its affiliates. All rights reserved.
#
# This script will generate ZPR namespace and security-attribute tfvars from the CD3 workbook.
#
# Author: Suruchi
# Oracle Consulting


import csv
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from common.python.commonTools import commonTools


def create_terraform_zpr_ns_attrs(inputfile, outdir, service_dir, prefix, ct):
    """Generate ``<prefix>_zpr.auto.tfvars`` for the tenancy home region.

    A ZPR row defines one namespace and, optionally, one attribute. Namespace
    fields may be left blank on subsequent attribute rows; their preceding
    values are carried forward, consistent with the Tags sheet workflow.
    """
    sheetName="ZPR"
    df, _ = commonTools.read_cd3(inputfile, sheetName)
    missing_columns = {
        "Region", "Compartment Name", "ZPR Namespace", "Namespace Description",
        "ZPR Attribute", "Attribute Description", "Validator",
    }.difference(df.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"ZPR sheet is missing required column(s): {missing}")

    df = df.dropna(how="all").reset_index(drop=True)
    for column in ("Region", "Compartment Name", "ZPR Namespace", "Namespace Description"):
        df[column] = df[column].ffill()

    namespaces = {}
    attributes = {}
    for index in df.index:
        row_number = index + 3
        region = str(df.loc[index, "Region"]).strip()
        region = "" if region.lower() == "nan" else region
        if region in commonTools.endNames:
            break
        if not region:
            raise ValueError(f"Region cannot be empty in ZPR row {row_number}.")
        if region.lower() != ct.home_region.lower():
            raise ValueError(
                f"Invalid Region '{region}' in ZPR row {row_number}; "
                f"ZPR resources must use home region '{ct.home_region}'."
            )

        namespace_name = str(df.loc[index, "ZPR Namespace"]).strip()
        namespace_name = "" if namespace_name.lower() == "nan" else namespace_name
        if not namespace_name:
            raise ValueError(f"ZPR Namespace cannot be empty in ZPR row {row_number}.")
        namespace_tf_name = commonTools.check_tf_variable(namespace_name)
        namespace_description = str(df.loc[index, "Namespace Description"]).strip()
        namespace_description = namespace_name if namespace_description.lower() == "nan" else namespace_description
        compartment_name = str(df.loc[index, "Compartment Name"]).strip()
        compartment_name = "" if compartment_name.lower() == "nan" else compartment_name
        if not compartment_name:
            raise ValueError(f"Compartment Name cannot be empty in ZPR row {row_number}.")
        compartment_tf_name = (
            compartment_name
            if compartment_name.lower() == "root" or compartment_name.startswith("ocid1.compartment.oc")
            else commonTools.check_tf_variable(compartment_name)
        )

        namespace = {
            "name": namespace_name,
            "description": namespace_description,
            "compartment_id": compartment_tf_name,
        }
        if namespace_tf_name in namespaces and namespaces[namespace_tf_name] != namespace:
            raise ValueError(
                f"ZPR Namespace '{namespace_name}' has conflicting values in row {row_number}."
            )
        namespaces[namespace_tf_name] = namespace

        attribute_name = str(df.loc[index, "ZPR Attribute"]).strip()
        attribute_name = "" if attribute_name.lower() == "nan" else attribute_name
        if not attribute_name:
            continue
        attribute_tf_name = commonTools.check_tf_variable(attribute_name)
        if attribute_tf_name in attributes:
            raise ValueError(f"Duplicate ZPR Attribute '{attribute_name}' in row {row_number}.")
        attributes[attribute_tf_name] = {
            "name": attribute_name,
            "description": attribute_name if str(df.loc[index, "Attribute Description"]).strip().lower() == "nan" else str(df.loc[index, "Attribute Description"]).strip(),
            "security_attribute_namespace_id": namespace_tf_name,
            "validator_values": [],
        }
        validator = str(df.loc[index, "Validator"]).strip()
        if validator.lower() != "nan" and validator:
            if validator.upper().startswith("ENUM::"):
                validator = validator.split("::", 1)[1]
            try:
                attributes[attribute_tf_name]["validator_values"] = [
                    value.strip() for value in next(csv.reader([validator], skipinitialspace=True)) if value.strip()
                ]
            except csv.Error as error:
                raise ValueError(f"Invalid Validator value in ZPR row {row_number}: {error}") from error

    if not namespaces and not attributes:
        return

    template_dir = Path(__file__).parent / "templates"
    environment = Environment(
        loader=FileSystemLoader(template_dir),
        keep_trailing_newline=True,
        trim_blocks=True,
        lstrip_blocks=True,
        undefined=StrictUndefined,
    )
    namespace_str = ""
    attribute_str = ""
    template = environment.get_template("zpr-template")
    for namespace_tf_name, namespace in namespaces.items():
        namespace_str = namespace_str + template.render(
            count=1,
            resource_type="namespace",
            namespace_tf_name=namespace_tf_name,
            namespace_name=namespace["name"],
            namespace_description=namespace["description"],
            compartment_tf_name=namespace["compartment_id"],
        )
    for attribute_tf_name, attribute in attributes.items():
        attribute_str = attribute_str + template.render(
            count=1,
            resource_type="attribute",
            attribute_tf_name=attribute_tf_name,
            attribute_name=attribute["name"],
            attribute_description=attribute["description"],
            namespace_tf_name=attribute["security_attribute_namespace_id"],
            validator_values=attribute["validator_values"],
        )
    output = template.render(count=0, region=ct.home_region)
    output = output.replace(
        "##Add New ZPR Namespaces for " + ct.home_region.lower() + " here##",
        namespace_str + "\n    ##Add New ZPR Namespaces for " + ct.home_region.lower() + " here##",
    )
    output = output.replace(
        "##Add New ZPR Attributes for " + ct.home_region.lower() + " here##",
        attribute_str + "\n    ##Add New ZPR Attributes for " + ct.home_region.lower() + " here##",
    )
    output = "".join([line for line in output.strip().splitlines(True) if line.strip("\r\n").strip()])

    output_dir = Path(outdir) / ct.home_region / service_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{prefix}_zpr.auto.tfvars"
    commonTools.backup_file(str(output_dir), "zpr", filename)
    outfile = output_dir / filename
    outfile.write_text(output, encoding="utf-8")
    print(f"{outfile} for ZPR namespaces and attributes has been created for region {ct.home_region}")
