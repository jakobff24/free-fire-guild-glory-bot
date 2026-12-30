# -*- coding: utf-8 -*-
"""cPanel / Phusion Passenger WSGI entrypoint for FADExHERE.

Starts the aiohttp server on a background daemon thread (127.0.0.1:30045)
if not already listening, and proxies incoming WSGI requests to it.
"""

import asyncio
import http.client
import os
import socket
import sys
import threading
import time

import json

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)


def _load_configured_port(default: int = 30045) -> int:
    cfg_path = os.path.join(CURRENT_DIR, "config.json")
    try:
        if os.path.exists(cfg_path):
            with open(cfg_path, "r", encoding="utf-8") as f:
                val = int(json.load(f).get("port", default))
                if 1 <= val <= 65535:
                    return val
    except Exception:
        pass
    return default


BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = int(os.environ.get("PORT") or _load_configured_port(30045))

_server_lock = threading.Lock()
_server_started = False


def _is_port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def _run_aiohttp_forever():
    import aiohttp.web
    import app as main_app

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    async def _boot():
        web_app = main_app.create_web_app()
        runner = aiohttp.web.AppRunner(web_app)
        await runner.setup()
        site = aiohttp.web.TCPSite(runner, BACKEND_HOST, BACKEND_PORT)
        await site.start()
        while True:
            await asyncio.sleep(3600)

    loop.run_until_complete(_boot())


def _ensure_backend():
    global _server_started
    if _server_started or _is_port_open(BACKEND_HOST, BACKEND_PORT):
        _server_started = True
        return
    with _server_lock:
        if _server_started or _is_port_open(BACKEND_HOST, BACKEND_PORT):
            _server_started = True
            return
        t = threading.Thread(target=_run_aiohttp_forever, name="FADExHERE-Backend", daemon=True)
        t.start()
        for _ in range(40):
            if _is_port_open(BACKEND_HOST, BACKEND_PORT):
                break
            time.sleep(0.15)
        _server_started = True


def application(environ, start_response):
    _ensure_backend()

    method = environ.get("REQUEST_METHOD", "GET")
    path = environ.get("PATH_INFO", "/") or "/"
    query = environ.get("QUERY_STRING", "")
    target = f"{path}?{query}" if query else path

    content_length = int(environ.get("CONTENT_LENGTH") or 0)
    body = environ["wsgi.input"].read(content_length) if content_length > 0 else None

    headers = {}
    for k, v in environ.items():
        if k.startswith("HTTP_"):
            h_name = k[5:].replace("_", "-").title()
            if h_name.lower() not in ("host", "connection"):
                headers[h_name] = v
    if environ.get("CONTENT_TYPE"):
        headers["Content-Type"] = environ["CONTENT_TYPE"]

    conn = http.client.HTTPConnection(BACKEND_HOST, BACKEND_PORT, timeout=60)
    try:
        conn.request(method, target, body=body, headers=headers)
        resp = conn.getresponse()
        resp_body = resp.read()
        hop_by_hop = {"connection", "keep-alive", "transfer-encoding", "te", "trailers", "upgrade"}
        resp_headers = [(k, v) for k, v in resp.getheaders() if k.lower() not in hop_by_hop]
        start_response(f"{resp.status} {resp.reason}", resp_headers)
        return [resp_body]
    except Exception as exc:
        msg = f"Backend unavailable: {exc}".encode("utf-8")
        start_response("502 Bad Gateway", [("Content-Type", "text/plain; charset=utf-8"), ("Content-Length", str(len(msg)))])
        return [msg]
    finally:
        conn.close()
