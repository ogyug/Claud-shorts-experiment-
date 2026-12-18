"""Step 3: download free portrait stock clips from Pexels."""
import os
import random

import requests

API = "https://api.pexels.com/videos/search"


def _pick_file(video):
    files = [
        f for f in video.get("video_files", [])
        if f.get("file_type") == "video/mp4" and f.get("width") and f.get("height")
        and f["height"] >= f["width"] and f["width"] >= 540
    ]
    if not files:
        return None
    return min(files, key=lambda f: abs(f["width"] - 1080))


def _fetch(keyword, workdir, key, used, idx):
    r = requests.get(
        API,
        headers={"Authorization": key},
        params={"query": keyword, "orientation": "portrait", "per_page": 15},
        timeout=20,
    )
    r.raise_for_status()
    vids = [v for v in r.json().get("videos", []) if v["id"] not in used and v.get("duration", 0) >= 4]
    random.shuffle(vids)
    for v in vids[:6]:
        f = _pick_file(v)
        if not f:
            continue
        path = os.path.join(workdir, f"src{idx}.mp4")
        with requests.get(f["link"], stream=True, timeout=60) as dl:
            dl.raise_for_status()
            with open(path, "wb") as out:
                for chunk in dl.iter_content(1 << 16):
                    out.write(chunk)
        used.add(v["id"])
        return path
    return None


def fetch_clips(keywords, workdir, api_key):
    """Returns a list the same length as keywords; None = use plain background."""
    clips, used = [], set()
    for i, kw in enumerate(keywords):
        path = None
        if api_key:
            try:
                path = _fetch(kw, workdir, api_key, used, i)
            except Exception as e:
                print(f"    visual '{kw}' failed: {e}")
        clips.append(path)
    return clips
