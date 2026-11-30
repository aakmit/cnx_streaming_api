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


def register_network_config(app):
  @app.command(help="show dhcp-relay config all")
  def show_dhcprelay(limit: int= typer.Option(default=0, help="limit display per page")
                    ):
      base_resp = new_central_conn.command(api_method="GET", 
                                                  api_path="network-config/v1alpha1/dhcp-relay"
                                                  )
      pprint(base_resp['msg'])      


  @app.command(help="create configuration profile ")
  def create_dhcprelay(profile_name: str = typer.Argument(help= "DHCP-Relay profile name "),
                   scope_id: str = typer.Argument(help= "device-ID, site-id, group-id, get it from show-devices")
                   ):
    params={"scope_id": scope_id}
    payload = {
        "ipv4": {
            "enable": True,
            "option-xml": "dhcpopt82_1.xml",
            "option-82": {
                "enable": True,
                "policy": "REPLACE",
                "remote-id": "MAC"
            }
        },
        "name": profile_name
    }

    base_resp = new_central_conn.command(api_method="POST", 
                                                api_path="network-config/v1alpha1/dhcp-relay/"+profile_name,
                                                api_params=params,
                                                api_data=payload
                                                )
    pprint (base_resp)

####################################

  @app.command(help="show gateway system profile")
  def show_gw_system():

    base_resp = new_central_conn.command(api_method="GET", 
                                                api_path="network-config/v1alpha1/gw-system"
                                                )
    pprint (base_resp['msg'])

  @app.command(help="show AP system profile")
  def show_ap_system():

    base_resp = new_central_conn.command(api_method="GET", 
                                                api_path="network-config/v1alpha1/ap-system"
                                                )
    pprint (base_resp['msg'])

  @app.command(help="update AP system profile")
  def update_ap_system(profile_name: str = typer.Argument(help= "profile name ")
                   ):
    payload = { "dhcp-option82-xml": "DEFAULT_DHCPOPT82_2_XML",
                "dhcp-option82-xml-vlan-list": "99-101"
              }
    base_resp = new_central_conn.command(api_method="PATCH", 
                                                api_path="network-config/v1alpha1/ap-system/"+profile_name,
                                                api_data= payload
                                                )
    pprint (base_resp['msg'])

####################
  @app.command(help="update vlan interface profile")
  def update_vlan_interface(vlan_int_id: str = typer.Argument(help= "profile name ")
                   ):
    payload = { "ipv4": { "option-82": False } }
    base_resp = new_central_conn.command(api_method="PATCH", 
                                                api_path="network-config/v1alpha1/vlan-interfaces/"+vlan_int_id,
                                                api_data= payload
                                                )
    pprint (base_resp['msg'])

  @app.command(help="show vlan interface profile")
  def show_vlan_interface(vlan_int_id: str = typer.Argument(help= "profile name ")
                   ):
    base_resp = new_central_conn.command(api_method="GET", 
                                                api_path="network-config/v1alpha1/vlan-interfaces/"+vlan_int_id
                                                )
    pprint (base_resp['msg'])

  @app.command(help="get Remote management config profiles")
  def show_remote_mgmt(scope_id: str = typer.Option(default="", help="specific scope-id, use command show-sites-info to get the info")):
      
      params = {"scope-id":scope_id}
      base_resp = new_central_conn.command(api_method="GET", 
                                                  api_path="network-config/v1alpha1/remote-management",
                                                  api_params=params
                                                  )
      pprint (base_resp['msg'])

  @app.command(help="create Remote management config profiles")
  def create_remote_mgmt(profile_name: str = typer.Argument(help= "profile name"),cop_ip: str =typer.Argument(help="COP IP address")
                      ):
        
        payload = { "central-location": cop_ip,
                    "enable": True,
                    "name": "cnxop-demo"
                  }
        base_resp = new_central_conn.command(api_method="POST", 
                                                    api_path="network-config/v1alpha1/remote-management/"+profile_name,
                                                    api_data= payload
                                                    )
        pprint (base_resp['msg'])


#https://de1.api.central.arubanetworks.com/network-config/v1alpha1/remote-management
#https://de1.api.central.arubanetworks.com/network-config/v1alpha1/vlan-interfaces/{id}