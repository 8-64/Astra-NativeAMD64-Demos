#!/bin/bash
# Render the complete performance offline. FFmpeg only encodes the recording.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p preview
./iondrift --video | ffmpeg -hide_banner -loglevel warning -stats \
    -f rawvideo -pix_fmt bgra -s 1280x720 -framerate 60 -i pipe:0 \
    -f f32le -ar 48000 -ac 2 -i <(./iondrift --audio) \
    -vf 'scale=out_color_matrix=bt709,format=yuv420p' \
    -colorspace bt709 -color_trc bt709 -color_primaries bt709 \
    -c:v libx264 -crf 19 -preset fast -maxrate 14M -bufsize 28M \
    -c:a aac -b:a 224k -movflags +faststart -metadata title="ION DRIFT" \
    -y preview/iondrift.mp4
