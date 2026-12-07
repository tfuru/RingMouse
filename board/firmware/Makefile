PIO ?= pio
ENV ?= seeed_xiao_nrf52840_plus
ENV_FLAG := $(if $(ENV),-e $(ENV),)

.PHONY: all build upload monitor clean

all: build

build:
	$(PIO) run $(ENV_FLAG)

upload:
	$(PIO) run $(ENV_FLAG) -t upload

monitor:
	$(PIO) device monitor

clean:
	$(PIO) run $(ENV_FLAG) -t clean
