#!/usr/bin/env bash

# AppImages Launcher for Polybar / i3 with Firejail Sandboxing
APP_DIR="$HOME/.config/AppImages"
THEME="$HOME/.config/rofi/themes/rofi-network.rasi"

# Ensure directory exists
mkdir -p "$APP_DIR"

# Collect all AppImage files and executable scripts/binaries (including symlinks)
mapfile -t files < <(find -L "$APP_DIR" -maxdepth 1 \( -type f -o -type l \) \( -iname "*.appimage" -o -perm /111 \) ! -name ".*" 2>/dev/null | sort)

if [ ${#files[@]} -eq 0 ]; then
    empty_choice=$(printf "󰅖  No AppImages found in %s\n󰉋  Open AppImages Folder" "$APP_DIR" | rofi -dmenu -i -p "󰏔 AppImages" ${THEME:+-theme "$THEME"})
    if [ "$empty_choice" = "󰉋  Open AppImages Folder" ]; then
        xdg-open "$APP_DIR" >/dev/null 2>&1 &
    fi
    exit 0
fi

declare -A app_map
declare -a options

for file in "${files[@]}"; do
    base=$(basename "$file")
    # Clean display name by stripping extension
    clean_name="$base"
    if [[ "$base" =~ \.[aA][pP][pP][iI][mM][aA][gG][eE]$ ]]; then
        clean_name="${base%.*}"
    fi
    
    label="󰏖  $clean_name"
    # In case of duplicate clean names, use full filename
    if [[ -n "${app_map["$label"]}" ]]; then
        label="󰏖  $base"
    fi
    options+=("$label")
    app_map["$label"]="$file"
done

# Add an option to open the folder at the bottom
open_folder_opt="󰉋  Open AppImages Folder"
options+=("$open_folder_opt")

chosen=$(printf "%s\n" "${options[@]}" | rofi -dmenu -i -p "󰏔 AppImages" ${THEME:+-theme "$THEME"})

[ -z "$chosen" ] && exit 0

if [ "$chosen" = "$open_folder_opt" ]; then
    xdg-open "$APP_DIR" >/dev/null 2>&1 &
    exit 0
fi

target="${app_map["$chosen"]}"
if [ -n "$target" ] && [ -e "$target" ]; then
    real_target=$(realpath "$target")
    # Ensure executable permission
    if [ ! -x "$real_target" ]; then
        chmod +x "$real_target" 2>/dev/null
    fi

    app_name=$(basename "$target")

    # Prompt whether to run with Firejail (Default) or Direct
    opt_firejail="󰒃  Run with Firejail (Default - Sandboxed)"
    opt_direct="󰈈  Run without Sandbox (Direct)"
    opt_folder="󰉋  Open AppImages Folder"

    mode_choice=$(printf "%s\n%s\n%s" "$opt_firejail" "$opt_direct" "$opt_folder" | \
        rofi -dmenu -i -p "󰒃 $app_name" ${THEME:+-theme "$THEME"})

    [ -z "$mode_choice" ] && exit 0

    if [ "$mode_choice" = "$opt_folder" ]; then
        xdg-open "$APP_DIR" >/dev/null 2>&1 &
        exit 0
    elif [ "$mode_choice" = "$opt_firejail" ]; then
        if command -v firejail >/dev/null 2>&1; then
            notify-send "AppImages" "Launching $app_name in Firejail sandbox..." -i security-high 2>/dev/null
            if [[ "$real_target" =~ \.[aA][pP][pP][iI][mM][aA][gG][eE]$ ]]; then
                raw_base=$(basename "$real_target")
                clean_app=$(echo "$raw_base" | sed -E 's/[-_][0-9].*//; s/\.[aA][pP][pP][iI][mM][aA][gG][eE]$//' | tr '[:upper:]' '[:lower:]')
                if [ -f "$HOME/.config/firejail/${clean_app}.profile" ] || [ -f "/etc/firejail/${clean_app}.profile" ]; then
                    setsid -f firejail --profile="$clean_app" --appimage "$real_target" </dev/null >/dev/null 2>&1 &
                else
                    setsid -f firejail --noprofile --appimage "$real_target" </dev/null >/dev/null 2>&1 &
                fi
            else
                setsid -f firejail "$real_target" </dev/null >/dev/null 2>&1 &
            fi
        else
            notify-send "AppImages" "Firejail is not installed! Running directly.\nInstall with: sudo apt install firejail" -u normal -i dialog-warning 2>/dev/null
            setsid -f "$real_target" </dev/null >/dev/null 2>&1 &
        fi
    elif [ "$mode_choice" = "$opt_direct" ]; then
        notify-send "AppImages" "Launching $app_name without sandbox..." -i application-x-executable 2>/dev/null
        setsid -f "$real_target" </dev/null >/dev/null 2>&1 &
    fi
fi
