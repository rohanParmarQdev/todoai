"""
One-time script to generate Gmail OAuth2 token.

Run this ONCE before starting the server:
  python scripts/generate_gmail_token.py

Prerequisites:
  1. Go to Google Cloud Console → APIs & Services → Credentials
  2. Create an OAuth 2.0 Client ID (Desktop app type)
  3. Download the JSON file
  4. Save it as credentials.json in the project root (d:/Todo-AI/)

After running this script:
  - token.json is created in the project root
  - The server will auto-refresh the token as needed
"""

import sys
from pathlib import Path

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).parent.parent))

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
CREDENTIALS_FILE = Path("credentials.json")
TOKEN_FILE = Path("token.json")


def main():
    if not CREDENTIALS_FILE.exists():
        print("ERROR: credentials.json not found in project root.")
        print()
        print("Steps to fix:")
        print("  1. Go to https://console.cloud.google.com")
        print("  2. Select your project → APIs & Services → Credentials")
        print("  3. Create an OAuth 2.0 Client ID → Desktop app")
        print("  4. Download JSON → save as credentials.json in d:/Todo-AI/")
        sys.exit(1)

    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        print("ERROR: google-auth-oauthlib not installed.")
        print("Run: pip install google-auth-oauthlib")
        sys.exit(1)

    print("Opening browser for Google OAuth2 authorization...")
    print("Sign in and grant gmail.readonly access.")
    print()

    flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
    creds = flow.run_local_server(port=0)

    TOKEN_FILE.write_text(creds.to_json())
    print(f"Token saved to {TOKEN_FILE.resolve()}")
    print("Gmail integration is now ready. Start the server normally.")


if __name__ == "__main__":
    main()
