from __future__ import annotations

import subprocess


def download_youtube_audio(url: str, output_path_no_ext: str) -> str:
    if not url:
        raise ValueError("Missing YouTube URL")

    # Download audio-only stream directly (much faster than full video)
    cmd = [
        "yt-dlp",
        "-f", "bestaudio[ext=m4a]/bestaudio",  # Audio only, prefer m4a
        "-x",  # Extract audio
        "--audio-format", "wav",
        "--audio-quality", "0",
        "--no-playlist",  # Single video only
        "--no-check-certificates",
        "--user-agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "--extractor-retries", "3",
        "--retries", "5",
        "--concurrent-fragments", "4",  # Download faster with multiple connections
        "-o",
        output_path_no_ext + ".%(ext)s",
        url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"yt-dlp failed: {proc.stderr[-2000:]}")

    # yt-dlp writes .wav based on requested format
    return output_path_no_ext + ".wav"
