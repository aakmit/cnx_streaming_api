#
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

sys.path.insert(0, "./libs")

# Import Aruba Central Base
""" Define pycentral from folder-name"""
from central_connection import new_central_conn
app = typer.Typer()


def register_scope_persona_assignment(app):
  @app.command(help="show scope persona assign ")
  def show_scope(scope_id: str = typer.Option(default="",help= "device-ID, site-id, group-id, get it from show-devices"),
                    device_function: str = typer.Option(default="",help= "BRANCH_GW, ACCESS_SWITCH, CAMPUS_AP"),
                    limit: int= typer.Option(default=0, help="limit display per page")
                    ):
      # Optional filters go as query params (the path form returns 400)
      params = {}
      if scope_id:
        params["scope-id"] = scope_id
      if device_function:
        params["device-function"] = device_function
      base_resp = new_central_conn.command(api_method="GET",
                                                  api_path="network-config/v1alpha1/config-assignments",
                                                  api_params=params
                                                  )
  

      pprint(base_resp['msg'])      


  @app.command(help="create scope persona assignment ")
  def assign_scope_config(scope_id: str = typer.Argument(help= "device-ID, site-id, group-id, get it from show-devices"),
                   device_function: str = typer.Argument(help= "BRANCH_GW, ACCESS_SWITCH, CAMPUS_AP"),
                   profile_type: str = typer.Argument(help= "profile on each module ie dns, dhcp-relay etc. "),
                   profile_name: str = typer.Argument(help= "profile name where you configured "),
                   ):

    payload = { "config-assignment": [
        {
            "scope-id": scope_id,
            "device-function": device_function,
            "profile-type": profile_type,
            "profile-instance": profile_name
        }
    ] }
    base_resp = new_central_conn.command(api_method="POST", 
                                                api_path="network-config/v1alpha1/config-assignments/",
                                                api_data= payload
                                                )
    pprint (base_resp)

