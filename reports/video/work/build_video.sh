#!/usr/bin/env bash
# Builds reports/video/CoastEye_demo_60s_<theme>.mp4 (theme: black, the default, or green) from the rendered scene
# frames (frames/<scene>/ for black, frames_green/<scene>/ for green), the live clip (live_5s.mp4 = source 25.0-30.0 s)
# and a synthesised ambient bed. Run from anywhere: build_video.sh [black|green]. Needs ffmpeg.
# One ffmpeg job at a time, 4 threads.
set -euo pipefail
cd "$(dirname "$0")"
THEME="${1:-black}"
case "$THEME" in black) FR=frames ;; green) FR=frames_green ;; *) echo "theme: black or green" >&2; exit 2 ;; esac
CL="clips_$THEME"
OUT=..
NAME="CoastEye_demo_60s_$THEME"
FF="ffmpeg -hide_banner -loglevel error -y -threads 4"
UP="scale=1920:1080:flags=lanczos:out_range=tv,setsar=1,fps=30,format=yuv420p"   # JPEG frames are full range: convert to TV range
ENC="-c:v libx264 -preset medium -crf 14 -pix_fmt yuv420p -color_range tv -r 30"
mkdir -p "$CL"

# 1. Raw UAV recording at its real capture times (variable rate, 4-5 fps) -> 30 fps CFR, 1440x810, as captured.
python3 - "$CL" <<'EOF'
import os, sys
fs = sorted(os.listdir("uav_frames"))
ts = [int(f.split("_")[1].split(".")[0]) / 1000 for f in fs]
with open(f"{sys.argv[1]}/uav_concat.txt", "w") as o:
    for i, f in enumerate(fs):
        d = (ts[i + 1] - ts[i]) if i + 1 < len(fs) else 0.2
        o.write(f"file '../uav_frames/{f}'\nduration {d:.3f}\n")
    o.write(f"file '../uav_frames/{fs[-1]}'\n")
EOF
[ -f uav_raw.mp4 ] || $FF -f concat -safe 0 -i "$CL/uav_concat.txt" -vf "fps=30,scale=out_range=tv,format=yuv420p" $ENC uav_raw.mp4

# 1b. Live clip. Black: as captured. Green: the phone page's navy background and cards hue-shifted to sea-green,
#     the camera view itself (x 16..600, y 24..805) left untouched. Frame 48 is scenes/live_freeze[_green].png.
LIVE=live_5s.mp4
if [ "$THEME" = green ]; then
  $FF -i live_5s.mp4 -filter_complex "[0]split[a][b];[a]hue=h=-48:s=1.35,eq=brightness=0.025:saturation=1.1[g];[b]crop=584:781:16:24[cam];[g][cam]overlay=16:24,format=yuv420p" $ENC live_green.mp4
  LIVE=live_green.mp4
fi

# 2. Scene clips, upscaled 1440x810 -> 1920x1080 (lanczos). "opening" = the website's own intro (<frames>/site) + hook text.
for s in opening problem method live_intro live_freeze uav numbers end; do
  $FF -framerate 30 -i "$FR/$s/%04d.jpg" -vf "$UP" $ENC "$CL/$s.mp4"
done

# 3. Live segment: clip (5.0 s) -> freeze push-in (3.2 s), lower third on top, after the 3.0 s lead-in = 10.4 s.
$FF -i "$LIVE" -i "$CL/live_freeze.mp4" -framerate 30 -i "$FR/live_lower/%04d.png" -filter_complex "
  [0]fps=30,format=yuv420p,setsar=1[a];[1]fps=30,setsar=1[b];
  [a][b]xfade=transition=fade:duration=0.4:offset=4.6[body];
  [2]scale=1920:1080:flags=lanczos,format=yuva420p,trim=end_frame=234,setpts=PTS-STARTPTS[lt];
  [body][lt]overlay=0:0:format=auto:eof_action=pass,format=yuv420p[v]" -map "[v]" $ENC "$CL/live_body.mp4"
$FF -i "$CL/live_intro.mp4" -i "$CL/live_body.mp4" -filter_complex \
  "[0]fps=30[i0];[1]fps=30[i1];[i0][i1]xfade=transition=fade:duration=0.4:offset=2.6,format=yuv420p[v]" -map "[v]" $ENC "$CL/live.mp4"

# 4. Ambient bed: brown-noise surf (slow swell) + a soft A-major sine pad, all synthesised. -> about -24 LUFS.
$FF -f lavfi -i "anoisesrc=color=brown:amplitude=0.6:sample_rate=48000:duration=60" \
    -f lavfi -i "aevalsrc='0.10*sin(2*PI*110*t)*(0.6+0.4*sin(2*PI*0.07*t))+0.07*sin(2*PI*164.81*t)*(0.6+0.4*sin(2*PI*0.05*t+1))+0.05*sin(2*PI*220*t)*(0.5+0.5*sin(2*PI*0.09*t+2))+0.03*sin(2*PI*277.18*t)*(0.5+0.5*sin(2*PI*0.04*t+3))':s=48000:d=60" \
    -filter_complex "
  [0]highpass=f=40,lowpass=f=420,volume='0.55+0.45*sin(2*PI*t/7.5)':eval=frame[surf];
  [1]lowpass=f=900,aecho=0.8:0.7:240|410:0.35|0.25[pad];
  [surf][pad]amix=inputs=2:weights='1 0.8':normalize=0,pan=stereo|c0=c0|c1=c0,
  afade=t=in:st=0:d=1.5,afade=t=out:st=57.6:d=2.4,loudnorm=I=-24:TP=-3:LRA=7,aresample=48000[a]" \
    -map "[a]" -c:a pcm_s16le "$CL/ambient.wav"

# 5. Assembly: 7 clips, 0.4 s crossfades centred on 6.5, 12.5, 21.5, 31.5, 47.5, 55 s. Fade to black over the last 0.8 s.
$FF -i "$CL/opening.mp4" -i "$CL/problem.mp4" -i "$CL/method.mp4" -i "$CL/live.mp4" -i "$CL/uav.mp4" -i "$CL/numbers.mp4" -i "$CL/end.mp4" \
    -i "$CL/ambient.wav" -filter_complex "
  [0]fps=30[i0];[1]fps=30[i1];[2]fps=30[i2];[3]fps=30[i3];[4]fps=30[i4];[5]fps=30[i5];[6]fps=30[i6];
  [i0][i1]xfade=transition=fade:duration=0.4:offset=6.3[x1];
  [x1][i2]xfade=transition=fade:duration=0.4:offset=12.3[x2];
  [x2][i3]xfade=transition=fade:duration=0.4:offset=21.3[x3];
  [x3][i4]xfade=transition=fade:duration=0.4:offset=31.3[x4];
  [x4][i5]xfade=transition=fade:duration=0.4:offset=47.3[x5];
  [x5][i6]xfade=transition=fade:duration=0.4:offset=54.8,fade=t=out:st=59.2:d=0.8,scale=out_range=tv,format=yuv420p[v]" \
    -map "[v]" -map 7:a -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p -color_range tv -r 30 \
    -c:a aac -b:a 160k -ar 48000 -t 60 -movflags +faststart "$OUT/$NAME.mp4"

# 6. Poster: the hook title over the website's sea (5.6 s), at full resolution.
$FF -ss 5.6 -i "$OUT/$NAME.mp4" -frames:v 1 "$OUT/${NAME}_poster.png"
echo "built $OUT/$NAME.mp4"
