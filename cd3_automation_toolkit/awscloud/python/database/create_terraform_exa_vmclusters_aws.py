#!/usr/bin/env python3
# Copyright (c) 2016, 2024, Oracle and/or its affiliates. All rights reserved.
"""Validate this resource's worksheet and render its complete template once."""
import copy
import ipaddress
import json
import math
import os
import re
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from ..awsCommonTools import awsCommonTools

_SHEET = 'EXA-VMCluster-AWS'
_TEMPLATE = 'exa-vmcluster-aws-template'
_VARIABLE = 'aws_oci_exa_vmclusters'
_FIELDS = {
    'display_name': ('text',),
    'create_odb_network': ('bool',),
    'odb_network_name': ('text',),
    'exadata_infrastructure_name': ('text',),
    'region': ('text',),
    'cluster_name': ('text',),
    'hostname_prefix': ('text',),
    'gi_version': ('text',),
    'cpu_core_count': ('int',),
    'memory_size_in_gbs': ('int',),
    'data_storage_size_in_tbs': ('number',),
    'db_node_storage_size_in_gbs': ('int',),
    'ssh_public_keys': ('list',),
    'license_model': ('upper',),
    'timezone': ('text',),
    'is_local_backup_enabled': ('bool',),
    'is_sparse_diskgroup_enabled': ('bool',),
    'scan_listener_port_tcp': ('int', 1521),
    'is_diagnostics_events_enabled': ('bool', True),
    'is_health_monitoring_enabled': ('bool', True),
    'is_incident_logs_enabled': ('bool', True),
    'timeout_create': ('text', '24h'),
    'timeout_update': ('text', '2h'),
    'timeout_delete': ('text', '8h'),
    'common_tags': ('tags', {}),
}
_ALIASES = {'tags': 'common_tags'}


def _header(value):
    return re.sub(r'[^a-z0-9]+', '_', str(value).strip().lower()).strip('_')


def _read_grid(inputfile):
    path = Path(inputfile).expanduser()
    if path.suffix.lower() == '.xls':
        import pandas as pd
        return pd.read_excel(path, sheet_name=_SHEET, header=None,
                             dtype=object, keep_default_na=False).values.tolist()
    from openpyxl import load_workbook
    with path.open('rb') as handle:
        book = load_workbook(handle, read_only=True, data_only=False)
        try:
            if _SHEET not in book.sheetnames:
                raise ValueError('Missing worksheet: ' + _SHEET)
            return [[('__FORMULA__', c.value) if c.data_type == 'f' else c.value
                     for c in row] for row in book[_SHEET].iter_rows()]
        finally:
            book.close()


def _convert(value, kind, field):
    if kind in ('text', 'upper', 'cidr'):
        result = str(value).strip()
        if kind == 'cidr':
            ipaddress.IPv4Network(result, strict=True)
        return result.upper() if kind == 'upper' else result
    if kind == 'bool':
        key = str(value).strip().lower()
        if key not in {'true', 'false', 'yes', 'no', '1', '0', '1.0', '0.0'}:
            raise ValueError('Expected true/false, yes/no, or 1/0')
        return key in {'true', 'yes', '1', '1.0'}
    if kind in ('int', 'number'):
        if isinstance(value, bool):
            raise ValueError('Expected a number, not a boolean')
        result = float(str(value).strip())
        if not math.isfinite(result) or (kind == 'int' and not result.is_integer()):
            raise ValueError('Expected a finite whole number' if kind == 'int' else 'Expected a finite number')
        return int(result) if result.is_integer() else result
    if kind == 'tags':
        return awsCommonTools.split_tag_values(field, value, {})[field]
    result = awsCommonTools.split_list(value)
    if kind == 'int_list':
        result = [_convert(item, 'int', field) for item in result]
    elif kind == 'upper_list':
        result = [item.upper() for item in result]
    elif kind == 'emails' and any(not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', item) for item in result):
        raise ValueError('Expected email addresses separated by commas, ;, :: or newlines')
    return list(dict.fromkeys(result))


def _prepare_resources(grid):
    if len(grid) < 2:
        raise ValueError(_SHEET + ': expected headers in Excel row 2')
    columns, errors = {}, []
    for index, value in enumerate(grid[1]):
        if awsCommonTools.is_blank(value):
            continue
        key = _header(value)
        key = _ALIASES.get(key, key)
        if key in columns.values():
            errors.append('Duplicate header or alias: ' + str(value))
        columns[index] = key
    if 'display_name' not in columns.values():
        errors.append('Missing Display Name header')
    if errors:
        raise ValueError(_SHEET + ':\n' + '\n'.join(errors))
    resources, seen = {}, {}
    for number, values in enumerate(grid[2:], 3):
        if all(awsCommonTools.is_blank(value) for value in values):
            continue
        raw = {key: values[index] if index < len(values) else None for index, key in columns.items()}
        name = raw.get('display_name')
        if isinstance(name, str) and name.strip().lower() == '<end>':
            break
        row, row_errors = {}, []
        for index, value in enumerate(values):
            key = columns.get(index)
            if key not in _FIELDS and key not in {'notes', 'comments', 'description'} and not awsCommonTools.is_blank(value):
                label = grid[1][index] if index < len(grid[1]) else '(no header)'
                row_errors.append('Unrecognized populated column: ' + str(label))
        for field, spec in _FIELDS.items():
            value = raw.get(field)
            try:
                if isinstance(value, tuple) and value and value[0] == '__FORMULA__':
                    raise ValueError('Replace formula with its calculated value')
                if awsCommonTools.is_blank(value):
                    if len(spec) == 1:
                        raise ValueError('Required value is blank or header is missing')
                    row[field] = copy.deepcopy(spec[1])
                else:
                    row[field] = _convert(value, spec[0], field)
                    if len(spec) == 1 and row[field] == []:
                        raise ValueError('Required list is empty')
            except (ValueError, TypeError) as error:
                row_errors.append(field + ': ' + str(error))
        name = row.get('display_name')
        if name in seen:
            row_errors.append('Duplicate Display Name; first used in row ' + str(seen[name]))
        if name:
            seen.setdefault(name, number)
        if not row_errors:
            try:
                _validate(row)
            except ValueError as error:
                row_errors.append(str(error))
        if row_errors:
            errors.extend('row {}: {}'.format(number, error) for error in row_errors)
        else:
            resources[name] = row
    if errors:
        raise ValueError(_SHEET + ':\n' + '\n'.join(errors))
    return resources


def _check_output_conflicts(directory, filename):
    if not directory.exists():
        return
    for path in directory.iterdir():
        if path.name == filename or not path.is_file():
            continue
        if path.name.endswith('.auto.tfvars.json') or path.name == 'terraform.tfvars.json':
            conflict = _VARIABLE in json.loads(path.read_text(encoding='utf-8'))
        elif path.name.endswith('.auto.tfvars') or path.name == 'terraform.tfvars':
            conflict = re.search(r'(?m)^\s*' + re.escape(_VARIABLE) + r'\s*=', path.read_text(encoding='utf-8'))
        else:
            continue
        if conflict:
            raise ValueError(str(path) + ' also defines ' + _VARIABLE + '; reconcile that file before generating')


def _write_output(directory, filename, content):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / filename
    if path.exists() and path.read_text(encoding='utf-8') == content:
        print(str(path) + ' is unchanged')
        return path
    fd, staging = tempfile.mkstemp(prefix='.cd3-', suffix='.tmp', dir=str(directory))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            handle.write(content)
        if path.exists():
            backup = directory / ('backup_' + _SHEET.lower()) / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
            backup.mkdir(parents=True)
            shutil.copy2(path, backup / filename)
        os.replace(staging, path)
    finally:
        if os.path.exists(staging):
            os.unlink(staging)
    print(str(path) + ' has been created')
    return path


def _validate(row):
    for field in ('cpu_core_count', 'memory_size_in_gbs', 'data_storage_size_in_tbs', 'db_node_storage_size_in_gbs'):
        if row[field] <= 0:
            raise ValueError(field + ' must be greater than zero')
    if not 1 <= row['scan_listener_port_tcp'] <= 65535:
        raise ValueError('Scan Listener Port TCP must be from 1 to 65535')
    if not row['ssh_public_keys']:
        raise ValueError('SSH Public Keys cannot be empty')


def create_terraform_exa_vmclusters_aws(inputfile, outdir, prefix, *, validate_only=False, _resources=None):
    """Generate tfvars; the setup menu may validate all sheets before writing."""
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', str(prefix)):
        raise ValueError('Prefix must start with a letter/digit and contain only letters, digits, _, . or -')
    resources = _prepare_resources(_read_grid(inputfile)) if _resources is None else _resources
    directory = Path(outdir).expanduser()
    filename = prefix + '_' + _SHEET.lower() + '.auto.tfvars'
    _check_output_conflicts(directory, filename)
    env = Environment(loader=FileSystemLoader(str(Path(__file__).parent / 'templates')),
                      undefined=StrictUndefined, keep_trailing_newline=True, autoescape=False)
    env.filters['hcl'] = awsCommonTools.hcl
    content = env.get_template(_TEMPLATE).render(resources=resources)
    if validate_only:
        return resources
    return _write_output(directory, filename, content)
