help:
    just --list

lint:
    ruff check
    ruff format --check --diff

format:
    ruff check --fix-only
    ruff format

test-python:
    cd python && python -m pytest

test-vscode:
    cd vscode && bun install --frozen-lockfile && bun run test

test:
    just lint
    just test-python
    just test-vscode

# regenerate the manifest of the conformance fixture
fixture-manifest:
    PYTHONPATH=python/src python -m file_stepper manifest conformance/features/steps

# build python/dist/*.whl and *.tar.gz
wheel:
    python -m build python

# build vscode/file-stepper-<version>.vsix
vsix:
    cd vscode && bun install --frozen-lockfile && bun run package

# check that a release tag like v1.2.3 matches both package versions
check-version TAG:
    python scripts/check_version.py {{TAG}}
