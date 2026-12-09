# -*- coding: utf-8 -*-
"""One-time Google OAuth2 Desktop Flow helper for Google Search Console (`webmasters.readonly`)."""

from __future__ import annotations

import argparse
import html
import json
import secrets
import shutil
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

import requests

ROOT = Path(__file__).resolve().parents[1]
OAUTH_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
GSC_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"


def _load_client_pair(
    *,
    client_id: str | None = None,
    client_secret: str | None = None,
    client_secrets_file: Path | None = None,
) -> tuple[str, str]:
    cid = (client_id or "").strip()
    csec = (client_secret or "").strip()
    if client_secrets_file is not None:
        raw = json.loads(Path(client_secrets_file).read_text(encoding="utf-8"))
        block = raw.get("installed") or raw.get("web") or raw
        cid = cid or str(block.get("client_id") or "").strip()
        csec = csec or str(block.get("client_secret") or "").strip()
    if not cid or not csec:
        raise ValueError("Both client_id and client_secret are required.")
    return cid, csec


def run_gsc_oauth_flow(
    client_id: str,
    client_secret: str,
    *,
    timeout_seconds: int = 180,
    open_browser: bool = True,
) -> dict[str, Any]:
    """Capture a Google OAuth2 authorization code via loopback HTTP server for GSC."""
    state_token = secrets.token_urlsafe(24)
    result_box: dict[str, Any] = {}
    done_event = threading.Event()

    class _CallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path != "/callback":
                self.send_response(404)
                self.end_headers()
                return
            qs = parse_qs(parsed.query)
            req_state = (qs.get("state") or [""])[0]
            err = (qs.get("error") or [""])[0]
            code = (qs.get("code") or [""])[0]

            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()

            if req_state != state_token:
                result_box["error"] = "OAuth state mismatch."
                self.wfile.write(b"<h3>Authorization failed: state mismatch.</h3>")
            elif err:
                result_box["error"] = err
                self.wfile.write(f"<h3>Authorization error: {html.escape(err)}</h3>".encode("utf-8"))
            elif code:
                result_box["code"] = code
                self.wfile.write(b"<h3>Google Search Console OAuth succeeded. You may close this tab.</h3>")
            else:
                result_box["error"] = "Missing authorization code."
                self.wfile.write(b"<h3>Missing authorization code.</h3>")
            done_event.set()

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = HTTPServer(("127.0.0.1", 0), _CallbackHandler)
    redirect_uri = f"http://127.0.0.1:{server.server_port}/callback"
    auth_url = f"{OAUTH_AUTH_URL}?" + urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": GSC_SCOPE,
            "access_type": "offline",
            "prompt": "consent",
            "state": state_token,
        }
    )

    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        print(f"[*] Open this URL in your browser to authorize Google Search Console:\n{auth_url}\n")
        if open_browser:
            webbrowser.open(auth_url)
        if not done_event.wait(timeout=timeout_seconds):
            raise TimeoutError("Timed out waiting for OAuth callback.")
        if "error" in result_box:
            raise RuntimeError(f"OAuth failed: {result_box['error']}")
        resp = requests.post(
            OAUTH_TOKEN_URL,
            data={
                "code": result_box["code"],
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()
    finally:
        server.shutdown()
        server.server_close()


def push_gsc_secret_to_github(refresh_token: str) -> None:
    gh = shutil.which("gh")
    if not gh:
        raise RuntimeError("gh CLI not found in PATH.")
    subprocess.run([gh, "secret", "set", "GSC_REFRESH_TOKEN", "--body", refresh_token], check=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="One-time OAuth2 setup for Google Search Console (GSC_REFRESH_TOKEN).")
    parser.add_argument("--client-secrets-file", type=Path, default=None)
    parser.add_argument("--client-id", default=None)
    parser.add_argument("--client-secret", default=None)
    parser.add_argument("--push-gh-secrets", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)

    cid, csec = _load_client_pair(
        client_id=args.client_id,
        client_secret=args.client_secret,
        client_secrets_file=args.client_secrets_file,
    )
    tokens = run_gsc_oauth_flow(cid, csec, open_browser=not args.no_browser)
    refresh_token = str(tokens.get("refresh_token") or "").strip()
    if not refresh_token:
        raise RuntimeError("Google did not return a refresh_token (ensure prompt=consent).")
    if args.push_gh_secrets:
        push_gsc_secret_to_github(refresh_token)
        print("[+] Pushed GSC_REFRESH_TOKEN to GitHub Secrets.")
    else:
        print(f"GSC_REFRESH_TOKEN={refresh_token}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
