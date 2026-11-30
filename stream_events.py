#!/usr/bin/env python3
"""
New Central Streaming API client - Phase 1 (print events to the terminal).

Built on pycentral 2.0a27 `Streaming` (libs/pycentral/streaming/streaming.py).
The event list, URL paths and protobuf decoders all come from upstream
`SUPPORTED_EVENTS`; this file only adds:
  * pretty printing (rich panel per event, CloudEvent header + decoded JSON)
  * clear hints and a stop on 400/403/404 (upstream only logs them)
  * exponential backoff 5→60s; token renewed only when expired (JWT exp) or on 401;
    a network error during renewal is retried instead of stopping the stream
  * TLS verified with certifi's CA bundle (python.org builds on macOS often
    have no system CA store)
  * --path to try an event that upstream does not know yet (payload shown raw)

Usage examples:
  python stream_events.py --list-events
  python stream_events.py                                   # audit-trail-events
  python stream_events.py -e ap-events
  python stream_events.py -e audit-trail-events \
      -f com.hpe.greenlake.network-services.v1alpha1.audit-trail.device-monitoring
  python stream_events.py --raw --debug                     # hex dump + WS trace
"""
import os
import sys

# All third-party packages (pycentral, websocket-client, protobuf, ...) live in ./libs, not in the venv.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "libs"))

import base64
import json
import logging
import re
import signal
import threading
import time
from datetime import datetime
from typing import List, Optional
from urllib.parse import urlencode

import certifi
import typer
import websocket
from google.protobuf import symbol_database
from google.protobuf.json_format import MessageToDict
from google.protobuf.message import DecodeError
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

from config import TOKEN_FILE
from pycentral import NewCentralBase
from pycentral.streaming import streaming as upstream
from pycentral.streaming.streaming import Streaming, SUPPORTED_EVENTS
from pycentral.streaming.events.ap import ap_events_pb2
from pycentral.streaming.events.event import event_pb2

console = Console()


class _RedactBearer(logging.Filter):
    """--debug WS trace prints request headers; never let the access token through."""

    def filter(self, record):
        record.msg = re.sub(r"(Bearer\s+)\S+", r"\1***REDACTED***", record.getMessage())
        record.args = ()
        return True


def _flatten_supported_events():
    """SUPPORTED_EVENTS is {service: {version: {event: decoder}}}.
    Flatten it to {event: {"path": "service/version/event", "decoder": cls|None}}."""
    known = {}
    for service, versions in SUPPORTED_EVENTS.items():
        for version, events in versions.items():
            for name, decoder in events.items():
                known[name] = {"path": f"{service}/{version}/{name}", "decoder": decoder}
    return known


# Source of truth: libs/pycentral/streaming/streaming.py -> SUPPORTED_EVENTS
KNOWN_EVENTS = _flatten_supported_events()


class StreamClient(Streaming):
    """Upstream Streaming + pretty print, fatal-error hints, backoff, --path override."""

    def __init__(
        self,
        central_conn,
        event: str,
        filters: Optional[List[str]] = None,
        path: Optional[str] = None,
        raw: bool = False,
        reconnect_delay: int = 5,
        max_backoff: int = 60,
    ):
        if event in KNOWN_EVENTS:
            # Upstream sets app_route, token_key, endpoint, decoder, filters, verify, ...
            super().__init__(central_conn, event, reconnect_delay=reconnect_delay,
                             filters=filters, verify=certifi.where())
        else:
            # Unknown to upstream (its __init__ would raise): same attributes, no decoder.
            self.central_conn = central_conn
            self.app_route = central_conn._app_routes["new_central"]
            self.token_key = self.app_route["token_key"]
            self.endpoint = event
            self.decoder = None
            self.reconnect_delay = reconnect_delay
            self.verify = certifi.where()
            self.logger = central_conn.logger
            self.ws = None
            self.stop_event = threading.Event()
            self.filters = self._normalize_filters(filters)

        self.path = path or KNOWN_EVENTS.get(event, {}).get("path") or event
        self.raw = raw
        self.max_backoff = max_backoff
        self.count = 0
        self._opened = False
        self._refresh_token = False
        self._fatal = None

    # ---------- URL ----------
    def _get_wss_url(self):
        host = self.app_route["base_url"].rstrip("/")
        for prefix in ("https://", "http://", "wss://"):
            if host.startswith(prefix):
                host = host[len(prefix):]
        url = f"wss://{host}/{self.path.strip('/')}"
        if self.filters:
            url += "?" + urlencode({"event-types": self.filters}, safe=",")
        return url

    # ---------- decoding ----------
    def _message_class(self, type_url):
        """Fixed decoder from SUPPORTED_EVENTS, else resolve from the Any type_url
        (same dynamic dispatch upstream uses for ap-events)."""
        if self.decoder is not None:
            return self.decoder
        if not type_url:
            return None
        type_name = type_url.rsplit("/", 1)[-1]
        try:
            return symbol_database.Default().GetSymbol(type_name)
        except KeyError:
            return getattr(ap_events_pb2, type_name.rsplit(".", 1)[-1], None)

    def _decode_payload(self, ce):
        kind = ce.WhichOneof("data")
        if kind == "proto_data":
            data, type_url = ce.proto_data.value, ce.proto_data.type_url
        elif kind == "binary_data":
            data, type_url = ce.binary_data, None
        elif kind == "text_data":
            try:
                return json.loads(ce.text_data)
            except ValueError:
                return {"text_data": ce.text_data}
        else:
            return {}

        cls = self._message_class(type_url)
        if cls is None:
            return {"_undecoded_bytes": len(data), "_type_url": type_url,
                    "_hex_preview": data[:64].hex()}
        try:
            msg = cls()
            msg.ParseFromString(data)
            return MessageToDict(msg, preserving_proto_field_name=True)
        except DecodeError as err:
            return {"_decode_error": str(err), "_type_url": type_url, "_bytes": len(data)}

    # ---------- WebSocket callbacks ----------
    def _on_open(self, ws):
        self._opened = True
        console.print(f"[bold green]Connected[/] → listening for [cyan]{self.endpoint}[/]"
                      + (f"  filters: [yellow]{self.filters}[/]" if self.filters else ""))
        if self.endpoint not in KNOWN_EVENTS:
            console.print("[yellow]Event not in pycentral SUPPORTED_EVENTS - "
                          "payload is decoded only if its type_url is a known proto.[/]")

    def _on_message(self, ws, message):
        if isinstance(message, str):
            message = message.encode()
        self.count += 1
        now = datetime.now().strftime("%H:%M:%S")

        ce = event_pb2.CloudEvent()
        try:
            ce.ParseFromString(message)
        except DecodeError as err:
            console.print(f"[red]#{self.count} {now} cannot parse CloudEvent: {err}[/]")
            console.print(message[:256].hex())
            return

        payload = self._decode_payload(ce)
        header = f"source={ce.source}  id={ce.id}"
        if ce.HasField("time"):
            header = f"time={ce.time.ToJsonString()}  " + header
        if ce.WhichOneof("data") == "proto_data":
            header += f"\ntype_url={ce.proto_data.type_url}"
        if ce.attributes:
            # Convert only the attributes map: MessageToDict(ce) would also try to
            # expand proto_data (an Any) and fail for type_urls not in the descriptor pool.
            attrs = {k: MessageToDict(v, preserving_proto_field_name=True)
                     for k, v in ce.attributes.items()}
            header += f"\nattributes={json.dumps(attrs, default=str)}"

        body = Syntax(json.dumps(payload, indent=2, ensure_ascii=False, default=str),
                      "json", word_wrap=True)
        console.print(Panel(body, title=f"#{self.count}  {now}  [bold]{ce.type}[/]",
                            subtitle=header, subtitle_align="left", border_style="blue"))
        if self.raw:
            console.print(f"[dim]raw ({len(message)} bytes): {message[:512].hex()}[/]")

    def _on_error(self, ws, error):
        status = getattr(error, "status_code", None)
        text = str(error)
        if status == 401 or "401" in text:
            console.print("[yellow]401 Unauthorized - token will be refreshed before reconnect.[/]")
            self._refresh_token = True
        elif status == 403 or "403" in text:
            self._fatal = ("403 Forbidden - check the token's API client is a New Central client, "
                           "and devices have Advanced licensing.")
        elif status == 400 or "400" in text:
            self._fatal = "400 Bad Request - check the event name / filter values."
        elif status == 404 or "404" in text:
            self._fatal = f"404 Not Found - endpoint path '{self.path}' is wrong; try --path."
        elif status == 429 or "429" in text:
            console.print("[yellow]429 Too Many Requests - backing off.[/]")
        elif not isinstance(error, KeyboardInterrupt):
            console.print(f"[red]WebSocket error:[/] {error}")

    def _on_close(self, ws, code, msg):
        if not self.stop_event.is_set():
            console.print(f"[yellow]Disconnected[/] (code={code}, msg={msg})")

    # ---------- token ----------
    def _token_expired(self, margin: int = 60) -> bool:
        """True if the access token (a JWT) expires within `margin` seconds.
        Reads only the `exp` claim; the token itself is never printed."""
        token = self.central_conn.token_info[self.token_key].get("access_token") or ""
        try:
            payload = token.split(".")[1]
            payload += "=" * (-len(payload) % 4)
            exp = json.loads(base64.urlsafe_b64decode(payload)).get("exp")
        except Exception:
            return False  # not a JWT: rely on the server's 401 instead
        return bool(exp) and exp - time.time() < margin

    # ---------- main loop ----------
    def stream(self, callback=None):
        prev_sigint = signal.signal(signal.SIGINT, self._handle_sigint)
        backoff = self.reconnect_delay
        url = self._get_wss_url()
        console.print(f"[dim]token_key={self.token_key}  url={url}[/]")
        try:
            while not self.stop_event.is_set():
                if self._refresh_token or self._token_expired():
                    try:
                        self.central_conn._renew_token(self.token_key)
                        console.print("[green]Token refreshed.[/]")
                        self._refresh_token = False
                    except Exception as err:
                        status = getattr(err, "status_code", None)
                        if status in (400, 401, 403):
                            # Credentials rejected (e.g. invalid_client): retrying won't help.
                            console.print(f"[bold red]Token refresh rejected ({status}): {err}[/]")
                            break
                        # Network problem (reset, DNS, timeout): keep the stream alive and retry.
                        console.print(f"[yellow]Token refresh failed (network?): {err}. "
                                      f"Retrying in {backoff}s …[/]")
                        if self.stop_event.wait(backoff):
                            break
                        backoff = min(backoff * 2, self.max_backoff)
                        continue

                self._opened = False
                self.ws = websocket.WebSocketApp(
                    url,
                    header=self._build_headers(),
                    on_open=self._on_open,
                    on_message=self._on_message,
                    on_error=self._on_error,
                    on_close=self._on_close,
                )
                self.ws.run_forever(
                    sslopt=self._sslopt(),
                    ping_interval=upstream._PING_INTERVAL,  # Central-mandated 10s
                    ping_timeout=upstream._PING_TIMEOUT,    # 5s
                )

                if self.stop_event.is_set():
                    break
                if self._fatal:
                    console.print(f"[bold red]{self._fatal}[/]")
                    break
                if self._opened:
                    # Was connected then dropped. Reset the backoff, but do NOT refresh
                    # the token here: a drop is often just the network (ping/pong timeout).
                    # The token is renewed only if it is expired (checked above) or the
                    # server answers 401 on the reconnect.
                    backoff = self.reconnect_delay
                console.print(f"Reconnecting in {backoff}s … (events are queued up to 15 min)")
                if self.stop_event.wait(backoff):
                    break
                backoff = min(backoff * 2, self.max_backoff)
        finally:
            signal.signal(signal.SIGINT, prev_sigint)
            console.print(f"[bold]Stopped.[/] {self.count} event(s) received.")

    def _handle_sigint(self, signum, frame):
        console.print("\n[dim]Ctrl+C - closing connection (1000)…[/]")
        self.stop_event.set()
        if self.ws:
            try:
                self.ws.close(status=websocket.STATUS_NORMAL)
            except Exception:
                pass


def main(
    event: str = typer.Option("audit-trail-events", "--event", "-e", help="Event stream to subscribe"),
    filters: Optional[List[str]] = typer.Option(None, "--filter", "-f", help="event-types filter (repeatable)"),
    path: Optional[str] = typer.Option(None, help="Override URL path, e.g. network-monitoring/v1/clients-events"),
    raw: bool = typer.Option(False, help="Also print raw message hex"),
    debug: bool = typer.Option(False, help="Enable WebSocket trace + DEBUG logging"),
    list_events: bool = typer.Option(False, "--list-events", help="Show known events and exit"),
):
    """Subscribe to a New Central Streaming API event and print it to the terminal."""
    if list_events:
        t = Table("event", "url path", "decoder",
                  title="pycentral SUPPORTED_EVENTS (libs/pycentral/streaming/streaming.py)")
        for name, info in KNOWN_EVENTS.items():
            dec = info["decoder"]
            t.add_row(name, info["path"],
                      f"{dec.__module__.rsplit('.', 1)[-1]}.{dec.__name__}" if dec
                      else "[cyan]dynamic (CloudEvent type_url)[/]")
        console.print(t)
        raise typer.Exit()

    if event not in KNOWN_EVENTS and not path:
        console.print(f"[red]'{event}' is not in pycentral SUPPORTED_EVENTS. "
                      f"Use --list-events, or give --path to try it anyway.[/]")
        raise typer.Exit(1)

    if debug:
        handler = logging.StreamHandler()
        handler.addFilter(_RedactBearer())
        websocket.enableTrace(True, handler=handler)
    conn = NewCentralBase(token_info=TOKEN_FILE, log_level="DEBUG" if debug else "INFO")
    if "new_central" not in conn._app_routes:
        console.print(f"[red]Token file has no Central app (found {list(conn.token_info)}).[/]")
        raise typer.Exit(1)

    StreamClient(conn, event, filters=filters, path=path, raw=raw).stream()


if __name__ == "__main__":
    typer.run(main)
