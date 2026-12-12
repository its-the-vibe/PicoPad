import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

import system_hardware


class HardwareTest(unittest.TestCase):
    def make_system(self, board):
        machine = types.ModuleType("machine")
        machine.mem32 = {0x40014000 + 29 * 8 + 4: 7, 0x4001C000 + 4 + 29 * 4: 123}
        machine.events = []
        machine.cs = 1
        machine.raw = 33000
        machine.fail = False

        class Pin:
            IN = 0

            def __init__(self, number):
                self.number = number

            def value(self):
                return machine.cs

            def init(self, mode, pull=None):
                machine.events.append(("pin", self.number, mode, pull))
                machine.mem32[0x40014000 + 29 * 8 + 4] = 5
                machine.mem32[0x4001C000 + 4 + 29 * 4] = 456

        class ADC:
            def __init__(self, channel):
                machine.events.append(("adc", channel))

            def read_u16(self):
                if machine.fail:
                    raise OSError("ADC failed")
                return machine.raw

        class PWM:
            def __init__(self, pin):
                machine.pwm_pin = pin.number

            def freq(self, frequency):
                machine.frequency = frequency

            def duty_u16(self, duty):
                machine.duty = duty

        machine.Pin, machine.ADC, machine.PWM = Pin, ADC, PWM
        machine.disable_irq = lambda: machine.events.append("disable") or 42
        machine.enable_irq = lambda state: machine.events.append(("enable", state))
        with patch.dict(sys.modules, {"machine": machine}), \
             patch.object(sys, "implementation", types.SimpleNamespace(_machine=board)):
            system = system_hardware.PicoSystem()
        return system, machine

    def test_pico_w_idle_read_restores_pins_and_interrupts(self):
        system, machine = self.make_system("Raspberry Pi Pico W with RP2040")
        with patch.object(system_hardware.time, "sleep_us", create=True) as sleep:
            self.assertAlmostEqual(system.voltage(), 33000 * 9.9 / 65535)
        sleep.assert_called_once_with(100)
        self.assertEqual(list(machine.mem32.values()), [7, 123])
        self.assertEqual(machine.events[-1], ("enable", 42))
        self.assertEqual(machine.pwm_pin, 13)
        self.assertEqual(machine.frequency, 1000)
        self.assertEqual(machine.duty, 65535)
        system.set_brightness(10)
        self.assertEqual(machine.duty, 6553)
        with self.assertRaises(ValueError):
            system.set_brightness(0)

    def test_busy_or_failed_read_does_not_leave_wifi_pins_modified(self):
        system, machine = self.make_system("Raspberry Pi Pico W with RP2040")
        machine.cs = 0
        self.assertIsNone(system.voltage())
        self.assertEqual(machine.events[-1], ("enable", 42))
        self.assertNotIn(("pin", 29, 0, None), machine.events)
        machine.cs = 1
        machine.fail = True
        with patch.object(system_hardware.time, "sleep_us", create=True), \
             self.assertRaises(OSError):
            system.voltage()
        self.assertEqual(list(machine.mem32.values()), [7, 123])
        self.assertEqual(machine.events[-1], ("enable", 42))

    def test_standard_pico_and_unsupported_board(self):
        system, machine = self.make_system("Raspberry Pi Pico with RP2040")
        self.assertAlmostEqual(system.voltage(), 33000 * 9.9 / 65535)
        self.assertIn(("adc", 29), machine.events)
        other, _ = self.make_system("Raspberry Pi Pico 2 W with RP2350")
        self.assertIsNone(other.voltage())


class SystemScreenTest(unittest.TestCase):
    def test_readings_and_brightness_buttons(self):
        tgui = types.ModuleType("gui.core.tgui")
        colors = types.ModuleType("gui.core.colors")
        widgets = types.ModuleType("gui.widgets")
        colors.BLACK = 0

        class Screen:
            def reg_task(self, coro, on_change=False):
                self.cancel_on_change = on_change
                coro.close()

        class Label:
            def __init__(self, writer, row, col, text):
                self.text = text

            def value(self, value):
                self.text = value

        class Button:
            def __init__(self, writer, row, col, **kwargs):
                self.callback = kwargs["callback"]

        tgui.Screen = Screen
        widgets.Label, widgets.Button = Label, Button
        widgets.CloseButton = lambda *args, **kwargs: None
        modules = {"gui": types.ModuleType("gui"), "gui.core": types.ModuleType("gui.core"),
                   "gui.core.tgui": tgui, "gui.core.colors": colors, "gui.widgets": widgets}
        source = Path(__file__).resolve().parents[1] / "system_screen.py"
        spec = importlib.util.spec_from_file_location("system_screen", source)
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, modules):
            spec.loader.exec_module(module)
        system = system_hardware.DesktopSystem()
        system.voltage = lambda: 4.95
        system.free_memory = lambda: 12345
        screen = module.SystemScreen(object(), system)
        self.assertEqual(screen.voltage_label.text, "VSYS: 4.95 V (approx)")
        self.assertEqual(screen.memory_label.text, "Free memory: 12345 bytes")
        for _ in range(12):
            screen.darker(None)
        self.assertEqual(screen.brightness_label.text, "Backlight: 10%")
        for _ in range(12):
            screen.brighter(None)
        self.assertEqual(screen.brightness_label.text, "Backlight: 100%")
        system.voltage = lambda: None
        system.free_memory = lambda: None
        screen.update_readings()
        self.assertEqual(screen.voltage_label.text, "VSYS: unavailable")
        self.assertEqual(screen.memory_label.text, "Free memory: unavailable")
        screen.after_open()
        self.assertTrue(screen.cancel_on_change)


if __name__ == "__main__":
    unittest.main()
