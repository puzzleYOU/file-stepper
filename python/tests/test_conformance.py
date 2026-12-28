"""Checks against `conformance/`, which the extension tests use as well."""

import json
import operator
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import pytest
from behave.matchers import ParseMatcher

from file_stepper import TemplateError, render, slug, unquote

CONFORMANCE = Path(__file__).parents[2] / "conformance"
FEATURES = CONFORMANCE / "features"
SRC = Path(__file__).parents[1] / "src"
CASES = json.loads((CONFORMANCE / "cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "case", CASES["slug"], ids=operator.itemgetter("input")
)
def test_slug(case: dict[str, Any]):
    assert slug(case["input"]) == case["expected"]


@pytest.mark.parametrize(
    "case", CASES["unquote"], ids=operator.itemgetter("input")
)
def test_unquote(case: dict[str, Any]):
    assert unquote(case["input"]) == case["expected"]


@pytest.mark.parametrize(
    "case", CASES["render"], ids=operator.itemgetter("template")
)
def test_render(case: dict[str, Any]):
    if case.get("error"):
        with pytest.raises(TemplateError):
            render(case["template"], case["variables"])
    else:
        assert render(case["template"], case["variables"]) == case["expected"]


@pytest.mark.parametrize(
    "case", CASES["match"], ids=lambda c: f"{c['pattern']} <- {c['text']}"
)
def test_match_agrees_with_behave(case: dict[str, Any]):
    class Matcher(ParseMatcher):
        CASE_SENSITIVE = case["caseSensitive"]

    arguments = Matcher(None, case["pattern"]).check_match(case["text"])

    if case["expected"] is None:
        assert arguments is None
    else:
        actual = {
            argument.name: {
                "start": argument.start,
                "end": argument.end,
                "value": argument.value,
            }
            for argument in arguments
        }
        assert actual == case["expected"]


def _run(*args: str, **env: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args],
        cwd=CONFORMANCE,
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join(
                filter(None, [str(SRC), os.environ.get("PYTHONPATH")])
            ),
            **env,
        },
        capture_output=True,
        text=True,
        check=False,
    )


def test_fixture_manifest_is_up_to_date():
    result = _run("-m", "file_stepper", "manifest", "features/steps", "--check")
    assert result.returncode == 0, result.stderr


def test_behave_resolves_expected_links(tmp_path: Path):
    record = tmp_path / "record.jsonl"
    result = _run(
        "-m", "behave", "features", "--format", "plain",
        FILE_STEPPER_RECORD=str(record),
    )  # fmt: skip
    assert result.returncode == 0, result.stdout + result.stderr

    resolved = defaultdict(list)
    for line in record.read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        resolved[entry["feature"]].append(entry["path"])
    expected = json.loads(
        (CONFORMANCE / "expected-links.json").read_text(encoding="utf-8")
    )
    assert dict(resolved) == {
        feature: [link["path"] for link in links]
        for feature, links in expected.items()
    }
    for links in expected.values():
        for link in links:
            assert (FEATURES / link["path"]).exists() == link["exists"]
