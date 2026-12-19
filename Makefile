.PHONY: help install board tasks backlog

ARGS ?= --help

help:
	@printf '%s\n' \
		'  make install             Install project dependencies from the lockfile' \
		'  make board               Start the local board without opening a browser' \
		'  make tasks               List tasks in plain text' \
		"  make backlog ARGS='...'  Run a Backlog.md command or show help"

install:
	npm ci --ignore-scripts

board:
	npm run --silent board

tasks:
	npm run --silent backlog -- task list --plain

backlog:
	npm run --silent backlog -- $(ARGS)
