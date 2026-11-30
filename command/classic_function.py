#
# Copyright (c) 2020 Aruba, a Hewlett Packard Enterprise company
from pprint import pprint
import json
import typer
import pwinput
from rich.table import Table
from rich import print
from rich.console import Console
from datetime import datetime

# Import Aruba Central Base
""" Define pycentral from folder-name"""
from pycentral.classic.push_config import *
from pycentral.base import ArubaCentralBase
# aos10_gw currently references a URL class that isn't defined in
# url_utils.py yet, so gateway push/show commands are disabled until that's implemented.
from pycentral.classic.aos10_gw import *
from pycentral.configuration import *
from pycentral.monitoring import *
from pycentral.audit_logs import *
from pycentral.rapids import *
from pycentral.classic.workflows.workflows_utils import *  # Get central_information from file by calling this module
from pycentral.device_inventory import Inventory

from central_connection import central, classic_config_file, classic_account

group = Groups()
wlan = Wlan()
ap_conf = ApConfiguration()
ap_setup = ApSettings()
devices = Devices()
audit = Audit()
rapids = Rogues()
console = Console()
# gateway = AOS10()  # disabled: see aos10_gw import note above

app = typer.Typer(help="Classic Aruba Central (on-prem / API Gateway) commands")
@app.command()
def show_neighbor_aps(group_name: str = typer.Option(default="",help="show neighbor AP under this group")):
  module_resp = rapids.list_neighbor_aps(central,group_name)
  pprint(module_resp["msg"])

@app.command()
def show_events_detail(event_id: str = typer.Option(help="use show-events to get event-id detail for more information")):
  module_resp = audit.get_eventlogs_detail(central,event_id)
  pprint(module_resp["msg"])

@app.command()
def show_events(limit: int = typer.Option(default=100), offset: int = typer.Option(default=0)):
  module_resp = audit.get_eventlogs(central,limit,offset)
  pprint(module_resp["msg"])

@app.command()
def show_group(offset: int = typer.Option(default=0),limit: int = typer.Option(default=20)):
  module_resp = group.get_groups(central,offset,limit)
  pprint(module_resp)

@app.command()
def clone_group(new_group, existing_group):
  module_resp = group.clone_create_group(central,new_group, existing_group)
  pprint(module_resp)

@app.command()
def create_new_wlan(group_name,
                    wlan_name: str =typer.Argument(help="WLAN profile name not SSID name "),
                    config_file: str =typer.Argument(help="use sample wlan_config.json ")
                    ):
  with open(config_file,'r') as config_file:
    wlan_config = json.load(config_file)

  module_resp = wlan.create_wlan(central,group_name,wlan_name,wlan_config)
  pprint(module_resp)

@app.command(help="update basic wlan config ie. ESSID, policy firewall, BW control etc.")
def update_config_wlan(group_name,wlan_name,config_file: str =typer.Argument(help="use sample wlan_config.json ") ):
  with open(config_file,'r') as config_file:
    wlan_config = json.load(config_file)

  module_resp = wlan.update_wlan(central,group_name,wlan_name,wlan_config)
  pprint(module_resp)

@app.command(help="update Full wlan config ")
def update_full_config_wlan(group_name,wlan_name,config_file: str =typer.Argument(help="use sample whole_config.json ") ):
  with open(config_file,'r') as config_file:
    wlan_config = json.load(config_file)

  module_resp = wlan.update_full_wlan(central,group_name,wlan_name,wlan_config)
  pprint(module_resp)


@app.command(help="SHow wlan ")
def show_all_wlans(group_name: str =typer.Argument(help="group name ")):
  module_resp = wlan.get_all_wlans(central,group_name)
  pprint(module_resp)

@app.command(help="Delete wlan ")
def delete_wlan(group_name: str =typer.Argument(help="group name "),
                wlan_name: str = typer.Argument(help="wlan_name")):
  module_resp = wlan.delete_wlan(central,group_name,wlan_name)
  pprint(module_resp)


@app.command(help="show ap setting individual by Serial number")
def show_ap_settings(ap_sn):
  module_resp = ap_setup.get_ap_settings(central,ap_sn)
  pprint(module_resp)

@app.command(help="Update individual AP ie hostname,ip-address etc.")
def update_ap_settings(ap_sn,config_file):
  with open(config_file,'r') as config_file:
    ap_data = json.load(config_file)

  module_resp = ap_setup.update_ap_settings(central,ap_sn,ap_data)
  pprint(module_resp)

@app.command(help="get individual AP System setting")
def show_ap_system_setting(ap_sn):
  module_resp = ap_setup.get_ap_system_settings(central,ap_sn)
  pprint(module_resp)


@app.command(help="Update individual AP ie hostname,ip-address etc.")
def update_ap_system_setting(ap_sn,config_file):
  with open(config_file,'r') as config_file:
    ap_data = json.load(config_file)

  module_resp = ap_setup.update_ap_system_setting(central,ap_sn,ap_data)
  pprint(module_resp)



@app.command(help="show All AP configuration from Group level")
def show_ap_config(group_name):
  module_resp = ap_conf.get_ap_config(central,group_name)
  module_resp = {"clis": module_resp["msg"] }
  pprint (module_resp)
  with open(r"whole_config.json", 'w') as file:
    file.write(json.dumps(module_resp,indent=2))

@app.command(help="Replace All AP configuration from Group level")
def replace_ap_config(group_name,config_file):
  with open(config_file,'r') as config_file:
    ap_data = json.load(config_file)

  module_resp = ap_conf.replace_ap(central,group_name,ap_data)
  pprint(module_resp)

@app.command()
def change_wlan_status(group_name,wlan_name:str = typer.Argument(help="wlan profile name not SSID "),wlan_status:str = typer.Argument(help="enable or disable")):
  if wlan_status == "enable":
    wlan_status = True
  elif wlan_status == "disable":
    wlan_status = False
  module_resp = ap_conf.change_wlan_status(central,group_name,wlan_name,wlan_status)
  pprint(module_resp)

@app.command()
def move_device(group_name: str = typer.Argument(help="Group-name for devices to be moved"),config_file: str = typer.Argument(help="configuration file in json format ")):
  with open(config_file,'r') as config_file:
    ap_data = json.load(config_file)

  ap_sn = ap_data["serial"]
  module_resp = devices.move_devices(central,group_name,ap_sn)
  pprint(module_resp)

@app.command()
#def delete_device(ap_sn: str = typer.Argument(help="AP serial number ")):
def delete_device(config_file: str = typer.Argument(help="configuration file in json format ")):
  with open(config_file,'r') as config_file:
    ap_sn = json.load(config_file)

  for i in range (len(ap_sn["serial"])) :
    #print (ap_sn["serial"][i])
    apiPath = "/monitoring/v1/aps/"+ap_sn["serial"][i]
    apiMethod = "DELETE"
    base_resp = central.command(apiMethod=apiMethod,
                               apiPath=apiPath)
    pprint(base_resp)

@app.command()
def list_aps():
  apiPath = "/monitoring/v2/aps"
  apiMethod = "GET"
  base_resp = central.command(apiMethod=apiMethod,
                              apiPath=apiPath)
  pprint(base_resp["msg"])

#########################################

############ AP WLAN Overlay 
@app.command(help="Show WLAN Overlay cluster mapping")
def show_wlan_cluster_mapping(group_name: str = typer.Option(help="group wlan name"),
                              ssid_name: str = typer.Option(help="SSID profile name"),
                              cluster_group_name: str = typer.Option(help="Cluster-group name"),
                              ):
    node_type="GROUP"
    profile_type ="WIRELESS_PROFILE"
    cluster_redundancy_type="PRIMARY"
    apiPath = f"/overlay-wlan-config/v2/node_list/{node_type}/{group_name}/config/ssid_cluster/{ssid_name}/{profile_type}/gw_cluster_list/{cluster_redundancy_type}/{cluster_group_name}"
    apiMethod = "GET"
    base_resp = central.command(apiMethod=apiMethod,
                               apiPath=apiPath)
    pprint(base_resp)

@app.command(help="Show WLAN Overlay config")
def show_wlan_overlay_config(group_name: str = typer.Option(help="group wlan name"),
                              ):
    node_type="GROUP"
    apiPath = f"/overlay-wlan-config/v2/node_list/{node_type}/{group_name}/config"
    apiMethod = "GET"
    base_resp = central.command(apiMethod=apiMethod,
                               apiPath=apiPath)
    pprint(base_resp)


@app.command(help="create WLAN Overlay ")
def create_wlan_overlay(group_name: str = typer.Option(help="group wlan name"),
                        ssid_profile: str = typer.Option(help="ssid profile name")
                              ):
    node_type="GROUP"
    payload = { "ssid_cluster": [
        {
            "profile_type": "WIRELESS_PROFILE",
            "profile": ssid_profile,
            "gw_cluster_list": [
                {
                    "cluster_redundancy_type": "PRIMARY",
                    "cluster_type": "CLUSTER_ID",
                    "tunnel_type": "GRE",
                    "cluster": "scb-cluster",
                    "cluster_group_name": group_name
                }
            ]
        }
    ] }
    apiPath = f"/overlay-wlan-config/v2/node_list/{node_type}/{group_name}/config"
    apiMethod = "POST"
    base_resp = central.command(apiMethod=apiMethod,
                               apiPath=apiPath,
                               apiData=payload)
    pprint(base_resp)


'''
url = "https://api-base-url/overlay-wlan-config/v2/node_list/GROUP/SCB-API/config/"

payload = { "ssid_cluster": [
        {
            "profile_type": "WIRELESS_PROFILE",
            "gw_cluster_list": [
                {
                    "cluster_redundancy_type": "PRIMARY",
                    "cluster_type": "CLUSTER_ID",
                    "tunnel_type": "GRE",
                    "cluster": "scb-cluster",
                    "cluster_group_name": "SCB-API"
                }
            ],
            "profile": "scb-tunnel-api"
        }
    ] }
'''
########################################

############### Cloud Guest ############
@app.command()
def list_visitors(portal_id: str = typer.Argument(help="show all Cloud Guest Visitors"),
                  limit: int = typer.Option(default=100), 
                  offset: int = typer.Option(default=0)
                  ):
  apiPath = f"/guest/v1/portals/{portal_id}/visitors"
  apiMethod = "GET"
  apiParams = {"limit" :limit,
               "offset" : offset,
               }
  base_resp = central.command(apiMethod=apiMethod,
                              apiPath=apiPath,
                              apiParams=apiParams)
  x=[]
  table = Table(title="Show Visitors")
  table.add_column("Name")
  table.add_column("status")
  table.add_column("Username")
#  table.add_column("Expirs in ")
  table.add_column("Expired at ")
  



  for i in range(len(base_resp['msg']['visitors'])):

    expire_at = base_resp['msg']['visitors'][i]['expire_at']
    days = base_resp['msg']['visitors'][i]['valid_till_days']
    hours_float = base_resp['msg']['visitors'][i]['valid_till_hours']

    if days is not None and hours_float is not None:
        days = int(days)
        hours = int(hours_float)
        minutes = int((hours_float - hours) * 60)
        expire_text = f"Expires in {days} day {hours} hour {minutes} mins"

    else:
        expire_text = "Never"

    if expire_at is not None:
        dt = datetime.fromtimestamp(expire_at)

    else:
        dt = None

    user_data = {
                "Name": (base_resp['msg']['visitors'][i]['name']),
                "status": (base_resp['msg']['visitors'][i]['status']),
                "Username": (base_resp['msg']['visitors'][i]['user']['email']),
#                "Expire_at": dt,                
                "Expires_in": expire_text
            }
    x.append(user_data)
    table.add_row(
              str(user_data["Name"]),
              str(user_data["status"]),
              str(user_data["Username"]),
#              str(user_data["Expire_at"]),
              str(user_data["Expires_in"]),
              )
  console = Console()
  console.print(table)
#  pprint(base_resp["msg"])

@app.command(help= "Show Cloud Guest Portal profile (for ID)")
def list_guest_portal(limit: int = typer.Option(default=100), offset: int = typer.Option(default=0)):
  apiPath = f"/guest/v1/portals"
  apiMethod = "GET"
  apiParams = {"limit" :limit,
               "offset" : offset,
               }
  base_resp = central.command(apiMethod=apiMethod,
                              apiPath=apiPath,
                              apiParams=apiParams,
                              )
  pprint(base_resp["msg"])


############### end Cloud Guest ############

@app.command()
def update_11g_radio(group_name,dot11g_profile,config_file: str = typer.Argument(help="configuration file in json format ")):
  with open(config_file,'r') as config_file:
    wlan_data = json.load(config_file)
  
  apiPath = "/configuration/v1/dot11g_radio_profile/"+group_name+"/"+dot11g_profile  
  apiMethod = "POST" 
  apiData = wlan_data
  base_resp = central.command(apiMethod=apiMethod,
                              apiPath=apiPath,
                              apiData=apiData
                              )
  pprint(base_resp)

@app.command()
def update_11a_radio(group_name,dot11a_profile,config_file: str = typer.Argument(help="configuration file in json format ")):
  with open(config_file,'r') as config_file:
    wlan_data = json.load(config_file)

  apiPath = "/configuration/v1/dot11a_radio_profile/"+group_name+"/"+dot11a_profile  
  apiMethod = "POST" 
  apiData = wlan_data
  base_resp = central.command(apiMethod=apiMethod,
                              apiPath=apiPath,
                              apiData=apiData
                              )
  pprint(base_resp)


# show_gw_committed is disabled along with the aos10_gw import above (see note).
# @app.command(help="show gateway commited configuration and save to file gw_config.json")
# def show_gw_committed(group_name):
#   resp = gateway.get_config_committed(central,group_name)
#   resp = {"cli_cmds": resp["msg"]["config"]}
#   with open(r"gw_config.json", 'w') as file:
#       file.write(json.dumps(resp,indent=2))
#   pprint(resp)



@app.command(help="push configuration from file to AOS10_GW")
def push_config(

    group_name: str = typer.Argument(
        ...,
        help="group/device name of group/device. Ex: Seattle or Seattle/c2:46:65:dc:f8:16"),
    config_file: str = typer.Argument(..., help="json config file to push")

):

  resp = caas_push_configuration(group_name,config_file,central.getToken(),classic_config_file,classic_account)
 # print (resp)
  #print (config_file)
  #print (group_name)


"""
@app.command()
def push_config(
    config_file: str = typer.Argument(..., help="json config file to push"),
    group_name: str = typer.Argument(
        ...,
        help="group/device name of group/device. Ex: Seattle or Seattle/c2:46:65:dc:f8:16")
    
):
    
    central_info = get_file_contents (central_data1)
    token = central.getToken()
    with open(config_file,'r') as payload:
      gw_data = json.load(payload)

    apiPath = "/caasapi/v1/exec/cmd"
    apiMethod = "POST"    
    apiParams = {
            "cid": central_info[account_name]["customer_id"],
            "group_name": group_name,
        }
    apiHeaders = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token["access_token"]}",  # type: ignore
        }
    apiData=gw_data

    print(f"[bold]You are about to push changes to the account[/bold] [#ff8300]{account_name}[/#ff8300]!")
    confirm = console.input(f"Type`[bold red]confirm[/bold red]` to [red]push[/red] changes in file \
                '[cyan]{config_file}[/cyan]' to [yellow]{group_name}[/yellow]: "
        )
    if confirm == "confirm":
        print("\nConfirmation recieved!")
        print(f"Pushing configuration in [blue]{config_file}[/blue] to [green]{group_name}[/green]...\n")

        resp = central.command(apiMethod=apiMethod,
                           headers=apiHeaders,     
                           apiPath=apiPath, 
                           apiParams=apiParams,
                           apiData=apiData)
        
        if resp["code"] != 200:
          pprint(f"[red]Error Status Code: {resp['code']} : {resp['msg']}[/red]")
        else:
          print (resp["msg"])
    else:
      print("Aborting changes...")
      response = ""
      exit(1)
"""