.PHONY: help install tui board tasks backlog

ARGS ?= --help

help:
	@printf '%s\n' \
		'  make install             Install project dependencies from the lockfile' \
		'  make tui                 Open the interactive board in the terminal' \
		'  make board               Start the optional Web UI without opening a browser' \
		'  make tasks               List tasks in plain text' \
		"  make backlog ARGS='...'  Run a Backlog.md command or show help"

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
