#!/usr/bin/python3
"""Generate ZPR policy tfvars from the CD3 workbook."""

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from common.python.commonTools import commonTools


def create_terraform_zpr_policies(inputfile, outdir, service_dir, prefix, ct):
    """Generate ``<prefix>_zpr-policies.auto.tfvars`` for the home region."""
    df, _ = commonTools.read_cd3(inputfile, "ZPR-Policies")
    missing_columns = {"Region", "ZPR Policy Name", "Policy Description", "Policy Statements"}.difference(df.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"ZPR sheet is missing required policy column(s): {missing}")

    df = df.dropna(how="all").reset_index(drop=True)
    df["Region"] = df["Region"].ffill()
    policies = {}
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
                f"ZPR policies must use home region '{ct.home_region}'."
            )

        policy_name = str(df.loc[index, "ZPR Policy Name"]).strip()
        policy_name = "" if policy_name.lower() == "nan" else policy_name
        if not policy_name:
            continue
        policy_tf_name = commonTools.check_tf_variable(policy_name)
        if policy_tf_name in policies:
            raise ValueError(f"Duplicate ZPR Policy 'Name{policy_name}' in row {row_number}.")
        policies[policy_tf_name] = {
            "name": policy_name,
            "description": policy_name if str(df.loc[index, "Policy Description"]).strip().lower() == "nan" else str(df.loc[index, "Policy Description"]).strip(),
            "statements": [statement.strip() for statement in str(df.loc[index, "Policy Statements"]).strip().split("\n") if statement.strip()],
        }
        if not policies[policy_tf_name]["statements"]:
            raise ValueError(f"Policy Statements cannot be empty in ZPR row {row_number}.")

    if not policies:
        return

    environment = Environment(
        loader=FileSystemLoader(Path(__file__).parent / "templates"),
        keep_trailing_newline=True,
        trim_blocks=True,
        lstrip_blocks=True,
        undefined=StrictUndefined,
    )
    policy_str = ""
    template = environment.get_template("zpr-policies-template")
    for policy_tf_name, policy in policies.items():
        policy_str = policy_str + template.render(
            count=1,
            zpr_policy_tf_name=policy_tf_name,
            zpr_policy_name=policy["name"],
            policy_description=policy["description"],
            policy_statements=policy["statements"],
        )
    output = template.render(count=0, region=ct.home_region)
    output = output.replace(
        "##Add New ZPR Policies for " + ct.home_region.lower() + " here##",
        policy_str + "\n    ##Add New ZPR Policies for " + ct.home_region.lower() + " here##",
    )
    output = "".join([line for line in output.strip().splitlines(True) if line.strip("\r\n").strip()])

    output_dir = Path(outdir) / ct.home_region / service_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{prefix}_zpr-policies.auto.tfvars"
    commonTools.backup_file(str(output_dir), "zpr-policies", filename)
    outfile = output_dir / filename
    outfile.write_text(output, encoding="utf-8")
    print(f"{outfile} for ZPR policies has been created for region {ct.home_region}")
