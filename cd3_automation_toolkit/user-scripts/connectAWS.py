#!/usr/bin/python3

import sys
from pathlib import Path
import os
import argparse
import configparser
import logging
import shutil
import datetime

#sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.append(os.getcwd())
sys.path.append(os.getcwd()+"/..")
#from awscloud.python.awsCommonTools import awsCommonTools, read_aws_auth_properties
from awscloud.python import *

def create_region_terraform_files(regions, terraform_root, aws_access_key_id, aws_secret_access_key):

    for region in regions:

        region_dir = os.path.join(terraform_root, region)
        os.makedirs(region_dir, exist_ok=True)

        # Copy every root .tf file except the variables template.
        for source_file in Path(tf_modules_dir).glob("*.tf"):
            if not source_file.is_file():
                continue

            if source_file.name == "variables_example.tf":
                continue

            shutil.copy(
                source_file,
                os.path.join(region_dir, source_file.name)
            )

        # Read variables template
        variables_template = os.path.join(tf_modules_dir, "variables_example.tf")

        with open(variables_template, "r") as f:
            variable_data = f.read()

        # Replace placeholders in variables
        aws_region = "" if region == "tf-region" else region
        variable_data = variable_data.replace("<AWS_REGION>", aws_region)
        variable_data = variable_data.replace("<AWS_ACCESS_KEY>", aws_access_key_id)
        variable_data = variable_data.replace("<AWS_SECRET_KEY>", aws_secret_access_key)

        variable_file = os.path.join(region_dir, f"variable_{region}.tf")

        with open(variable_file, "w") as f:
            f.write(variable_data)


parser = argparse.ArgumentParser(description="Connects Container to AWS")
parser.add_argument("propsfile", help="Path to properties file")
args = parser.parse_args()
config = configparser.RawConfigParser()
config.read(args.propsfile)


current_time = str(datetime.datetime.now())
cloud = "AWS"

# Initialize Toolkit Variables
user_dir = "/cd3user/"+cloud.lower()+"/"

toolkit_dir = os.path.dirname(os.path.abspath(__file__)) + "/.."
tf_modules_dir = toolkit_dir + "/awscloud/terraform"

setupcloud_props_toolkit_file_path = toolkit_dir + "/setUpAWS.properties"

# Read prefix
prefix = config.get('Default', 'prefix').strip()
if prefix == "" or prefix == "\n":
    print("Invalid Prefix. Please try again......Exiting !!")
    exit(1)


# Prefix safety check
prefixes = []
f = os.path.basename(__file__).rstrip("py") + "safe"
safe_file = user_dir + f

if os.path.exists(safe_file):

    f = open(safe_file, "r")
    safe_file_lines = f.readlines()

    for l in safe_file_lines:
        if "SUCCESS" in l or "LOCAL_ONLY" in l:
            prefixes.append(l.split("\t")[0])


if prefixes != []:
    if prefix in prefixes:

        print("WARNING: A workspace has already been generated with this prefix.")
        print("Continue only if you intend to regenerate its files.")

        inp = input("\nDo you want to proceed (y/n):")

        if inp.lower() == "n":
            exit(1)

# Directory structure
prefix_dir = user_dir + "/" + prefix
config_files = prefix_dir + "/.config_files"
terraform_files = prefix_dir + "/terraform_files"

setupcloud_props_file_path = prefix_dir + "/" + prefix + "_setUpAWS.properties"



# Praseed
# Read AWS Credentials
aws_access_key_id = config.get(
    'Default', 'aws_access_key_id', fallback=''
).strip()

aws_secret_access_key = config.get(
    'Default', 'aws_secret_access_key', fallback=''
).strip()

connected = 0

if aws_access_key_id and aws_secret_access_key:
    try:
        session = awsCommonTools().authenticate(args.propsfile)
    except Exception as e:
        print("AWS authentication failed:", e)
        sys.exit(1)

    try:
        response = session.client("ec2").describe_regions()
        regions = [r["RegionName"] for r in response["Regions"]]
    except Exception as e:
        print("Unable to retrieve enabled AWS regions:", e)
        sys.exit(1)

    connected = 1

elif not aws_access_key_id and not aws_secret_access_key:
    regions = ["common"]
    print("No credentials provided.")
    print("Creating offline Terraform directory: "+regions[0])
    print("AWS region and credentials will be left empty.")
    print("AWS account access has not been verified.")

else:
    print("Incomplete credentials.")
    print("Provide both AWS credentials.")
    sys.exit(1)


# Copy Terraform modules
os.makedirs(prefix_dir, exist_ok=True)
os.makedirs(config_files, exist_ok=True)
os.makedirs(terraform_files, exist_ok=True)

shutil.copy(args.propsfile, config_files + "/" + prefix + "_connectAWS.properties")
modules_src = os.path.join(tf_modules_dir, "modules")
modules_dest = os.path.join(terraform_files, "modules")

if os.path.exists(modules_src):
    if not os.path.exists(modules_dest):
        shutil.copytree(modules_src, modules_dest)

# Create region Terraform files
print("terraform_files", terraform_files)

create_region_terraform_files(regions,terraform_files,aws_access_key_id,aws_secret_access_key)

excel_name="CD3-"+cloud.upper()+"-template.xlsx"
shutil.copy(os.path.join(toolkit_dir, 'example', excel_name), os.path.join(prefix_dir, excel_name))

# Generate setUpAWS.properties
print("Creating setUpAWS.properties")
with open(setupcloud_props_toolkit_file_path, 'r') as f:
    data = f.read()

data = data.replace("outdir=", "outdir=" + terraform_files)
data = data.replace("prefix=", "prefix=" + prefix)
if connected == 1:
    data = data.replace("aws_access_key_id=", "aws_access_key_id=" + aws_access_key_id)
    data = data.replace("aws_secret_access_key=", "aws_secret_access_key=" + aws_secret_access_key)

with open(setupcloud_props_file_path, "w") as f:
    f.write(data)

# Logging setup

outfile = prefix_dir + '/' + os.path.basename(__file__).rstrip("py") + "out"
print(outfile)
logging.basicConfig(filename=outfile, format='%(message)s', filemode='w', level=logging.INFO)

print("==================================================================================================================================")


# Write success entry
f = open(safe_file, "a")
status = "SUCCESS" if connected == 1 else "LOCAL_ONLY"
data = prefix + "\t" + status + "\t" + current_time + "\n"
f.write(data)
f.close()

# Logging

logging.info(
    "Prefix Specific Working Directory Path: " + prefix_dir + "\n"
)

if connected == 1:
    logging.info("AWS authentication successful.")
    logging.info(
        "Terraform directories generated for enabled AWS regions."
    )

    logging.info("\n######################################")
    logging.info("Next Steps for using toolkit via CLI")
    logging.info("######################################")

    logging.info(
        "Modify " + prefix_dir + "/" + prefix
        + "_setUpAWS.properties with input values "
        "for cd3file and workflow_type"
    )

else:
    logging.info(
        "Offline Terraform directory generated: "+regions[0])
    logging.info("AWS account access has not been verified.")

logging.info("Terraform directory: " + terraform_files)

# Print logfile contents
with open(outfile, 'r') as log_file:
    data = log_file.read().rstrip()

print("\nToolkit setup completed successfully")
print(data)

print("===================================================================")