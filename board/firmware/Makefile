PIO ?= pio
ENV ?= seeed_xiao_nrf52840_plus
ENV_FLAG := $(if $(ENV),-e $(ENV),)
PORT ?=
SECONDS ?= 10
PORT_FLAG := $(if $(PORT),--port $(PORT),)

.PHONY: all build upload monitor clean test check flash log verify

all: build

build:
	$(PIO) run $(ENV_FLAG)

upload:
	$(PIO) run $(ENV_FLAG) -t upload

monitor:
	$(PIO) device monitor

clean:
	$(PIO) run $(ENV_FLAG) -t clean

# Automation (see tools/devloop.py)
test:
	python3 tools/devloop.py test

check:
	python3 tools/devloop.py check

flash:
	python3 tools/devloop.py flash $(PORT_FLAG)

log:
	python3 tools/devloop.py log $(PORT_FLAG) --seconds $(SECONDS)

verify:
	python3 tools/devloop.py verify $(PORT_FLAG) --seconds $(SECONDS)
