# Shorts Bot

Makes faceless short videos (AI script, voiceover, stock footage, captions) and, once connected, uploads them to YouTube every day. Runs free in the cloud on GitHub Actions.

## Setup (one time)
1. Add these in GitHub: repo -> Settings -> Secrets and variables -> Actions -> New repository secret
   - `ANTHROPIC_API_KEY` (from console.anthropic.com)
   - `PEXELS_API_KEY` (free at pexels.com/api)
2. Go to the Actions tab -> "Daily shorts" -> Run workflow. Tick "dry run" first to test, then run it for real.
3. Open the finished run -> Artifacts -> download `shorts` to see the videos.

## Turn on YouTube uploads (later)
Needs `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_TOKENS` secrets, then set `upload: true` in `config.yaml`.
`YT_TOKENS` is one line of JSON, one entry per page, e.g. `{"facts":"<token>","stories":"<token>"}`.
Get each token by running `python src/get_youtube_token.py` once per channel.

## Changing niches
Edit `config.yaml`: add/remove pages, change `niche`, `style`, `voice`, `shorts_per_day`.

## Files
- `src/scripts.py` script writer (Claude) - `src/voice.py` voiceover - `src/visuals.py` stock footage
- `src/assemble.py` video + captions - `src/upload.py` YouTube - `src/main.py` runs everything
- `.github/workflows/daily.yml` the daily schedule (09:00 India time)
