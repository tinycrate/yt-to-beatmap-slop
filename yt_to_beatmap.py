#!/usr/bin/env python3
import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import yt_dlp
from yt_dlp.utils import download_range_func


@dataclass
class VideoMetadata:
    url: str
    video_id: str
    title: str


def sanitize_folder_name(name: str) -> str:
    """Sanitize strings exclusively for safe directory creation."""
    sanitized = "".join(c if c.isalnum() or c in " -_()[]！「」『』〜・" else "_" for c in name)
    sanitized = re.sub(r'[\s_]+', '_', sanitized.strip())
    return sanitized[:100]


def escape_for_hydra(value: str) -> str:
    """Escape string for Hydra CLI."""
    if not value:
        return '""'
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def get_video_metadata(url: str) -> VideoMetadata:
    """Fetch video metadata."""
    ydl_opts = {'quiet': True, 'no_warnings': True, 'extract_flat': True}
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        return VideoMetadata(
            url=url,
            video_id=info.get('id', 'unknown'),
            title=info.get('title', 'Unknown_Title').strip()
        )


def get_output_folder_path(base_dir: str, meta: VideoMetadata, start: float = None, end: float = None) -> Path:
    """Constructs the output folder path."""
    folder_name = meta.video_id
    if start is not None or end is not None:
        folder_name += f"_clip_{int(start or 0)}-{int(end or 0)}"
    folder_name += f"_{sanitize_folder_name(meta.title)}"
    
    return Path(base_dir) / folder_name


def download_audio(youtube_url: str, output_folder: Path, start: float = None, end: float = None) -> Tuple[str, str]:
    """Download audio + thumbnail. Returns (audio_path, background_path)"""
    output_folder.mkdir(parents=True, exist_ok=True)

    # ====================== Audio & Thumbnail Download ======================
    existing_mp3s = sorted(output_folder.glob("*.mp3"), key=os.path.getmtime, reverse=True)
    
    if existing_mp3s:
        audio_path = str(existing_mp3s[0].absolute())
        print(f"✅ Reusing existing audio: {audio_path}")
    else:
        print(f"Downloading audio and thumbnail...")
        print(f"→ Folder: {output_folder}")

        ydl_opts = {
            'format': 'bestaudio/best',
            # yt-dlp automatically handles illegal filesystem characters when using %(title)s
            'outtmpl': str(output_folder / '%(title)s.%(ext)s'),
            'writethumbnail': True,
            'postprocessors': [
                {
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                },
                {
                    'key': 'FFmpegThumbnailsConvertor',
                    'format': 'jpg',
                }
            ],
            'quiet': False,
        }

        if start is not None or end is not None:
            ranges = [(start or 0, end or None)]
            ydl_opts['download_ranges'] = download_range_func(None, ranges)

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([youtube_url])
        except Exception as e:
            print(f"⚠️  yt-dlp encountered a warning/error during download: {e}")

        mp3_files = sorted(output_folder.glob("*.mp3"), key=os.path.getmtime, reverse=True)
        if not mp3_files:
            raise FileNotFoundError(f"MP3 file not found in {output_folder}")
        
        audio_path = str(mp3_files[0].absolute())
        print(f"✅ Audio ready: {audio_path}")

    # ====================== Thumbnail Fallback Check ======================
    background_path = None
    jpg_files = list(output_folder.glob("*.jpg"))
    
    if jpg_files:
        background_path = str(jpg_files[0].absolute())
        print(f"✅ Thumbnail ready: {background_path}")
    else:
        print("⚠️  Could not find/download thumbnail. Proceeding without background.")

    return audio_path, background_path


def run_mapperatorinator(audio_path: str, output_folder: str, title: str, **kwargs):
    """Executes the inference script with the given core and extra parameters."""
    cmd = [
        sys.executable,
        "inference.py",
        f"audio_path={escape_for_hydra(audio_path)}",
        f"output_path={escape_for_hydra(output_folder)}",
        f"title={escape_for_hydra(title)}",
    ]

    for key, value in kwargs.items():
        if value is None or value == []:
            continue
        if isinstance(value, list):
            val_str = str(value).replace("'", '"')
            cmd.append(f"{key}={val_str}")
        elif isinstance(value, bool):
            cmd.append(f"{key}={str(value).lower()}")
        elif isinstance(value, (int, float)):
            cmd.append(f"{key}={value}")
        else:
            cmd.append(f"{key}={escape_for_hydra(str(value))}")

    print("\n=== Running Mapperatorinator ===")
    print(" ".join(cmd))
    print("-" * 80)

    subprocess.run(cmd, cwd=os.getcwd(), check=True)
    print("✅ Beatmap generation finished!")


def main():
    parser = argparse.ArgumentParser(description="YouTube → MP3 + Thumbnail → osu! Beatmap")

    # Core arguments
    parser.add_argument("url", help="YouTube URL")
    parser.add_argument("--start", type=float, help="Start time in seconds (for download)")
    parser.add_argument("--end", type=float, help="End time in seconds (for download)")
    parser.add_argument("--output-dir", default="generated_beatmaps", help="Base output directory")
    parser.add_argument("--title", help="Override beatmap title")
    
    # Retime overrides
    parser.add_argument("--use-cached-time", action="store_true", help="Use the last generated beatmap for timing if possible")

    # Background overrides
    parser.add_argument("--background", type=str, help="Override background with a custom file path")
    parser.add_argument("--no-thumbnail", action="store_true", help="Do not pass background to Mapperatorinator")

    # Mapperatorinator parameters (Single source of truth)
    mapper_params = [
        ("--beatmap_path", {"type": str}),
        ("--lora_path", {"type": str}),
        ("--gamemode", {"type": int}),
        ("--beatmap_id", {"type": int}),
        ("--difficulty", {"type": float, "default": 5.0}),
        ("--mapper_id", {"type": int}),
        ("--year", {"type": int, "default": 2023}),
        ("--hitsounded", {"action": "store_true"}),
        ("--circle_size", {"type": float}),
        ("--overall_difficulty", {"type": float}),        
        ("--approach_rate", {"type": float}),
        ("--slider_multiplier", {"type": float}),
        ("--slider_tick_rate", {"type": int}),
        ("--keycount", {"type": int}),
        ("--hold_note_ratio", {"type": float}),
        ("--scroll_speed_ratio", {"type": float}),
        ("--descriptors", {"nargs": "*"}),
        ("--negative_descriptors", {"nargs": "*"}),
        ("--seed", {"type": int}),
        ("--precision", {"type": str}),
        ("--add_to_beatmap", {"action": "store_true"}),
        ("--export_osz", {"action": "store_true"}),
        ("--cfg_scale", {"type": float}),
        ("--super_timing", {"action": "store_true"}),
        ("--in_context", {"nargs": "*"}),
        ("--start_time", {"type": int}),
        ("--end_time", {"type": int}),
        # Add new parameters here
    ]

    # Add arguments dynamically
    for flag, kwargs in mapper_params:
        parser.add_argument(flag, **kwargs)

    args = parser.parse_args()
    Path(args.output_dir).mkdir(parents=True, exist_ok=True)

    # 1. Fetch metadata and build output folder path
    meta = get_video_metadata(args.url)
    output_folder = get_output_folder_path(args.output_dir, meta, args.start, args.end)

    # 2. Download/Gather media
    audio_path, yt_background_path = download_audio(
        args.url, output_folder, args.start, args.end
    )
    
    # Resolve the final beatmap title
    final_title = args.title or meta.title

    # 3. Build extra_params dynamically from argparse
    extra_params = {}
    for flag, _ in mapper_params:
        key = flag.lstrip("-").replace("-", "_")
        value = getattr(args, key)
        extra_params[key] = value

    # 4. Inject background logic into extra_params
    if args.background:
        print(f"🖼️  Using custom background: {args.background}")
        extra_params['background'] = args.background
    elif args.no_thumbnail:
        print("🚫 --no-thumbnail passed. Ignoring background.")
        extra_params['background'] = None
    else:
        # Default to whatever yt-dlp gave us (will be None if it failed)
        extra_params['background'] = yt_background_path

    # 5. Skip retiming if possible
    if args.use_cached_time:
        if extra_params['beatmap_path'] and extra_params['in_context']:
            print(f"⚠️  --use-cached-time is ignored if either --beatmap_path or --in_context is provided")
        else:
            osu_files = sorted(output_folder.glob("*.osu"), key=os.path.getmtime, reverse=True)
            if osu_files:
                last_map = str(osu_files[0].absolute())
                print(f"✅ Reusing previously generated map timing: {last_map}")
                extra_params['beatmap_path'] = last_map
                extra_params['in_context'] = ["TIMING"]

    # 6. Execute
    run_mapperatorinator(audio_path, str(output_folder.absolute()), final_title, **extra_params)


if __name__ == "__main__":
    main()