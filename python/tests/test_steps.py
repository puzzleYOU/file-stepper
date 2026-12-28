from pathlib import Path

import pytest
from behave.runner import Context
from behave.step_registry import StepRegistry, setup_step_decorators

from file_stepper import (
    FileStep,
    FileStepError,
    ManifestError,
    StepLocation,
    build_manifest,
    steps as steps_module,
)

ROOT = Path("/project/features")


@pytest.fixture
def registry(monkeypatch: pytest.MonkeyPatch) -> StepRegistry:
    registry = StepRegistry()
    decorators = {}
    setup_step_decorators(decorators, registry)
    for keyword in ("given", "when", "then", "step"):
        monkeypatch.setattr(steps_module.behave, keyword, decorators[keyword])
    return registry


class Base(FileStep):
    root = ROOT
    param_format = "quoted"

    def run(self, context: Context, path: Path, **params: str):
        self.ran_with = (path, params)


def test_resolve_path():
    class Asset(Base):
        file_param = "file"
        template = "{feature_dir}/{feature_stem}/{scenario|slug}/{file}"

    location = StepLocation(ROOT / "sub" / "x.feature", "Some Scenario")
    path = Asset().resolve_path(location, {"file": "a.json"})
    assert path == ROOT / "sub/x/some-scenario/a.json"


def test_registers_patterns_in_order(registry: StepRegistry):
    class Asset(
        Base, keyword="then", patterns=("{a} then {file}", "{file} only")
    ):
        file_param = "file"
        template = "{file}"

    assert [m.pattern for m in registry.steps["then"]] == [
        "{a} then {file}",
        "{file} only",
    ]
    assert registry.steps["then"][0].func.file_step.__class__ is Asset


def test_call_converts_params_and_resolves(registry: StepRegistry):
    class Asset(Base, keyword="then", patterns=("{key} is {file}",)):
        file_param = "file"
        template = "assets/{scenario|slug}/{file}"

    class Feature:
        filename = str(ROOT / "a.feature")

    class Scenario:
        name = "My Scenario"

    class Context:
        feature = Feature
        scenario = Scenario

    instance = registry.steps["then"][0].func.file_step
    registry.steps["then"][0].func(Context, key="'k'", file="'f.json'")
    assert instance.ran_with == (
        ROOT / "assets/my-scenario/f.json",
        {"key": "k", "file": "f.json"},
    )


@pytest.mark.parametrize(
    ("keyword", "patterns", "template", "message"),
    [
        ("given", (), "{file}", "no patterns"),
        ("whenever", ("{file}",), "{file}", "keyword must be one of"),
        ("given", ("no field",), "{file}", "has no field 'file'"),
        ("given", ("{file:d}",), "{file}", "plain {name} fields"),
        ("given", ("{file} {file}",), "{file}", "plain {name} fields"),
        ("given", ("{} {file}",), "{file}", "plain {name} fields"),
        ("given", ("{{x}} {file}",), "{file}", "plain {name} fields"),
        ("given", ("{scenario} {file}",), "{file}", "shadows built-in"),
        ("given", ("{file}",), "{file}/{other}", "not provided by"),
    ],
)
def test_validation(
    registry: StepRegistry,
    keyword: str,
    patterns: tuple[str, ...],
    template: str,
    message: str,
):
    with pytest.raises(FileStepError, match=message):
        type(
            "Invalid",
            (Base,),
            {"file_param": "file", "template": template},
            keyword=keyword,
            patterns=patterns,
        )


def test_manifest(registry: StepRegistry):
    @steps_module.behave.given("a plain step {x}")
    def plain(context: Context, x: str):
        pass

    class Asset(Base, keyword="given", patterns=("asset {file}",)):
        file_param = "file"
        template = "assets/{file}"

    root, manifest = build_manifest(registry)
    assert root == ROOT
    assert manifest["steps"]["given"] == [
        {"pattern": "a plain step {x}"},
        {
            "pattern": "asset {file}",
            "file": {
                "param": "file",
                "template": "assets/{file}",
                "paramFormat": "quoted",
            },
        },
    ]


def test_manifest_requires_single_root(registry: StepRegistry):
    class A(Base, keyword="given", patterns=("a {file}",)):
        file_param = "file"
        template = "{file}"

    class B(Base, keyword="given", patterns=("b {file}",)):
        root = Path("/elsewhere")
        file_param = "file"
        template = "{file}"

    with pytest.raises(ManifestError, match="different roots"):
        build_manifest(registry)


def test_manifest_requires_file_steps(registry: StepRegistry):
    with pytest.raises(ManifestError, match="no file steps"):
        build_manifest(registry)
