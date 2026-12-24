.PHONY: help install tui board tasks backlog run test

ARGS ?= --help

help:
	@printf '%s\n' \
		'  make install             Install project dependencies from the lockfile' \
		'  make tui                 Open the interactive board in the terminal' \
		'  make board               Start the optional Web UI without opening a browser' \
		'  make tasks               List tasks in plain text' \
		"  make backlog ARGS='...'  Run a Backlog.md command or show help" \
		'  make run                 Start the MOKA CLI with uv' \
		'  make test                Run the offline application tests'

install:
	npm ci --ignore-scripts

tui:
	@npm run --silent backlog -- board

board:
	npm run --silent board

tasks:
	npm run --silent backlog -- task list --plain

backlog:
	npm run --silent backlog -- $(ARGS)

run:
	uv run --locked python -m moka.cli

test:
	uv run --locked python -m unittest discover -s tests
