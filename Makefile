# Makefile for running linters and tests in development and CI
#
# Note that we always redirect stderr to stdout for every command (2>&1). This
# is because Github Actions buffers the two streams separately, and so lines can
# be printed out of order there without this.

# ----------------------------------------------------------------------------
# Self-Documented Makefile
# ref: http://marmelab.com/blog/2016/02/29/auto-documented-makefile.html
# ----------------------------------------------------------------------------

.PHONY: help docs
.DEFAULT_GOAL := help

# Use a single shell instance for each recipe
.ONESHELL:

help:											## ⁉️  - Display help comments for each make command
	@grep -E '^[0-9a-zA-Z_-]+:.*? .*$$'  \
		$(MAKEFILE_LIST)  \
		| awk 'BEGIN { FS=":.*?## " }; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'  \
		| sort

SHELL := /bin/bash

# Echo commands as they're executed and fail if any single command fails
.SHELLFLAGS := -exc

all: check test coverage ## 🧰 - Run everything

dj-check:	## ✅ - Run Django checks
	uv run ./manage.py check --settings=tests.settings

test: dj-check ## 🧪 - Run test suite
	@echo "🧪 - Running test suite"
	uv run tox

cov: dj-check ## 🧪 - Run test suite with coverage against current Python version for coverage reporting
	uv run pytest -v -n auto --color=yes --cov=brok

cov-reports: cov ## 🧪 - Generate coverage reportss
	uv run coverage report -m
	uv run coverage html
	uv run coverage lcov

check: ruff ty  ## 🔨 - Run linters and formatters in check mode (i.e. just report errors)

ruff: ## 🔨 - Run ruff linter and formatter in check mode
	uv run ruff check . 2>&1
	uv run ruff format --check --diff . 2>&1

ty: ## 🔨 - Run ty type checker
	uv run ty check 2>&1

format: ## 🔨 - Apply formatters (caution, changes files!)
	uv run ruff check . --fix 2>&1
	uv run ruff format . 2>&1

docs: ## 📚 - Build the documentation (warnings are errors)
	uv run sphinx-build -W --keep-going -b html docs docs/_build/html 2>&1

install:  ## 📦 - Install package and optional dependencies
	@echo "📦 - Installing package with testing and linting deps"
	uv sync
	uv run pre-commit install
