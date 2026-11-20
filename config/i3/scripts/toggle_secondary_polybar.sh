#!/usr/bin/env bash

# Script to Toggle / Hide / Show Polybar on the Secondary Monitor

get_secondary_pid() {
    for pid in $(pgrep -x polybar); do
        if grep -q "secondary" "/proc/$pid/cmdline" 2>/dev/null; then
            echo "$pid"
            return 0
        fi
    done
}

start_secondary_bar() {
    local primary_mon
    local secondary_mon
    primary_mon=$(xrandr --query | grep " connected primary" | awk '{print $1}')
    [ -z "$primary_mon" ] && primary_mon=$(xrandr --query | grep " connected" | head -n 1 | awk '{print $1}')
    secondary_mon=$(xrandr --query | grep " connected" | grep -v "$primary_mon" | awk '{print $1}' | head -n 1)

    if [ -n "$secondary_mon" ]; then
        local theme="square"
        [ -f "$HOME/.config/polybar/launch.sh" ] && theme=$(grep "^THEME=" "$HOME/.config/polybar/launch.sh" | cut -d= -f2)
        [ -z "$theme" ] && theme="square"
        local dir="$HOME/.config/polybar/$theme"
        setsid -f env MONITOR_SECONDARY="$secondary_mon" polybar -q secondary -c "$dir"/config.ini </dev/null >/dev/null 2>&1
    fi
}

toggle_bar() {
    local sec_pid
    sec_pid=$(get_secondary_pid)
    if [ -n "$sec_pid" ]; then
        polybar-msg -p "$sec_pid" cmd toggle >/dev/null 2>&1
    else
        start_secondary_bar
    fi
}

hide_bar() {
    local sec_pid
    sec_pid=$(get_secondary_pid)
    if [ -n "$sec_pid" ]; then
        polybar-msg -p "$sec_pid" cmd hide >/dev/null 2>&1
    fi
}

show_bar() {
    local sec_pid
    sec_pid=$(get_secondary_pid)
    if [ -n "$sec_pid" ]; then
        polybar-msg -p "$sec_pid" cmd show >/dev/null 2>&1
    else
        start_secondary_bar
    fi
}

run_autohide_daemon() {
    local daemon_pid
    daemon_pid=$(pgrep -f "toggle_secondary_polybar.sh --autohide-loop")
    if [ -n "$daemon_pid" ]; then
        kill "$daemon_pid" 2>/dev/null
        notify-send "Polybar" "Secondary monitor auto-hide disabled" -i video-display
        exit 0
    fi

    notify-send "Polybar" "Secondary monitor auto-hide enabled" -i video-display
    nohup "$0" --autohide-loop </dev/null >/dev/null 2>&1 &
    disown
}

autohide_loop() {
    local primary_mon
    primary_mon=$(xrandr --query | grep " connected primary" | awk '{print $1}')
    [ -z "$primary_mon" ] && primary_mon=$(xrandr --query | grep " connected" | head -n 1 | awk '{print $1}')
    local sec_line
    sec_line=$(xrandr --query | grep " connected" | grep -v "$primary_mon" | head -n 1)
    [ -z "$sec_line" ] && exit 0

    local geom
    geom=$(echo "$sec_line" | grep -o "[0-9]\+x[0-9]\++[0-9]\++[0-9]\+")
    [ -z "$geom" ] && exit 0

    local w h ox oy
    w=$(echo "$geom" | cut -d'x' -f1)
    h=$(echo "$geom" | cut -d'x' -f2 | cut -d'+' -f1)
    ox=$(echo "$geom" | cut -d'+' -f2)
    oy=$(echo "$geom" | cut -d'+' -f3)

    local x_min=$ox
    local x_max=$((ox + w))
    local is_visible=1
    local leave_counter=0

    # Start with bar hidden in auto-hide mode
    hide_bar
    is_visible=0

    while true; do
        sleep 0.2
        eval "$(xdotool getmouselocation --shell 2>/dev/null)" || continue
        
        # Check if cursor is on secondary monitor
        if [ "$X" -ge "$x_min" ] && [ "$X" -le "$x_max" ] && [ "$Y" -ge "$oy" ] && [ "$Y" -le "$((oy + h))" ]; then
            # If cursor touches top edge (within 3px of top)
            if [ "$Y" -le "$((oy + 3))" ]; then
                if [ "$is_visible" -eq 0 ]; then
                    show_bar
                    is_visible=1
                fi
                leave_counter=0
            elif [ "$Y" -gt "$((oy + 40))" ]; then
                # Cursor moved below bar area
                if [ "$is_visible" -eq 1 ]; then
                    ((leave_counter++))
                    # Hide after cursor stays away for ~0.8s
                    if [ "$leave_counter" -ge 4 ]; then
                        hide_bar
                        is_visible=0
                        leave_counter=0
                    fi
                fi
            else
                # Cursor is inside the bar itself
                leave_counter=0
            fi
        else
            # Cursor left the secondary monitor completely
            if [ "$is_visible" -eq 1 ]; then
                ((leave_counter++))
                if [ "$leave_counter" -ge 4 ]; then
                    hide_bar
                    is_visible=0
                    leave_counter=0
                fi
            fi
        fi
    done
}

case "$1" in
    --toggle|toggle|"")
        toggle_bar
        ;;
    --hide|hide)
        hide_bar
        ;;
    --show|show)
        show_bar
        ;;
    --autohide)
        run_autohide_daemon
        ;;
    --autohide-loop)
        autohide_loop
        ;;
    *)
        echo "Usage: $0 {--toggle|--hide|--show|--autohide}"
        exit 1
        ;;
esac
