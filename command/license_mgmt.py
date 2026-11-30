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


def register_license_management(app):
  @app.command(help="show Licenses ")
  def show_licenses():
      base_resp = new_central_conn.command(api_method="GET", 
                                                  api_path="subscriptions/v1/subscriptions"
                                                  )

      pprint(base_resp['msg'])      


 