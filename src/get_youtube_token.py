"""ONE-TIME helper: gets the permission token that lets the bot upload to a YouTube channel.
Works on a phone or any browser (no local server needed). Run once per channel."""
import os
from urllib.parse import urlparse, parse_qs

from google_auth_oauthlib.flow import Flow

os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"
SCOPE = ["https://www.googleapis.com/auth/youtube.upload"]
REDIRECT = "http://localhost:8080/"

client_id = input("Client ID: ").strip()
client_secret = input("Client secret: ").strip()
cfg = {"installed": {
    "client_id": client_id, "client_secret": client_secret,
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token",
    "redirect_uris": [REDIRECT],
}}
flow = Flow.from_client_config(cfg, scopes=SCOPE, redirect_uri=REDIRECT)
url, _ = flow.authorization_url(access_type="offline", prompt="consent")
print("\n1) Open this link, sign in, and pick the CHANNEL you want to post to:\n\n" + url)
print("\n2) After you allow access, the page will fail to load (that's normal).")
print("   Copy the FULL address from the address bar and paste it below.\n")
pasted = input("Pasted address: ").strip()
code = parse_qs(urlparse(pasted).query)["code"][0]
flow.fetch_token(code=code)
print("\nYour refresh token (keep secret, save it in GitHub secrets):\n")
print(flow.credentials.refresh_token)
