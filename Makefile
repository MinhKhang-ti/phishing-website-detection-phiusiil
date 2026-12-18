.DEFAULT_GOAL := web
.PHONY: web run open setup help

PORT ?= 8765
export PYTHONUTF8 := 1
export MPLCONFIGDIR := $(CURDIR)/data/demo/mpl

ifeq ($(OS),Windows_NT)
VENV_PY := .venv/Scripts/python.exe
PYTHON ?= py -3.13
else
VENV_PY := .venv/bin/python
PYTHON ?= python3.13
endif

# Use the prepared environment without requiring shell activation.
DEMO_PY := $(if $(wildcard $(VENV_PY)),$(VENV_PY),$(PYTHON))

run: web

web open:
	@$(DEMO_PY) src/demo_server.py --port $(PORT) $(if $(filter open,$@),--open)

setup:
ifeq ($(wildcard $(VENV_PY)),)
	$(PYTHON) -m venv .venv
endif
	$(VENV_PY) -m pip install -r requirements-demo.txt

help:
	@echo make web             - Serve PhishLens at http://127.0.0.1:$(PORT)/
	@echo make open            - Start the server and open your browser
	@echo make web PORT=8766   - Use another port
	@echo make setup           - Install demo dependencies with Python 3.13
	@echo Ctrl+C               - Stop the server
