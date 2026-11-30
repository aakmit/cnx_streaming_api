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

def register_device_wlan_monitoring(app):
    @app.command(help="show All devices")
    def show_all_devices():
        resp = MonitoringDevices.get_all_devices(new_central_conn)
        pprint(resp)


    ##### Monitoring command ######
    @app.command(help="show AP")
    def show_aps():
        resp = MonitoringAPs.get_all_aps(new_central_conn)
        pprint(resp)
    
    @app.command(help="show AP details")
    def show_ap_details(serial_no: str = typer.Argument(help= "Device Serial number")):
        resp = MonitoringAPs.get_ap_details(new_central_conn,serial_no)
        pprint(resp)

    @app.command(help="show AP stats")
    def show_ap_stats(serial_no: str = typer.Argument(help= "Device Serial number")):
        resp = MonitoringAPs.get_ap_stats(new_central_conn,serial_no)
        pprint(resp)

    @app.command(help="show AP latest stats")
    def show_latest_ap_stats(serial_no: str = typer.Argument(help= "Device Serial number")):
        resp = MonitoringAPs.get_latest_ap_stats(new_central_conn,serial_no)
        pprint(resp)

    @app.command(help="show wlan active ")
    def show_wlan_active():
        resp = MonitoringAPs.get_wlans(new_central_conn)
        pprint(resp)

    @app.command(help="show wlan configuration ")
    def show_wlan_config(ssid_name: str = typer.Option(default="",help= "WLAN ssid name")):
        base_resp = new_central_conn.command(api_method="GET", 
                                                    api_path="network-config/v1alpha1/wlan-ssids/"+ssid_name
                                                    )
        pprint (base_resp['msg'])


    ##### End Monitoring command ######