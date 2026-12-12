import asyncio

from gui.core.colors import BLACK
from gui.core.tgui import Screen
from gui.widgets import Button, CloseButton, Label


class SystemScreen(Screen):
    def __init__(self, wri, system):
        super().__init__()
        self.system = system
        Label(wri, 20, 20, "System")
        self.voltage_label = Label(wri, 55, 20, 240)
        self.memory_label = Label(wri, 80, 20, 240)
        self.brightness_label = Label(wri, 115, 20, 240)
        Button(wri, 145, 20, text="-", width=70, height=50, callback=self.darker)
        Button(wri, 145, 110, text="+", width=70, height=50, callback=self.brighter)
        CloseButton(wri, bgcolor=BLACK)
        self.update_readings()
        self.update_brightness()

    def darker(self, button):
        self.system.set_brightness(max(10, self.system.brightness - 10))
        self.update_brightness()

    def brighter(self, button):
        self.system.set_brightness(min(100, self.system.brightness + 10))
        self.update_brightness()

    def update_brightness(self):
        self.brightness_label.value("Backlight: {}%".format(self.system.brightness))

    def update_readings(self):
        voltage = self.system.voltage()
        memory = self.system.free_memory()
        self.voltage_label.value("VSYS: unavailable" if voltage is None else
                                 "VSYS: {:.2f} V (approx)".format(voltage))
        self.memory_label.value("Free memory: unavailable" if memory is None else
                                "Free memory: {} bytes".format(memory))

    def after_open(self):
        self.reg_task(self.refresh(), True)

    async def refresh(self):
        while True:
            await asyncio.sleep_ms(2000)
            self.update_readings()
