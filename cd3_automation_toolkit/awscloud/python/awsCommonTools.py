# Copyright (c) 2016, 2024, Oracle and/or its affiliates.
# All rights reserved.

from typing import Dict, Optional
from common.python.commonTools import *
import json as _json
import re as _re


class awsCommonTools:

    def authenticate(self, propsfile):
        import boto3
        import configparser

        config = configparser.RawConfigParser()
        with open(propsfile) as handle:
            config.read_file(handle)

        session = boto3.Session(
            aws_access_key_id=config.get(
                "Default", "aws_access_key_id"
            ).strip(),
            aws_secret_access_key=config.get(
                "Default", "aws_secret_access_key"
            ).strip(),
            region_name="us-east-1",
        )

        session.client("sts").get_caller_identity()
        return session

    tagColumns = {
        "common tags", "common_tags",
        "peering tags", "peering_tags",
    }

    def is_blank(value):
        return (
            value is None
            or (isinstance(value, float) and value != value)
            or (
                isinstance(value, str)
                and value.strip().lower() in {"", "nan", "none", "null"}
            )
        )

    def split_list(value):
        if awsCommonTools.is_blank(value):
            return []

        result = []
        values = value if isinstance(value, (list, tuple)) else [value]

        for item in values:
            for part in _re.split(r"::|[,;\r\n]+", str(item)):
                part = part.strip()
                if part and part not in result:
                    result.append(part)

        return result

    def split_tag_values(columnname, columnvalue, tempdict):
        parsed = {}

        if not awsCommonTools.is_blank(columnvalue):
            for item in _re.split(r"[;\r\n]+", str(columnvalue)):
                if not item.strip():
                    continue

                key, separator, value = item.partition("=")
                key = key.strip()

                if not separator or not key:
                    raise ValueError(
                        "Tags must use key=value;key=value format"
                    )

                if key in parsed:
                    raise ValueError("Duplicate tag key: " + key)

                parsed[key] = value.strip()

        result = dict(tempdict)
        columnname = commonTools.check_column_headers(
            columnname
        ).strip("_")
        result[columnname] = parsed
        return result

    def hcl(value):
        # Serialize values and preserve literal HCL interpolation characters.
        return _json.dumps(
            value, ensure_ascii=True, allow_nan=False
        ).replace("${", "$${").replace("%{", "%%{")

    def _flatten_tags(tags: Optional[Dict[str, str]]) -> str:
        return ";".join(
            f"{key}={value}"
            for key, value in (tags or {}).items()
            if value is not None
        )