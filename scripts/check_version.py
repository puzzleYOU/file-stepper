"""Check that a release tag matches the Python and VS Code package versions."""

import json
import sys
from pathlib import Path

import tomllib

ROOT = Path(__file__).parents[1]


def main() -> int:
    tag = sys.argv[1]
    expected = tag.removeprefix("v")
    with (ROOT / "python" / "pyproject.toml").open("rb") as fp:
        python = tomllib.load(fp)["project"]["version"]
    vscode = json.loads(
        (ROOT / "vscode" / "package.json").read_text(encoding="utf-8")
    )["version"]
    if python != expected or vscode != expected:
        print(
            f"tag {tag} does not match the package versions:"
            f" python {python}, vscode {vscode}",
            file=sys.stderr,
        )
        return 1
    print(f"tag {tag} matches the package versions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
