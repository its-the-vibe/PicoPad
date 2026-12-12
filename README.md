# PicoPad
An interactive 480×320 touchscreen display and UI project for the Raspberry Pi Pico using MicroPython.

```
pipx install mpremote
pip3 install micropython-rp2-pico_w-stubs --target ./typings

mpremote fs cp xmas_tree_screen.py :xmas_tree_screen.py
mpremote fs cp pixel_tree_screen.py :pixel_tree_screen.py
mpremote fs cp system_screen.py :system_screen.py
mpremote fs cp system_hardware.py :system_hardware.py
mpremote fs cp main.py :main.py
```

The System menu shows approximate VSYS voltage, free MicroPython heap, and
backlight controls (10–100%). Brightness lasts until reset. VSYS uses the
Pico's 3:1 divider and assumes a 3.3 V ADC reference; it is not a calibrated
battery reading. On Pico W (RP2040), GP29 is shared with Wi-Fi: the reading
is taken only when chip select is idle, with the pin restored immediately.
Other boards report voltage unavailable. The backlight uses GP13.

The desktop bridge simulates brightness and reports voltage as unavailable;
free heap is shown when supported by the local MicroPython build.
