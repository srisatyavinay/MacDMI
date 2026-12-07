#!/bin/zsh
# Record the demo runs: one screen recording of the main display per setting, each wrapped around one runner call.
# Usage (repo root, sandbox off, hands off the Mac): paper/video/record_demo.sh <sweep> <task> <max-key-usage> [settings...]
# Writes results/<sweep>/video/<setting>.mp4 and <setting>.start (epoch seconds of the first frame, for captions).
set -e
sweep=$1 task=$2 cap=$3; shift 3
(( $# )) || set -- s1 s2 s3 s4
out=results/$sweep/video; mkdir -p $out
for s in "$@"; do
  ffmpeg -v error -y -f avfoundation -capture_cursor 1 -capture_mouse_clicks 1 -framerate 30 -pixel_format nv12 \
    -i "${SCREEN:-4}:none" -c:v h264_videotoolbox -b:v 12M $out/$s.mp4 </dev/null & rec=$!
  python3 -c 'import time; print(time.time())' > $out/$s.start
  sleep 2
  PYTHONPATH=src .venv/bin/python -m macdmi.eval.runner --plan final_complex --prompts v2 --tasks $task --models terra \
    --reps 0 --settings $s --sweep $sweep --max-key-usage $cap || true
  sleep 3; kill -INT $rec; wait $rec || true
done
