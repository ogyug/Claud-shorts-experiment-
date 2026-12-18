"""Runs the whole pipeline: scripts -> voice -> visuals -> video -> (optional) upload."""
import argparse
import datetime as dt
import json
import os
import shutil
import tempfile
import traceback

import yaml

from assemble import build_video
from scripts import SAMPLE, generate_scripts
from upload import upload_video
from visuals import fetch_clips
from voice import synthesize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_history(page_id):
    p = os.path.join(ROOT, "history", f"{page_id}.json")
    return json.load(open(p)) if os.path.exists(p) else []


def save_history(page_id, titles):
    p = os.path.join(ROOT, "history", f"{page_id}.json")
    json.dump(titles[-150:], open(p, "w"), indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", help="only run this page id")
    ap.add_argument("--count", type=int, help="shorts per page (overrides config)")
    ap.add_argument("--dry-run", action="store_true", help="offline test with fake voice/visuals")
    ap.add_argument("--no-upload", action="store_true")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(os.path.join(ROOT, "config.yaml")))
    st = cfg["settings"]
    tokens = json.loads(os.environ.get("YT_TOKENS", "{}") or "{}")
    do_upload = st.get("upload", False) and not args.no_upload and not args.dry_run
    today = dt.date.today().isoformat()
    summary = []

    for page in cfg["pages"]:
        if args.page and page["id"] != args.page:
            continue
        pid = page["id"]
        n = args.count or page.get("shorts_per_day", 1)
        print(f"\n=== {pid}: making {n} short(s) ===")
        history = load_history(pid)
        try:
            items = SAMPLE[:n] if args.dry_run else generate_scripts(page, n, history, st["model"])
        except Exception as e:
            print(f"  script generation failed: {e}")
            continue

        out_dir = os.path.join(ROOT, "out", pid)
        os.makedirs(out_dir, exist_ok=True)
        made = 0
        for i, item in enumerate(items, 1):
            print(f"  [{i}/{len(items)}] {item['title']}")
            work = tempfile.mkdtemp()
            try:
                audio = os.path.join(work, "voice.mp3")
                words = synthesize(item["voiceover"], page.get("voice", "en-US-AndrewNeural"),
                                   page.get("rate", "+0%"), audio, dry_run=args.dry_run)
                clips = [None] * len(item["visuals"]) if args.dry_run else \
                    fetch_clips(item["visuals"], work, os.environ.get("PEXELS_API_KEY"))
                out_mp4 = os.path.join(out_dir, f"{today}-{i}.mp4")
                secs = build_video(work, clips, audio, words, out_mp4)
                desc = item.get("description", "") + "\n\n" + " ".join(item.get("hashtags", []))
                json.dump({**item, "seconds": round(secs, 1)},
                          open(out_mp4.replace(".mp4", ".json"), "w"), indent=1)
                made += 1
                history.append(item["title"])
                print(f"      video ready ({secs:.0f}s)")

                token = tokens.get(pid)
                if do_upload and token:
                    publish_at = None
                    hrs = st.get("spread_hours", 0)
                    if hrs and len(items) > 1:
                        when = dt.datetime.now(dt.timezone.utc) + dt.timedelta(
                            hours=1 + (i - 1) * hrs / len(items))
                        publish_at = when.strftime("%Y-%m-%dT%H:%M:%SZ")
                    vid = upload_video(out_mp4, item["title"], desc, item.get("hashtags", []),
                                       token, os.environ["YT_CLIENT_ID"], os.environ["YT_CLIENT_SECRET"],
                                       st.get("privacy", "public"), publish_at)
                    print(f"      uploaded: https://youtube.com/shorts/{vid}")
                elif do_upload:
                    print(f"      no YouTube token for '{pid}', skipped upload")
            except Exception:
                print("      FAILED:")
                traceback.print_exc()
            finally:
                shutil.rmtree(work, ignore_errors=True)
        if not args.dry_run:
            save_history(pid, history)
        summary.append((pid, made, len(items)))

    print("\n=== summary ===")
    for pid, made, total in summary:
        print(f"{pid}: {made}/{total} videos made")


if __name__ == "__main__":
    main()
