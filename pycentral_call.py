#!/usr/bin/python3
import typer
app = typer.Typer()

#from command.pycentral_function import *
from command.scope_persona_assignment import register_scope_persona_assignment
from command.site_device_monitoring import register_site_device_monitoring
from command.device_wlan_monitor import register_device_wlan_monitoring
from command.scope_persona_management import register_scope_persona_management
from command.network_config import register_network_config
from command.classic_function import app as classic_app
from command.license_mgmt import register_license_management

# group all New Central (GLP) commands under their own sub-app
cnx_app = typer.Typer(help="New Central (GLP) commands")
register_network_config(cnx_app)
register_scope_persona_assignment(cnx_app)
register_site_device_monitoring(cnx_app)
register_device_wlan_monitoring(cnx_app)
register_scope_persona_management(cnx_app)
register_license_management(cnx_app)


app.add_typer(cnx_app, name="cnx", help="New Central (GLP) commands")
app.add_typer(classic_app, name="classic", help="Classic Aruba Central")

if __name__ == "__main__":
    app()

