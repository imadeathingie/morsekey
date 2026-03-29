"""
Morse key USB HID — Pi Pico (MicroPython v1.20+)
-------------------------------------------------
Presents as a USB keyboard. Key mapping:
  Paddle left  (GP16) → '.'  (period  / dit)
  Paddle right (GP17) → '-'  (hyphen  / dah)
  Button A     (GP15) → ENTER  (e.g. launch)
  Button B     (GP14) → ESCAPE (e.g. exit)

Requires: micropython-usb-device-hid
  Install via mpremote:
    mpremote mip install usb-device-hid

  Or drop the 'usb' package from micropython-lib onto the Pico manually.
"""

import time
from machine import Pin
import usb.device
from usb.device.keyboard import KeyboardInterface, KeyCode

# ---------------------------------------------------------------------------
# Pin setup — all active LOW (component connects control pin to GND)
# ---------------------------------------------------------------------------
PADDLE_LEFT  = Pin(16, Pin.IN, Pin.PULL_UP)   # dit
PADDLE_RIGHT = Pin(17, Pin.IN, Pin.PULL_UP)   # dah
BUTTON_A     = Pin(15, Pin.IN, Pin.PULL_UP)
BUTTON_B     = Pin(14, Pin.IN, Pin.PULL_UP)

# ---------------------------------------------------------------------------
# Key mapping
# ---------------------------------------------------------------------------
# Standard HID keycodes. Adjust to whatever your software expects.
# Common choices for morse logging apps: period/hyphen, or left/right Ctrl.
MAP = {
    "paddle_left":  KeyCode.DOT,           # '.'  dit
    "paddle_right": KeyCode.MINUS,         # '-'  dah
    "button_a":     KeyCode.ENTER,
    "button_b":     KeyCode.ESCAPE,
}

# ---------------------------------------------------------------------------
# Debounce helper
# ---------------------------------------------------------------------------
DEBOUNCE_MS = 10

class DebouncedPin:
    def __init__(self, pin: Pin):
        self._pin = pin
        self._state = False          # current debounced state
        self._last_raw = False
        self._last_change = time.ticks_ms()

    def update(self) -> tuple[bool, bool]:
        """
        Call every loop iteration.
        Returns (state, changed):
          state   — True if currently pressed
          changed — True if state just flipped
        """
        raw = self._pin.value() == 0
        now = time.ticks_ms()
        if raw != self._last_raw:
            self._last_raw = raw
            self._last_change = now
        if time.ticks_diff(now, self._last_change) >= DEBOUNCE_MS:
            if raw != self._state:
                self._state = raw
                return self._state, True
        return self._state, False

# ---------------------------------------------------------------------------
# USB HID keyboard setup
# ---------------------------------------------------------------------------
kbd = KeyboardInterface()
usb.device.get().init(kbd, builtin_driver=True)

# Wait until USB enumeration is complete
while not kbd.is_open():
    time.sleep_ms(10)

print("USB HID keyboard ready.")

# ---------------------------------------------------------------------------
# Input objects
# ---------------------------------------------------------------------------
pins = {
    "paddle_left":  DebouncedPin(PADDLE_LEFT),
    "paddle_right": DebouncedPin(PADDLE_RIGHT),
    "button_a":     DebouncedPin(BUTTON_A),
    "button_b":     DebouncedPin(BUTTON_B),
}

pressed_keys: set[int] = set()

# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
def main():
    while True:
        changed = False

        for name, db_pin in pins.items():
            state, did_change = db_pin.update()
            if did_change:
                keycode = MAP[name]
                if state:
                    pressed_keys.add(keycode)
                else:
                    pressed_keys.discard(keycode)
                changed = True

        if changed:
            # Send the current set of held keys as a HID report.
            # KeyboardInterface.send_keys() accepts up to 6 simultaneous keys.
            kbd.send_keys(list(pressed_keys)[:6])

        time.sleep_ms(1)   # 1 ms poll — tight enough for comfortable keying

if __name__ == "__main__":
    main()
