#!/usr/bin/env bash

# Ensure snap and flatpak desktop files are included in XDG_DATA_DIRS for rofi
if [[ ":$XDG_DATA_DIRS:" != *":/var/lib/snapd/desktop:"* ]]; then
    export XDG_DATA_DIRS="${XDG_DATA_DIRS:-/usr/local/share:/usr/share}:/var/lib/snapd/desktop"
fi

dir="$HOME/.config/rofi/menu"

case $1 in
    "1") theme="style-1"
        ;;
    "2") theme="style-2"
        ;;
esac

## Run
rofi \
    -show drun \
    -theme ${dir}/${theme}.rasi

