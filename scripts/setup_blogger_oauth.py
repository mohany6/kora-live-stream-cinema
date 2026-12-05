# -*- coding: utf-8 -*-
"""One-time Google OAuth2 Desktop Flow helper for Blogger API v3 automation.

Usage examples:
  python scripts/setup_blogger_oauth.py --client-secrets-file client_secret.json --write-env --push-gh-secrets
  python scripts/setup_blogger_oauth.py --client-id XXX --client-secret YYY --push-gh-secrets
"""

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
BLOGGER_SELF_BLOGS_URL = "https://www.googleapis.com/blogger/v3/users/self/blogs"
BLOGGER_SCOPE = "https://www.googleapis.com/auth/blogger"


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
        raise ValueError(
            "Both client_id and client_secret are required. Pass --client-secrets-file or --client-id/--client-secret."
        )
    return cid, csec


def run_localhost_oauth_flow(
    client_id: str,
    client_secret: str,
    *,
    timeout_seconds: int = 180,
    open_browser: bool = True,
) -> dict[str, Any]:
    """Capture a Google OAuth2 authorization code via loopback HTTP server and exchange for tokens."""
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
                self.wfile.write(
                    b"<h3>Blogger API authorization complete! You may close this browser tab and return to the terminal.</h3>"
                )
            else:
                result_box["error"] = "No authorization code received."
                self.wfile.write(b"<h3>No authorization code received.</h3>")
            done_event.set()

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    server = HTTPServer(("127.0.0.1", 0), _CallbackHandler)
    port = server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{port}/callback"

    auth_params = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": BLOGGER_SCOPE,
            "access_type": "offline",
            "prompt": "consent",
            "state": state_token,
        }
    )
    auth_url = f"{OAUTH_AUTH_URL}?{auth_params}"
    print("\n[*] Open this URL in your browser to authorize Blogger API access:")
    print(f"    {auth_url}\n")

    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        if open_browser:
            try:
                webbrowser.open(auth_url)
            except Exception:
                pass
        if not done_event.wait(timeout=timeout_seconds):
            raise TimeoutError(f"Timed out after {timeout_seconds}s waiting for Google OAuth callback.")
    finally:
        server.shutdown()
        server.server_close()

    if result_box.get("error"):
        raise RuntimeError(f"Google OAuth authorization failed: {result_box['error']}")

    resp = requests.post(
        OAUTH_TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "code": result_box["code"],
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=20,
    )
    resp.raise_for_status()
    return dict(resp.json())


def fetch_user_blogs(access_token: str) -> list[dict[str, str]]:
    """List blogs owned by the authorized Blogger account."""
    resp = requests.get(
        BLOGGER_SELF_BLOGS_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=20,
    )
    resp.raise_for_status()
    items = resp.json().get("items") or []
    return [
        {
            "id": str(b.get("id") or ""),
            "name": str(b.get("name") or ""),
            "url": str(b.get("url") or ""),
        }
        for b in items
        if isinstance(b, dict)
    ]


def upsert_env_values(env_path: Path, updates: dict[str, str]) -> None:
    """Update or append key=value entries in ``env_path`` without dropping existing settings."""
    existing_lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    remaining = dict(updates)
    new_lines: list[str] = []
    for line in existing_lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in line:
            key = line.split("=", 1)[0].strip()
            if key in remaining:
                new_lines.append(f"{key}={remaining.pop(key)}")
                continue
        new_lines.append(line)
    for key, val in remaining.items():
        new_lines.append(f"{key}={val}")
    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def push_github_secrets(secrets_map: dict[str, str], *, repo_dir: Path = ROOT) -> None:
    """Upload secrets cleanly using GitHub CLI ``gh secret set`` via stdin."""
    if not shutil.which("gh"):
        raise RuntimeError("GitHub CLI (`gh`) is not installed or not in PATH.")
    for name, value in secrets_map.items():
        if not value:
            continue
        subprocess.run(
            ["gh", "secret", "set", name, "--body", value],
            cwd=str(repo_dir),
            check=True,
        )
        print(f"  [✓] GitHub Secret updated: {name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Set up Blogger API v3 OAuth2 refresh token for CI publishing.")
    parser.add_argument("--client-secrets-file", type=Path, help="Path to Google Cloud Desktop OAuth JSON file")
    parser.add_argument("--client-id", help="Google OAuth2 Client ID")
    parser.add_argument("--client-secret", help="Google OAuth2 Client Secret")
    parser.add_argument("--blog-id", help="Optional BLOGGER_BLOG_ID to select/write")
    parser.add_argument("--write-env", action="store_true", help="Write credentials to local .env")
    parser.add_argument("--push-gh-secrets", action="store_true", help="Push credentials to GitHub repository secrets via gh CLI")
    parser.add_argument("--no-browser", action="store_true", help="Print auth URL without opening browser")
    args = parser.parse_args(argv)

    client_id, client_secret = _load_client_pair(
        client_id=args.client_id,
        client_secret=args.client_secret,
        client_secrets_file=args.client_secrets_file,
    )
    tokens = run_localhost_oauth_flow(
        client_id,
        client_secret,
        open_browser=not args.no_browser,
    )

    refresh_token = str(tokens.get("refresh_token") or "").strip()
    access_token = str(tokens.get("access_token") or "").strip()
    if not refresh_token:
        print("[-] Google did not return a refresh_token. Revoke previous app access at https://myaccount.google.com/permissions and retry.")
        return 1

    selected_blog_id = (args.blog_id or "").strip()
    if access_token:
        try:
            blogs = fetch_user_blogs(access_token)
            print("\n[*] Authorized Blogger blogs:")
            for b in blogs:
                print(f"    - {b['name']} | ID: {b['id']} | URL: {b['url']}")
            if not selected_blog_id and len(blogs) == 1:
                selected_blog_id = blogs[0]["id"]
        except Exception as exc:
            print(f"[!] Could not list Blogger blogs automatically: {exc}")

    secrets_to_save = {
        "BLOGGER_CLIENT_ID": client_id,
        "BLOGGER_CLIENT_SECRET": client_secret,
        "BLOGGER_REFRESH_TOKEN": refresh_token,
    }
    if selected_blog_id:
        secrets_to_save["BLOGGER_BLOG_ID"] = selected_blog_id

    if args.write_env:
        env_path = ROOT / ".env"
        upsert_env_values(env_path, secrets_to_save)
        print(f"\n[✓] Saved credentials to {env_path}")

    if args.push_gh_secrets:
        print("\n[*] Pushing secrets to GitHub repository...")
        push_github_secrets(secrets_to_save, repo_dir=ROOT)

    if not args.write_env and not args.push_gh_secrets:
        print("\n[✓] Refresh token obtained! Run with --push-gh-secrets (and/or --write-env) or set:")
        print("    BLOGGER_CLIENT_ID, BLOGGER_CLIENT_SECRET, BLOGGER_REFRESH_TOKEN")

    return 0


if __name__ == "__main__":
    sys.exit(main())
