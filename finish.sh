#!/bin/bash
set -eu
cd "$(dirname "$0")"
./py score.py
ffmpeg -hide_banner -loglevel error -y -i build/silent.mp4 -i build/music.wav -c:v copy -c:a aac -b:a 192k -movflags +faststart -metadata title="Graphite | A hand learns to draw" -metadata comment="240 Hz contact traces. Original procedural portraits and music." output/Graphite.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,sample_rate -of compact output/Graphite.mp4
nice -n 12 ffmpeg -threads 1 -v warning -i output/Graphite.mp4 -f null - 2>build/decode.log
test ! -s build/decode.log
