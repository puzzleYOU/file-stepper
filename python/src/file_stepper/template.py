"""
Path templates and parameter formats.

Everything in here has a twin in the VS Code extension
(`vscode/src/spec.ts`). Both are checked against `conformance/cases.json`,
so change them together.
"""

import re
import unicodedata
from collections.abc import Mapping

PARAM_FORMATS = ("raw", "quoted")

_PLACEHOLDER = re.compile(r"\{(\w+)(?:\|(\w+))?\}")


class TemplateError(ValueError):
    pass


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode().lower().replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


FILTERS = {"slug": slug}


def placeholders(template: str) -> list[tuple[str, str | None]]:
    """
    Parse the placeholders of a template.

    Returns:
        A `(variable, filter)` pair for each placeholder.

    Raises:
        TemplateError: If a placeholder is malformed or uses an unknown filter.

    """
    found = _PLACEHOLDER.findall(template)
    rest = _PLACEHOLDER.sub("", template)
    if "{" in rest or "}" in rest:
        msg = f"malformed placeholder in template {template!r}"
        raise TemplateError(msg)
    result = []
    for name, filter_name in found:
        if filter_name and filter_name not in FILTERS:
            msg = f"unknown filter {filter_name!r} in template {template!r}"
            raise TemplateError(msg)
        result.append((name, filter_name or None))
    return result


def render(template: str, variables: Mapping[str, str]) -> str:
    placeholders(template)

    def replace(match: re.Match) -> str:
        name, filter_name = match.groups()
        if name not in variables:
            msg = f"unknown variable {name!r} in template {template!r}"
            raise TemplateError(msg)
        value = variables[name]
        return FILTERS[filter_name](value) if filter_name else value

    return _PLACEHOLDER.sub(replace, template)


def convert_param(value: str, param_format: str) -> str:
    if param_format == "quoted":
        return unquote(value)
    return value


def unquote(value: str) -> str:
    if len(value) > 1 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value
