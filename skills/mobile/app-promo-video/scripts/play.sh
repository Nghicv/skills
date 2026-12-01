#!/bin/bash
# One move in a real-time game while recording: resume, wait out the countdown, tap, pause again,
# screenshot so the next move can be planned on a frozen frame.
# usage: RESUME="x y" PAUSE="x y" [DLY=3.3] [SHOTS=dir] bash play.sh <x,y> [after_sec]
#   RESUME / PAUSE: real-pixel coordinates of the game's resume and pause buttons
#   DLY: seconds between tapping resume and the countdown ending
# Objects keep moving during the countdown: aim where they will be, not where they are.
set -e
: "${RESUME:?set RESUME=\"x y\"}" "${PAUSE:?set PAUSE=\"x y\"}"
xy="${1/,/ }"
adb shell "input tap $RESUME; sleep ${DLY:-3.3}; input tap $xy"
sleep "${2:-1.8}"
adb shell input tap $PAUSE
sleep 0.5
mkdir -p "${SHOTS:-shots}"
adb exec-out screencap -p > "${SHOTS:-shots}/cur.png" && sips -Z 1000 "${SHOTS:-shots}/cur.png" >/dev/null
echo "${SHOTS:-shots}/cur.png"
