#!/bin/bash
# Fail any image not 16:9 within one pixel. Uses sips on macOS.
f="$1"
[ -f "$f" ] || { echo "usage: check-aspect.sh <image>"; exit 2; }
width=$(sips -g pixelWidth "$f" 2>/dev/null | awk '/pixelWidth/{print $2}')
height=$(sips -g pixelHeight "$f" 2>/dev/null | awk '/pixelHeight/{print $2}')
[ -n "$width" ] && [ -n "$height" ] || { echo "cannot read size"; exit 1; }
want=$(( width * 9 / 16 ))
diff=$(( height - want )); diff=${diff#-}
echo "width=$width height=$height expected_height=$want"
if [ "$diff" -gt 1 ]; then echo "not 16:9"; exit 1; fi
echo "16:9 ok"
exit 0
