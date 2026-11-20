#!/usr/bin/env python3
"""
Headset Jack Detection Daemon for i3 / PipeWire / ALSA.
Monitors the 3.5mm combo audio jack on Dell Latitude / Realtek ALC3246.
When a headset or headphone is plugged in, it triggers the Rofi mode selector.
When unplugged, it resets audio routing back to internal speakers and mic.
"""

import ctypes
import fcntl
import os
import select
import signal
import subprocess
import sys
import time

LOCK_FILE = f"/tmp/headset_daemon_{os.getuid()}.lock"
SCRIPT_PATH = os.path.expanduser("~/.config/i3/scripts/headset_mode.sh")

class pollfd(ctypes.Structure):
    _fields_ = [('fd', ctypes.c_int), ('events', ctypes.c_short), ('revents', ctypes.c_short)]

class snd_ctl_event_t(ctypes.Structure):
    _fields_ = [('type', ctypes.c_uint), ('data', ctypes.c_byte * 1024)]

def acquire_lock():
    """Ensure only one instance of the daemon runs per user."""
    lock_fd = open(LOCK_FILE, 'w')
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return lock_fd
    except BlockingIOError:
        print("Another instance of headset_daemon is already running. Exiting.")
        sys.exit(0)

def is_jack_plugged():
    """Check if the physical 3.5mm jack is plugged in."""
    try:
        out = subprocess.check_output(
            ["amixer", "-c", "0", "cget", "iface=CARD,name='Headphone Mic Jack'"],
            stderr=subprocess.DEVNULL,
            text=True
        )
        return "values=on" in out
    except Exception:
        return False

def close_rofi():
    """Close any open headset mode rofi menu."""
    subprocess.run(["pkill", "-f", "headset_mode.*--menu"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["pkill", "-f", "rofi.*󰋋 Audio Jack Mode"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def main():
    lock_fd = acquire_lock()

    def handle_signal(sig, frame):
        close_rofi()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    # Load ALSA library
    try:
        asound = ctypes.cdll.LoadLibrary('libasound.so.2')
    except Exception as e:
        print(f"Failed to load libasound: {e}", file=sys.stderr)
        asound = None

    ctl = ctypes.c_void_p()
    poller = None

    if asound:
        if asound.snd_ctl_open(ctypes.byref(ctl), b'hw:0', 0) == 0:
            asound.snd_ctl_subscribe_events(ctl, 1)
            count = asound.snd_ctl_poll_descriptors_count(ctl)
            pfds = (pollfd * count)()
            asound.snd_ctl_poll_descriptors(ctl, pfds, count)

            poller = select.poll()
            for p in pfds:
                poller.register(p.fd, p.events)

    last_state = is_jack_plugged()
    ev = snd_ctl_event_t()

    print(f"Headset daemon started. Initial jack state: {'Plugged' if last_state else 'Unplugged'}")

    try:
        while True:
            # Wait for event or 1s timeout
            if poller:
                poller.poll(1000)
                # Drain event queue
                while asound.snd_ctl_read(ctl, ctypes.byref(ev)) > 0:
                    pass
            else:
                time.sleep(1)

            curr_state = is_jack_plugged()
            if curr_state != last_state:
                # Jack state changed!
                time.sleep(0.3)  # Debounce contact settling
                curr_state = is_jack_plugged()  # Re-verify after debounce

                if curr_state != last_state:
                    last_state = curr_state
                    if curr_state:
                        # Plugged in!
                        print("Headset jack plugged in. Opening Rofi mode selector...")
                        close_rofi()
                        env = os.environ.copy()
                        if "DISPLAY" not in env:
                            env["DISPLAY"] = ":0"
                        subprocess.Popen([SCRIPT_PATH, "--menu"], env=env)
                    else:
                        # Unplugged!
                        print("Headset jack unplugged. Resetting audio routing...")
                        close_rofi()
                        subprocess.run([SCRIPT_PATH, "--unplugged"])

    finally:
        if asound and ctl:
            asound.snd_ctl_close(ctl)

if __name__ == "__main__":
    main()
