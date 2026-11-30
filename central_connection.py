
# Copyright (c) 2020 Aruba, a Hewlett Packard Enterprise company
from pprint import pprint
from rich.table import Table
from rich.console import Console
from rich import print
import json
import typer
import pwinput
import os
import sys
import functools

from config import (
    TOKEN_FILE,
)

#sys.path.insert(0, "./libs")

# Import Aruba Central Base
""" Define pycentral from folder-name"""
from pycentral import NewCentralBase
from pycentral.base import ArubaCentralBase
from pycentral.classic.workflows.workflows_utils import *
from pycentral.scopes import Site, Device, Scopes
from pycentral.new_monitoring import MonitoringAPs,MonitoringDevices,Clients
from pycentral.configuration import *
#import command.scope_config_assignment as scope_config_assignment

# Create an instance of ArubaCentralBase using API access token
# or API Gateway credentials.
# The token file is chosen in .env (TOKEN_FILE=...), see config.py
token_file = TOKEN_FILE
if not os.path.exists(token_file):
    raise FileNotFoundError(
        f"Token file '{token_file}' not found. Check TOKEN_FILE in .env."
    )

# Initialize NewCentralBase class with the token credentials for New Central/GLP
new_central_conn = NewCentralBase(token_info=token_file)

# Use whichever app the token file defines (new_central or new_cnxop) as the
# default app_name, so base.py's hardcoded default never has to be edited.
# A call that passes app_name="..." explicitly still overrides this.
_apps = list(new_central_conn.token_info.keys())
if len(_apps) != 1:
    raise ValueError(
        f"Token file '{token_file}' must define exactly one app, found: {_apps}"
    )
DEFAULT_APP = _apps[0]
new_central_conn.command = functools.partial(
    new_central_conn.command, app_name=DEFAULT_APP
)

# Create an instance of the classic ArubaCentralBase (legacy Aruba Central /
# on-prem API Gateway), for code still targeting the classic APIs.
classic_config_file = "central_data.yml"
classic_account = "vorawut_sg"
if not os.path.exists(classic_config_file):
    raise FileNotFoundError(
        f"Classic Central config file '{classic_config_file}' not found. "
        "Please provide a valid config file."
    )

# Initialize ArubaCentralBase class with the classic central_info credentials
central = get_conn_from_file(classic_config_file, account=classic_account)

