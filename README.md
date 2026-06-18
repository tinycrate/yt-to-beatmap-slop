# YouTube to osu! Beatmap Generator Slop

A simple script for [Mapperatorinator](https://github.com/OliBomby/Mapperatorinator). It automates downloading songs from YouTube and turn it straight into an osu! beatmap.

> **Slop Alert**  
> This entire codebase is vibe-coded. Granted I supervised the whole thing and it isn't a complicated script after all. You have been warned for slop allergies.

---

## Example

```bash
python yt_to_beatmap.py --year 2023 --difficulty 6.8 --descriptors skillset/jumps --export_osz https://www.youtube.com/watch?v=RGVBtKtGfds
```

This downloads the YouTube video audio, uses the thumbnail as the background, generates a somewhat 6 star beatmap, and packages it into a ready-to-import `.osz` file. Find your beatmaps under the folder `generated_beatmaps`.

Refer to the [offical generation tips](https://github.com/OliBomby/Mapperatorinator#generation-tips) on how to use it. For example, adding `--cfg_scale 2.5` to your command should increase the effectiveness of the descriptors (map tags).

---

## How to Setup

1. **Clone Mapperatorinator:** Follow [the guide here](https://github.com/OliBomby/Mapperatorinator#installation).
   ```bash
   git clone https://github.com/OliBomby/Mapperatorinator.git
   cd Mapperatorinator
    ```
2. **Add the Script:** Download `yt_to_beatmap.py` and place it directly inside the cloned repository `Mapperatorinator`.
3. **Install yt-dlp:** You only need this (and ffmpeg), you should have ffmpeg installed if you follow the guide in step 1.
   ```bash
   pip install yt-dlp
   ```
4. **Run the script:** See Example above.
    ```bash
    python ./yt_to_beatmap.py
    ```

---

## Other arguments

* **`--output-dir`:** Change where the beatmaps are saved. Your downloaded mp3 and backgrounds are also saved here. Default is `generated_beatmaps`.
* **`--no-thumbnail`:** The script will extract the video thumbnail as the beatmap background. Use this if you do not want it.
* **`--start / --end`:** Download only a specific part of the video.
  ```bash
  python yt_to_beatmap.py "YOUR_URL" --start 30 --end 90
  ```
* **`--use-cached-time`:** Use the timing from the previous run if possible. It skips timing generation to save time. Use this when you are going to run the same command many times, especially after a `--super_timing` run.
* Mapperatorinator specific arguments are not listed here. Read here instead: https://github.com/OliBomby/Mapperatorinator#command-line-inference