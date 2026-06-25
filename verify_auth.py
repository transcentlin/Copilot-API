# -*- coding: utf-8 -*-
"""Verification helper for Copilot credentials validity.

Simulates a minimal connection to Microsoft Copilot to verify if the stored 
token.json credentials (cookies & access token) are still authorized.
Outputs exit code 0 on success, or 1 if login is required.
"""

import json
import os
import sys

# Ensure UTF-8 output to prevent print errors in GBK terminals
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

token_path = "session/token.json"
if not os.path.exists(token_path):
    sys.exit(1)

try:
    with open(token_path, "r", encoding="utf-8") as f:
        token_data = json.load(f)
except Exception:
    sys.exit(1)

cookies = token_data.get("cookies", {})
if not cookies or not token_data.get("access_token"):
    sys.exit(1)

# Load proxy settings including ALL_PROXY
proxy = (
    os.environ.get("HTTPS_PROXY")
    or os.environ.get("HTTP_PROXY")
    or os.environ.get("ALL_PROXY")
    or os.environ.get("https_proxy")
    or os.environ.get("http_proxy")
    or os.environ.get("all_proxy")
)
if proxy and "socks5h://" in proxy:
    proxy = proxy.replace("socks5h://", "socks5://")

from curl_cffi.requests import Session

url = "https://copilot.microsoft.com/c/api/conversations"
try:
    with Session(timeout=10, proxy=proxy, impersonate="chrome", cookies=cookies) as session:
        # Request homepage first to initialize session cookies
        session.get("https://copilot.microsoft.com/")
        # Post request to conversations
        res = session.post(url)
        if res.status_code == 200 and "application/json" in res.headers.get("content-type", ""):
            res.json().get("id")  # Verify JSON parser can read conversation id
            sys.exit(0)  # Valid credentials!
        else:
            sys.exit(1)  # Invalid (Redirected to home or blocked)
except Exception:
    sys.exit(1)  # Connection or parse failed
