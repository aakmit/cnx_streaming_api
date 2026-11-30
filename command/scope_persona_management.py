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

PERSONA = {"GATEWAY": "MOBILITY_GW",
           "SWITCH": [{"switch-type1":"ACCESS_SWITCH",
                       "switch-type2":"AGG_SWITCH",
                       "switch-type3":"CORE_SWITCH"}],
            "AP": "CAMPUS_AP",
           }

sys.path.insert(0, "./libs")

# Import Aruba Central Base
""" Define pycentral from folder-name"""
from central_connection import new_central_conn
app = typer.Typer()


def register_scope_persona_management(app):
    ########################
    #  Scope Management
    @app.command(help="show sites information detail ")
    def show_sites_info(offset: int = typer.Option(default=0,help= "number of sites that need to be fetched"),
                    limit: int= typer.Option(default=100, help="limit display per page")
                    ):
        base_resp = new_central_conn.command(api_method="GET", 
                                                    api_path="network-config/v1/sites"
                                                    ) 
        x=[]
        table = Table(title="Site name")
        table.add_column("Site Name (scopeName)")
        table.add_column("Scope ID for site", justify="right")
        table.add_column("Address")
        table.add_column("City")
        

        for i in range(len(base_resp['msg']['items'])):
            site_data = {
                "scopeName": (base_resp['msg']['items'][i]['scopeName']),
                "scopeId": (base_resp['msg']['items'][i]['scopeId']),
                "address": (base_resp['msg']['items'][i]['address']),
                "city": (base_resp['msg']['items'][i]['city']),
            }
            x.append(site_data)

            table.add_row(
            str(site_data["scopeName"]),
            str(site_data["scopeId"]),
            str(site_data["address"]),
            str(site_data["city"])

            )
        console = Console()
        console.print(table)
    

    @app.command(help="assign device to site ")
    def site_assign_device(desscopeid: str = typer.Argument(default="",help= "Site scopeID, can get from show-sites-info command"),
                    devices_sn: str= typer.Argument(default="",help="Serial number, if have multiple separate by comma , ie: searia1,serial2")
                    ):

        payload={"desScopeId":desscopeid,
                 "devices": devices_sn.split(",")           
                 }

        base_resp = new_central_conn.command(api_method="POST", 
                                                    api_path="network-config/v1/site-add-devices",
                                                    api_data=payload
                                                    ) 
        print (base_resp)


    @app.command(help="Get list of device type  ")
    def show_device_type(device_type: str = typer.Option(default="",help= ""),
                        limit: int = typer.Option(default=100,help= "Limit for pagination."),
                        offset: int= typer.Option(default=0,help="Offset for pagination.")
                    ):
           

        base_resp = new_central_conn.command(api_method="GET", 
                                            api_path="network-config/v1/device-persona-mapping/"+device_type
                                                    )
        print (base_resp['msg'])


    @app.command(help="assign device-function  ")
    def assign_device_function(device_type: str = typer.Argument(help= "use command show-device-type to list a value of device-function"),
                        devices_sn: str= typer.Argument(default="",help="Serial number, if have multiple separate by comma , ie: searia1,serial2")
                    ):
        
        payload={"persona-device-list": [
                    {
                        "device-function": PERSONA[device_type],
                        "device-id":   devices_sn.split(",")
                    }
                    ]
                }
        
        print (device_type)
        print (payload)
        
        base_resp = new_central_conn.command(api_method="POST", 
                                            api_path="network-config/v1/persona-assignment/"+device_type,
                                            api_data=payload,                                                                                        
                                            ) 
        print (base_resp)