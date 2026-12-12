import gc
import time


class PicoSystem:
    def __init__(self):
        import machine
        import sys

        self.machine = machine
        board = sys.implementation._machine
        self.is_pico_w = "Pico W with RP2040" in board
        self.is_pico = "Pico with RP2040" in board
        self.adc = machine.ADC(3) if self.is_pico_w else (
            machine.ADC(29) if self.is_pico else None
        )
        self.sense = machine.Pin(29)
        self.wifi_cs = machine.Pin(25) if self.is_pico_w else None
        self.backlight = machine.PWM(machine.Pin(13))
        self.backlight.freq(1000)
        self.brightness = 100
        self.set_brightness(self.brightness)

    def voltage(self):
        if self.adc is None:
            return None
        if not self.is_pico_w:
            return self.adc.read_u16() * 9.9 / 65535

        # GP29 is also the Wi-Fi clock. Restore its exact function and pad settings.
        irq = self.machine.disable_irq()
        try:
            if not self.wifi_cs.value():
                return None
            mem = self.machine.mem32
            ctrl_address = 0x40014000 + 29 * 8 + 4
            pad_address = 0x4001C000 + 4 + 29 * 4
            ctrl, pad = mem[ctrl_address], mem[pad_address]
            try:
                self.sense.init(self.machine.Pin.IN, pull=None)
                time.sleep_us(100)
                raw = self.adc.read_u16()
            finally:
                mem[pad_address] = pad
                mem[ctrl_address] = ctrl
        finally:
            self.machine.enable_irq(irq)
        return raw * 9.9 / 65535

    def free_memory(self):
        return gc.mem_free()

    def set_brightness(self, percent):
        if not 10 <= percent <= 100:
            raise ValueError("brightness must be between 10 and 100")
        self.backlight.duty_u16(percent * 65535 // 100)
        self.brightness = percent


class DesktopSystem:
    def __init__(self):
        self.brightness = 100

    def voltage(self):
        return None

    def free_memory(self):
        return gc.mem_free() if hasattr(gc, "mem_free") else None

    def set_brightness(self, percent):
        if not 10 <= percent <= 100:
            raise ValueError("brightness must be between 10 and 100")
        self.brightness = percent
