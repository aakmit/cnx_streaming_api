# cnx_streaming_api

Python tools for **HPE Aruba Networking New Central / GLP** (cloud and On-Prem) and Classic Central:

- **`stream_events.py`**: subscribes to the New Central **Streaming API** (WebSocket) and prints every event, decoded, in the terminal.
- **`pycentral_call.py`**: a command-line tool (Typer) for everyday REST tasks, such as listing sites, devices and APs, assigning devices and pushing configuration.

Both are built on [pycentral](https://pypi.org/project/pycentral/) **2.0a27**, which is vendored in `libs/` with a few local patches.

---

## 1. Requirements

| Item | Notes |
|---|---|
| Python **3.14** | The binaries in `libs/` were built for macOS + Python 3.14. For another OS or Python version, rebuild `libs/` ([section 7](#7-updating-or-rebuilding-libs)). |
| New Central API client | Needs a `client_id` and `client_secret` from a **New Central** API client. Old Classic API clients return 403. |
| **Advanced** license | Required by the Streaming API. |
| Network access | Outbound HTTPS/WSS (443) to your Central cluster, e.g. `<cluster>.api.central.arubanetworks.com`. |

## 2. Install

Clone the repository:
```bash
git clone git@github.com:aakmit/cnx_streaming_api.git
```

```bash
cd cnx_streaming_api
```

Create a virtual environment:
```bash
python3.14 -m venv venv
```

```bash
source venv/bin/activate
```

Install the CLI packages:
```bash
pip install -r requirements.txt
```

`requirements.txt` holds only the CLI packages (typer, rich, python-dotenv, ...). **pycentral and its dependencies are not installed into the venv.** They come from `libs/`, which the scripts add to `sys.path` themselves. Always run the scripts from the project folder.

## 3. Configure credentials

Credential files are listed in `.gitignore` and are never committed. Create them from the examples:

```bash
cp .env.example .env
```

```bash
cp cnx_data.example.yaml cnx_data.yaml
```

### 3.1 New Central token file (`cnx_data.yaml`)

```yaml
new_central:
  base_url: <your-cluster>.api.central.arubanetworks.com
  client_id: <client-id>
  client_secret: <client-secret>
```

- The file has exactly **one** top-level key: `new_central`.
- `access_token` is optional. The tool creates a token from `client_id`/`client_secret`, saves it back into this file, and renews it when it expires.
- To get the credentials: in HPE GreenLake, go to **Manage Workspace → Personal API clients**, create a client for **HPE Aruba Networking Central**, and copy its ID and secret.
- **Central On-Prem (CNXOP):** also add the SSO token endpoint of that site:
  ```yaml
  new_central:
    base_url: apigw-<site>.example.com
    token_endpoint: https://sso-<site>.example.com/as/token.oauth2
    client_id: <client-id>
    client_secret: <client-secret>
  ```

### 3.2 Choose the token file (`.env`)

```
TOKEN_FILE=cnx_data.yaml
```

Keep one token file per environment and switch between them here, or per command:
```bash
TOKEN_FILE=cnxop_data.yaml python pycentral_call.py cnx show-sites-id
```

### 3.3 Classic Central (`central_data.yml`), only for `pycentral_call.py`

`pycentral_call.py` also opens a Classic Central connection at start-up, so it needs this file even for `cnx` commands. `stream_events.py` does not need it.

```bash
cp central_data.example.yml central_data.yml
```

Fill in the account. The account name the CLI uses is set by `classic_account` in `central_connection.py`; it must match a top-level key in this file.

## 4. Streaming API: `stream_events.py`

### 4.1 Quick start

Show the available events:
```bash
python stream_events.py --list-events
```

Stream audit-trail events (the default):
```bash
python stream_events.py
```

Stream another event:
```bash
python stream_events.py -e rssi-events
```

Press **Ctrl+C** to stop. The connection closes cleanly with code 1000 in about 3 seconds.

### 4.2 Available events

The list, URL paths and decoders come from pycentral (`SUPPORTED_EVENTS` in `libs/pycentral/streaming/streaming.py`). A pycentral upgrade adds new events automatically.

| Event | URL path | What it carries |
|---|---|---|
| `audit-trail-events` | `network-services/v1alpha1/audit-trail-events` | User and API actions (logins, config changes) |
| `location` | `network-services/v1alpha1/location` | Client and device location |
| `rssi-events` | `network-services/v1alpha1/rssi-events` | RSSI of each client as seen by each AP |
| `geofence` | `network-services/v1alpha1/geofence` | Clients entering or leaving a zone |
| `ap-events` | `network-monitoring/v1alpha1/ap-events` | AP info and statistics; the message type is chosen per message |
| `clients-events` | `network-monitoring/v1/clients-events` | Client updates |
| `switch-events` | `network-monitoring/v1/switch-events` | Switch statistics |
| `alert-events` | `network-notifications/v1/alert-events` | Alerts |

### 4.3 Options

| Option | Purpose | Example |
|---|---|---|
| `-e`, `--event` | Event to subscribe to (default `audit-trail-events`) | `-e switch-events` |
| `-f`, `--filter` | Only these event types; repeat for several. An invalid type returns HTTP 400. | `-f com.hpe.greenlake.network-services.v1alpha1.audit-trail.device-monitoring` |
| `--path` | Try an event pycentral does not know yet. Its payload is decoded only if the type is known. | `-e my-event --path network-monitoring/v1/my-event` |
| `--raw` | Also print each message as hex | `--raw` |
| `--debug` | WebSocket trace and DEBUG logs; the `Authorization` header is masked | `--debug` |
| `--list-events` | Print the event table and exit | |

### 4.4 Output

Each event is printed as a panel:

- **Title:** message number, local time and CloudEvent `type`, e.g. `com.hpe.greenlake.network-services.v1alpha1.rssi.raw-rssi`
- **Body:** the decoded payload as JSON
- **Footer:** `time`, `source`, `id` and `type_url`

Every message is a protobuf **CloudEvent** envelope that holds the event as a second protobuf message (`proto_data`, a `google.protobuf.Any`). The script decodes the envelope first, then the payload with that event's schema.

### 4.5 Connection behaviour

| Situation | What the script does |
|---|---|
| Connection drops (e.g. `ping/pong timed out`) | Reconnects after 5 s, then 10, 20 … up to 60 s. Keeps the same token. |
| Token expires within 60 s (read from the JWT `exp`) | Gets a new token before reconnecting. |
| Server answers **401** | Gets a new token, then reconnects. |
| Token renewal fails because of the network | Retries with the same backoff; does not stop. |
| Token renewal rejected (400/401/403, e.g. `invalid_client`) | Stops. Fix `client_id`/`client_secret`. |
| **400 / 403 / 404** on connect | Stops with a hint (bad filter / license or API client type / wrong path). |

Central keeps events for **15 minutes** after a disconnect, so a short outage loses nothing. Keep-alive pings are sent every 10 s (5 s timeout), as Central requires.

## 5. REST CLI: `pycentral_call.py`

The CLI logs in to New Central and Classic Central when it starts, so even `--help` needs valid credentials in both files (sections 3.1 and 3.3).

Show the command groups:
```bash
python pycentral_call.py --help
```

Show the New Central commands:
```bash
python pycentral_call.py cnx --help
```

Show the Classic Central commands:
```bash
python pycentral_call.py classic --help
```

Get help for one command:
```bash
python pycentral_call.py cnx show-devices --help
```

| Group | Examples | Commands |
|---|---|---|
| `cnx` (New Central / GLP) | `show-sites-id`, `show-devices`, `show-aps`, `show-ap-details`, `site-assign-device`, `assign-device-function`, `show-wlan-config`, `show-licenses` | in `command/*.py` |
| `classic` (Classic Central) | `show-group`, `list-aps`, `show-all-wlans`, `update-config-wlan`, `push-config`, `move-device` | `command/classic_function.py` |

A device needs a **device function** (e.g. `CAMPUS_AP`) before it can be assigned to a site or group. Run `assign-device-function` first, then `site-assign-device`.

Sample request bodies for configuration commands are in `config_files/`. Files in that folder that contain passwords are not in the repository; create your own.

## 6. Project layout

```
pycentral_call.py        CLI entry point (sub-apps: cnx, classic)
stream_events.py         Streaming API client
central_connection.py    Builds the New Central and Classic connections
config.py                Loads .env (TOKEN_FILE)
command/                 CLI commands, one module per area
config_files/            Sample JSON bodies for configuration commands
libs/                    Vendored pycentral 2.0a27 + dependencies (patched)
requirements.txt         Packages for the venv (CLI only)
libs-requirements.txt    Packages for libs/
*.example.*              Templates for the credential files
```

## 7. Updating or rebuilding `libs/`

Rebuild `libs/` for a new pycentral version, or for another OS or Python. Install into an **empty** folder: `pip install --upgrade` into an existing `libs/` leaves old `*.dist-info` folders behind.

Install into a new folder:
```bash
pip install --target libs_new -r libs-requirements.txt
```

Re-apply the local patches below into `libs_new/pycentral/`, then replace `libs/` with `libs_new/`.

**Local patches** (not in upstream pycentral; the CLI's `classic` commands need them):

| File in `libs/pycentral/` | Change |
|---|---|
| `classic/push_config.py` | Local-only file. `command/classic_function.py` imports it. |
| `classic/aos10_gw.py` | Local-only file (AOS10 gateway committed config). |
| `classic/url_utils.py` | Adds `ConfigurationUrl.AP_SYSTEM_CONFIGURATION` (`/configuration/v1/system_config`) and `class AOS10_URL`. |
| `classic/configuration.py` | Adds `get_ap_system_settings()` and `update_ap_system_setting()` before `class ApConfiguration`. |

Compare with the current files in this repository when re-applying them.

## 8. Security

- Never commit `.env`, `*_data.yaml`, `central_data.yml`, `temp/` (saved tokens) or device configs with passwords. They are already in `.gitignore`; check `git status` before every commit.
- The tools never print `client_secret` or `access_token`.
- If a secret was ever pushed, rotate it in GreenLake or Central. Deleting the file does not remove it from Git history.

## 9. Troubleshooting

| Symptom | Likely cause |
|---|---|
| `LoginError ... unauthorized_request` or `invalid_client` | Wrong `client_id`/`client_secret`, or the API client was deleted. |
| `Unknown app name 'new_cnxop'` | Old token file format. Rename the key to `new_central` and add `token_endpoint`. |
| `nodename nor servname provided` | DNS cannot resolve the Central or SSO host (VPN or internal network needed?). |
| 403 on the stream | Old Classic API client, or no Advanced license. |
| 404 on the stream | Wrong URL path; check `--list-events` or use `--path`. |
| Connected but no events | The event type is quiet. For audit events, log in and out of Central to trigger one. |
| `ModuleNotFoundError: pycentral` | Run the script from the project folder; `libs/` must exist. |
