import os
import json
import sys
import subprocess


def render_progress(filename, percent, status="Processing"):
    clamped = max(0, min(100, int(percent)))
    bar_width = 30
    filled = int(bar_width * clamped / 100)
    bar = "#" * filled + "-" * (bar_width - filled)
    sys.stdout.write(f"\r{filename}: [{bar}] {clamped:3d}% - {status}")
    sys.stdout.flush()
    if clamped == 100:
        sys.stdout.write("\n")
        sys.stdout.flush()


def run_ffmpeg_with_progress(cmd, filename, duration, start_pct, end_pct, status):
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        bufsize=1
    )
    span = end_pct - start_pct
    if process.stdout is not None:
        for line in process.stdout:
            line = line.strip()
            if line.startswith("out_time_us=") or line.startswith("out_time_ms="):
                key, val = line.split("=", 1)
                try:
                    microseconds = int(val)
                    if microseconds > 0 and duration > 0:
                        elapsed_sec = microseconds / 1_000_000.0
                        ratio = min(1.0, elapsed_sec / duration)
                        pct = start_pct + ratio * span
                        render_progress(filename, pct, status)
                except ValueError:
                    pass
            elif line == "progress=end":
                render_progress(filename, end_pct, status)
    process.wait()
    return process.returncode


def compress_video(input_path, output_path, target_size_mb):
    filename = os.path.basename(input_path)
    target_size_bytes = target_size_mb * 1024 * 1024 * 0.90
    duration = get_duration(input_path)

    if duration <= 0:
        return

    render_progress(filename, 0, "Starting")

    audio_bitrate = get_audio_bitrate(input_path)
    target_bitrate = (target_size_bytes * 8) / duration
    video_bitrate = target_bitrate - audio_bitrate

    if video_bitrate < 100000:
        video_bitrate = 100000

    pass1_cmd = [
        'ffmpeg', '-y', '-i', input_path,
        '-c:v', 'libx264',
        '-b:v', str(int(video_bitrate)),
        '-pass', '1',
        '-an',
        '-progress', 'pipe:1', '-nostats',
        '-f', 'null',
        os.devnull if os.name != 'nt' else 'NUL'
    ]
    pass1_code = run_ffmpeg_with_progress(pass1_cmd, filename, duration, 0, 50, "Pass 1/2")

    if pass1_code != 0:
        cleanup_logs()
        sys.stdout.write(f"\r{filename}: [------------------------------]   0% - Failed\n")
        sys.stdout.flush()
        return

    pass2_cmd = [
        'ffmpeg', '-y', '-i', input_path,
        '-c:v', 'libx264',
        '-b:v', str(int(video_bitrate)),
        '-pass', '2',
        '-c:a', 'copy',
        '-progress', 'pipe:1', '-nostats',
        output_path
    ]
    pass2_code = run_ffmpeg_with_progress(pass2_cmd, filename, duration, 50, 99, "Pass 2/2")

    cleanup_logs()

    if pass2_code != 0 or not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
        if os.path.exists(output_path):
            os.remove(output_path)
        sys.stdout.write(f"\r{filename}: [------------------------------]   0% - Failed\n")
        sys.stdout.flush()
        return

    render_progress(filename, 100, "Ready in completed")


def cleanup_logs():
    for f in ['ffmpeg2pass-0.log', 'ffmpeg2pass-0.log.mbtree', 'x264_2pass.log', 'x264_2pass.log.mbtree']:
        if os.path.exists(f):
            os.remove(f)


def get_duration(input_path):
    result = subprocess.run([
        'ffprobe', '-v', 'error',
        '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        input_path
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        return float(result.stdout)
    except ValueError:
        return 0.0


def get_audio_bitrate(input_path):
    result = subprocess.run([
        'ffprobe', '-v', 'error',
        '-select_streams', 'a:0',
        '-show_entries', 'stream=bit_rate',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        input_path
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        return float(result.stdout)
    except ValueError:
        return 128000


def main():
    if not os.path.exists('settings.json'):
        with open('settings.json', 'w') as f:
            json.dump({'target_size_mb': 10}, f)

    with open('settings.json', 'r') as f:
        settings = json.load(f)

    target_size = settings.get('target_size_mb', 10)

    waiting_dir = 'waiting'
    completed_dir = 'completed'

    os.makedirs(waiting_dir, exist_ok=True)
    os.makedirs(completed_dir, exist_ok=True)

    for filename in os.listdir(waiting_dir):
        if filename.lower().endswith('.mp4'):
            input_path = os.path.join(waiting_dir, filename)
            output_path = os.path.join(completed_dir, filename)
            compress_video(input_path, output_path, target_size)


if __name__ == '__main__':
    main()