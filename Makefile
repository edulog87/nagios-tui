# Makefile for nagios-tui

# Project variables
NAME         := nagios-tui
VENV         := venv
PYTHON       := $(VENV)/bin/python
PIP          := $(VENV)/bin/pip
PYINSTALLER  := $(VENV)/bin/pyinstaller

# Installation paths
PREFIX       ?= /usr/local
BINDIR       := $(PREFIX)/bin

.PHONY: all help dev test lint run clean build bin install uninstall

all: lint test bin

help:
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@echo "  dev         Install development dependencies"
	@echo "  test        Run unit tests"
	@echo "  lint        Run linter and type checking"
	@echo "  run         Run application from source"
	@echo "  build       Generate Python distributions (wheel/sdist)"
	@echo "  bin         Generate standalone binary executable"
	@echo "  install     Install binary to $(BINDIR) (requires sudo)"
	@echo "  uninstall   Remove binary from $(BINDIR) (requires sudo)"
	@echo "  clean       Clean temporary and build files"

dev:
	$(PIP) install -e ".[dev]"

test:
	$(PYTHON) -m pytest tests/ -v

lint:
	$(PYTHON) -m ruff check src/
	$(PYTHON) -m mypy src/nagios_tui/

run:
	$(PYTHON) -m nagios_tui

build:
	$(PYTHON) -m build

bin:
	$(PYINSTALLER) --onefile --name $(NAME) \
		--add-data "src/nagios_tui/theme.py:nagios_tui" \
		--collect-all textual \
		src/nagios_tui/__main__.py

install: bin
	sudo install -m 755 dist/$(NAME) $(BINDIR)/$(NAME)
	@echo "Installed in $(BINDIR)/$(NAME)"

uninstall:
	sudo rm -f $(BINDIR)/$(NAME)
	@echo "Uninstalled from $(BINDIR)/$(NAME)"

clean:
	rm -rf build/ dist/ *.egg-info .pytest_cache .mypy_cache .coverage
	find . -type d -name "__pycache__" -exec rm -rf {} +
