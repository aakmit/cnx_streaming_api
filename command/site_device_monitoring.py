
#
# Copyright (c) 2020 Aruba, a Hewlett Packard Enterprise company
from pprint import pprint
from rich.table import Table
from rich.console import Console
from rich import print
from pathlib import Path
import json
import typer
import os
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "libs"))
sys.path.insert(0, str(PROJECT_ROOT))

# Import Aruba Central Base
""" Define pycentral from folder-name"""
from central_connection import new_central_conn
from pycentral.scopes import Site, Device, Scopes
from pycentral.new_monitoring import MonitoringAPs,MonitoringDevices,Clients

app = typer.Typer()

def register_site_device_monitoring(app):
    @app.command(help="show sites")
    def show_sites_id():
        scopes = Scopes(new_central_conn)

        table = Table(title="Sites")
        table.add_column("Name")
        table.add_column("ID", justify="right")
        table.add_column("Type")

        for s in scopes.sites:
            table.add_row(str(s.get_name()), str(s.get_id()), str(s.get_type()))

        Console().print(table)

    @app.command(help="List devices")
    def show_devices():
        scopes = Scopes(new_central_conn)
        x=[]
        table = Table(title="Devices")
        table.add_column("Name")
        table.add_column("Serial")
        table.add_column("Device Type")
        table.add_column("ID", justify="right")
        table.add_column("Site ID", justify="right")
        table.add_column("Group ID", justify="right")

        for d in scopes.devices:
    #        x = (str(getattr(d, "device_type", None)))
    #        if (str(getattr(d, "device_type", None))== "ACCESS_POINT"):
            device_data = {
                "name": d.get_name(),
                "serial": d.get_serial(),
                "device_type": getattr(d, "device_type", None),
                "id": d.get_id(),
                "site_id": getattr(d, "site_id", None),
                "group_id": getattr(d, "group_id", None),
    #            "raw": d.__dict__,   # optional: full internals
            }
            x.append(device_data)

            table.add_row(
                str(d.get_name()),                 # from ScopeBase        
                str(d.get_serial()),               # from Device
                str(getattr(d, "device_type", None)),
                str(d.get_id()),                   # from ScopeBase
                str(getattr(d, "site_id", None)),  # attribute set by setattr()
                str(getattr(d, "group_id", None)),
    #              str(getattr(d, "central_conn", None)),
            )

        console = Console()
        console.print(table) 

    @app.command(help="List site-collection")
    def show_site_collection():
        base_resp = new_central_conn.command(api_method="GET", 
                                                    #api_path="network-config/v1alpha1/hierarchy"
                                                    api_path="network-config/v1alpha1/sites"
                                                    )
        pprint (base_resp['msg'])

