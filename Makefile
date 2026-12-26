.PHONY: install test lint build run

install:
	python -m pip install -e ".[test]"

test:
	python -m pytest -q

lint:
	ruff check src tests

build:
	python -m build

run:
	python -m sirm_studio serve
