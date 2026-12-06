# copy to main.py
import lib.updater
from machine import Pin
import wifi
from secrets import GITHUB_REPO

wifi = wifi.Wifi()

def bootstrap():
    wifi.connect()

    lib.updater.check_for_updates(GITHUB_REPO)

def shutdown():
    wifi.disconnect(flash=True)
