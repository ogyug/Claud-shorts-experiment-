"""Step 5: upload to YouTube (Shorts are just vertical videos under 3 minutes)."""
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPE = ["https://www.googleapis.com/auth/youtube.upload"]


def upload_video(path, title, description, tags, refresh_token, client_id, client_secret,
                 privacy="public", publish_at=None):
    creds = Credentials(
        None, refresh_token=refresh_token, token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id, client_secret=client_secret, scopes=SCOPE,
    )
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
    if publish_at:  # scheduled release: video is uploaded private, then goes live at this time
        status.update({"privacyStatus": "private", "publishAt": publish_at})
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:4900],
            "tags": [t.lstrip("#") for t in tags][:15],
            "categoryId": "22",
        },
        "status": status,
    }
    media = MediaFileUpload(path, mimetype="video/mp4", chunksize=-1, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return resp["id"]
