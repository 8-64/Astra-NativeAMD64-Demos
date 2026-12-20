#!/bin/bash
# Render the show offline without dedicated stress threads or live readings.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p preview
work=$(mktemp -d preview/.heater.XXXXXXXX)
trap 'rm -f -- "$work/score.pcm" "$work/heater.mp4" "$work/scenes.png" "$work/controls.png"; rmdir -- "$work"' EXIT
export OMP_WAIT_POLICY=PASSIVE OMP_THREAD_LIMIT=4
./heater --audio > "$work/score.pcm"
[[ $(stat -c %s "$work/score.pcm") == $((60*48000*4)) ]]

{
    ./heater --frame 4.7
    for t in 9.3 18.18 26 41 47.4; do
        ./heater --no-hud --frame "$t"
    done
} | ffmpeg -loglevel error -xerror -f rawvideo -s 1280x720 -pix_fmt bgr0 \
    -framerate 1 -i pipe:0 -vf 'scale=512:288:flags=lanczos,tile=3x2:padding=4:color=0x110b10' \
    -frames:v 1 -update 1 "$work/scenes.png"
mv -- "$work/scenes.png" preview/scenes.png
./heater --frame 18.18 --tunnel | ffmpeg -loglevel error -xerror \
    -f rawvideo -s 1280x720 -pix_fmt bgr0 -i pipe:0 -frames:v 1 -update 1 "$work/controls.png"
mv -- "$work/controls.png" preview/controls.png

./heater --no-hud --video | ffmpeg -hide_banner -loglevel warning -stats -xerror \
    -f rawvideo -pix_fmt bgr0 -s 1280x720 -framerate 60 -i pipe:0 \
    -f s16le -ar 48000 -ac 2 -i "$work/score.pcm" \
    -vf 'scale=out_color_matrix=bt709,format=yuv420p' \
    -colorspace bt709 -color_trc bt709 -color_primaries bt709 \
    -c:v libx264 -threads 5 -crf 18 -preset fast -maxrate 9600k -bufsize 12300k \
    -c:a aac -b:a 192k -movflags +faststart -metadata title="CPU HEATER" \
    "$work/heater.mp4"

frames=$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames \
    -of default=nw=1:nk=1 "$work/heater.mp4")
if [[ $frames != $((60 * 60)) ]]; then
    echo "Expected 3600 video frames, got $frames" >&2
    exit 1
fi
mv -- "$work/heater.mp4" preview/heater.mp4
