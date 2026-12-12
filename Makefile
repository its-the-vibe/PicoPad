PORT ?= 4003
MPREMOTE = mpremote connect port:rfc2217://localhost:$(PORT)

.PHONY: deploy

bootstrap:
	mpremote fs cp secrets.py :secrets.py
	mpremote mip install github:its-the-vibe/TinyUpdater/updater.py
# 	mpremote fs cp -r gui :
# 	mpremote fs cp -r touch :
	mpremote fs mkdir drivers
	mpremote fs cp drivers/boolpalette.py :drivers/boolpalette.py
	mpremote fs cp bootstrap_pico.py :bootstrap.py
	mpremote fs cp touch_setup.pico.py :touch_setup.py
	mpremote run bootstrap_pico.py

deploy:
	mpremote fs cp xmas_tree_screen.py :xmas_tree_screen.py
	mpremote fs cp pixel_tree_screen.py :pixel_tree_screen.py
	mpremote fs cp system_screen.py :system_screen.py
	mpremote fs cp system_hardware.py :system_hardware.py
	mpremote fs cp main.py :main.py
	mpremote fs cp secrets.py :secrets.py
	mpremote fs cp touch_setup.pico.py :touch_setup.py
	mpremote fs cp ili9486_16bit.py :ili9486_16bit.py
	mpremote fs cp wifi.py :wifi.py
	mpremote run main.py

dev:
	$(MPREMOTE) fs cp xmas_tree_screen.py :xmas_tree_screen.py
	$(MPREMOTE) fs cp pixel_tree_screen.py :pixel_tree_screen.py
	$(MPREMOTE) fs cp system_screen.py :system_screen.py
	$(MPREMOTE) fs cp system_hardware.py :system_hardware.py
	$(MPREMOTE) run main.py
