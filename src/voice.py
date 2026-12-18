"""Step 2: text-to-speech with word timings (free, via edge-tts)."""
import asyncio
import subprocess

import edge_tts


async def _speak(text, voice, rate, mp3_path):
    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(mp3_path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                words.append((start, start + chunk["duration"] / 1e7, chunk["text"]))
    if not words:
        raise RuntimeError("TTS returned no word timings")
    return words


def synthesize(text, voice, rate, mp3_path, dry_run=False):
    """Returns list of (start_sec, end_sec, word)."""
    if dry_run:  # silent audio + evenly spaced fake timings, for offline testing
        toks = text.split()
        per = 0.4
        total = per * len(toks)
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
             "anullsrc=r=24000:cl=mono", "-t", f"{total:.2f}", "-q:a", "9", mp3_path],
            check=True,
        )
        return [(i * per, (i + 1) * per, w) for i, w in enumerate(toks)]

    last = None
    for _ in range(3):
        try:
            return asyncio.run(_speak(text, voice, rate, mp3_path))
        except Exception as e:
            last = e
    raise RuntimeError(f"Voiceover failed: {last}")
