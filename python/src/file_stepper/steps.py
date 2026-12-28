import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, ClassVar, NoReturn

import behave
from behave.runner import Context

from .template import PARAM_FORMATS, convert_param, placeholders, render

KEYWORDS = ("given", "when", "then", "step")
BUILTIN_VARIABLES = ("feature_stem", "feature_dir", "scenario")

_FIELD = re.compile(r"\{\{|\}\}|\{([^{}]*)\}")
_FIELD_NAME = re.compile(r"[A-Za-z]\w*")


class FileStepError(TypeError):
    pass


def pattern_fields(pattern: str) -> list[str] | None:
    """
    Parse the fields of a step pattern.

    Returns:
        The field names, or `None` if the pattern uses parse features the
        extension does not reproduce: typed or anonymous fields, repeated
        names and escaped braces.

    """
    names = []
    for match in _FIELD.finditer(pattern):
        name = match.group(1)
        if name is None or not _FIELD_NAME.fullmatch(name) or name in names:
            return None
        names.append(name)
    return names


@dataclass(frozen=True)
class StepLocation:
    feature_path: Path
    scenario_name: str

    @classmethod
    def from_context(cls, context: Context) -> "StepLocation":
        return cls(Path(context.feature.filename), context.scenario.name)

    def variables(self, root: Path) -> dict[str, str]:
        feature_path = self.feature_path.resolve()
        return {
            "feature_stem": feature_path.stem,
            "feature_dir": feature_path.parent.relative_to(
                root.resolve()
            ).as_posix(),
            "scenario": self.scenario_name,
        }


class FileStep(ABC):
    """
    A step whose parameters reference a file.

    The file's path is `root / template`, rendered with the step's parameters
    and the variables of `BUILTIN_VARIABLES`. Subclasses passing `keyword` and
    `patterns` are registered with behave:

        class JsonAsset(MyFileStep, keyword="then", patterns=(
            "{key} json equals asset {file_path}",
        )):
            file_param = "file_path"
            template = "assets/{feature_stem}/{scenario|slug}/{file_path}"

            def run(self, context, path, key, file_path): ...

    Patterns are registered in the given order and behave uses the first one
    that matches, so list the more specific ones first.
    """

    root: ClassVar[Path]
    template: ClassVar[str]
    file_param: ClassVar[str]
    param_format: ClassVar[str] = "raw"

    def __init_subclass__(
        cls,
        keyword: str | None = None,
        patterns: tuple[str, ...] = (),
        **kwargs: Any,
    ):
        super().__init_subclass__(**kwargs)
        if keyword is None:
            return
        _validate(cls, keyword, patterns)
        instance = cls()

        def step_impl(context: Context, **params: str):
            instance(context, **params)

        step_impl.__name__ = step_impl.__qualname__ = cls.__name__
        # behave reports the location of the unwrapped function
        step_impl.__wrapped__ = cls.run
        step_impl.file_step = instance
        # The same decorators step modules use: behave may replace
        # `behave.step_registry.registry`, but not the registry they add to.
        decorator = getattr(behave, keyword)
        for pattern in patterns:
            decorator(pattern)(step_impl)

    def resolve_path(
        self, location: StepLocation, params: dict[str, str]
    ) -> Path:
        variables = {**params, **location.variables(self.root)}
        return self.root / render(self.template, variables)

    @abstractmethod
    def run(self, context: Context, path: Path, **params: str) -> None: ...

    def __call__(self, context: Context, **raw: str) -> None:
        params = {
            name: convert_param(value, self.param_format)
            for name, value in raw.items()
        }
        path = self.resolve_path(StepLocation.from_context(context), params)
        self.run(context, path, **params)


def _validate(cls: type[FileStep], keyword: str, patterns: tuple[str, ...]):
    if keyword not in KEYWORDS:
        _fail(cls, f"keyword must be one of {KEYWORDS}, got {keyword!r}")
    if not patterns:
        _fail(cls, "no patterns given")
    for attribute in ("root", "template", "file_param"):
        if not hasattr(cls, attribute):
            _fail(cls, f"missing class attribute {attribute!r}")
    if cls.param_format not in PARAM_FORMATS:
        _fail(cls, f"param_format must be one of {PARAM_FORMATS}")
    variables = [name for name, _ in placeholders(cls.template)]
    for pattern in patterns:
        _validate_pattern(cls, pattern, variables)


def _validate_pattern(cls: type[FileStep], pattern: str, variables: list[str]):
    fields = pattern_fields(pattern)
    if fields is None:
        _fail(cls, f"pattern {pattern!r} may only use plain {{name}} fields")
    if clashes := [name for name in fields if name in BUILTIN_VARIABLES]:
        _fail(cls, f"pattern {pattern!r} shadows built-in variables {clashes}")
    if cls.file_param not in fields:
        _fail(cls, f"pattern {pattern!r} has no field {cls.file_param!r}")
    known = set(fields) | set(BUILTIN_VARIABLES)
    if unknown := [name for name in variables if name not in known]:
        _fail(cls, f"template uses {unknown} not provided by {pattern!r}")


def _fail(cls: type[FileStep], message: str) -> NoReturn:
    msg = f"{cls.__name__}: {message}"
    raise FileStepError(msg)
