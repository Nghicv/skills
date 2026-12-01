#!/bin/bash
# Contact sheet of a video (or a clip range) to review without playing it.
# Homebrew ffmpeg here has no drawtext, so tiles are unlabelled: tile N = second N/fps.
# usage: bash sheet.sh in.mp4 out.png [fps=1] [cols=12]
ffmpeg -v error -y -i "$1" -vf "fps=${3:-1},scale=180:-1,tile=${4:-12}x3" -frames:v 1 "$2" && echo "$2"
