#!/usr/bin/env python3
"""
One-time local OAuth2 browser login helper for Mohandes Memari Studio.
Reads oauth_client.json (in repo root), opens your browser to authorize
Google Drive + Google Sheets once, and writes token.json (with refresh_token).

Copy the full contents of token.json into GitHub Secret: GOOGLE_CREDENTIALS_JSON.
"""
import json
import sys
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

REPO_ROOT = Path(__file__).resolve().parent.parent
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def find_client_file() -> Path:
    primary = REPO_ROOT / "oauth_client.json"
    if primary.exists():
        return primary
    matches = list(REPO_ROOT.glob("client_secret*.json"))
    if matches:
        return matches[0]
    raise FileNotFoundError(
        f"Could not find oauth_client.json in {REPO_ROOT}. "
        "Please place your Google OAuth Desktop Client JSON as oauth_client.json in the project root."
    )


def main():
    client_path = find_client_file()
    print(f"[OAUTH] Using client secrets file: {client_path.name}")
    flow = InstalledAppFlow.from_client_secrets_file(str(client_path), SCOPES)
    creds = flow.run_local_server(
        port=0,
        access_type="offline",
        prompt="consent",
    )

    token_data = json.loads(creds.to_json())
    token_data["type"] = "authorized_user"

    out_path = REPO_ROOT / "token.json"
    out_path.write_text(json.dumps(token_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[SUCCESS] Saved OAuth credentials to: {out_path}")
    print("[NEXT] Copy the ENTIRE contents of token.json into GitHub Secret: GOOGLE_CREDENTIALS_JSON")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)
