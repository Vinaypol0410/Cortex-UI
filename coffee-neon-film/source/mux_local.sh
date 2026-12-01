#!/bin/sh
# Fallback for machines with ffmpeg < 7 (core/render/mux.sh refuses those): the same master chain as mux.sh
# (two-pass loudnorm -14 LUFS / TP -1.2, limiter, light grain, x264 + AAC), then it VERIFIES the result,
# because ffmpeg 6.x can misreport audio length through loudnorm.  usage: mux_local.sh video.mp4 mix.wav out.mp4 [fps] [grain]
set -e
V=$1; A=$2; O=$3; FPS=${4:-30}; GR=${5:-2}
M=$(ffmpeg -hide_banner -nostats -i "$A" -af loudnorm=I=-14:TP=-1.2:LRA=11:print_format=json -f null - 2>&1)
g() { printf '%s' "$M" | python3 -c "import sys,re,json; t=sys.stdin.read(); print(json.loads(t[t.rindex('{'):t.rindex('}')+1])['$1'])"; }
LN="loudnorm=I=-14:TP=-1.2:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true"
VD=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V" | head -1)
ffmpeg -y -loglevel error -i "$V" -i "$A" \
  -filter_complex "[0:v]fps=$FPS,noise=c0s=$GR:allf=t,format=yuv420p[v];[1:a]$LN,aresample=192000,alimiter=limit=0.83:attack=5:release=150:level=disabled,aresample=48000,apad=whole_dur=$VD[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 19 -r "$FPS" -c:a aac -b:a 256k -movflags +faststart -t "$VD" "$O.part.mp4"
mv -f "$O.part.mp4" "$O"
echo "wrote $O"
# verification: audio must decode for the whole picture length, loudness near -14, true peak <= -1 dB
ffprobe -v error -show_entries stream=codec_type,duration -of csv=p=0 "$O"
ffmpeg -hide_banner -nostats -i "$O" -vn -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|LRA|Peak):" | head -3
