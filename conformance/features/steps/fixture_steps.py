"""
Steps for the end-to-end conformance fixture.

Every file step appends the path it resolved to the file named by
`FILE_STEPPER_RECORD`, so the Python tests can compare behave's real
execution with `expected-links.json`, which the extension tests use as well.
"""

import json
import os
from pathlib import Path

from behave import given, step, then, use_step_matcher
from behave.runner import Context

from file_stepper import FileStep

ROOT = Path(__file__).parents[1]
EVENTS = "assets/{feature_stem}/{scenario|slug}/events/{event_type}"


# -- Registered before the file steps, so behave tries them first.


@given("a running server")
def running_server_impl(context: Context):
    pass


@given("a running server with config:")
def running_server_with_config_impl(context: Context):
    pass


@then("{key} equals asset 'shadowed.json'")
def shadowed_asset_impl(context: Context, key: str):
    pass


use_step_matcher("re")


@given(r"a regex step with (\d+) items")
def regex_impl(context: Context, count: str):
    pass


use_step_matcher("parse")


# -- File steps


class RecordingStep(FileStep):
    root = ROOT
    param_format = "quoted"

    def run(self, context: Context, path: Path, **params: str):
        if record := os.environ.get("FILE_STEPPER_RECORD"):
            feature = Path(context.feature.filename).resolve()
            entry = {
                "feature": feature.relative_to(self.root).as_posix(),
                "path": path.relative_to(self.root).as_posix(),
            }
            with Path(record).open("a", encoding="utf-8") as fp:
                fp.write(json.dumps(entry) + "\n")


class UpdateEvent(
    RecordingStep,
    keyword="when",
    patterns=(
        "receiving {event_type} update event {name} {state}",
        "receiving {event_type} update event {name}",
    ),
):
    file_param = "name"
    template = EVENTS + "/update/{name}"


class GenericEvent(
    RecordingStep,
    keyword="when",
    patterns=("receiving {event_type} event {name}",),
):
    file_param = "name"
    template = EVENTS + "/{name}"


class ResponseAsset(
    RecordingStep,
    keyword="then",
    patterns=("{key} equals asset {file_path}",),
):
    file_param = "file_path"
    template = "{feature_dir}/responses/{scenario|slug}/{file_path}"


class SharedFile(
    RecordingStep,
    keyword="step",
    patterns=("any keyword reads {file}",),
):
    file_param = "file"
    template = "shared/{file}"


# -- Registered after the file steps, so they never shadow them.


@step("{anything} is ignored")
def ignored_impl(context: Context, anything: str):
    pass
