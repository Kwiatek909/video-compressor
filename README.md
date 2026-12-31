# Video Compressor

A simple Python script that batch-compresses `.mp4` videos to a target file size using two-pass `libx264` encoding with `ffmpeg` and `ffprobe`.

It shows a live progress bar per file in the console and marks completed files at `100%` once they are ready in the `completed` folder.

## Main Features

- **Target size compression** - calculates video bitrate from a configured target size in megabytes (`target_size_mb`), accounting for audio bitrate and a 90% size safety factor.
- **Two-pass encoding** - runs pass 1 and pass 2 with `libx264` while preserving the audio stream via `-c:a copy`.
- **Per-file progress bar** - displays live progress (`0%` to `100%`) for each `.mp4` file and shows when a file is ready in `completed`.
- **Automatic configuration** - creates `settings.json` with a default `10` MB target if it does not already exist.
- **Folder workflow & cleanup** - reads `.mp4` files from `waiting`, writes finished files to `completed`, removes temporary two-pass log files, and deletes empty or failed output files.

## How to Run and Use

1. Make sure **Python 3**, **FFmpeg** (`ffmpeg`), and **FFprobe** (`ffprobe`) are installed and available in your system `PATH`.
2. Place the script in your working directory.
3. Run the script:

   ```bash
   python main.py
   ```
   
4. On the first run, the script creates `waiting`, `completed`, and `settings.json`.
5. Edit `target_size_mb` in `settings.json` if you want a different target size.
6. Put your `.mp4` files inside the `waiting` folder and run `python main.py` again.
7. Wait for each file's progress bar to reach `100%` (`Ready in completed`), then find the compressed files in the `completed` folder.

## Notes

- Only files in `waiting` whose names end with `.mp4` (case-insensitive) are processed.
- Calculated video bitrates below `100000` bps are clamped to `100000` bps.
- If an audio stream bitrate cannot be read by `ffprobe`, the script falls back to `128000` bps.
- Temporary two-pass log files (`ffmpeg2pass-0.log`, `ffmpeg2pass-0.log.mbtree`, `x264_2pass.log`, `x264_2pass.log.mbtree`) are cleaned up after encoding.
- If encoding fails or produces a `0`-byte output file, any partial output file is removed and the file is not marked as ready.
