#!/bin/bash
# Render the full 64-second show offline and replace the preview only on success.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p preview
work=$(mktemp -d preview/.nova.XXXXXXXX)
trap 'rm -f -- "$work/score.pcm" "$work/nova.mp4"; rmdir -- "$work"' EXIT

./nova a > "$work/score.pcm"
if [[ $(stat -c %s "$work/score.pcm") != $((64 * 48000 * 2 * 2)) ]]; then
    echo "Expected exactly 64 seconds of stereo audio" >&2
    exit 1
fi

./nova v | ffmpeg -hide_banner -loglevel warning -stats -xerror \
    -f rawvideo -pix_fmt bgr0 -s 1280x720 -framerate 60 -i pipe:0 \
    -f s16le -ar 48000 -ac 2 -i "$work/score.pcm" \
    -vf 'scale=out_color_matrix=bt709,format=yuv420p' \
    -colorspace bt709 -color_trc bt709 -color_primaries bt709 \
    -c:v libx264 -crf 18 -preset medium -maxrate 5400k -bufsize 8100k \
    -c:a aac -b:a 192k -movflags +faststart -metadata title="POCKET NOVA" \
    "$work/nova.mp4"

frames=$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames \
    -of default=nw=1:nk=1 "$work/nova.mp4")
if [[ $frames != $((64 * 60)) ]]; then
    echo "Expected 3840 video frames, got $frames" >&2
    exit 1
fi
mv -- "$work/nova.mp4" preview/nova.mp4
