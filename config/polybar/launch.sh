#!/usr/bin/env bash

# Add this script to your wm startup file.

THEME=square
DIR="$HOME/.config/polybar/$THEME"

# Terminate already running bar instances
killall -q polybar

# Wait until the processes have been shut down
while pgrep -u $UID -x polybar >/dev/null; do sleep 1; done

# Detect primary and secondary monitors
primary_mon=$(xrandr --query | grep " connected primary" | awk '{print $1}')
if [ -z "$primary_mon" ]; then
    primary_mon=$(xrandr --query | grep " connected" | head -n 1 | awk '{print $1}')
fi

secondary_mon=$(xrandr --query | grep " connected" | grep -v "$primary_mon" | awk '{print $1}' | head -n 1)

# Launch primary bar
setsid -f env MONITOR="$primary_mon" polybar -q main -c "$DIR"/config.ini </dev/null >/dev/null 2>&1

# Launch secondary bar if connected
if [ -n "$secondary_mon" ]; then
    setsid -f env MONITOR_SECONDARY="$secondary_mon" polybar -q secondary -c "$DIR"/config.ini </dev/null >/dev/null 2>&1
fi


