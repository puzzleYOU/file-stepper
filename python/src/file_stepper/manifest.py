"""
The manifest of all steps, written for the VS Code extension.

It tells the extension which steps exist and how their file parameters
resolve, without the extension having to run Python.
"""

import json
from pathlib import Path
from typing import Any

from behave.matchers import Matcher
from behave.step_registry import StepRegistry

from .steps import FileStep, pattern_fields

MANIFEST_NAME = "file-stepper.json"
VERSION = 1


class ManifestError(ValueError):
    pass


def build_manifest(registry: StepRegistry) -> tuple[Path, dict[str, Any]]:
    """
    Describe all registered steps in behave's matching order.

    Returns:
        The root directory of the file steps, which is where the manifest
        belongs, together with the manifest itself.

    Raises:
        ManifestError: If the steps cannot be described by one manifest.

    """
    roots = set()
    case_sensitivity = set()
    steps = {}
    for keyword, matchers in registry.steps.items():
        steps[keyword] = []
        for matcher in matchers:
            entry, file_step = _describe(matcher)
            steps[keyword].append(entry)
            if file_step is not None:
                roots.add(file_step.root.resolve())
            if "opaque" not in entry:
                case_sensitivity.add(_case_sensitive(matcher))

    if not roots:
        msg = "no file steps registered"
        raise ManifestError(msg)
    if len(roots) > 1:
        msg = f"file steps use different roots: {sorted(map(str, roots))}"
        raise ManifestError(msg)
    if len(case_sensitivity) > 1:
        msg = "steps mix case-sensitive and case-insensitive matching"
        raise ManifestError(msg)

    manifest = {
        "version": VERSION,
        "caseSensitive": case_sensitivity.pop(),
        "steps": steps,
    }
    return roots.pop(), manifest


def dump_manifest(manifest: dict[str, Any]) -> str:
    return json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"


def _describe(matcher: Matcher) -> tuple[dict[str, Any], FileStep | None]:
    file_step = getattr(matcher.func, "file_step", None)
    supported = (
        matcher.NAME == "parse" and pattern_fields(matcher.pattern) is not None
    )
    entry: dict[str, Any] = {"pattern": matcher.pattern}
    if not supported:
        if file_step is not None:
            msg = f"file step {matcher.describe()} uses an unsupported matcher"
            raise ManifestError(msg)
        # The extension assumes such steps never match.
        entry["opaque"] = True
    if file_step is not None:
        entry["file"] = {
            "param": file_step.file_param,
            "template": file_step.template,
            "paramFormat": file_step.param_format,
        }
    return entry, file_step


def _case_sensitive(matcher: Matcher) -> bool:
    # behave < 1.2.7 has no such attribute and matches case-insensitively
    return getattr(type(matcher), "CASE_SENSITIVE", False)
