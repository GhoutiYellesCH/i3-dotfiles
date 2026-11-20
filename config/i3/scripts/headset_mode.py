#!/usr/bin/env python3
import json
import os
import subprocess
import sys

ROFI_THEME = os.path.expanduser("~/.config/rofi/themes/rofi-network.rasi")

def get_audio_info():
    """Dynamically discover sink ID, source ID, card ID, and route indices."""
    try:
        out = subprocess.check_output(["pw-dump"], text=True)
        data = json.loads(out)
    except Exception as e:
        print(f"Error querying pw-dump: {e}", file=sys.stderr)
        return None

    sink_id = None
    source_id = None
    card_id = None
    routes = {}

    for obj in data:
        props = obj.get("info", {}).get("props", {})
        media_class = props.get("media.class", "")
        node_name = props.get("node.name", "")
        device_name = props.get("device.name", "")

        if media_class == "Audio/Sink" and ("analog-stereo" in node_name or "analog" in node_name):
            sink_id = obj["id"]
        elif media_class == "Audio/Source" and ("analog-stereo" in node_name or "analog" in node_name):
            source_id = obj["id"]
        elif "alsa_card" in device_name and "pci" in device_name:
            card_id = obj["id"]
            for r in obj.get("info", {}).get("params", {}).get("EnumRoute", []):
                routes[r.get("name")] = r.get("index")

    return {
        "sink_id": sink_id,
        "source_id": source_id,
        "card_id": card_id,
        "routes": routes
    }

def apply_mode(mode_name):
    info = get_audio_info()
    if not info or not info["sink_id"] or not info["source_id"]:
        print("Failed to detect audio devices", file=sys.stderr)
        return False

    sink_id = info["sink_id"]
    source_id = info["source_id"]
    routes = info["routes"]

    # Route index fallbacks if not found dynamically
    r_spk = routes.get("analog-output-speaker", 3)
    r_hp = routes.get("analog-output-headphones", 4)
    r_intmic = routes.get("analog-input-internal-mic", 0)
    r_extmic = routes.get("analog-input-headphone-mic", 1)
    r_headsetmic = routes.get("analog-input-headset-mic", 2)

    if mode_name == "headset":
        # Mode: Headset + Mic (Headphones out + Headset Mic in)
        subprocess.run(["wpctl", "set-route", str(sink_id), str(r_hp)], check=False)
        subprocess.run(["wpctl", "set-route", str(source_id), str(r_headsetmic)], check=False)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name='Headphone Playback Switch'", "on,on"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name='Headphone Playback Volume'", "87,87"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name='Speaker Playback Switch'", "off,off"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name=Capture Source", "1"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["pamixer", "--default-source", "-u"], check=False)
        subprocess.run([
            "notify-send", "-a", "Headset", "-i", "audio-headset",
            "Headset Connected", "Mode: Headset (Headphones + Mic)"
        ], check=False)
        print("Switched to Headset (Headphones + Mic)")

    elif mode_name == "headphones":
        # Mode: Headphones only (Headphones out + Laptop Internal Mic in)
        subprocess.run(["wpctl", "set-route", str(sink_id), str(r_hp)], check=False)
        subprocess.run(["wpctl", "set-route", str(source_id), str(r_intmic)], check=False)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name='Headphone Playback Switch'", "on,on"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name='Headphone Playback Volume'", "87,87"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name='Speaker Playback Switch'", "off,off"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name=Capture Source", "0"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run([
            "notify-send", "-a", "Headset", "-i", "audio-headphones",
            "Headphones Connected", "Mode: Headphones (Audio only, Laptop Mic)"
        ], check=False)
        print("Switched to Headphones (Audio only)")

    elif mode_name == "mic":
        # Mode: Mic only (Speakers out + External Mic in)
        subprocess.run(["wpctl", "set-route", str(sink_id), str(r_spk)], check=False)
        subprocess.run(["wpctl", "set-route", str(source_id), str(r_extmic)], check=False)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name='Speaker Playback Switch'", "on,on"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name='Headphone Playback Switch'", "off,off"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name=Capture Source", "2"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["pamixer", "--default-source", "-u"], check=False)
        subprocess.run([
            "notify-send", "-a", "Headset", "-i", "audio-input-microphone",
            "Microphone Connected", "Mode: External Mic (Laptop Speakers + Mic)"
        ], check=False)
        print("Switched to External Mic only")

    elif mode_name == "unplugged":
        # Mode: Unplugged / Reset (Speakers out + Internal Mic in)
        subprocess.run(["wpctl", "set-route", str(sink_id), str(r_spk)], check=False)
        subprocess.run(["wpctl", "set-route", str(source_id), str(r_intmic)], check=False)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name='Speaker Playback Switch'", "on,on"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name='Headphone Playback Switch'", "off,off"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run(["amixer", "-c", "0", "cset", "iface=MIXER,name=Capture Source", "0"], check=False, stdout=subprocess.DEVNULL)
        subprocess.run([
            "notify-send", "-a", "Headset", "-i", "audio-speakers",
            "Headset Unplugged", "Switched back to Laptop Speakers & Internal Mic"
        ], check=False)
        print("Restored default Speakers and Internal Mic")

    return True

def show_menu():
    # If another instance of this rofi menu is open, don't spawn a second one
    options = [
        "󰋎  Headset (Headphones + Mic)",
        "󰋋  Headphones (Audio Only)",
        "󰍬  External Mic (Speakers + Mic)"
    ]
    menu_input = "\n".join(options)

    cmd = [
        "rofi",
        "-dmenu",
        "-i",
        "-p", "󰋋 Audio Jack Mode",
        "-theme-str", "window { width: 440px; } listview { lines: 3; }",
    ]
    if os.path.exists(ROFI_THEME):
        cmd.extend(["-theme", ROFI_THEME])

    try:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        choice, _ = proc.communicate(input=menu_input)
        choice = choice.strip()
    except Exception as e:
        print(f"Error running rofi: {e}", file=sys.stderr)
        return

    if not choice:
        # User cancelled (e.g. pressed Escape)
        return

    if "Headset (Headphones + Mic)" in choice:
        apply_mode("headset")
    elif "Headphones (Audio Only)" in choice:
        apply_mode("headphones")
    elif "External Mic (Speakers + Mic)" in choice:
        apply_mode("mic")

def print_status():
    info = get_audio_info()
    print("Audio info:")
    print(json.dumps(info, indent=2))
    try:
        jack = subprocess.check_output(
            ["amixer", "-c", "0", "cget", "iface=CARD,name='Headphone Mic Jack'"],
            text=True
        )
        print("\nJack status:")
        print(jack.strip())
    except Exception as e:
        print(f"Jack query error: {e}")

if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "--menu"
    if arg in ("--menu", "-m"):
        show_menu()
    elif arg in ("--headset", "-hs"):
        apply_mode("headset")
    elif arg in ("--headphones", "-hp"):
        apply_mode("headphones")
    elif arg in ("--mic", "-mic"):
        apply_mode("mic")
    elif arg in ("--unplugged", "-u"):
        apply_mode("unplugged")
    elif arg in ("--status", "-s"):
        print_status()
    else:
        print(f"Usage: {sys.argv[0]} [--menu | --headset | --headphones | --mic | --unplugged | --status]")
