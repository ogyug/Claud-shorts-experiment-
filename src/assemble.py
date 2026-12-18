"""Step 4: stitch clips + voiceover + burned-in captions into a 1080x1920 video."""
import os
import subprocess

W, H, FPS = 1080, 1920, 30
COLORS = ["0x1b1f3b", "0x2d1b3d", "0x10343a", "0x3b1f1f", "0x1f3b2a", "0x2b2b2b"]


def _run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg error: " + r.stderr[-1500:])


def audio_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def _make_clip(src, dur, out, idx):
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p"]
    if src:
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
              f"crop={W}:{H},fps={FPS},setsar=1")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", src,
               "-t", f"{dur:.3f}", "-vf", vf, "-an", *enc, out]
    else:
        color = COLORS[idx % len(COLORS)]
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
               f"color=c={color}:s={W}x{H}:r={FPS}", "-t", f"{dur:.3f}", *enc, out]
    _run(cmd)


def _ass_time(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def _write_captions(words, path, group=3):
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,82,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,8,2,2,60,60,560,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    chunks = [words[i:i + group] for i in range(0, len(words), group)]
    for i, ch in enumerate(chunks):
        start = ch[0][0]
        end = chunks[i + 1][0][0] if i + 1 < len(chunks) else ch[-1][1] + 0.3
        text = " ".join(w[2] for w in ch).upper().replace("{", "").replace("}", "")
        lines.append(f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},Default,,0,0,0,,{text}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(header + "\n".join(lines) + "\n")


def build_video(workdir, clips, audio_path, words, out_path):
    total = audio_duration(audio_path) + 0.5
    per = total / len(clips)
    names = []
    for i, src in enumerate(clips):
        name = f"clip{i}.mp4"
        _make_clip(src, per, os.path.join(workdir, name), i)
        names.append(name)

    with open(os.path.join(workdir, "list.txt"), "w") as f:
        f.write("".join(f"file '{n}'\n" for n in names))
    _run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
          "-i", "list.txt", "-c", "copy", "joined.mp4"], cwd=workdir)

    _write_captions(words, os.path.join(workdir, "captions.ass"))
    _run(["ffmpeg", "-y", "-loglevel", "error", "-i", "joined.mp4", "-i", os.path.abspath(audio_path),
          "-vf", "subtitles=captions.ass", "-map", "0:v", "-map", "1:a",
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
          os.path.abspath(out_path)], cwd=workdir)
    return total
