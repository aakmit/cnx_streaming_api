import os
import sys
sys.path.insert(0, "./libs")
from pycentral import NewCentralBase
from pprint import pprint
# Validate token file exists
token_file = "cnx_data.yaml"
if not os.path.exists(token_file):
    raise FileNotFoundError(
        f"Token file '{token_file}' not found. Please provide a valid token file."
    )

# Initialize NewCentralBase class with the token credentials for New Central/GLP
new_central_conn = NewCentralBase(token_info=token_file)

# New Central API Call
new_central_resp = new_central_conn.command(
    api_method="GET", api_path="network-monitoring/v1alpha1/devices"
)

# Check response status and print results or error message
if new_central_resp["code"] == 200:
    pprint(new_central_resp["msg"])
else:
    print(f"Error - Response code {new_central_resp['code']}")
    print(new_central_resp["msg"])
