"""Step 1: ask Claude for short-video scripts."""
import json
import os
import re

import anthropic

PROMPT = """You write scripts for viral faceless YouTube Shorts / Instagram Reels.

Niche: {niche}
Style: {style}

Write {n} different short-video scripts. Rules:
- Each voiceover is 80-110 words (about 35-45 seconds spoken).
- The first sentence is a strong hook that makes people stop scrolling.
- Plain spoken English, short sentences. No emojis, no stage directions, no hashtags inside the voiceover.
- End with a line that makes people comment or follow (a question or a teaser).
- Only true, verifiable information. Never invent statistics, quotes, names or studies.
- Every script covers a different topic. Do NOT reuse these recent topics: {recent}
- "visuals" = 6-8 short stock-footage search phrases (2-4 words each, concrete things a camera can film, e.g. "ocean waves", "city traffic night"), in the order they appear in the voiceover.

Return ONLY a JSON array, no other text. Each item:
{{"title": "under 70 characters, curiosity-driven", "voiceover": "...", "visuals": ["..."], "description": "1-2 sentences", "hashtags": ["#shorts", "...", "(5 total)"]}}
"""


def _parse(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        raise ValueError("No JSON array in model reply")
    return json.loads(text[start : end + 1])


def generate_scripts(page, n, recent_titles, model):
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    prompt = PROMPT.format(
        niche=page["niche"],
        style=page.get("style", "engaging"),
        n=n,
        recent="; ".join(recent_titles[-40:]) or "none yet",
    )
    last_err = None
    for _ in range(3):
        try:
            msg = client.messages.create(
                model=model,
                max_tokens=8000,
                messages=[{"role": "user", "content": prompt}],
            )
            items = _parse(msg.content[0].text)
            good = [
                i for i in items
                if i.get("title") and i.get("voiceover") and len(i.get("visuals", [])) >= 3
            ]
            if good:
                return good[:n]
        except Exception as e:  # retry on parse/API hiccups
            last_err = e
    raise RuntimeError(f"Script generation failed: {last_err}")


SAMPLE = [{
    "title": "Octopuses have three hearts",
    "voiceover": ("Did you know an octopus has three hearts and blue blood? Two hearts pump blood "
                  "through the gills, and the third sends it to the rest of the body. Here's the "
                  "strange part. When an octopus swims, the main heart actually stops beating. "
                  "That's why they prefer crawling along the sea floor instead of swimming. "
                  "Swimming literally tires them out. Their blood is blue because it uses copper "
                  "instead of iron to carry oxygen, which works better in cold, deep water. "
                  "So the next time you see an octopus, remember it is basically a walking "
                  "science experiment. Which sea creature should I cover next?"),
    "visuals": ["octopus underwater", "ocean waves", "coral reef", "deep sea", "fish swimming", "ocean sunlight"],
    "description": "Octopuses are stranger than you think.",
    "hashtags": ["#shorts", "#facts", "#ocean", "#animals", "#science"],
}]
