.PHONY: help install tui board tasks backlog run run-tui run-ascii test

ARGS ?= --help

help:
	@printf '%s\n' \
		'  make install             Install project dependencies from the lockfile' \
		'  make tui                 Open the interactive board in the terminal' \
		'  make board               Start the optional Web UI without opening a browser' \
		'  make tasks               List tasks in plain text' \
		"  make backlog ARGS='...'  Run a Backlog.md command or show help" \
		'  make run                 Start the plain MOKA CLI with uv' \
		'  make run-tui             Start MOKA in the full-screen terminal interface' \
		'  make run-ascii           Start MOKA with the animated ASCII transcript' \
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

run-tui:
	uv run --locked --extra terminal python -m moka.cli --tui

run-ascii:
	uv run --locked --extra terminal python -m moka.cli --ascii

test:
	uv run --locked --extra terminal python -m unittest discover -s tests
