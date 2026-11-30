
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
from pycentral import NewCentralBase
from pycentral.scopes import Site, Device, Scopes
from pycentral.new_monitoring import MonitoringAPs,MonitoringDevices,Clients
import command.scope_persona_assignment as scope_persona_assignment

# Create an instance of ArubaCentralBase using API access token
# or API Gateway credentials.
token_file = "cnx_data.yaml"
if not os.path.exists(token_file):
    raise FileNotFoundError(
        f"Token file '{token_file}' not found. Please provide a valid token file."
    )

# Initialize NewCentralBase class with the token credentials for New Central/GLP
new_central_conn = NewCentralBase(token_info=token_file)
app = typer.Typer()





##### Monitoring client command  #########

@app.command(help="show site clients")
def show_all_site_clients(site_id: str = typer.Argument(help= "Site ID")):
      resp = Clients.get_all_site_clients(new_central_conn,site_id)
      pprint(resp)


##### End Monitoring client command ######


@app.command(help="show sites")
def show_sites():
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
#1    d = scopes.devices[0]
#1    print(d.__dict__.keys())
#    print(x)


@app.command(help="create ssid ")
def create_ssid(
          ssid: str = typer.Argument(help= "ssid name"), 
          ssid_password: str =typer.Argument(help="ssid password")
          ):
  payload = {
    "essid": { "name": ssid },
    "ssid-utf8": True,
    "opmode": "WPA2_PERSONAL",
    "personal-security": {
        "passphrase-format": "STRING",
        "wpa-passphrase": ssid_password
    },
    "type": "EMPLOYEE",
    "ssid": ssid
  }
  base_resp = new_central_conn.command(api_method="POST", 
#                                              api_path="network-config/v1alpha1/wlan-ssids/API_WLAN/?object-type=LOCAL&scope-id={id}&device-function=".format(id=scope_id),
                                              api_path="network-config/v1alpha1/wlan-ssids/"+ssid,
                                              api_data=payload
                                              )
  pprint (base_resp)

@app.command(help="Assign SSID to the site level")
def assign_ssid_to_site(
          devices: str = typer.Argument(help= "device serial number "), 
          desscopeid: str =typer.Argument(help="site scope-id")
          ):
  
  payload = {
    "devices": [devices],
    "desScopeId": desscopeid
  }
  base_resp = new_central_conn.command(api_method="POST", 
                                              api_path="network-config/v1/site-add-devices",
                                              api_data=payload
                                              )
  pprint (base_resp)


@app.command(help="show exiting policy")
def show_policy(
          name: str = typer.Argument(help= "Policy name"),
          offet: int = typer.Option(default=100,help=" default offset 100"),
          limit: int = typer.Option(default=20,help=" default limit 20"),
          ):
  
  params= {"offet":offet,"limit":limit}
  base_resp = new_central_conn.command(api_method="GET",                                        
                                              api_path="network-config/v1alpha1/policies/"+name,
                                              api_params=params
                                              )
  data = json.dumps(base_resp['msg'], indent =4 )
  print (data)
  #pprint (base_resp['msg'])


@app.command(help="update exiting policy")
def update_policy(
            name: str = typer.Argument(help="policy name"),
            config: str = typer.Argument(help= "configuration file .json")            
            ):

  with open(config,'r') as config_file:
    policy_config = json.load(config_file)
  
  base_resp = new_central_conn.command(api_method="PATCH",                                        
                                              api_path="network-config/v1alpha1/policies/"+name,
                                              api_data = policy_config
                                              )
  print (base_resp)


@app.command(help="get all exiting captiveportal")
def show_all_captiveportal():
  base_resp = new_central_conn.command(api_method="GET",                                        
                                      api_path="network-config/v1alpha1/captive-portal"
                                      )

  data = json.dumps(base_resp['msg'], indent =4 )
  print (data)


@app.command(help="create new captiveportal")
def create_cp(cpname: str = typer.Argument(help= "captiveportal profile name"),
                         config: str = typer.Argument(help= "captiveportal profile config in json format")
                         ):

  with open(config,'r') as config_file:
    cp_config = json.load(config_file)

  cp_config['name']= cpname
  print(cp_config)
  base_resp = new_central_conn.command(api_method="POST",                                        
                                     api_path="network-config/v1alpha1/captive-portal/"+cpname,
                                     api_data= cp_config
                                    )
  print (base_resp)






'''
curl --request GET \
     --url 'https://api-gw-cnxop-seath.arubaseath.com/nnetwork-config/v1/aps' \
     --header 'accept: application/json' \
     --header 'authorization: Bearer <ACCESS_TOKEN>' \
     --header 'content-type: application/json' \


curl --request PATCH \
     --url https://internal.api.central.arubanetworks.com/network-config/v1alpha1/captive-portal/seath_internal \
     --header 'accept: application/json' \
     --header 'authorization: Bearer <ACCESS_TOKEN>' \
     --header 'content-type: application/json' \

curl --request POST \
     --url 'https://de1.api.central.arubanetworks.com/network-config/v1alpha1/wlan-ssids/API_WLAN?object-type=LOCAL&scope-id=123123123123&device-function=CAMPUS_AP' \
     --header 'accept: application/json' \
     --header 'content-type: application/json' \
     --data '
{
  "essid": {
    "name": "API_WLAN"
  },
  "hide-ssid": true,
  "ssid-utf8": true,
  "opmode": "WPA2_PERSONAL",
  "ssid": "API_WLAN",
  "type": "EMPLOYEE",
  "personal-security": {
    "passphrase-format": "STRING",
    "wpa-passphrase": "<WPA_PASSPHRASE>"
  }
}
'
###########


@app.command(help="show devices ")
def show_devices():
  base_resp = new_central_conn.command(api_method="GET", 
                                              api_path="network-monitoring/v1alpha1/devices"
                                              )
  pprint (base_resp)

@app.command(help="show sites ")
def show_sites(offset):
  base_resp = new_central_conn.command(api_method="GET", 
                                              api_path="network-config/v1alpha1/sites"
                                              )
  x=len(base_resp['msg']['items'])
  pprint (base_resp['msg']['items'])
  print ("you have {0} sites under your account.".format(x))


@app.command(help="show groups ")
def show_groups():
  base_resp = new_central_conn.command(api_method="GET", 
                                      api_path="network-config/v1alpha1/device-groups"
                                              )
  #x=len(base_resp['msg']['items'])
  pprint (base_resp['msg']['items'])


@app.command(help="show ssid ")
def show_ssid(ssid_name: str = typer.Option(default="",help="show specific SSID")):

  ssid_profile=ssid_name
  base_resp = new_central_conn.command(api_method="GET", 
                                              api_path="network-config/v1alpha1/wlan-ssids/{}".format(ssid_profile)
                                              )
  pprint (base_resp['msg'])

@app.command(help="show Client Detail ")
def show_client_detail(client_mac: str = typer.Option(default="",help="show client detail")):
  base_resp = new_central_conn.command(api_method="GET", 
                                              api_path="network-monitoring/v1/clients/"+client_mac
                                              )
  pprint (base_resp['msg'])
'''